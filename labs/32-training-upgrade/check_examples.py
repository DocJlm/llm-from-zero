"""CPU behavior checks; no CUDA execution is claimed."""
import copy
from dataclasses import replace
import io
import math
from pathlib import Path
import tempfile
import unittest

import torch

import training_upgrade as lab


def small():
    return lab.Config(steps=6, history_limit=8, position_capacity=8, width=8, heads=2,
                      hidden=16, layers=1, update_targets=7, microbatch=3, eval_every=3)


def gradients(model, rows, parts, wrong=False):
    model.zero_grad(set_to_none=True)
    for group in parts:
        ids, positions, labels = lab.collate([rows[i] for i in group])
        total, count = lab.loss_sum(model(ids, positions), labels)
        denominator = count * len(parts) if wrong else sum(len(p) for p in parts)
        (total / denominator).backward()
    return {name: p.grad.detach().clone() for name, p in model.named_parameters()}


class Checks(unittest.TestCase):
    def test_01_predeclared_only_history_changes(self):
        a = lab.read_config(lab.HERE/'configs/context8.json')
        b = lab.read_config(lab.HERE/'configs/context32.json')
        self.assertEqual(replace(a, history_limit=32), b)

    def test_02_data_roles_and_vocabulary(self):
        documents, vocabulary = lab.read_data()
        self.assertEqual([sum(d['split'] == split for d in documents) for split in ('train', 'development')], [16, 8])
        self.assertEqual(len(vocabulary), 283)
        self.assertEqual({d['source_split'] for d in documents if d['split'] == 'development'}, {'validation', 'test'})
        self.assertNotIn('test', {d['split'] for d in documents})

    def test_03_anchor_targets_match_and_each_once(self):
        documents, vocabulary = lab.read_data()
        short, long = [lab.anchors(documents, vocabulary, lab.Config(history_limit=n)) for n in (8, 32)]
        for split in short:
            self.assertEqual([(r['document'], r['target_position'], r['target']) for r in short[split]],
                             [(r['document'], r['target_position'], r['target']) for r in long[split]])
            for a, b in zip(short[split], long[split]):
                self.assertEqual(a['inputs'], b['inputs'][-8:])
                self.assertEqual(a['positions'], b['positions'][-8:])
        self.assertEqual(len(short['train']), 782)
        self.assertEqual(len(short['development']), 392)
        self.assertEqual(sum(r['target'] == lab.UNK for r in short['development']), 54)
        for doc in documents:
            rows = [r for r in long[doc['split']] if r['document'] == doc['id']]
            self.assertEqual([r['target_position'] for r in rows], list(range(1, len(doc['text']) + 2)))
            self.assertEqual(rows[0]['inputs'], [lab.BOS])
            self.assertEqual(rows[-1]['target'], lab.EOS)

    def test_04_position_example(self):
        docs = [{'id': 'a', 'split': 'train', 'text': 'abcdefghijkl'}]
        vocab = lab.SPECIALS + list('abcdefghijkl')
        short = lab.anchors(docs, vocab, lab.Config(history_limit=8))['train'][11]
        long = lab.anchors(docs, vocab, lab.Config(history_limit=32))['train'][11]
        self.assertEqual(long['positions'], list(range(12)))
        self.assertEqual(short['positions'], list(range(4, 12)))
        self.assertEqual(short['target'], long['target'])

    def test_05_one_target_right_padding(self):
        rows = [{'inputs': [2, 4, 5], 'positions': [0, 1, 2], 'target': 3},
                {'inputs': [2], 'positions': [0], 'target': 1}]
        ids, pos, labels = lab.collate(rows)
        self.assertEqual(labels.tolist(), [[-100, -100, 3], [1, -100, -100]])
        self.assertEqual(ids.tolist(), [[2, 4, 5], [2, 0, 0]])
        self.assertEqual(int((labels != -100).sum()), 2)

    def test_06_initial_parameters_and_order_match(self):
        a, b = lab.Trainer(lab.Config(history_limit=8)), lab.Trainer(lab.Config(history_limit=32))
        self.assertTrue(lab.equal(a.model.state_dict(), b.model.state_dict()))
        self.assertEqual(a.initial_parameter_hash, b.initial_parameter_hash)
        self.assertEqual(sum(p.numel() for p in a.model.parameters()), 44608)
        self.assertEqual(a.stream.next(), b.stream.next())

    def test_07_padding_and_future_causality(self):
        trainer = lab.Trainer(small())
        ids = torch.tensor([[2, 4, 5]])
        pos = torch.tensor([[0, 1, 2]])
        padded = torch.tensor([[2, 4, 5, 0, 0]])
        padded_pos = torch.tensor([[0, 1, 2, 0, 0]])
        with torch.no_grad():
            expected = trainer.model(ids, pos)
            actual = trainer.model(padded, padded_pos)[:, :3]
            torch.testing.assert_close(expected, actual, rtol=1e-6, atol=1e-6)
            changed = ids.clone(); changed[0, 2] = 6
            torch.testing.assert_close(expected[:, :2], trainer.model(changed, pos)[:, :2], rtol=1e-6, atol=1e-6)

    def test_08_loss_denominator_and_ignored_gradient(self):
        scores = torch.zeros(2, 3, 7, requires_grad=True)
        labels = torch.tensor([[-100, -100, 4], [1, -100, -100]])
        total, count = lab.loss_sum(scores, labels)
        self.assertEqual(count, 2)
        self.assertAlmostEqual(float(total.detach())/count, math.log(7), places=6)
        (total/count).backward()
        self.assertEqual(float(scores.grad[0, :2].abs().sum()), 0)
        self.assertGreater(float(scores.grad[1, 0].abs().sum()), 0)

    def test_09_unequal_microbatches_match_large_batch(self):
        trainer = lab.Trainer(small())
        rows = trainer.rows['train'][:7]
        a = gradients(trainer.model, rows, [list(range(7))])
        b = gradients(trainer.model, rows, [[0, 1, 2], [3, 4, 5], [6]])
        wrong = gradients(trainer.model, rows, [[0, 1, 2], [3, 4, 5], [6]], wrong=True)
        for key in a:
            torch.testing.assert_close(a[key], b[key], rtol=2e-5, atol=2e-6)
        self.assertGreater(max(float((a[k]-wrong[k]).abs().max()) for k in a), 0.001)

    def test_10_last_update_uses_actual_denominator(self):
        stream = lab.Stream(10, 7, 1)
        self.assertEqual(len(stream.next()), 7)
        self.assertEqual(len(stream.next()), 3)
        self.assertEqual(len(stream.next()), 7)

    def test_11_actual_update_and_clear(self):
        trainer = lab.Trainer(small()); trainer.start()
        old = copy.deepcopy(trainer.model.state_dict())
        trainer.train_until(1)
        self.assertFalse(lab.equal(old, trainer.model.state_dict()))
        self.assertEqual(trainer.history[0]['micro_counts'], [3, 3, 1])
        self.assertTrue(all(p.grad is None for p in trainer.model.parameters()))
        self.assertTrue(all(p.dtype == torch.float32 for p in trainer.model.parameters()))

    def test_12_complete_resume_and_repeat(self):
        trainer = lab.Trainer(small()); trainer.start(); trainer.train_until(2)
        state = trainer.checkpoint(); trainer.train_until(6)
        expected = trainer.checkpoint()
        stream = io.BytesIO(); torch.save(state, stream); stream.seek(0)
        decoded = torch.load(stream, weights_only=True, map_location='cpu')
        for _ in range(2):
            resumed = lab.Trainer.restore(decoded); resumed.warmup(); resumed.train_until(6)
            self.assertTrue(lab.equal(expected, resumed.checkpoint()))

    def test_13_evaluation_warmup_no_training_changes(self):
        trainer = lab.Trainer(small()); trainer.start(); trainer.train_until(2)
        before = trainer.checkpoint()
        lab.evaluate(trainer.model, trainer.rows['development'], trainer.device, trainer.precision, 17)
        trainer.warmup()
        self.assertTrue(lab.equal(before, trainer.checkpoint()))

    def test_14_eval_weighted_manual(self):
        trainer = lab.Trainer(small())
        rows = trainer.rows['development'][:7]
        result = lab.evaluate(trainer.model, rows, trainer.device, trainer.precision, 3)
        values = []
        with torch.no_grad():
            for row in rows:
                ids, pos, _ = lab.collate([row])
                scores = trainer.model(ids, pos)[0, -1]
                values.append(float(torch.logsumexp(scores, -1) - scores[row['target']]))
        self.assertAlmostEqual(result['mean_nll'], math.fsum(values)/7, places=6)

    def test_15_stream_rng_and_bad_cursor(self):
        stream = lab.Stream(5, 3, 1); stream.next(); stream.next()
        state = stream.state()
        expected = [stream.next() for _ in range(5)]
        resumed = lab.Stream(5, 3, 999); resumed.restore(state)
        self.assertEqual(expected, [resumed.next() for _ in range(5)])
        state['cursor'] = 8
        with self.assertRaises(ValueError): resumed.restore(state)

    def test_16_invalid_shapes_labels_and_positions(self):
        trainer = lab.Trainer(small())
        with self.assertRaises(ValueError): trainer.model(torch.tensor([[2.0]]), torch.tensor([[0]]))
        with self.assertRaises(ValueError): trainer.model(torch.tensor([[2]]), torch.tensor([[8]]))
        with self.assertRaises(ValueError): lab.loss_sum(torch.zeros(1, 2, 3), torch.full((1, 2), -100))
        with self.assertRaises(ValueError): lab.loss_sum(torch.zeros(1, 2, 3), torch.tensor([[0, 3]]))

    def test_17_device_and_precision_errors(self):
        with self.assertRaises(ValueError): lab.select_device('cpu', 'bf16')
        with self.assertRaises(ValueError): lab.select_device('mps', 'fp32')
        with self.assertRaises(ValueError): lab.select_device('cpu', 'fp16')
        if not torch.cuda.is_available():
            with self.assertRaisesRegex(ValueError, 'CUDA is unavailable'): lab.select_device('cuda:0', 'fp32')

    def test_18_bad_resume_contract(self):
        trainer = lab.Trainer(small()); trainer.start()
        state = trainer.checkpoint()
        broken = copy.deepcopy(state); del broken['optimizer']
        with self.assertRaises(ValueError): lab.Trainer.restore(broken)
        broken = copy.deepcopy(state); broken['runtime']['torch'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'runtime'): lab.Trainer.restore(broken)
        broken = copy.deepcopy(state); broken['identity']['data_sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'identity'): lab.Trainer.restore(broken)

    def test_19_save_new_directory(self):
        trainer = lab.Trainer(small()); trainer.start(); trainer.train_until(1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'run'
            lab.save(path, trainer, trainer.report())
            self.assertTrue(lab.equal(lab.load(path/'last.pt'), trainer.checkpoint()))
            with self.assertRaises(FileExistsError): lab.save(path, trainer, trainer.report())

    def test_20_timing_not_checkpoint_and_no_gpu_claim(self):
        trainer = lab.Trainer(small()); trainer.start(); trainer.warmup(); trainer.train_until(2)
        report = trainer.report()
        self.assertGreater(report['timing']['update_seconds'], 0)
        self.assertEqual(report['timing']['measured_effective_targets'], 14)
        self.assertIsNone(report['cuda_peak_allocated_bytes'])
        self.assertIsNone(report['cuda_peak_reserved_bytes'])
        self.assertNotIn('timing', trainer.checkpoint())

    def test_21_invalid_configuration(self):
        for kwargs in ({'history_limit': 33}, {'width': 7}, {'microbatch': 0}, {'steps': True}, {'learning_rate': math.nan}):
            with self.assertRaises(ValueError): lab.Config(**kwargs)


if __name__ == '__main__':
    unittest.main(verbosity=2)

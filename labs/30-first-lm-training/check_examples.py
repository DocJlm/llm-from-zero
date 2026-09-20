"""Behavior checks for data boundaries, loss denominators and actual recovery."""
import copy
import io
import json
import math
from pathlib import Path
import random
import tempfile
import unittest
from types import SimpleNamespace

import torch
from torch.nn import functional as F

import train as lab


def tiny_config():
    return lab.TrainConfig(steps=12, context=8, width=8, heads=2, hidden=16, layers=1,
                           batch_size=4, eval_every=4)


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = lab.read_documents()
        cls.vocab = lab.build_vocabulary(cls.documents)
        cls.samples, cls.unknowns = lab.make_samples(cls.documents, cls.vocab, 32)

    def test_01_split_ids_and_counts(self):
        groups = [{r['id'] for r in self.documents if r['split'] == split}
                  for split in ('train', 'validation', 'test')]
        self.assertEqual([len(g) for g in groups], [16, 4, 4])
        self.assertTrue(all(not groups[i] & groups[j] for i in range(3) for j in range(i + 1, 3)))

    def test_02_vocabulary_uses_train_only(self):
        changed = copy.deepcopy(self.documents)
        changed[-1]['text'] += '🦉'
        self.assertEqual(lab.build_vocabulary(changed), self.vocab)
        self.assertNotIn('🦉', self.vocab)
        self.assertEqual(len(self.vocab), 283)

    def test_03_unknowns_preserve_positions(self):
        ids, unknown = lab.encode('我🦉僻', self.vocab)
        self.assertEqual(ids[1:], [lab.UNK, lab.UNK])
        self.assertEqual([x['position'] for x in unknown], [1, 2])
        with self.assertRaisesRegex(ValueError, 'position 1'):
            lab.encode('我🦉', self.vocab, strict=True)

    def test_04_each_original_target_once(self):
        for doc in self.documents:
            sequence = [lab.BOS] + lab.encode(doc['text'], self.vocab)[0] + [lab.EOS]
            rows = [r for r in self.samples[doc['split']] if r['document'] == doc['id']]
            positions, targets = [], []
            for row in rows:
                start, length = row['offset'], len(row['inputs'])
                self.assertEqual(row['inputs'], sequence[start:start + length])
                positions.extend(range(start + 1, start + length + 1))
                targets.extend(row['targets'])
            self.assertEqual(positions, list(range(1, len(sequence))))
            self.assertEqual(targets, sequence[1:])
            self.assertEqual(targets.count(lab.EOS), 1)
            self.assertNotIn(lab.BOS, targets)

    def test_05_right_padding_contract(self):
        inputs, targets = lab.collate([{'inputs': [lab.BOS, 4, 5], 'targets': [4, 5, lab.EOS]},
                                      {'inputs': [lab.BOS], 'targets': [lab.EOS]}])
        self.assertEqual(inputs.tolist(), [[2, 4, 5], [2, 0, 0]])
        self.assertEqual(targets.tolist(), [[4, 5, 3], [3, -100, -100]])
        self.assertEqual(int((targets != lab.IGNORE).sum()), 4)

    def test_06_no_cross_document_target(self):
        docs = [{'id': 'a', 'split': 'train', 'text': '甲乙'}, {'id': 'b', 'split': 'train', 'text': '丙'}]
        vocab = lab.build_vocabulary(docs)
        samples, _ = lab.make_samples(docs, vocab, 2)
        self.assertEqual(samples['train'][1]['targets'], [lab.EOS])
        self.assertEqual(samples['train'][2]['inputs'][0], lab.BOS)
        self.assertEqual(samples['train'][2]['targets'][-1], lab.EOS)

    def test_07_padding_does_not_change_valid_logits(self):
        trainer = lab.Trainer(tiny_config())
        short = torch.tensor([[lab.BOS, 4, 5]])
        padded = torch.tensor([[lab.BOS, 4, 5, lab.PAD, lab.PAD]])
        with torch.no_grad():
            torch.testing.assert_close(trainer.model(short), trainer.model(padded)[:, :3], rtol=0, atol=1e-12)

    def test_08_loss_ignores_pads_not_unk(self):
        logits = torch.zeros((1, 3, 6), dtype=torch.float64, requires_grad=True)
        targets = torch.tensor([[lab.UNK, lab.EOS, lab.IGNORE]])
        loss = lab.decoder.language_loss(logits, targets)
        self.assertAlmostEqual(float(loss.detach()), math.log(6))
        loss.backward()
        self.assertEqual(float(logits.grad[0, 2].abs().sum()), 0)
        self.assertNotEqual(float(logits.grad[0, 0].abs().sum()), 0)

    def test_09_evaluation_is_token_weighted(self):
        trainer = lab.Trainer(tiny_config())
        rows = trainer.samples['validation'][:3]
        actual = lab.evaluate(trainer.model, rows, 2)
        sums, counts = [], []
        with torch.no_grad():
            for row in rows:
                x, y = lab.collate([row])
                selected = F.log_softmax(trainer.model(x), dim=-1).gather(-1, y.unsqueeze(-1))
                sums.append(-float(selected.sum()))
                counts.append(y.numel())
        self.assertAlmostEqual(actual['mean_nll'], math.fsum(sums) / sum(counts), places=12)
        self.assertEqual(actual['targets'], sum(counts))

    def test_10_baseline_hand_calculation(self):
        samples = {'train': [{'targets': [4, 4, 3]}], 'validation': [{'targets': [4, 1]}], 'test': [{'targets': [3]}]}
        result = lab.baselines(samples, 5)
        self.assertEqual(result['denominator'], 8)
        self.assertEqual(result['probabilities'], [1/8, 1/8, 1/8, 2/8, 3/8])
        self.assertAlmostEqual(result['splits']['validation']['unigram_mean_nll'], (-math.log(3/8) - math.log(1/8))/2)

    def test_11_no_data_leakage_in_baseline(self):
        changed = copy.deepcopy(self.samples)
        changed['validation'][0]['targets'] += [4] * 50
        a, b = lab.baselines(self.samples, len(self.vocab)), lab.baselines(changed, len(self.vocab))
        self.assertEqual(a['training_counts'], b['training_counts'])
        self.assertEqual(a['probabilities'], b['probabilities'])

    def test_12_sampler_last_batch_and_resume_rng(self):
        stream = lab.BatchStream(5, 3, 7101)
        first, last = stream.next_indices(), stream.next_indices()
        self.assertEqual([len(first), len(last)], [3, 2])
        self.assertEqual(sorted(first + last), list(range(5)))
        state = stream.state_dict()
        expected = [stream.next_indices() for _ in range(7)]
        restored = lab.BatchStream(5, 3, 1)
        restored.load_state_dict(state)
        self.assertEqual([restored.next_indices() for _ in range(7)], expected)
        wrong = lab.BatchStream(5, 3, 1)
        wrong_state = copy.deepcopy(state)
        wrong_state['rng'] = wrong.generator.get_state()
        wrong.load_state_dict(wrong_state)
        self.assertNotEqual([wrong.next_indices() for _ in range(7)], expected)

    def test_13_sampler_rejects_bad_states(self):
        stream = lab.BatchStream(5, 3, 1)
        for key, value in [('cursor', 6), ('cursor', True), ('order', [0]*5), ('epoch', -1), ('size', 4)]:
            state = stream.state_dict()
            state[key] = value
            with self.assertRaises(ValueError):
                stream.load_state_dict(state)

    def test_14_training_updates_and_clears_gradients(self):
        trainer = lab.Trainer(tiny_config())
        trainer.start()
        before = copy.deepcopy(trainer.model.state_dict())
        trainer.train_until(2)
        self.assertFalse(lab.equal_state(before, trainer.model.state_dict()))
        self.assertTrue(all(p.grad is None for p in trainer.model.parameters()))
        self.assertTrue(all(math.isfinite(row['batch_mean_nll_before_update']) for row in trainer.history))

    def test_15_complete_checkpoint_recovery(self):
        trainer = lab.Trainer(tiny_config())
        trainer.start()
        trainer.train_until(5)
        state = trainer.checkpoint()
        trainer.train_until(12)
        expected = trainer.checkpoint()
        buffer = io.BytesIO()
        torch.save(state, buffer)
        buffer.seek(0)
        restored = lab.Trainer.restore(torch.load(buffer, weights_only=True))
        restored.train_until(12)
        self.assertTrue(lab.equal_state(expected, restored.checkpoint()))
        # Reusing the same decoded checkpoint cannot mutate its optimizer tensors.
        repeated = lab.Trainer.restore(state)
        repeated.train_until(12)
        self.assertTrue(lab.equal_state(expected, repeated.checkpoint()))

    def test_16_missing_optimizer_and_cursor_change_path(self):
        trainer = lab.Trainer(tiny_config())
        trainer.start()
        trainer.train_until(5)
        checkpoint = trainer.checkpoint()
        trainer.train_until(6)
        expected = trainer.model.state_dict()
        no_optimizer = lab.Trainer.restore(checkpoint)
        no_optimizer.optimizer.state.clear()
        no_optimizer.train_until(6)
        self.assertFalse(lab.equal_state(expected, no_optimizer.model.state_dict()))
        wrong_cursor = lab.Trainer.restore(checkpoint)
        wrong_cursor.stream.cursor = 0
        wrong_cursor.train_until(6)
        self.assertFalse(lab.equal_state(expected, wrong_cursor.model.state_dict()))

    def test_17_eval_and_generation_do_not_change_training(self):
        trainer = lab.Trainer(tiny_config())
        trainer.start()
        trainer.train_until(3)
        state = trainer.checkpoint()
        trainer.train_until(4)
        expected = trainer.checkpoint()
        extra = lab.Trainer.restore(state)
        lab.evaluate(extra.model, extra.samples['validation'], 3)
        lab.generate(extra.model, extra.vocabulary, max_new_tokens=20)
        self.assertTrue(lab.equal_state(state, extra.checkpoint()))
        extra.train_until(4)
        self.assertTrue(lab.equal_state(expected, extra.checkpoint()))

    def test_18_report_does_not_change_rng_or_checkpoint(self):
        trainer = lab.Trainer(tiny_config())
        trainer.start()
        trainer.train_until(2)
        state = trainer.checkpoint()
        report = trainer.report(include_test=False)
        self.assertFalse(report['test_evaluated'])
        self.assertNotIn('test', report['selected'])
        self.assertNotIn('test', report['baselines']['splits'])
        self.assertTrue(lab.equal_state(state, trainer.checkpoint()))

    def test_19_checkpoint_identity_and_missing_state(self):
        trainer = lab.Trainer(tiny_config())
        trainer.start()
        state = trainer.checkpoint()
        for key in ('optimizer', 'sampler', 'torch_rng'):
            broken = copy.deepcopy(state)
            del broken[key]
            with self.assertRaisesRegex(ValueError, 'complete'):
                lab.Trainer.restore(broken)
        state['identity']['data_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'hash'):
            lab.Trainer.restore(state)

    def test_20_step_and_best_schedule_validation(self):
        trainer = lab.Trainer(tiny_config())
        trainer.start()
        trainer.train_until(4)
        for field, value in [('step', 5), ('evaluations', [])]:
            state = trainer.checkpoint()
            state[field] = value
            with self.assertRaises(ValueError):
                lab.Trainer.restore(state)
        state = trainer.checkpoint()
        state['best']['step'] = 3
        with self.assertRaisesRegex(ValueError, 'best'):
            lab.Trainer.restore(state)

    def test_21_eos_and_forbidden_ids(self):
        class Fixed(torch.nn.Module):
            def __init__(self, token):
                super().__init__()
                self.config = SimpleNamespace(context=3)
                self.token = token
            def forward(self, ids):
                result = torch.full((*ids.shape, len(Checks.vocab)), -1000., dtype=torch.float64)
                result[..., self.token] = 20
                result[..., lab.PAD] = result[..., lab.BOS] = 100
                return result
        model = Fixed(lab.EOS).train()
        generated = lab.generate(model, self.vocab, prefix='我', greedy=True)
        self.assertEqual(generated['new_token_ids'], [lab.EOS])
        self.assertTrue(generated['stopped_on_eos'])
        self.assertTrue(model.training)
        unknown = lab.generate(Fixed(lab.UNK), self.vocab, prefix='', max_new_tokens=1, greedy=True)
        self.assertEqual(unknown['text'], '〈未知〉')

    def test_22_crop_positions_and_zero_generation(self):
        class Recorder(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.config = SimpleNamespace(context=3)
                self.seen = []
            def forward(self, ids):
                self.seen.append(ids.tolist()[0])
                logits = torch.full((*ids.shape, len(Checks.vocab)), -1000., dtype=torch.float64)
                logits[..., 4] = 0
                return logits
        model = Recorder()
        result = lab.generate(model, self.vocab, prefix='我', max_new_tokens=4, greedy=True)
        self.assertEqual([len(s) for s in model.seen], [2, 3, 3, 3])
        self.assertEqual(result['cropped_steps'], 2)
        self.assertEqual(lab.generate(model, self.vocab, max_new_tokens=0)['new_token_ids'], [])

    def test_23_invalid_generation_and_configuration(self):
        trainer = lab.Trainer(tiny_config())
        for kwargs in ({'max_new_tokens': -1}, {'temperature': 0}, {'temperature': math.nan}, {'prefix': '🦉'}):
            with self.assertRaises(ValueError):
                lab.generate(trainer.model, trainer.vocabulary, **kwargs)
        for kwargs in ({'steps': 0}, {'width': 7}, {'learning_rate': math.inf}, {'batch_size': True}, {'beta1': 1}):
            with self.assertRaises(ValueError):
                lab.TrainConfig(**kwargs)

    def test_24_new_output_and_restricted_load(self):
        trainer = lab.Trainer(tiny_config())
        trainer.start()
        trainer.train_until(1)
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / 'run'
            report = trainer.report(include_test=False)
            lab.save_run(destination, trainer, report)
            state = lab.load_checkpoint(destination / 'last.pt')
            self.assertTrue(lab.equal_state(state, trainer.checkpoint()))
            with self.assertRaises(FileExistsError):
                lab.save_run(destination, trainer, report)
            with self.assertRaisesRegex(ValueError, 'complete'):
                lab.Trainer.restore(lab.load_checkpoint(destination / 'best-for-generation.pt'))

    def test_25_duplicate_document_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.jsonl'
            rows = self.documents + [self.documents[0]]
            path.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                lab.read_documents(path)

    def test_26_formal_parameter_count_and_token_counts(self):
        trainer = lab.Trainer()
        self.assertEqual(sum(p.numel() for p in trainer.model.parameters()), 26496 + 64 * len(self.vocab))
        self.assertEqual(sum(len(row['targets']) for row in self.samples['train']), 782)
        self.assertEqual(sum(len(row['targets']) for row in self.samples['validation']), 194)
        self.assertEqual(sum(row['targets'].count(lab.UNK) for row in self.samples['validation']), 20)


if __name__ == '__main__':
    unittest.main(verbosity=2)

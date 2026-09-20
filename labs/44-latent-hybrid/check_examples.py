"""Small mechanism checks, including deliberate wrong implementations as counterexamples."""
import contextlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import torch

from common import leaf_weights, maximum_error, rotate
import hybrid
import latent
import run
import scalar_oracle as oracle

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / 'config.json').read_text(encoding='utf-8'))
torch.set_num_threads(1)


class Mechanisms(unittest.TestCase):
    def setUp(self):
        self.x, self.w, self.d = latent.make_inputs(CONFIG['mla'], CONFIG['seed'])
        self.hx, self.hw = hybrid.make_inputs(CONFIG['hybrid'], 2)
        self.docs = [0] * 7

    def assertTensor(self, a, b, tolerance=2e-12):
        self.assertEqual(tuple(a.shape), tuple(b.shape))
        self.assertLess(maximum_error(a, b), tolerance)

    def test_01_three_mla_outputs_and_probabilities(self):
        first, _, p = latent.forward(self.x, self.w, self.d, 'expanded')
        for mode in ('absorbed', 'output_absorbed'):
            other, _, probability = latent.forward(self.x, self.w, self.d, mode)
            self.assertTensor(first, other)
            self.assertTensor(p, probability)

    def test_02_all_parameters_receive_equivalent_gradients(self):
        reference = run.gradients(self.x, self.w, self.d, 'expanded', [7])
        for mode in ('absorbed', 'output_absorbed'):
            other = run.gradients(self.x, self.w, self.d, mode, [7])
            self.assertLess(oracle.nested_error(reference['input'], other['input']), 2e-12)
            for name in self.w:
                self.assertLess(oracle.nested_error(reference['parameters'][name], other['parameters'][name]), 2e-12)
                self.assertGreater(torch.tensor(other['parameters'][name]).abs().sum().item(), 0)

    def test_03_chunk_and_token_outputs(self):
        expected = latent.forward(self.x, self.w, self.d)[0]
        for mode in ('expanded', 'absorbed', 'output_absorbed'):
            for chunks in ([3, 2, 1, 1], [1] * 7, [2, 5]):
                result, cache = latent.cached(self.x, self.w, self.d, chunks, mode)
                self.assertTensor(expected, result)
                self.assertEqual(cache.positions, tuple(range(7)))

    def test_04_cached_graph_preserves_all_gradients(self):
        reference = run.gradients(self.x, self.w, self.d, 'expanded', [7])
        for mode in ('expanded', 'absorbed', 'output_absorbed'):
            other = run.gradients(self.x, self.w, self.d, mode, [3, 2, 1, 1])
            self.assertLess(oracle.nested_error(reference['input'], other['input']), 2e-12)
            for name in self.w:
                self.assertLess(oracle.nested_error(reference['parameters'][name], other['parameters'][name]), 2e-12)

    def test_05_scalar_mla_oracle(self):
        output, _, p = latent.forward(self.x, self.w, self.d)
        actual, expected_p = oracle.mla(self.x.tolist(), {k: v.tolist() for k, v in self.w.items()}, self.d.__dict__)
        self.assertLess(oracle.nested_error(output.tolist(), actual), 2e-12)
        self.assertLess(oracle.nested_error(p.tolist(), expected_p), 2e-12)

    def test_06_scalar_numerical_gradients(self):
        x = self.x.tolist()
        w = {k: v.tolist() for k, v in self.w.items()}
        objective = lambda: oracle.squared_objective(oracle.mla(x, w, self.d.__dict__)[0])
        analytic = run.gradients(self.x, self.w, self.d, 'output_absorbed', [7])
        input_grad = oracle.difference(objective, x, [0, 2, 1])
        self.assertAlmostEqual(input_grad, analytic['input'][0][2][1], delta=2e-8)
        for name, index in [('gain', [1]), ('key_up', [1, 0, 2]), ('output', [2, 3]), ('down', [1, 2])]:
            expected = analytic['parameters'][name]
            for value in index:
                expected = expected[value]
            self.assertAlmostEqual(oracle.difference(objective, w[name], index), expected, delta=2e-8)

    def test_07_nonunit_norm_gain_is_used(self):
        first = latent.forward(self.x, self.w, self.d)[0]
        weights = dict(self.w, gain=torch.ones_like(self.w['gain']))
        self.assertGreater(maximum_error(first, latent.forward(self.x, weights, self.d)[0]), 1e-3)

    def test_08_norm_cannot_move_across_projection(self):
        example = latent.norm_counterexample()
        self.assertGreater(oracle.nested_error(example['projection_after_norm'], example['norm_after_projection']), .5)
        self.assertGreater(oracle.nested_error(*example['gradients']), .2)

    def test_09_content_rotation_depends_on_history_position(self):
        query = torch.tensor([1., 2.], dtype=torch.float64)
        up = torch.tensor([[1., 0., 2.], [0., 1., 1.]], dtype=torch.float64)
        rotation = torch.tensor([[math.cos(1), -math.sin(1)], [math.sin(1), math.cos(1)]], dtype=torch.float64)
        self.assertGreater(maximum_error(up.T @ query, up.T @ rotation.T @ query), 1.)

    def test_10_mla_future_values_and_gradients_are_hidden(self):
        first = latent.forward(self.x, self.w, self.d)[0]
        edited = self.x.clone()
        edited[:, 4:] += 4
        self.assertTensor(first[:, :4], latent.forward(edited, self.w, self.d)[0][:, :4])
        x = self.x.clone().requires_grad_(True)
        latent.forward(x, self.w, self.d)[0][:, 3].sum().backward()
        self.assertEqual(x.grad[:, 4:].abs().sum().item(), 0)

    def test_11_mla_budget_and_actual_storage(self):
        budget = latent.cache_budget(self.d, 2, 7)
        self.assertEqual(list(budget['bytes'].values()), [1344, 1120, 560])
        self.assertEqual(budget['full_square_core_flops'], dict(expanded=2352, absorbed=3136))
        self.assertEqual(sum(v.numel() for v in self.w.values()), 129)
        with torch.no_grad():
            _, cache = latent.cached(self.x, self.w, self.d, [3, 2, 1, 1])
        self.assertEqual(cache.latent.untyped_storage().nbytes() + cache.rotary.untyped_storage().nbytes(), 560)

    def test_12_cache_append_rejects_wrong_start(self):
        _, cache, _ = latent.forward(self.x[:, :3], self.w, self.d)
        with self.assertRaisesRegex(ValueError, 'discontinuity'):
            latent.forward(self.x[:, 3:4], self.w, self.d, start=0, cache=cache)

    def test_13_mla_invalid_shapes_and_nonfinite(self):
        with self.assertRaises(ValueError):
            latent.forward(self.x.float(), self.w, self.d)
        with self.assertRaises(ValueError):
            latent.forward(self.x[:, :0], self.w, self.d)
        changed = self.x.clone(); changed[0, 0, 0] = math.inf
        with self.assertRaises(ValueError):
            latent.forward(changed, self.w, self.d)
        with self.assertRaises(ValueError):
            latent.Dimensions(rotary=3)
        with self.assertRaises(ValueError):
            latent.cached(self.x, self.w, self.d, [3, 3])

    def test_14_graph_reachability(self):
        expected = {'LL': [2, 3, 4, 5, 6], 'GL': list(range(7)), 'LG': list(range(7)), 'GG': list(range(7)), 'LLL': list(range(7))}
        for pattern, last in expected.items():
            actual = hybrid.reachable(pattern, 7, 3, self.docs)
            self.assertEqual(actual[-1][-1], last)
            self.assertEqual(actual, oracle.ancestors(pattern, 7, 3, self.docs))

    def test_15_scalar_multilayer_outputs(self):
        for pattern in CONFIG['hybrid']['patterns']:
            x, weights = hybrid.make_inputs(CONFIG['hybrid'], len(pattern))
            actual = hybrid.run(x, weights, pattern, 3, self.docs, [7])[0]
            expected = oracle.hybrid(x.tolist(), [{k: v.tolist() for k, v in w.items()} for w in weights], pattern, 3, self.docs)
            self.assertLess(oracle.nested_error(actual.tolist(), expected), 2e-12)

    def test_16_chunking_with_both_cache_policies(self):
        for pattern in CONFIG['hybrid']['patterns']:
            x, weights = hybrid.make_inputs(CONFIG['hybrid'], len(pattern))
            expected = hybrid.run(x, weights, pattern, 3, self.docs, [7], 'full')[0]
            for policy in ('full', 'compact'):
                for chunks in ([3, 2, 1, 1], [1] * 7, [2, 5]):
                    actual = hybrid.run(x, weights, pattern, 3, self.docs, chunks, policy)[0]
                    self.assertTensor(expected, actual)

    def test_17_cache_compaction_uses_real_storage(self):
        for pattern, expected in [('LL', 192), ('GL', 320), ('LG', 320), ('GG', 448)]:
            with torch.no_grad():
                _, caches = hybrid.run(self.hx, self.hw, pattern, 3, self.docs, [3, 2, 1, 1])
            actual = hybrid.footprint(caches)
            self.assertEqual(actual['logical_bytes'], expected)
            self.assertEqual(actual['storage_bytes'], expected)
        with torch.no_grad():
            _, full = hybrid.run(self.hx, self.hw, 'LL', 3, self.docs, [7], 'full')
        self.assertEqual(hybrid.footprint(full)['storage_bytes'], 448)

    def test_18_evicting_before_block_computation_is_wrong(self):
        probe = hybrid.early_eviction_probe(CONFIG['hybrid'])['probes']
        self.assertEqual(probe['original']['maximum_error'], 0.)
        self.assertGreater(probe['one_value_changed']['maximum_error'], 1e-5)
        self.assertEqual(probe['one_value_changed']['second_query_error'], 0.)

    def test_19_window_includes_current_and_endpoint(self):
        mask = hybrid.allowed_mask([3], list(range(7)), self.docs, 3)
        self.assertEqual(mask.tolist(), [[False, True, True, True, False, False, False]])
        self.assertEqual(hybrid.allowed_mask([3], list(range(7)), self.docs, 1).nonzero().tolist(), [[0, 3]])

    def test_20_forbidden_paths_have_zero_gradients(self):
        for pattern in CONFIG['hybrid']['patterns']:
            x, weights = hybrid.make_inputs(CONFIG['hybrid'], len(pattern))
            gradients = hybrid.input_jacobian(x, weights, pattern, 3, self.docs).abs().sum(-1)
            reachable = hybrid.reachable(pattern, 7, 3, self.docs)[-1]
            for t in range(7):
                for j in range(7):
                    if j in reachable[t]:
                        self.assertGreater(gradients[t, j].item(), 1e-8)  # Observation for these fixed weights only.
                    else:
                        self.assertEqual(gradients[t, j].item(), 0.)

    def test_21_document_isolation_and_global_leak(self):
        docs = CONFIG['hybrid']['split_documents']
        good = hybrid.input_jacobian(self.hx, self.hw, 'GL', 3, docs)
        bad = hybrid.input_jacobian(self.hx, self.hw, 'GL', 3, docs, True)
        self.assertEqual(good[3:, :3].abs().sum().item(), 0)
        self.assertGreater(bad[-1, :3].abs().sum().item(), .3)
        self.assertEqual(hybrid.document_positions(docs), [0, 1, 2, 0, 1, 2, 3])
        self.assertEqual(hybrid.reachable('GL', 7, 3, docs), oracle.ancestors('GL', 7, 3, docs))

    def test_22_isolated_and_leaking_cache_still_matches(self):
        docs = CONFIG['hybrid']['split_documents']
        for leak in (False, True):
            full = hybrid.run(self.hx, self.hw, 'GL', 3, docs, [7], 'full', leak)[0]
            cached = hybrid.run(self.hx, self.hw, 'GL', 3, docs, [3, 2, 1, 1], 'compact', leak)[0]
            self.assertTensor(full, cached)

    def test_23_multilayer_cached_gradients(self):
        results = []
        for chunks in ([7], [3, 2, 1, 1]):
            x = self.hx.clone().requires_grad_(True)
            w = [leaf_weights(item) for item in self.hw]
            out = hybrid.run(x, w, 'GL', 3, self.docs, chunks)[0]
            out.square().sum().backward()
            results.append([x.grad] + [value.grad for layer in w for value in layer.values()])
        for a, b in zip(*results, strict=True):
            self.assertTensor(a, b)

    def test_24_invalid_document_order_and_chunks(self):
        for docs in ([0, 0], [0, 1, 0, 1, 1, 1, 1], [False] * 7):
            with self.assertRaises(ValueError):
                hybrid.run(self.hx, self.hw, 'GL', 3, docs, [7])
        with self.assertRaises(ValueError):
            hybrid.run(self.hx, self.hw, 'GL', 0, self.docs, [7])

    def test_25_sink_hand_calculation_and_derivative(self):
        scores = torch.tensor([0., math.log(2.)], dtype=torch.float64)
        values = torch.tensor([[2.], [4.]], dtype=torch.float64)
        sink = torch.tensor(math.log(3.), dtype=torch.float64, requires_grad=True)
        out, p = hybrid.sink_attention(scores, values, sink)
        out.backward()
        self.assertAlmostEqual(out.item(), 5 / 3)
        self.assertTensor(p, torch.tensor([1 / 6, 2 / 6, 1 / 2], dtype=torch.float64))
        self.assertAlmostEqual(sink.grad.item(), -5 / 6)
        step = 1e-6
        plus = hybrid.sink_attention(scores, values, sink.detach() + step)[0]
        minus = hybrid.sink_attention(scores, values, sink.detach() - step)[0]
        self.assertAlmostEqual(((plus - minus) / (2 * step)).item(), sink.grad.item(), delta=1e-9)

    def test_26_sink_extremes_and_empty_reals(self):
        values = torch.tensor([[2.], [4.]], dtype=torch.float64)
        for logits, sink, expected in [([1000., -1000.], -1000., 2.), ([-1000., -1000.], 1000., 0.)]:
            out, p = hybrid.sink_attention(torch.tensor(logits, dtype=torch.float64), values, torch.tensor(sink, dtype=torch.float64))
            self.assertEqual(out.item(), expected)
            self.assertTrue(torch.isfinite(p).all().item())
        out, p = hybrid.sink_attention(torch.empty(0, dtype=torch.float64), torch.empty(0, 2, dtype=torch.float64), torch.tensor(0., dtype=torch.float64))
        self.assertEqual(out.tolist(), [0., 0.]); self.assertEqual(p.tolist(), [1.])

    def test_27_sink_shift_invariance_has_conditions(self):
        scores = torch.tensor([0., 1.], dtype=torch.float64)
        values = torch.tensor([[2.], [4.]], dtype=torch.float64)
        sink = torch.tensor(.5, dtype=torch.float64)
        original = hybrid.sink_attention(scores, values, sink)[0]
        self.assertTensor(original, hybrid.sink_attention(scores + 1000, values, sink + 1000)[0])
        self.assertGreater(maximum_error(original, hybrid.sink_attention(scores + 3, values, sink)[0]), .3)

    def test_28_sink_rejects_invalid_shapes_and_nan(self):
        with self.assertRaises(ValueError):
            hybrid.sink_attention(torch.tensor([math.nan], dtype=torch.float64), torch.ones(1, 1, dtype=torch.float64), torch.tensor(0., dtype=torch.float64))
        with self.assertRaises(ValueError):
            hybrid.sink_attention(torch.zeros(2, dtype=torch.float64), torch.ones(1, 1, dtype=torch.float64), torch.tensor(0., dtype=torch.float64))

    def test_29_depth_sharing_source_indices(self):
        result = hybrid.shared_sources()
        self.assertEqual(result['sources'][:20], list(range(20)))
        self.assertEqual(result['sources'][20:], [18, 18, 18, 18, 19])
        self.assertEqual(result['distinct_sources'], 20)
        self.assertEqual(result['query_layers'], 25)

    def test_30_input_creation_does_not_change_global_rng(self):
        before = torch.random.get_rng_state().clone()
        latent.make_inputs(CONFIG['mla'], CONFIG['seed'])
        self.assertTrue(torch.equal(before, torch.random.get_rng_state()))

    def test_31_non_cwd_and_refuse_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            first = subprocess.run([sys.executable, '-X', 'utf8', str(HERE / 'run.py'), '--output', 'one'], cwd=temp, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(first.returncode, 0, first.stderr)
            path = Path(temp) / 'one' / 'report.json'
            before = path.read_bytes()
            second = subprocess.run([sys.executable, '-X', 'utf8', str(HERE / 'run.py'), '--output', 'one'], cwd=temp, capture_output=True, text=True, encoding='utf-8')
            self.assertNotEqual(second.returncode, 0)
            self.assertIn('already exists', second.stderr)
            self.assertEqual(path.read_bytes(), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)

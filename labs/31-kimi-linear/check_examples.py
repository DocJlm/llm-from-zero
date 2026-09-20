"""Independent scalar oracles, hand calculations and interventions for Lab31."""

import math
import unittest

import torch

from kda_memory import cache_budget, chunked, core_flops, demo_inputs, reconstruction_step, recurrent


def t(data):
    return torch.tensor(data, dtype=torch.float64)


def scalar_oracle(q, k, v, alpha, beta, initial):
    """Plain Python scalar loops, no outer/matmul/triangular solve."""
    qs, ks, vs, alphas, betas, s = [x.tolist() for x in (q, k, v, alpha, beta, initial)]
    output = []
    for qr, kr, vr, ar, br in zip(qs, ks, vs, alphas, betas):
        decayed = [[ar[i] * s[i][j] for j in range(len(vr))] for i in range(len(kr))]
        prediction = [sum(kr[i] * decayed[i][j] for i in range(len(kr))) for j in range(len(vr))]
        s = [[decayed[i][j] + br * kr[i] * (vr[j] - prediction[j]) for j in range(len(vr))] for i in range(len(kr))]
        output.append([sum(qr[i] * s[i][j] for i in range(len(qr))) for j in range(len(vr))])
    return t(output), t(s)


class MemoryChecks(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)
        self.args = demo_inputs()

    def close(self, a, b, tol=2e-12):
        torch.testing.assert_close(a, b, atol=tol, rtol=0)

    def test_recurrence_scalar_oracle(self):
        for a, b in zip(recurrent(*self.args), scalar_oracle(*self.args)):
            self.close(a, b)

    def test_UT_scalar_oracle_multiple_sizes_and_short_tail(self):
        reference = scalar_oracle(*self.args)
        for size in [1, 2, 3, 4, 6, 10]:
            with self.subTest(chunk=size):
                for a, b in zip(chunked(*self.args, chunk_size=size), reference):
                    self.close(a, b)

    def test_variable_beta_hand_calculation_and_output_diagonal(self):
        args = (t([[1], [1], [1]]), t([[1], [1], [1]]), t([[9], [2], [5]]), t([[1], [1], [1]]), t([0, .3, 1]), t([[0]]))
        for fn in [lambda: recurrent(*args), lambda: chunked(*args, chunk_size=3)]:
            output, final = fn()
            self.close(output, t([[0], [.6], [5]]))
            self.close(final, t([[5]]))

    def test_exact_association_replacement_and_orthogonal_preservation(self):
        initial = t([[2, 1], [4, 2]])
        args = (t([[1, 0]]), t([[1, 0]]), t([[5, 0]]), t([[1, 1]]), t([1]))
        _, once = recurrent(*args, initial)
        _, twice = recurrent(*args, once)
        self.close(once, t([[5, 0], [4, 2]]))
        self.close(twice, once)

    def test_conflicting_association_changes_old_queries(self):
        key = t([[1, 1]]) / math.sqrt(2)
        _, final = recurrent(key, key, t([[10]]), t([[1, 1]]), t([1]), t([[1], [2]]))
        self.close(key @ final, t([[10]]))
        self.assertGreater(float((final - t([[1], [2]])).abs().max()), 1)

    def test_unit_key_loss_contraction_by_hand(self):
        key = t([1, 1]) / math.sqrt(2)
        updated, _, before, after = reconstruction_step(t([[1, 2], [3, 4]]), key, t([2, -1]), t([.5, .8]), t(.6))
        self.assertAlmostEqual(after, (1 - .6)**2 * before, places=12)
        self.assertEqual(tuple(updated.shape), (2, 2))

    def test_fast_state_gradient_finite_difference(self):
        initial, key, value, alpha = t([[1, 2], [3, 4]]), t([.6, .8]), t([2, -1]), t([.5, .8])
        _, gradient, _, _ = reconstruction_step(initial, key, value, alpha, t(.6))
        decayed = alpha[:, None] * initial
        eps = 1e-5
        for i in range(2):
            for j in range(2):
                plus, minus = decayed.clone(), decayed.clone()
                plus[i, j] += eps
                minus[i, j] -= eps
                numerical = (.5 * ((key @ plus - value)**2).sum() - .5 * ((key @ minus - value)**2).sum()) / (2 * eps)
                self.assertAlmostEqual(float(numerical), float(gradient[i, j]), places=8)

    def test_nonunit_key_can_increase_loss(self):
        _, _, before, after = reconstruction_step(t([[0], [0]]), t([2, 0]), t([1]), t([1, 1]), t(1))
        self.assertEqual((before, after), (.5, 4.5))

    def test_fast_state_SGD_matches_recurrence(self):
        initial, key, value, alpha, beta = t([[1, 2], [3, 4]]), t([.6, .8]), t([2, -1]), t([.5, .8]), t(.6)
        updated, _, _, _ = reconstruction_step(initial, key, value, alpha, beta)
        _, final = recurrent(key[None], key[None], value[None], alpha[None], beta[None], initial)
        self.close(updated, final)

    def test_noncommuting_decay_hand_difference(self):
        initial, key, alpha, beta = t([[1, 2], [3, 4]]), t([1, 1]) / math.sqrt(2), t([.5, .8]), t(.6)
        p = torch.eye(2, dtype=torch.float64) - beta * torch.outer(key, key)
        difference = (p @ torch.diag(alpha) - torch.diag(alpha) @ p) @ initial
        self.close(difference, t([[-.27, -.36], [.09, .18]]))
        self.close(p @ torch.diag(t([.7, .7])), torch.diag(t([.7, .7])) @ p)

    def test_beta_zero_is_only_decay(self):
        q, k, v, alpha, beta, initial = self.args
        _, final = recurrent(q, k, v, alpha, beta * 0, initial)
        self.close(final, alpha.prod(dim=0)[:, None] * initial)

    def test_scalar_alpha_GDN_control(self):
        q, k, v, alpha, beta, initial = self.args
        scalar = t([.7, .8, .6, .9, .75, .85])
        _, actual = recurrent(q, k, v, scalar[:, None].expand_as(alpha), beta, initial)
        state = initial.clone()
        for index in range(6):
            state = scalar[index] * (state - beta[index] * torch.outer(k[index], k[index] @ state)) + beta[index] * torch.outer(k[index], v[index])
        self.close(actual, state)

    def test_resume_from_carried_state(self):
        for split in [1, 3, 5]:
            first, state = recurrent(*(x[:split] for x in self.args[:5]), self.args[5])
            rest, final = recurrent(*(x[split:] for x in self.args[:5]), state)
            expected, expected_final = recurrent(*self.args)
            self.close(torch.cat((first, rest)), expected)
            self.close(final, expected_final)

    def test_future_all_inputs_do_not_change_past(self):
        original, _ = recurrent(*self.args)
        changed = [x.clone() for x in self.args]
        for x in changed[:3]:
            x[3:] *= -2
        changed[3][3:] = .3
        changed[4][3:] = .99
        output, _ = chunked(*changed, chunk_size=6)
        self.close(output[:3], original[:3])
        self.assertGreater(float((output[3:] - original[3:]).abs().max()), .1)

    def test_reordering_writes_changes_state(self):
        _, final = recurrent(*self.args)
        _, reversed_final = recurrent(*(x.flip(0) for x in self.args[:5]), self.args[5])
        self.assertGreater(float((final - reversed_final).abs().max()), .1)

    def test_no_input_mutation(self):
        copies = [x.clone() for x in self.args]
        recurrent(*self.args)
        chunked(*self.args, chunk_size=4)
        for original, copy in zip(self.args, copies):
            self.assertTrue(torch.equal(original, copy))

    def test_empty_sequence_preserves_state(self):
        empty = [x[:0] for x in self.args[:5]] + [self.args[5]]
        for fn in [lambda: recurrent(*empty), lambda: chunked(*empty, chunk_size=4)]:
            output, final = fn()
            self.assertEqual(tuple(output.shape), (0, 3))
            self.close(final, self.args[5])

    def test_zero_decay_supported_only_by_recurrence_here(self):
        q, k, v, alpha, beta, initial = self.args
        alpha = alpha.clone()
        alpha[0] = 0
        recurrent(q, k, v, alpha, beta, initial)
        with self.assertRaises(ValueError):
            chunked(q, k, v, alpha, beta, initial, chunk_size=4)

    def test_gamma_underflow_is_explained_not_silent(self):
        q, k, v, alpha, beta, initial = self.args
        with self.assertRaises(FloatingPointError):
            chunked(q, k, v, alpha * 1e-200, beta, initial, chunk_size=6)
        self.assertAlmostEqual(float((t(-1001) - t(-1000)).exp()), math.exp(-1), places=15)

    def test_invalid_shapes_and_nonfinite(self):
        for index, replacement in [(4, t([[.5] for _ in range(6)])), (5, t([[1]])), (0, self.args[0].float()), (2, torch.full_like(self.args[2], float('nan'))), (3, self.args[3] + 2)]:
            altered = list(self.args)
            altered[index] = replacement
            with self.assertRaises((ValueError, TypeError)):
                recurrent(*altered)

    def test_invalid_chunk_size(self):
        for value in [0, -2, True, 2.5]:
            with self.assertRaises(ValueError):
                chunked(*self.args, chunk_size=value)

    def test_resource_hand_bytes(self):
        row = cache_budget(4096)
        self.assertEqual(row['state_bytes_per_head'], 65536)
        self.assertEqual(row['hybrid_cache_bytes'], 7 * 2**20)
        self.assertEqual(row['four_MLA_cache_bytes'], 16 * 2**20)
        self.assertEqual(row['cache_saved_fraction'], .5625)

    def test_resource_batch_and_length(self):
        short, long, doubled = cache_budget(4096), cache_budget(1_048_576), cache_budget(4096, 2)
        self.assertEqual(short['three_KDA_state_bytes'], long['three_KDA_state_bytes'])
        self.assertGreater(long['hybrid_cache_bytes'], short['hybrid_cache_bytes'])
        self.assertEqual(doubled['hybrid_cache_bytes'], 2 * short['hybrid_cache_bytes'])
        self.assertEqual(long['cache_saved_fraction'], .749267578125)
        self.assertLess(cache_budget(128)['cache_saved_fraction'], 0)

    def test_core_algebraic_crossing_and_contracts(self):
        row = core_flops(496)
        self.assertEqual(row['KDA_core'], row['full_attention_core'])
        for bad in [0, -1, True, 1.5]:
            with self.assertRaises(ValueError):
                cache_budget(bad)


if __name__ == '__main__':
    unittest.main(verbosity=2)

"""Hand-derived and finite-difference checks for the original K2 arithmetic lab."""

import math
import unittest

import torch

from muon_clip import (MLAWeights, adam_first_direction, causal_head_max, clip_weights,
                       k2_shape_scale, momentum_direction, newton_schulz,
                       partial_polar, rms, squared_policy_residual, storage_ledger,
                       toy_attention_scores, toy_weights)


def t(data):
    return torch.tensor(data, dtype=torch.float64)


def scalar_ns(singular, steps=5, eps=1e-7):
    norm = math.sqrt(sum(x * x for x in singular))
    values = [x / (norm + eps) for x in singular]
    for _ in range(steps):
        values = [3.4445 * x - 4.775 * x**3 + 2.0315 * x**5 for x in values]
    return values


class ArithmeticChecks(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)

    def close(self, actual, expected, atol=2e-12):
        torch.testing.assert_close(torch.as_tensor(actual, dtype=torch.float64), torch.as_tensor(expected, dtype=torch.float64), atol=atol, rtol=0)

    def test_rectangular_polar_by_hand(self):
        gradient = t([[4, 0], [0, .2], [0, 0], [0, 0]])
        expected = t([[1, 0], [0, 1], [0, 0], [0, 0]])
        self.close(partial_polar(gradient), expected)
        self.close(partial_polar(gradient.T), expected.T)
        self.close(expected.T @ expected, torch.eye(2))
        self.assertFalse(torch.allclose(expected @ expected.T, torch.eye(4, dtype=torch.float64)))

    def test_nondiagonal_2x2_polar_closed_form(self):
        # For positive determinant [[a,b],[c,d]], its polar rotation has this closed form.
        denominator = math.sqrt(6**2 + .9**2)
        expected = t([[6, .9], [-.9, 6]]) / denominator
        self.close(partial_polar(t([[4, 1], [.1, 2]])), expected)

    def test_shape_RMS_full_rank_and_rank_deficiency(self):
        tall = t([[1, 0], [0, 1], [0, 0], [0, 0]])
        self.close(rms(tall), .5)
        self.close(rms(k2_shape_scale(tall)), .2)
        partial = partial_polar(t([[1, 0], [0, 0]]))
        self.close(rms(partial), .5)
        self.close(rms(k2_shape_scale(partial)), .2 / math.sqrt(2))

    def test_NS_independent_scalar_polynomial_at_several_steps(self):
        gradient = t([[4, 0], [0, .2], [0, 0]])
        for steps in [0, 1, 2, 5, 10]:
            x, y = scalar_ns([4, .2], steps)
            self.close(newton_schulz(gradient, steps), t([[x, 0], [0, y], [0, 0]]), atol=3e-12)

    def test_finite_NS_not_exact_orthogonalization(self):
        out = newton_schulz(t([[4, 0], [0, .2]]))
        self.assertGreater(float((out.T @ out - torch.eye(2)).abs().max()), .1)

    def test_zero_direction_stays_zero(self):
        self.close(newton_schulz(t([[0, 0], [0, 0]])), t([[0, 0], [0, 0]]))
        self.close(newton_schulz(t([[1, 0], [0, 0]]))[1], t([0, 0]))

    def test_NS_transpose_consistency(self):
        gradient = t([[4, 1], [.1, 2], [.2, -.4]])
        self.close(newton_schulz(gradient).T, newton_schulz(gradient.T))

    def test_actual_CPU_precision_paths(self):
        gradient = t([[4, 1], [.1, 2], [.2, -.4]])
        high = newton_schulz(gradient)
        low = newton_schulz(gradient, dtype=torch.float32)
        bf16 = newton_schulz(gradient, dtype=torch.bfloat16)
        self.assertEqual(low.dtype, torch.float32)
        self.assertEqual(bf16.dtype, torch.bfloat16)
        self.assertTrue(bool(torch.isfinite(bf16).all()))
        self.assertLess(float((low.double() - high).abs().max()), 1e-4)
        self.assertGreater(float((bf16.double() - high).abs().max()), 0)

    def test_simple_momentum_definition(self):
        gradient, previous = t([[1, 2], [3, 4]]), t([[2, 0], [0, -1]])
        _, moment = momentum_direction(gradient, previous, mu=.5)
        self.close(moment, t([[2, 2], [3, 3.5]]))
        self.close(previous, t([[2, 0], [0, -1]]))

    def test_Adam_first_step_bias_correction_independent(self):
        gradient = t([[4, 1], [.1, -2]])
        m, v = .1 * gradient, .001 * gradient**2
        expected = (m / .1) / (torch.sqrt(v / .001) + 1e-8)
        self.close(adam_first_direction(gradient), expected)
        self.assertLess(float(partial_polar(t([[4, 1], [.1, 2]]))[1, 0]), 0)

    def test_2x2_regression_gradient_by_closed_form(self):
        x, y, w = t([[1, 0], [0, 2], [1, 1]]), t([[1, 0], [0, -2], [1, -1]]), t([[.4, -.2], [.1, .3]])
        w.requires_grad_()
        residual = x @ w.T - y
        loss = .5 * residual.square().mean()
        gradient, = torch.autograd.grad(loss, w)
        expected = residual.detach().T @ x / residual.numel()
        self.close(gradient, expected)
        step, _ = momentum_direction(gradient, torch.zeros_like(gradient))
        updated = .999 * w.detach() - .1 * step
        self.assertLess(float(.5 * (x @ updated.T - y).square().mean()), float(loss.detach()))
        self.assertFalse(torch.allclose(updated.T @ updated, torch.eye(2, dtype=torch.float64)))

    def test_projection_scores_independent_scalar_formula(self):
        w, inputs, angles = toy_weights(), t([[1, 0], [0, 1]]), t([0, .5])
        actual = toy_attention_scores(w, inputs, angles)
        # Head0 self score: content20*20 + rotated(10,0) dot rotated(4,0).
        self.close(actual[0, 0, 0], 440 / math.sqrt(3))
        # At query position1 and key position0, rotated q=[-10sin(.5),10cos(.5)].
        self.close(actual[0, 1, 0], (100 - 40 * math.sin(.5)) / math.sqrt(3))
        self.close(actual[1, 0, 0], 10 / math.sqrt(3))

    def test_causal_max_excludes_future(self):
        scores = t([[[2, 999], [3, 4]]])
        self.close(causal_head_max(scores), t([4]))

    def test_QKClip_full_score_proportionality(self):
        w, x, angles = toy_weights(), t([[1, 0], [0, 1]]), t([0, .5])
        before = toy_attention_scores(w, x, angles)
        scaled, gamma = clip_weights(w, causal_head_max(before))
        after = toy_attention_scores(scaled, x, angles)
        self.close(after, gamma[:, None, None] * before)
        self.close(causal_head_max(after)[0], 100)
        self.close(after[1], before[1])
        self.close(scaled.kr_shared, w.kr_shared)

    def test_nonpositive_or_under_threshold_heads_are_unchanged(self):
        w = toy_weights()
        scaled, gamma = clip_weights(w, t([0, -100]))
        self.close(gamma, t([1, 1]))
        self.close(scaled.qc, w.qc)

    def test_shared_rotary_key_scaling_breaks_other_head(self):
        w, x, angles = toy_weights(), t([[1, 0], [0, 1]]), t([0, .5])
        before = toy_attention_scores(w, x, angles)
        scaled, gamma = clip_weights(w, causal_head_max(before))
        wrong = MLAWeights(scaled.qc, scaled.kc, scaled.qr, scaled.kr_shared * gamma[0])
        difference = toy_attention_scores(wrong, x, angles)[1] - before[1]
        self.assertGreater(float(difference.abs().max()), 1)

    def test_new_inputs_not_bounded_by_old_threshold(self):
        w, x, angles = toy_weights(), t([[1, 0], [0, 1]]), t([0, .5])
        scaled, _ = clip_weights(w, causal_head_max(toy_attention_scores(w, x, angles)))
        self.close(causal_head_max(toy_attention_scores(scaled, x * 2, angles))[0], 400)

    def test_new_weights_and_old_statistic_do_not_guarantee_same_threshold(self):
        w, x, angles = toy_weights(), t([[1, 0], [0, 1]]), t([0, .5])
        observed = causal_head_max(toy_attention_scores(w, x, angles))
        changed = MLAWeights(w.qc * 1.1, w.kc * 1.1, w.qr * 1.21, w.kr_shared)
        clipped, _ = clip_weights(changed, observed)
        self.close(causal_head_max(toy_attention_scores(clipped, x, angles))[0], 121)

    def test_parameter_clip_does_not_mutate_source(self):
        w = toy_weights()
        copied = [x.clone() for x in (w.qc, w.kc, w.qr, w.kr_shared)]
        clip_weights(w, t([400, 10]))
        for original, copy in zip((w.qc, w.kc, w.qr, w.kr_shared), copied):
            self.assertTrue(torch.equal(original, copy))

    def test_QK_spectral_product_bound_is_not_always_equality(self):
        a, b = t([[1, 0], [0, 0]]), t([[0, 0], [0, 1]])
        self.close(torch.linalg.matrix_norm(a @ b.T, ord=2), 0)
        self.close(torch.linalg.matrix_norm(a, ord=2) * torch.linalg.matrix_norm(b, ord=2), 1)
        self.close(torch.linalg.matrix_norm((2 * a) @ (2 * a).T, ord=2), 4)

    def test_policy_loss_gradient_at_old_policy_by_hand(self):
        old, rewards = t([.4, .6]), t([1, 0])
        logits = old.log().requires_grad_()
        loss = squared_policy_residual(logits, old, rewards)
        gradient, = torch.autograd.grad(loss, logits)
        self.close(loss.detach(), .25)
        self.close(gradient, t([-.1, .1]))
        self.assertGreater(float(torch.softmax(logits.detach() - .1 * gradient, dim=0)[0]), .4)

    def test_policy_gradient_away_from_old_matches_independent_formula(self):
        old, rewards, tau = t([.4, .6]), t([1, 0]), .2
        z = t([.2, -.4]).requires_grad_()
        loss = squared_policy_residual(z, old, rewards, tau)
        gradient, = torch.autograd.grad(loss, z)
        p = z.detach().softmax(dim=0)
        residual = rewards - rewards.mean() - tau * (p.log() - old.log())
        self.close(gradient, -2 * tau / 2 * (residual - p * residual.sum()))
        for i in range(2):
            plus, minus = z.detach().clone(), z.detach().clone()
            plus[i] += 1e-5
            minus[i] -= 1e-5
            finite = (squared_policy_residual(plus, old, rewards) - squared_policy_residual(minus, old, rewards)) / 2e-5
            self.close(gradient[i], finite, atol=1e-10)

    def test_storage_integer_units(self):
        row = storage_ledger()
        self.assertEqual(row['weight_bytes'], 2_086_000_000_000)
        self.assertEqual(row['combined_decimal_TB'], 6.258)
        self.assertEqual(row['ideal_256_way_decimal_GB'], 24.4453125)
        self.assertLess(row['ideal_256_way_GiB'], row['ideal_256_way_decimal_GB'])

    def test_invalid_contracts(self):
        for bad in [t([]), t([1, 2]), t([[float('nan')]])]:
            with self.assertRaises(ValueError):
                newton_schulz(bad)
        for steps in [-1, True, 1.5]:
            with self.assertRaises(ValueError):
                newton_schulz(t([[1]]), steps=steps)
        for threshold in [0, -1, float('inf')]:
            with self.assertRaises(ValueError):
                clip_weights(toy_weights(), t([400, 10]), threshold)
        with self.assertRaises(ValueError):
            squared_policy_residual(t([0, 0]), t([.4, .5]), t([1, 0]))


if __name__ == '__main__':
    unittest.main(verbosity=2)

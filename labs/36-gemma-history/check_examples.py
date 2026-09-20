"""Independent scalar oracles, gradients, invariants and explicit counterexamples."""
import math
import unittest
import torch
from gemma_arithmetic import (allowed_mask, branch_residual, distillation, geglu,
                              gqa, kv_budget, restricted_teacher, rms_norm, rope,
                              softcap, spatial_pool)
from run_lab import inputs


def scalar_attention(q, k, v, *, window=None, cap=2., scale=4., norm=False, factor=1.):
    # Scalar loops are intentionally independent of the grouped einsum implementation.
    q, k, v = q.tolist(), k.tolist(), v.tolist()
    hq, hk, time, width = len(q), len(k), len(q[0]), len(q[0][0])
    def rotate(row, pos):
        if norm:
            den = math.sqrt(sum(a * a for a in row) / width + 1e-6)
            row = [a / den for a in row]
        result = [0.] * width
        for c in range(width // 2):
            theta = pos * 100. ** (-c / (width // 2)) / factor
            a, b = row[c], row[c + width // 2]
            result[c] = a * math.cos(theta) - b * math.sin(theta)
            result[c + width // 2] = a * math.sin(theta) + b * math.cos(theta)
        return result
    output = []
    for h in range(hq):
        kh = h // (hq // hk)
        rows = []
        for t in range(time):
            keys = [j for j in range(time) if j <= t and (window is None or t - j < window)]
            a = rotate(q[h][t], t)
            scores = []
            for j in keys:
                b = rotate(k[kh][j], j)
                score = sum(x * y for x, y in zip(a, b)) / math.sqrt(scale)
                scores.append(score if cap is None else cap * math.tanh(score / cap))
            weights = [math.exp(s - max(scores)) for s in scores]
            den = sum(weights)
            rows.append([sum(w * v[kh][j][c] for w, j in zip(weights, keys)) / den for c in range(width)])
        output.append(rows)
    return torch.tensor(output, dtype=torch.float64)


class Checks(unittest.TestCase):
    def close(self, a, b, atol=2e-12):
        torch.testing.assert_close(a, b, rtol=0, atol=atol)

    def test_01_gqa_scalar_global(self):
        q, k, v = inputs()
        self.close(gqa(q, k, v)[0], scalar_attention(q, k, v))

    def test_02_gqa_scalar_local(self):
        q, k, v = inputs()
        self.close(gqa(q, k, v, window=2)[0], scalar_attention(q, k, v, window=2))

    def test_03_qknorm_rope_oracle(self):
        q, k, v = inputs()
        self.close(gqa(q, k, v, cap=None, qk_norm=True, factor=2)[0], scalar_attention(q, k, v, cap=None, norm=True, factor=2))

    def test_04_configured_scale_differs_from_width(self):
        q, k, v = inputs()
        altered = gqa(q, k, v, query_scale=9)[0]
        self.close(altered, scalar_attention(q, k, v, scale=9))
        self.assertGreater(float((altered - gqa(q, k, v)[0]).abs().max()), .001)

    def test_05_repeated_kv_equivalent(self):
        q, k, v = inputs()
        self.close(gqa(q, k, v)[0], gqa(q, k.repeat_interleave(2, 0), v.repeat_interleave(2, 0))[0])

    def test_06_future_cannot_change_past(self):
        q, k, v = inputs()
        original = gqa(q, k, v)[0]
        k[:, 3] += 100
        v[:, 3] -= 70
        self.close(original[:, :3], gqa(q, k, v)[0][:, :3])

    def test_07_window_counts_self(self):
        self.assertEqual(allowed_mask(4, 2).tolist(), [[True, False, False, False], [True, True, False, False], [False, True, True, False], [False, False, True, True]])

    def test_08_rope_preserves_length(self):
        q, _, _ = inputs()
        rotated = rope(q, torch.arange(4, dtype=torch.float64))
        self.close(q.square().sum(-1), rotated.square().sum(-1))

    def test_09_rope_relative_positions(self):
        a = torch.tensor([[[1., 2., 3., 4.]]], dtype=torch.float64)
        b = a.flip(-1).clone()
        r = lambda x, t: rope(x, torch.tensor([float(t)], dtype=torch.float64))
        self.close((r(a, 3) * r(b, 7)).sum(), (a * r(b, 4)).sum())

    def test_10_rope_interpolation(self):
        q, _, _ = inputs()
        positions = torch.arange(4, dtype=torch.float64)
        self.close(rope(q, positions, factor=2), rope(q, positions / 2))

    def test_11_mask_order_leaks(self):
        zeros = torch.zeros(4, 4, dtype=torch.float64)
        wrong = softcap(zeros.masked_fill(~allowed_mask(4), -torch.inf), 2).softmax(-1)
        correct = softcap(zeros, 2).masked_fill(~allowed_mask(4), -torch.inf).softmax(-1)
        self.assertEqual(float(correct[0, 1:].sum()), 0)
        self.assertAlmostEqual(float(wrong[0, 1:].sum()), 3 * math.exp(-2) / (1 + 3 * math.exp(-2)), 14)

    def test_12_softcap_is_smooth(self):
        z = torch.tensor([.1, 2., 4.], dtype=torch.float64, requires_grad=True)
        grad, = torch.autograd.grad(softcap(z, 2).sum(), z)
        self.close(grad, torch.tensor([1 - math.tanh(x / 2) ** 2 for x in z.tolist()], dtype=torch.float64))
        self.assertTrue(bool((grad > 0).all()))

    def test_13_rms_scalar_and_gain(self):
        x = torch.tensor([[3., 4.]], dtype=torch.float64)
        gain = torch.tensor([.1, -.2], dtype=torch.float64)
        expected = torch.tensor([[3 * 1.1 / math.sqrt(12.5 + 1e-6), 4 * .8 / math.sqrt(12.5 + 1e-6)]], dtype=torch.float64)
        self.close(rms_norm(x, gain), expected)

    def test_14_branch_is_normalized_before_add(self):
        x = torch.tensor([[3., 4.]], dtype=torch.float64)
        correct, branch = branch_residual(x, torch.eye(2, dtype=torch.float64))
        a = [3 / math.sqrt(12.5 + 1e-6), 4 / math.sqrt(12.5 + 1e-6)]
        den = math.sqrt(sum(v * v for v in a) / 2 + 1e-6)
        expected = torch.tensor([[3 + a[0] / den, 4 + a[1] / den]], dtype=torch.float64)
        self.close(correct, expected)
        self.assertGreater(float((correct - rms_norm(x + branch)).abs().max()), 3)

    def test_15_geglu_scalar_and_parameters(self):
        x = torch.tensor([[3., 4.]], dtype=torch.float64)
        g = torch.tensor([[.1, .2, -.3], [.4, -.2, .5]], dtype=torch.float64)
        u = torch.tensor([[.3, -.1, .2], [.2, .4, -.2]], dtype=torch.float64)
        d = torch.tensor([[.2, -.3], [.1, .4], [-.2, .5]], dtype=torch.float64)
        hidden = []
        for j in range(3):
            z = 3 * float(g[0, j]) + 4 * float(g[1, j])
            gelu = .5 * z * (1 + math.tanh(math.sqrt(2 / math.pi) * (z + .044715 * z ** 3)))
            hidden.append(gelu * (3 * float(u[0, j]) + 4 * float(u[1, j])))
        expected = torch.tensor([[sum(hidden[j] * float(d[j, i]) for j in range(3)) for i in range(2)]], dtype=torch.float64)
        self.close(geglu(x, g, u, d), expected)
        self.assertEqual(g.numel() + u.numel() + d.numel(), 3 * 2 * 3)

    def test_16_ce_kl_scalar(self):
        z = torch.tensor([0., .2, -.1, .3], dtype=torch.float64)
        p = torch.tensor([.55, .25, .15, .05], dtype=torch.float64)
        ce, kl, entropy = distillation(z, p)
        den = sum(math.exp(t) for t in z.tolist())
        probs = [math.exp(t) / den for t in z.tolist()]
        self.assertAlmostEqual(float(ce), -sum(a * math.log(b) for a, b in zip(p.tolist(), probs)), 14)
        self.assertAlmostEqual(float(kl), sum(a * math.log(a / b) for a, b in zip(p.tolist(), probs)), 14)
        self.assertAlmostEqual(float(ce - kl), float(entropy), 14)

    def test_17_gradient_and_teacher_detach(self):
        z = torch.tensor([0., .2, -.1, .3], dtype=torch.float64, requires_grad=True)
        p = torch.tensor([.55, .25, .15, .05], dtype=torch.float64, requires_grad=True)
        distillation(z, p)[0].backward()
        self.close(z.grad, z.detach().softmax(0) - p.detach())
        self.assertIsNone(p.grad)

    def test_18_finite_difference(self):
        z = torch.tensor([0., .2, -.1, .3], dtype=torch.float64, requires_grad=True)
        p = torch.tensor([.55, .25, .15, .05], dtype=torch.float64)
        grad, = torch.autograd.grad(distillation(z, p)[0], z)
        eps = 1e-5
        for j in range(4):
            delta = torch.zeros_like(z); delta[j] = eps
            numeric = (distillation(z.detach() + delta, p)[0] - distillation(z.detach() - delta, p)[0]) / (2 * eps)
            self.assertAlmostEqual(float(grad[j]), float(numeric), 9)

    def test_19_one_real_update(self):
        z = torch.tensor([0., .2, -.1, .3], dtype=torch.float64, requires_grad=True)
        p = torch.tensor([.55, .25, .15, .05], dtype=torch.float64)
        ce = distillation(z, p)[0]
        gradient, = torch.autograd.grad(ce, z)
        new_z = z.detach() - .4 * gradient
        self.assertLess(float(distillation(new_z, p)[0]), float(ce.detach()))
        self.assertGreater(float(new_z.softmax(0)[0]), float(z.detach().softmax(0)[0]))

    def test_20_hard_label_expectation_and_direction(self):
        q = torch.tensor([.1, .6, .2, .1], dtype=torch.float64)
        p = torch.tensor([.55, .25, .15, .05], dtype=torch.float64)
        gradients = q.unsqueeze(0) - torch.eye(4, dtype=torch.float64)
        self.close((p[:, None] * gradients).sum(0), q - p)
        # A single sampled target=1 pushes its logit up; teacher distribution pushes it down.
        self.assertLess(float(gradients[1, 1]), 0)
        self.assertGreater(float((q - p)[1]), 0)

    def test_21_subset_renormalization(self):
        p = torch.tensor([.55, .25, .15, .05], dtype=torch.float64)
        self.close(restricted_teacher(p, [0, 2]), torch.tensor([11 / 14, 0, 3 / 14, 0], dtype=torch.float64))
        self.assertFalse(torch.equal(restricted_teacher(p, [0, 2]), restricted_teacher(p, [0, 1])))

    def test_22_zero_teacher_probability(self):
        p = torch.tensor([1., 0, 0, 0], dtype=torch.float64)
        ce, kl, entropy = distillation(torch.zeros(4, dtype=torch.float64), p)
        self.assertEqual(float(entropy), 0)
        self.assertAlmostEqual(float(ce), math.log(4))
        self.assertEqual(float(ce), float(kl))

    def test_23_spatial_pool_nested_oracle(self):
        values = torch.arange(64, dtype=torch.float64).reshape(8, 8)
        x = torch.stack((values, values + 100), -1)
        expected = torch.tensor([[[sum(float(x[4 * r + i, 4 * c + j, channel]) for i in range(4) for j in range(4)) / 16 for channel in range(2)] for c in range(2)] for r in range(2)], dtype=torch.float64)
        self.close(spatial_pool(x), expected)
        self.close(expected[..., 0], torch.tensor([[13.5, 17.5], [45.5, 49.5]], dtype=torch.float64))

    def test_24_flat_pool_counterexample(self):
        x = torch.arange(64, dtype=torch.float64).reshape(8, 8, 1)
        self.assertFalse(torch.equal(spatial_pool(x).flatten(), x.flatten().reshape(4, 16).mean(-1)))

    def test_25_cache_independent_layer_sum(self):
        result = kv_budget()
        sizes = [131072 if (i + 1) % 6 == 0 else 1024 for i in range(34)]
        self.assertEqual(result['compact_theoretical_bytes'], sum(sizes) * 2 * 4 * 256 * 2)
        self.assertEqual(result['full_GiB'], 17.)
        self.assertEqual(result['compact_GiB'], 2.61328125)

    def test_26_cache_short_context_and_scaling(self):
        r = kv_budget(100)
        self.assertEqual(r['full_allocated_bytes'], r['compact_theoretical_bytes'])
        self.assertEqual(kv_budget(100, batch=3)['compact_theoretical_bytes'], 3 * r['compact_theoretical_bytes'])
        self.assertEqual(kv_budget(100, element_bytes=1)['full_allocated_bytes'] * 2, r['full_allocated_bytes'])

    def test_27_invalid_shapes_and_counts(self):
        q, k, v = inputs()
        for call in [lambda: gqa(q[:3], k, v), lambda: allowed_mask(4, 0), lambda: kv_budget(True), lambda: rope(q[..., :3], torch.arange(4, dtype=torch.float64)), lambda: spatial_pool(torch.zeros(7, 8, 1, dtype=torch.float64))]:
            with self.assertRaises(ValueError): call()

    def test_28_invalid_targets(self):
        p = torch.tensor([.55, .25, .15, .05], dtype=torch.float64)
        for call in [lambda: restricted_teacher(p, [0, 0]), lambda: restricted_teacher(p, [4]), lambda: distillation(torch.zeros(4, dtype=torch.float64), p * 2), lambda: restricted_teacher(torch.tensor([1., 0], dtype=torch.float64), [1])]:
            with self.assertRaises(ValueError): call()


if __name__ == '__main__':
    torch.set_num_threads(1)
    unittest.main(verbosity=2)

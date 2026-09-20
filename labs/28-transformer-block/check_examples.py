"""Independent numeric examples, dependency interventions and finite differences."""
import copy
import math
import unittest

import torch
from torch import nn
from torch.nn import functional as F

from decoder import (Config, DTYPE, DecoderBlock, FeedForward, TinyDecoder, configure_cpu,
                     language_loss, make_batch, manual_layer_norm, manual_rms_norm, parameter_budget)


class BlockChecks(unittest.TestCase):
    def setUp(self):
        configure_cpu()

    def close(self, actual, expected, atol=1e-12):
        torch.testing.assert_close(actual, torch.as_tensor(expected, dtype=DTYPE), rtol=0, atol=atol)

    def test_layernorm_closed_form_and_population_variance(self):
        x = torch.tensor([1., 2., 3.], dtype=DTYPE)
        a = 1 / math.sqrt(2 / 3 + 1e-5)
        self.close(manual_layer_norm(x), [-a, 0, a])
        self.close(nn.LayerNorm(3, eps=1e-5).double()(x), [-a, 0, a])
        self.assertAlmostEqual(float(manual_layer_norm(x).var(correction=0)), (2 / 3) / (2 / 3 + 1e-5))

    def test_epsilon_is_inside_sqrt(self):
        # Large epsilon makes sqrt(var)+eps observably wrong.
        self.close(manual_layer_norm(torch.tensor([0., 2.], dtype=DTYPE), 3), [-0.5, 0.5])

    def test_constant_input_affine_and_degenerate_width(self):
        layer = nn.LayerNorm(3, eps=1e-5).double()
        with torch.no_grad():
            layer.weight.copy_(torch.tensor([2., 3., 4.]))
            layer.bias.copy_(torch.tensor([5., 6., 7.]))
        self.close(layer(torch.ones(3, dtype=DTYPE) * 9), [5., 6., 7.])
        self.close(manual_layer_norm(torch.tensor([123.], dtype=DTYPE)), [0.])

    def test_rmsnorm_closed_form_matches_torch(self):
        x = torch.tensor([1., 2., 3.], dtype=DTYPE)
        scale = math.sqrt(14 / 3 + 1e-5)
        expected = [1 / scale, 2 / scale, 3 / scale]
        self.close(manual_rms_norm(x), expected)
        self.close(nn.RMSNorm(3, eps=1e-5).double()(x), expected)

    def test_shift_invariance_is_not_shared(self):
        x = torch.tensor([1., 2., 3.], dtype=DTYPE)
        self.close(manual_layer_norm(x + 10), manual_layer_norm(x))
        self.assertGreater(float((manual_rms_norm(x + 10) - manual_rms_norm(x)).abs().max()), 0.4)

    def test_rescale_epsilon_and_negative_sign_boundaries(self):
        x = torch.tensor([1., 2., 3.], dtype=DTYPE)
        self.close(manual_rms_norm(-x), -manual_rms_norm(x))
        self.assertFalse(torch.allclose(manual_rms_norm(2 * x, 1), manual_rms_norm(x, 1)))

    def test_normalization_does_not_mix_tokens_or_samples(self):
        x = torch.arange(24, dtype=DTYPE).reshape(2, 4, 3)
        changed = x.clone()
        changed[0, 3, 0] = -1000
        changed[1] = 100
        self.close(manual_layer_norm(changed)[0, :3], manual_layer_norm(x)[0, :3])
        self.close(manual_rms_norm(changed)[0, :3], manual_rms_norm(x)[0, :3])

    def test_time_axis_norm_leaks_future(self):
        x = torch.tensor([[[1., 2., 3.], [4., 5., 6.]]], dtype=DTYPE)
        changed = x.clone()
        changed[0, 1, 2] = 60
        self.assertGreater(float((F.layer_norm(x, (2, 3))[0, 0] - F.layer_norm(changed, (2, 3))[0, 0]).abs().max()), 0.5)

    def test_layernorm_train_eval_same(self):
        x = torch.randn(2, 4, 8, dtype=DTYPE)
        norm = nn.LayerNorm(8).double()
        train = norm.train()(x)
        self.close(norm.eval()(x), train)
        self.assertEqual(dict(norm.named_buffers()), {})

    def test_residual_gradient_can_cancel(self):
        for a in [-1., 0., 0.2]:
            x = torch.tensor(2., dtype=DTYPE, requires_grad=True)
            gradient, = torch.autograd.grad(x + a * x, x)
            self.assertAlmostEqual(float(gradient), 1 + a)

    def test_zero_branches_prenorm_identity_and_postnorm_difference(self):
        block = DecoderBlock(Config()).double()
        with torch.no_grad():
            for projection in (block.attention.out, block.ffn.down):
                projection.weight.zero_()
                projection.bias.zero_()
        x = torch.arange(16, dtype=DTYPE).reshape(1, 2, 8).requires_grad_()
        self.close(block(x), x)
        gradient, = torch.autograd.grad(block(x).sum(), x)
        self.close(gradient, torch.ones_like(x))
        post = F.layer_norm(F.layer_norm(x, (8,)), (8,))
        self.assertGreater(float((post - x).detach().abs().max()), 1)

    def test_ffn_uses_shared_map_at_every_position(self):
        ffn = FeedForward(2, 3).double()
        x = torch.tensor([[[1., 2.], [-1., 0.], [1., 2.]]], dtype=DTYPE)
        y = ffn(x)
        self.close(y[:, 0], y[:, 2])
        change = x.clone()
        change[:, 1] = 100
        self.close(ffn(change)[:, [0, 2]], y[:, [0, 2]])

    def test_ffn_independent_scalar_gelu_computation(self):
        ffn = FeedForward(2, 2).double()
        with torch.no_grad():
            ffn.up.weight.copy_(torch.tensor([[1., 0.], [0., 1.]]))
            ffn.up.bias.zero_()
            ffn.down.weight.copy_(torch.tensor([[1., 2.], [-1., 1.]]))
            ffn.down.bias.copy_(torch.tensor([0.5, -0.5]))
        g = lambda x: x * 0.5 * (1 + math.erf(x / math.sqrt(2)))
        self.close(ffn(torch.tensor([1., -1.], dtype=DTYPE)), [g(1) + 2 * g(-1) + .5, -g(1) + g(-1) - .5])

    def test_batch_label_shift_and_shapes(self):
        ids, targets = make_batch()
        self.assertEqual(ids.tolist(), [[0, 1, 3, 4], [0, 2, 3, 4]])
        self.assertEqual(targets.tolist(), [[1, 3, 4, 6], [2, 3, 4, 6]])
        self.assertEqual(TinyDecoder()(ids).shape, (2, 4, 7))

    def test_parameter_count_by_independent_component_inventory(self):
        model = TinyDecoder()
        # Per block: QKV 216, attention output 72, FFN 288+264, norms 16+16.
        expected = 56 + 64 + 2 * (216 + 72 + 288 + 264 + 16 + 16) + 16 + 56
        self.assertEqual(expected, 1936)
        self.assertEqual(sum(p.numel() for p in model.parameters()), expected)
        budget = parameter_budget(model.config)
        self.assertEqual(budget["blocks"], 1744)
        self.assertEqual(model.blocks[0].attention.allowed.numel(), 64)
        self.assertNotIn("blocks.0.attention.allowed", dict(model.named_parameters()))

    def test_tied_weight_is_one_parameter_not_two_copies(self):
        model = TinyDecoder(Config(tie_weights=True))
        self.assertIs(model.head.weight, model.token_embedding.weight)
        self.assertEqual(sum(p.numel() for p in model.parameters()), 1880)

    def test_future_token_change_cannot_change_past_logits(self):
        model = TinyDecoder().eval()
        ids, _ = make_batch()
        old = model(ids)
        for time in (1, 2, 3):
            changed = ids.clone()
            changed[0, time] = 5
            new = model(changed)
            self.close(new[0, :time], old[0, :time])
            self.close(new[1], old[1])
            self.assertGreater(float((new[0, time] - old[0, time]).detach().abs().max()), 1e-5)

    def test_shortened_prefix_matches_full_prefix(self):
        model = TinyDecoder().eval()
        ids, _ = make_batch()
        full = model(ids)
        for time in (1, 2, 3):
            self.close(model(ids[:, :time]), full[:, :time])

    def test_backward_future_and_cross_sample_dependencies_zero(self):
        model = TinyDecoder()
        ids, _ = make_batch()
        x = model.embed(ids).detach().requires_grad_()
        gradient, = torch.autograd.grad(model.forward_hidden(x)[0, 1, 4], x)
        self.close(gradient[0, 2:], torch.zeros(2, 8, dtype=DTYPE))
        self.close(gradient[1], torch.zeros(4, 8, dtype=DTYPE))
        self.assertGreater(float(gradient[0, 0].norm()), 1e-8)

    def test_gradient_matches_finite_difference_for_full_decoder(self):
        model = TinyDecoder()
        ids, targets = make_batch()
        loss = language_loss(model(ids), targets)
        loss.backward()
        parameter = model.blocks[0].ffn.up.weight
        analytic = float(parameter.grad[0, 0])
        original = float(parameter[0, 0].detach())
        values = []
        with torch.no_grad():
            for shift in (1e-5, -1e-5):
                parameter[0, 0] = original + shift
                values.append(float(language_loss(model(ids), targets)))
            parameter[0, 0] = original
        self.assertAlmostEqual(analytic, (values[0] - values[1]) / 2e-5, delta=1e-9)

    def test_loss_known_probabilities_and_ignored_denominator(self):
        logits = torch.tensor([[[math.log(3), 0.], [0., math.log(3)]]], dtype=DTYPE)
        self.assertAlmostEqual(float(language_loss(logits, torch.tensor([[0, 0]]))), (-math.log(.75) - math.log(.25)) / 2)
        self.assertAlmostEqual(float(language_loss(logits, torch.tensor([[-100, 0]]))), -math.log(.25))

    def test_uniform_loss_is_log_vocabulary(self):
        _, targets = make_batch()
        self.assertAlmostEqual(float(language_loss(torch.zeros(2, 4, 7, dtype=DTYPE), targets)), math.log(7))

    def test_backward_does_not_update_weights(self):
        model = TinyDecoder()
        ids, targets = make_batch()
        before = copy.deepcopy(model.state_dict())
        language_loss(model(ids), targets).backward()
        self.assertGreater(float(model.head.weight.grad.norm()), 0)
        for name, value in model.state_dict().items():
            self.assertTrue(torch.equal(before[name], value), name)

    def test_errors_have_explicit_contracts(self):
        with self.assertRaises(ValueError):
            Config(width=7)
        with self.assertRaises(ValueError):
            Config(eps=0)
        model = TinyDecoder()
        for ids in (torch.ones(1, 9, dtype=torch.long), torch.tensor([[7]]), torch.ones(1, 2), torch.empty(1, 0, dtype=torch.long)):
            with self.assertRaises(ValueError):
                model(ids)
        with self.assertRaises(ValueError):
            language_loss(torch.zeros(1, 2, 7), torch.full((1, 2), -100))


if __name__ == "__main__":
    unittest.main(verbosity=2)

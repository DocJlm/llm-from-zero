"""Independent scalar/closed-form checks for the small K3 arithmetic lab."""
import math
import unittest

import torch

from k3_arithmetic import (MLAInputs, block_trace, cache_ledger, compressed_mla, decay_logits,
                           delta_state, depth_attention, expanded_mla, merge_summaries,
                           prefix, situ, softmax_summary)
from run_lab import example, t


def scalar_mla(x):
    """Python scalar loops form each real K/V and a stable causal softmax."""
    h, time, dc = x.query_content.shape
    rank, ds, dv = x.latent.shape[1], x.shared.shape[1], x.value_up.shape[-1]
    result = torch.zeros((h, time, dv), dtype=torch.float64)
    for head in range(h):
        for query in range(time):
            scores, values = [], []
            for key in range(query + 1):
                kc = [sum(float(x.latent[key, r] * x.key_up[head, r, d]) for r in range(rank)) for d in range(dc)]
                score = sum(float(x.query_content[head, query, d]) * kc[d] for d in range(dc))
                score += sum(float(x.query_shared[head, query, d] * x.shared[key, d]) for d in range(ds))
                scores.append(score / math.sqrt(dc + ds))
                values.append([sum(float(x.latent[key, r] * x.value_up[head, r, d]) for r in range(rank)) for d in range(dv)])
            exps = [math.exp(s - max(scores)) for s in scores]
            for d in range(dv):
                pooled = sum(e * value[d] for e, value in zip(exps, values)) / sum(exps)
                result[head, query, d] = pooled / (1 + math.exp(-float(x.gate_logits[head, query, d])))
    return result


class Checks(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)

    def close(self, a, b, atol=2e-12):
        torch.testing.assert_close(torch.as_tensor(a, dtype=torch.float64), torch.as_tensor(b, dtype=torch.float64), atol=atol, rtol=0)

    def test_MLA_both_paths_against_scalar_oracle(self):
        x = example()
        oracle = scalar_mla(x)
        self.close(expanded_mla(x)[2], oracle)
        self.close(compressed_mla(x)[2], oracle)

    def test_MLA_scores_probabilities_and_outputs_agree(self):
        for left, right in zip(expanded_mla(example()), compressed_mla(example())):
            self.close(left, right)

    def test_MLA_first_position_hand_value_and_gate(self):
        output = compressed_mla(example())[2]
        # Head 0 V=[1+.5*.2, .1+.5*.8], first gate=[sigmoid(0),sigmoid(.3)].
        self.close(output[0, 0], t([.55, .5 / (1 + math.exp(-.3))]))

    def test_MLA_future_cannot_change_past(self):
        x = example()
        before = compressed_mla(x)[2]
        x.latent[-1] *= 100
        x.shared[-1] *= -50
        self.close(compressed_mla(x)[2][:, :2], before[:, :2])

    def test_MLA_prefix_decode_matches_full_causal(self):
        x = example()
        full = expanded_mla(x)[2]
        for length in range(1, 4):
            self.close(compressed_mla(prefix(x, length))[2][:, -1], full[:, length - 1])

    def test_MLA_nope_preserves_shared_branch(self):
        x = example()
        before = compressed_mla(x)[0]
        x.shared = torch.zeros_like(x.shared)
        self.assertGreater(float((compressed_mla(x)[0] - before).abs().max()), .01)

    def test_MLA_parameter_gradients_agree(self):
        outputs = []
        for operation in [expanded_mla, compressed_mla]:
            x = example()
            tensors = tuple(value.requires_grad_() for value in vars(x).values())
            loss = operation(x)[2].square().sum()
            outputs.append(torch.autograd.grad(loss, tensors))
        for left, right in zip(*outputs):
            self.close(left, right)

    def test_unmasked_nope_permutation_and_causal_boundary(self):
        x = example()
        permutation = torch.tensor([2, 0, 1])
        shuffled = MLAInputs(x.latent[permutation], x.shared[permutation], x.query_content[:, permutation], x.query_shared[:, permutation], x.key_up, x.value_up, x.gate_logits[:, permutation])
        self.close(compressed_mla(shuffled, False)[2], compressed_mla(x, False)[2][:, permutation])
        self.assertGreater(float((compressed_mla(shuffled)[2] - compressed_mla(x)[2][:, permutation]).abs().max()), .01)

    def test_depth_weights_by_closed_form(self):
        sources = t([[[2, 0]], [[0, 2]]])
        mixed, weights, _ = depth_attention(sources, t([1, 0]), t([1, 1]))
        a = 2 / math.sqrt(2 + 1e-5)
        first = 1 / (1 + math.exp(-a))
        self.close(weights[:, 0], t([first, 1 - first]))
        self.close(mixed[0], t([2 * first, 2 * (1 - first)]))

    def test_zero_depth_query_is_mean_not_sum(self):
        sources = t([[[2, 0]], [[0, 2]]])
        mixed, weights, _ = depth_attention(sources, t([0, 0]), t([1, 1]))
        self.close(mixed, t([[1, 1]]))
        self.close(weights, t([[.5], [.5]]))
        self.assertFalse(torch.equal(mixed, sources.sum(0)))

    def test_depth_values_keep_original_magnitude(self):
        sources = t([[[2, 0]], [[20, 0]]])
        mixed, _, _ = depth_attention(sources, t([0, 0]), t([1, 1]))
        self.close(mixed, t([[11, 0]]))

    def test_fixed_pseudoquery_still_input_dependent(self):
        sources = t([[[2, 0]], [[0, 2]]])
        before = depth_attention(sources, t([1, 0]), t([1, 1]))[1]
        sources[0] = t([[0, 2]])
        after = depth_attention(sources, t([1, 0]), t([1, 1]))[1]
        self.close(after, t([[.5], [.5]]))
        self.assertGreater(float((before - after).abs().max()), .3)

    def test_depth_attention_does_not_mix_token_positions(self):
        sources = t([[[2, 0], [0, 2]], [[0, 2], [2, 0]]])
        before = depth_attention(sources, t([1, -.25]), t([1, 1]))[0]
        sources[:, 1] *= 100
        after = depth_attention(sources, t([1, -.25]), t([1, 1]))[0]
        self.close(before[0], after[0])

    def test_online_softmax_merge_with_large_logits(self):
        scores, values = t([[1000, -1000], [999, 998], [-1000, 1000]]), t([[[1, 2], [3, 4]], [[2, 1], [4, 3]], [[-1, 2], [1, -2]]])
        expected = (scores.softmax(0)[..., None] * values).sum(0)
        _, ell, weighted = merge_summaries(softmax_summary(scores[:2], values[:2]), softmax_summary(scores[2:], values[2:]))
        self.close(weighted / ell[:, None], expected)

    def test_block_boundaries_no_empty_or_double_embedding(self):
        contributions = t([[[1, 0]], [[0, 2]], [[-1, 1]], [[2, -1]]])
        final, sources, trace, _ = block_trace(t([[2, 0]]), contributions, t([0, 0]), 1)
        self.assertEqual([row['sources'] for row in trace], [1, 2, 2, 3])
        self.close(sources, t([[[2, 0]], [[1, 2]], [[1, 0]]]))
        self.close(final, t([[4/3, 2/3]]))
        self.close(trace[2]['input'], [[1.5, 1]])

    def test_partial_final_block_and_real_layer_count(self):
        contributions = t([[[1, 0]], [[0, 2]], [[-1, 1]], [[2, -1]], [[1, 1]], [[0, 1]]])
        _, sources, trace, _ = block_trace(t([[2, 0]]), contributions, t([0, 0]), 2)
        self.assertEqual([row['sources'] for row in trace], [1, 2, 2, 2, 2, 3])
        self.close(sources, t([[[2, 0]], [[2, 2]], [[1, 2]]]))
        self.assertEqual(math.ceil(93 / 12) + 1, 9)

    def test_gate_at_zero_is_not_old_parameterization(self):
        old, new = decay_logits(t([0]))
        self.close(old, [-math.log(2)])
        self.close(new, [-2.5])
        self.assertGreater(abs(float(new.exp()[0] - old.exp()[0])), .4)

    def test_bounded_tile_range_is_conditional(self):
        old, new = decay_logits(t([8]))
        log_max = math.log(torch.finfo(torch.bfloat16).max)
        self.assertLess(float(-16 * new[0]), 80)
        self.assertLess(80, log_max)
        self.assertGreater(float(-16 * old[0]), log_max)

    def test_delta_state_by_hand_and_order(self):
        keys, values, alpha, beta = t([[1, 0], [0, 1]]), t([[2], [1]]), t([[.8, .5], [.8, .5]]), t([.5, .5])
        self.close(delta_state(keys, values, alpha, beta), t([[.8], [.5]]))
        self.close(delta_state(keys.flip(0), values.flip(0), alpha, beta), t([[1], [.25]]))

    def test_delta_affine_transition_independent_matrix_formula(self):
        keys, values = t([[1, 0], [.6, .8]]), t([[2, 1], [-1, 2]])
        alpha, beta = t([[.8, .5], [.7, .9]]), t([.5, .3])
        expected = t([[0, 0], [0, 0]])
        for key, value, retain, strength in zip(keys, values, alpha, beta):
            transition = (torch.eye(2) - strength * torch.outer(key, key)) @ torch.diag(retain)
            expected = transition @ expected + strength * torch.outer(key, value)
        self.close(delta_state(keys, values, alpha, beta), expected)

    def test_situ_coordinate_bound_not_full_FFN_bound(self):
        result = situ(t([-100, -1, 0, 1, 100]), t([100, 1, 0, -1, 100]))
        self.assertLessEqual(float(result.abs().max()), 100)
        self.assertGreater(float(result[-1] * 500), 10000)
        self.close(result[2], 0)

    def test_payload_units_sequence_and_state_scaling(self):
        one, two = cache_ledger(), cache_ledger(tokens=2_097_152)
        self.assertEqual(one['expanded_MLA_GiB'], 1440)
        self.assertEqual(one['compressed_MLA_GiB'], 27)
        self.assertEqual(two['expanded_MLA_bytes'], 2 * one['expanded_MLA_bytes'])
        self.assertEqual(two['conditional_KDA_float32_single_state_bytes'], one['conditional_KDA_float32_single_state_bytes'])
        self.assertEqual(cache_ledger(batch=2)['compressed_MLA_bytes'], 2 * one['compressed_MLA_bytes'])

    def test_inputs_are_not_modified(self):
        x = example()
        original = {key: value.clone() for key, value in vars(x).items()}
        expanded_mla(x)
        compressed_mla(x)
        for key, value in vars(x).items():
            self.assertTrue(torch.equal(value, original[key]))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            depth_attention(t([]), t([1]), t([1]))
        with self.assertRaises(ValueError):
            depth_attention(t([[[1]]]), t([1]), t([1]), eps=0)
        with self.assertRaises(ValueError):
            prefix(example(), 0)
        with self.assertRaises(ValueError):
            cache_ledger(tokens=True)
        x = example()
        x.shared = t([[float('nan')], [0], [0]])
        with self.assertRaises(ValueError):
            expanded_mla(x)


if __name__ == '__main__':
    unittest.main(verbosity=2)

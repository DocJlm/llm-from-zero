"""Behavioral checks and a scalar-loop oracle, independent of MLA einsums."""
import math
import unittest

import numpy as np

from mechanisms import (Dimensions, TinyMLA, bias_feedback, cache_budget,
                        causal_softmax, load_counts, mtp_positions, rotate, route)


def scalar_attention(model, inputs):
    """Build each query/key/value with Python loops, including causal RoPE.

    Does not call project(), either attention implementation or their softmax.
    It reads the fixed weights so that no claim about trained weights is made.
    """
    d = model.d

    def multiply(vector, matrix):
        return [sum(float(vector[i]) * float(matrix[i, j]) for i in range(len(vector)))
                for j in range(matrix.shape[1])]

    def rotation(vector, position):
        result = []
        for j in range(0, len(vector), 2):
            angle = position / 10000 ** (j / len(vector))
            a, b = vector[j:j+2]
            result.extend([a*math.cos(angle)-b*math.sin(angle),
                           a*math.sin(angle)+b*math.cos(angle)])
        return result

    content_queries, rotary_queries, content_keys, rotary_keys, values = [], [], [], [], []
    for position, row in enumerate(inputs):
        latent = multiply(row, model.down)
        denominator = math.sqrt(sum(v*v for v in latent) / len(latent) + 1e-6)
        latent = [v / denominator for v in latent]
        cq = multiply(row, model.query_content)
        rq = multiply(row, model.query_rotary)
        content_queries.append([cq[h*d.content:(h+1)*d.content] for h in range(d.heads)])
        rotary_queries.append([rotation(rq[h*d.rotary:(h+1)*d.rotary], position) for h in range(d.heads)])
        content_keys.append([multiply(latent, model.key_up[h]) for h in range(d.heads)])
        values.append([multiply(latent, model.value_up[h]) for h in range(d.heads)])
        rotary_keys.append(rotation(multiply(row, model.key_rotary), position))
    outputs = []
    for position in range(len(inputs)):
        heads = []
        for h in range(d.heads):
            scores = []
            for key_pos in range(position+1):
                score = sum(a*b for a,b in zip(content_queries[position][h], content_keys[key_pos][h]))
                score += sum(a*b for a,b in zip(rotary_queries[position][h], rotary_keys[key_pos]))
                scores.append(score / math.sqrt(d.content+d.rotary))
            maximum = max(scores)
            probabilities = [math.exp(v-maximum) for v in scores]
            total = sum(probabilities)
            probabilities = [v/total for v in probabilities]
            heads.extend(sum(probabilities[t]*values[t][h][v] for t in range(position+1))
                         for v in range(d.value))
        outputs.append(multiply(heads, model.output))
    return np.array(outputs)


class MechanismChecks(unittest.TestCase):
    def setUp(self):
        self.model = TinyMLA()
        self.inputs = np.random.default_rng(42).normal(size=(7, 6))

    def test_expanded_and_absorbed_match_scalar_oracle(self):
        oracle = scalar_attention(self.model, self.inputs)
        for result, _ in [self.model.expanded(self.inputs), self.model.absorbed(self.inputs)]:
            np.testing.assert_allclose(result, oracle, rtol=2e-13, atol=2e-13)

    def test_equivalence_across_shapes_and_seeds(self):
        for d in [Dimensions(), Dimensions(8, 3, 4, 3, 4, 2), Dimensions(4, 1, 2, 1, 2, 3)]:
            for seed in [0, 1, 11, 29, 103]:
                model = TinyMLA(d, seed)
                x = np.random.default_rng(seed+1).normal(size=(5, d.model))
                np.testing.assert_allclose(model.expanded(x)[0], model.absorbed(x)[0], rtol=2e-13, atol=2e-13)

    def test_future_changes_cannot_affect_prefix(self):
        changed = self.inputs.copy()
        changed[4:] += 10
        old = self.model.absorbed(self.inputs)[0]
        new = self.model.absorbed(changed)[0]
        np.testing.assert_array_equal(old[:4], new[:4])
        self.assertGreater(np.max(np.abs(old[4:]-new[4:])), 1e-4)

    def test_causal_probabilities(self):
        _, probabilities = self.model.expanded(self.inputs)
        np.testing.assert_allclose(probabilities.sum(axis=-1), 1)
        for t in range(7):
            np.testing.assert_array_equal(probabilities[t, :, t+1:], 0)
        np.testing.assert_array_equal(probabilities[0, :, 0], 1)

    def test_single_token_prefill_and_chunked_prefill(self):
        full = self.model.expanded(self.inputs)[0]
        for blocks in [[7], [1]*7, [3, 1, 1, 1, 1], [3, 2, 1, 1], [1, 5, 1]]:
            np.testing.assert_allclose(full, self.model.cached_blocks(self.inputs, blocks), rtol=2e-13, atol=2e-13)

    def test_absolute_mask_for_nonzero_prefix(self):
        probabilities = causal_softmax(np.zeros((2, 1, 5)), query_start=3)
        np.testing.assert_allclose(probabilities[0, 0], [.25, .25, .25, .25, 0])
        np.testing.assert_allclose(probabilities[1, 0], [.2]*5)

    def test_rope_preserves_norm_and_relative_dot(self):
        x = np.random.default_rng(31).normal(size=(7, 2, 4))
        a = rotate(x, np.arange(7))
        b = rotate(x, np.arange(7)+13)
        np.testing.assert_allclose((a*a).sum(-1), (x*x).sum(-1), rtol=2e-14, atol=2e-14)
        np.testing.assert_allclose(a[2] @ a[5].T, b[2] @ b[5].T, rtol=2e-14, atol=2e-14)

    def test_bad_shapes_and_chunk_boundaries_rejected(self):
        for blocks in [[], [0, 7], [3, 3], [7.0]]:
            with self.assertRaises(ValueError):
                self.model.cached_blocks(self.inputs, blocks)
        for x in [np.zeros(6), np.zeros((3, 7)), np.zeros((0, 6)), np.full((2, 6), np.nan)]:
            with self.assertRaises(ValueError):
                self.model.absorbed(x)
        with self.assertRaises(ValueError):
            Dimensions(rotary=3)

    def test_bias_selects_but_does_not_weight(self):
        scores = [[.8, .65, .55, .15]]
        indices, weights = route(scores, [-.3, -.1, .3, .1], route_scale=2.5)
        np.testing.assert_array_equal(indices, [[2, 1]])
        np.testing.assert_allclose(weights, [[2.5*.55/1.2, 2.5*.65/1.2]])
        wrong = 2.5*.85/(.85+.55)
        self.assertGreater(abs(weights[0, 0]-wrong), .1)

    def test_common_bias_changes_neither_indices_nor_weights(self):
        scores = [[.8, .65, .55, .15]]
        ids, weights = route(scores, [-.3, -.1, .3, .1])
        shifted_ids, shifted_weights = route(scores, [-2.3, -2.1, -1.7, -1.9])
        np.testing.assert_array_equal(ids, shifted_ids)
        np.testing.assert_allclose(weights, shifted_weights)

    def test_group_top_two_sum_is_not_maximum(self):
        scores = [[.99, .01, .7, .65, .6, .59, .1, .1]]
        ids, weights = route(scores, np.zeros(8), groups=4, keep_groups=1)
        np.testing.assert_array_equal(ids, [[2, 3]])
        self.assertAlmostEqual(weights.sum(), 1)

    def test_allowed_groups_do_not_force_equal_expert_counts(self):
        scores = [[.99, .01, .7, .65, .6, .59, .1, .1]]
        ids, _ = route(scores, np.zeros(8), groups=4, keep_groups=2)
        np.testing.assert_array_equal(ids, [[2, 3]])
        self.assertEqual(len(set((ids[0]//2).tolist())), 1)

    def test_batch_can_use_every_expert(self):
        ids, _ = route([[.9, .8, .1, .2], [.1, .2, .9, .8]], np.zeros(4))
        np.testing.assert_array_equal(load_counts(ids, 4), [1, 1, 1, 1])
        self.assertEqual(ids.shape, (2, 2))

    def test_ties_have_explicit_lab_policy(self):
        ids, weights = route([[.5]*4], np.zeros(4))
        np.testing.assert_array_equal(ids, [[0, 1]])
        np.testing.assert_array_equal(weights, [[.5, .5]])

    def test_load_feedback_direction(self):
        np.testing.assert_allclose(bias_feedback(np.zeros(4), [2, 2, 0, 0]), [-.1, -.1, .1, .1])
        np.testing.assert_array_equal(bias_feedback(np.zeros(4), [1, 1, 1, 1]), 0)
        np.testing.assert_array_equal(bias_feedback(np.ones(4), [2, 2, 0, 0], 0), 1)

    def test_invalid_routing_rejected(self):
        for kwargs in [dict(top_k=5), dict(groups=3), dict(top_k=0), dict(route_scale=0), dict(groups=4)]:
            with self.assertRaises(ValueError):
                route([[.5]*4], np.zeros(4), **kwargs)
        for scores in [[[0, .5]], [[1, .5]], [[np.nan, .5]]]:
            with self.assertRaises(ValueError):
                route(scores, np.zeros(2))

    def test_mtp_position_shifts_and_denominator(self):
        tokens = [101, 102, 103, 104, 105, 106, 107]
        first = mtp_positions(tokens, 1)
        np.testing.assert_array_equal(first['teacher_tokens'], [102, 103, 104, 105, 106])
        np.testing.assert_array_equal(first['mtp_targets'], [103, 104, 105, 106, 107])
        second = mtp_positions(tokens, 2)
        np.testing.assert_array_equal(second['teacher_tokens'], [103, 104, 105, 106])
        np.testing.assert_array_equal(second['mtp_targets'], [104, 105, 106, 107])
        self.assertEqual(first['valid_count'], 5)
        self.assertEqual(first['report_equation_denominator'], 6)
        # Uniform four-token predictions: equation 24 sums five losses / T=6.
        self.assertAlmostEqual(5*math.log(4)/6, math.log(4)*first['valid_count']/first['report_equation_denominator'])
        self.assertNotAlmostEqual(5*math.log(4)/6, math.log(4))

    def test_cache_bytes_and_scaling_are_conditional_arithmetic(self):
        budget = cache_budget(1, 61, 131072, 512, 64, 2)
        self.assertEqual(budget['bytes'], 9210691584)
        self.assertEqual(budget['GiB'], 8.578125)
        self.assertEqual(cache_budget(2, 61, 131072, 512, 64, 2)['bytes'], 2*budget['bytes'])
        self.assertEqual(cache_budget(1, 61, 131072, 512, 64, 4)['bytes'], 2*budget['bytes'])
        with self.assertRaises(ValueError):
            cache_budget(1, 61, 131072.0, 512, 64, 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)

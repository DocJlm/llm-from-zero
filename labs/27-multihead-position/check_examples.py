"""Independent formulas, shape sentinels and counterfactual information checks."""
import math
import unittest

from multihead_position import (I4, POSITION_TABLE, WO, X, add_positions, attention,
                                concat_columns, example, learned_positions, matmul,
                                max_difference, merge_heads, multi_head_explicit,
                                multi_head_fused, permute, relative_bias,
                                shift_sinusoidal, sinusoidal, split_heads)


class Checks(unittest.TestCase):
    def assertClose(self, a, b):
        self.assertLess(max_difference(a, b), 1e-11)

    def test_split_axis_sentinels(self):
        x = [[0, 1, 2, 3], [10, 11, 12, 13], [20, 21, 22, 23]]
        self.assertEqual(split_heads(x, 2), [
            [[0, 1], [10, 11], [20, 21]], [[2, 3], [12, 13], [22, 23]]])
        self.assertEqual(merge_heads(split_heads(x, 2)), x)

    def test_head_zero_closed_form_last_row(self):
        ratio = math.exp(1 / math.sqrt(2))
        first, middle = ratio / (2 * ratio + 1), 1 / (2 * ratio + 1)
        head = example(X)["heads"][0]
        self.assertClose([head["weights"][-1]], [[first, middle, first]])
        self.assertClose([head["output"][-1]], [[2 * first, middle]])

    def test_head_one_closed_form_last_row(self):
        ratio = math.exp(1 / math.sqrt(2))
        denominator = 1 + ratio + ratio * ratio
        p0, p1, p2 = 1 / denominator, ratio * ratio / denominator, ratio / denominator
        head = example(X)["heads"][1]
        self.assertClose([head["weights"][-1]], [[p0, p1, p2]])
        self.assertClose([head["output"][-1]], [[2 * p0, 2 * p1 + p2]])

    def test_output_projection_sum_and_difference(self):
        result = example(X)
        for joined, output in zip(result["concatenated"], result["output"]):
            a, b, c, d = joined
            self.assertClose([output], [[a + c, b + d, a - c, b - d]])

    def test_each_head_has_its_own_normalization(self):
        heads = example(X)["heads"]
        self.assertNotEqual(heads[0]["weights"][-1], heads[1]["weights"][-1])
        for head in heads:
            for i, row in enumerate(head["weights"]):
                self.assertAlmostEqual(sum(row), 1)
                self.assertTrue(all(x == 0 for x in row[i + 1:]))

    def test_fused_matches_separate_dense_projections(self):
        matrices = [[[((i + seed) * (j + 2) % 11 - 5) / 7 for j in range(4)]
                     for i in range(4)] for seed in [1, 3, 5, 7]]
        for count in [1, 2, 4]:
            for causal in [True, False]:
                a = multi_head_explicit(X, *matrices, count, causal=causal)
                b = multi_head_fused(X, *matrices, count, causal=causal)
                self.assertClose(a["output"], b["output"])
                for ah, bh in zip(a["heads"], b["heads"]):
                    self.assertClose(ah["q"], bh["q"])

    def test_head_reads_all_input_features_before_split(self):
        wq = [row[:] for row in I4]
        wq[3][0] = 5.0
        result = multi_head_fused([[0, 0, 0, 2]], wq, I4, I4, WO, 2)
        self.assertEqual(result["heads"][0]["q"], [[10, 0]])

    def test_swapping_heads_requires_matching_output_rows(self):
        order = [2, 3, 0, 1]
        changed = [[row[j] for j in order] for row in I4]
        matching_wo = [WO[i] for i in order]
        same = multi_head_fused(X, changed, changed, changed, matching_wo, 2)
        wrong = multi_head_fused(X, changed, changed, changed, WO, 2)
        self.assertClose(same["output"], example(X)["output"])
        self.assertGreater(max_difference(wrong["output"], example(X)["output"]), 0.1)

    def test_one_head_is_not_two_heads_with_same_total_width(self):
        one = multi_head_fused(X, I4, I4, I4, WO, 1)
        self.assertGreater(max_difference(one["output"], example(X)["output"]), 0.01)

    def test_zero_output_projection_erases_features_not_weights(self):
        result = multi_head_fused(X, I4, I4, I4, [[0] * 4 for _ in range(4)], 2)
        self.assertEqual(result["output"], [[0] * 4 for _ in range(3)])
        self.assertEqual(result["heads"], example(X)["heads"])

    def test_future_remains_invisible_in_all_heads(self):
        changed = [X[0], X[1], [100, -30, 70, 20]]
        self.assertClose(example(X)["output"][:2], example(changed)["output"][:2])

    def test_unmasked_permutation_equivariance(self):
        order = [2, 0, 1]
        self.assertClose(example(permute(X, order), causal=False)["output"],
                         permute(example(X, causal=False)["output"], order))

    def test_causal_last_row_invariant_but_not_every_row_equivariant(self):
        order = [1, 0, 2]
        original, shuffled = example(X)["output"], example(permute(X, order))["output"]
        self.assertClose([original[-1]], [shuffled[-1]])
        self.assertGreater(max_difference(shuffled, permute(original, order)), 0.1)

    def test_fixed_position_slots_break_last_row_invariance(self):
        for positions in [POSITION_TABLE, sinusoidal([0, 1, 2], 4)]:
            a = example(add_positions(X, positions))["output"]
            b = example(add_positions(permute(X, [1, 0, 2]), positions))["output"]
            self.assertGreater(max_difference([a[-1]], [b[-1]]), 0.01)

    def test_moving_content_and_position_together_is_different(self):
        positioned = add_positions(X, POSITION_TABLE)
        self.assertClose([example(positioned)["output"][-1]],
                         [example(permute(positioned, [1, 0, 2]))["output"][-1]])

    def test_learned_table_indices_and_bounds(self):
        self.assertEqual(learned_positions(POSITION_TABLE, [2, 0]), [POSITION_TABLE[2], POSITION_TABLE[0]])
        for bad in [[3], [-1], [1.5], []]:
            with self.assertRaises(ValueError):
                learned_positions(POSITION_TABLE, bad)

    def test_sinusoidal_zero_and_known_frequency(self):
        self.assertEqual(sinusoidal([0], 4), [[0, 1, 0, 1]])
        self.assertClose(sinusoidal([1], 4), [[math.sin(1), math.cos(1), math.sin(0.01), math.cos(0.01)]])

    def test_sinusoidal_pair_norm(self):
        for row in sinusoidal([0, 1, 19, 10000], 8):
            for i in range(0, 8, 2):
                self.assertAlmostEqual(row[i] ** 2 + row[i + 1] ** 2, 1)

    def test_sinusoidal_shift_angle_addition(self):
        for width in [2, 4, 8]:
            for start, offset in [(0, 1), (5, 17), (30, -7)]:
                actual = shift_sinusoidal(sinusoidal([start], width)[0], offset)
                self.assertClose([actual], sinusoidal([start + offset], width))

    def test_pure_position_dot_depends_on_difference(self):
        a, b = sinusoidal([7, 11], 4)
        expected = math.cos(4) + math.cos(0.04)
        self.assertAlmostEqual(sum(x * y for x, y in zip(a, b)), expected)

    def test_addition_of_content_does_not_guarantee_shift_invariance(self):
        def dot_at(indices):
            rows = add_positions(X, sinusoidal(indices, 4))
            return sum(a * b for a, b in zip(rows[0], rows[1]))
        self.assertGreater(abs(dot_at([0, 1, 2]) - dot_at([10, 11, 12])), 1)

    def test_relative_bias_exact_distribution_and_value(self):
        zeros = [[0, 0]] * 3
        result = attention(zeros, zeros, [[10], [20], [30]], bias=relative_bias([0, 1, 2], math.log(2)))
        self.assertClose([result["weights"][-1]], [[1 / 7, 2 / 7, 4 / 7]])
        self.assertAlmostEqual(result["output"][-1][0], 170 / 7)

    def test_relative_common_shift(self):
        self.assertEqual(relative_bias([0, 1, 2], 0.4), relative_bias([101, 102, 103], 0.4))

    def test_zero_relative_bias_is_plain_attention(self):
        self.assertEqual(attention(X, X, X), attention(X, X, X, bias=relative_bias([0, 1, 2], 0)))

    def test_shapes_and_configuration_errors(self):
        with self.assertRaises(ValueError):
            split_heads(X, 3)
        with self.assertRaises(ValueError):
            multi_head_fused(X, I4, I4, I4, [[1]], 2)
        with self.assertRaises(ValueError):
            add_positions(X, [[1, 2]])
        with self.assertRaises(ValueError):
            sinusoidal([0], 3)
        with self.assertRaises(ValueError):
            concat_columns([[[1]], [[1], [2]]])

    def test_projection_parameter_budget(self):
        for heads in [1, 2, 4]:
            total = sum(len(row) for w in [I4, I4, I4] for block in split_heads(w, heads) for row in block)
            total += sum(len(row) for row in WO)
            self.assertEqual(total, 4 * 4 ** 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

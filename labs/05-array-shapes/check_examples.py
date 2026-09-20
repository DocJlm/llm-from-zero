"""CPU 小检查：手算答案、空批次、意外广播、轴与复制、线性性质。"""

import copy
import unittest

import numpy as np

from array_shapes import (
    RECORDS,
    feature_matrix,
    linear_map,
    matmul_by_loops,
    paired_difference,
)


class ArrayShapeChecks(unittest.TestCase):
    def test_records_and_input_unchanged(self):
        original = copy.deepcopy(RECORDS)
        ids, X = feature_matrix(RECORDS)
        self.assertEqual(ids, ["r001", "r002", "r003"])
        self.assertEqual(X.shape, (3, 2))
        np.testing.assert_array_equal(X, [[10, 8], [10, 6], [5, 4]])
        X[0, 0] = 1
        self.assertEqual(RECORDS, original)

    def test_empty_and_single_record_keep_axes(self):
        ids, empty = feature_matrix([])
        self.assertEqual(ids, [])
        self.assertEqual(empty.shape, (0, 2))
        _, single = feature_matrix(RECORDS[:1])
        self.assertEqual(single.shape, (1, 2))
        W = np.array([[1, 0], [-1, 1]], dtype=np.float64)
        b = np.array([1, 0], dtype=np.float64)
        self.assertEqual(linear_map(empty, W, b).shape, (0, 2))
        np.testing.assert_array_equal(linear_map(single, W, b), [[3, 8]])

    def test_bad_records_rejected(self):
        modifications = [
            {"question_count": 0}, {"correct": -1}, {"correct": 11},
            {"correct": True}, {"correct": "8"}, {"learner": " "},
            {"id": ""}, {"question_count": 2**53 + 1},
        ]
        for change in modifications:
            with self.subTest(change=change):
                bad = dict(RECORDS[0], **change)
                with self.assertRaises((TypeError, ValueError)):
                    feature_matrix([bad])
        missing = dict(RECORDS[0])
        del missing["correct"]
        for records in ([missing], [RECORDS[0], RECORDS[0]], ["bad"], None):
            with self.subTest(records=records):
                with self.assertRaises((TypeError, ValueError)):
                    feature_matrix(records)

    def test_axis_results_have_meaning(self):
        C = np.array([[8, 2], [6, 4], [4, 1]], dtype=np.float64)
        np.testing.assert_array_equal(C.sum(axis=0), [18, 7])
        np.testing.assert_array_equal(C.sum(axis=1), [10, 10, 5])
        self.assertEqual(C.sum(axis=1, keepdims=True).shape, (3, 1))
        self.assertEqual(float(C.sum()), 25)

    def test_centering_and_average_denominators(self):
        _, X = feature_matrix(RECORDS)
        means = X.mean(axis=0, keepdims=True)
        self.assertEqual(means.shape, (1, 2))
        centered = X - means
        np.testing.assert_allclose(centered.sum(axis=0), [0, 0], atol=1e-12, rtol=0)
        self.assertAlmostEqual(float((X[:, 1] / X[:, 0]).mean()), 11 / 15)
        self.assertAlmostEqual(float(X[:, 1].sum() / X[:, 0].sum()), 18 / 25)

    def test_accidental_broadcast_is_rejected(self):
        predicted = np.array([[7], [5], [4]], dtype=np.float64)
        actual = np.array([8, 6, 4], dtype=np.float64)
        np.testing.assert_array_equal(
            predicted - actual,
            [[-1, 1, 3], [-3, -1, 1], [-4, -2, 0]],
        )
        with self.assertRaises(ValueError):
            paired_difference(predicted, actual)
        np.testing.assert_array_equal(paired_difference(predicted[:, 0], actual), [-1, -1, 0])
        np.testing.assert_array_equal(
            paired_difference(predicted, actual.reshape(3, 1)), [[-1], [-1], [0]]
        )
        for bad in (np.zeros((3, 2)), np.zeros((1, 1, 3))):
            with self.assertRaises(ValueError):
                paired_difference(bad, bad)

    def test_view_copy_and_transpose(self):
        _, X = feature_matrix(RECORDS)
        view = X[:, 1]
        view[0] = 0
        self.assertEqual(X[0, 1], 0)
        independent = X[:, 1].copy()
        independent[1] = 0
        self.assertEqual(X[1, 1], 6)
        advanced = X[[0, 2]]
        advanced[0, 0] = 99
        self.assertEqual(X[0, 0], 10)
        _, X = feature_matrix(RECORDS)
        np.testing.assert_array_equal(X.T, [[10, 10, 5], [8, 6, 4]])
        np.testing.assert_array_equal(X.reshape(2, 3), [[10, 8, 10], [6, 5, 4]])
        self.assertFalse(np.array_equal(X.T, X.reshape(2, 3)))

    def test_manual_matrix_product(self):
        A = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float64)
        B = np.array([[1, 1], [1, 2], [1, 3]], dtype=np.float64)
        expected = np.array([[6, 14], [15, 32]], dtype=np.float64)
        np.testing.assert_array_equal(matmul_by_loops(A, B), expected)
        np.testing.assert_array_equal(A @ B, expected)
        np.testing.assert_array_equal(B @ A, [[5, 7, 9], [9, 12, 15], [13, 17, 21]])
        # 同时换几组维度，防止只在正文恰好两行两列时成立。
        for n, d, m in ((0, 2, 3), (1, 3, 1), (4, 2, 3), (2, 0, 3)):
            left = np.arange(n * d, dtype=np.float64).reshape(n, d) / 3
            right = np.arange(d * m, dtype=np.float64).reshape(d, m) / 7
            result = matmul_by_loops(left, right)
            self.assertEqual(result.shape, (n, m))
            np.testing.assert_allclose(result, left @ right, rtol=1e-12, atol=1e-12)

    def test_invalid_matrices_do_not_hide_shape_errors(self):
        cases = [
            (np.zeros((2, 3)), np.zeros((4, 2))),
            (np.zeros(3), np.zeros((3, 2))),
            (np.array([["a"]]), np.ones((1, 1))),
            (np.array([[np.nan]]), np.ones((1, 1))),
            (np.array([[np.inf]]), np.ones((1, 1))),
            (np.array([[1j]]), np.ones((1, 1))),
        ]
        for left, right in cases:
            with self.subTest(left=left, right=right):
                with self.assertRaises((TypeError, ValueError)):
                    matmul_by_loops(left, right)
        with self.assertRaises(TypeError):
            matmul_by_loops([[1]], np.ones((1, 1)))
        with self.assertRaises(ValueError):
            linear_map(np.ones((2, 3)), np.ones((3, 2)), np.zeros(3))
        with self.assertRaises(ValueError):
            linear_map(np.ones((2, 3)), np.ones((2, 2)), np.zeros(2))

    def test_linear_and_affine_properties(self):
        u = np.array([[10, 8]], dtype=np.float64)
        v = np.array([[5, 4]], dtype=np.float64)
        W = np.array([[1, 0], [-1, 1]], dtype=np.float64)
        zero_bias = np.zeros(2, dtype=np.float64)
        np.testing.assert_array_equal(
            linear_map(u + v, W, zero_bias),
            linear_map(u, W, zero_bias) + linear_map(v, W, zero_bias),
        )
        np.testing.assert_array_equal(
            linear_map(3 * u, W, zero_bias), 3 * linear_map(u, W, zero_bias)
        )
        bias = np.array([1, 0], dtype=np.float64)
        np.testing.assert_array_equal(linear_map(np.zeros_like(u), W, bias), [[1, 0]])

    def test_batched_product_matches_separate_rounds(self):
        history = np.array([
            [[10, 8], [10, 6], [5, 4]],
            [[10, 9], [10, 7], [5, 5]],
        ], dtype=np.float64)
        W = np.array([[1, 0], [-1, 1]], dtype=np.float64)
        result = history @ W
        self.assertEqual(result.shape, (2, 3, 2))
        np.testing.assert_array_equal(result[:, :, 0], [[2, 4, 1], [1, 3, 0]])
        for round_index in range(2):
            np.testing.assert_array_equal(
                result[round_index], matmul_by_loops(history[round_index], W)
            )

    def test_distance_and_scale(self):
        v = np.array([3, 4], dtype=np.float64)
        self.assertEqual(float(v @ v), 25)
        self.assertEqual(float(np.linalg.vector_norm(v)), 5)
        self.assertAlmostEqual(float(np.linalg.vector_norm([30, 4])), 916**0.5)


if __name__ == "__main__":
    unittest.main(verbosity=2)

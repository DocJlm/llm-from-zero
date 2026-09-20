"""Check independent hand calculations and important mathematical boundaries."""

import math
from itertools import product
from statistics import NormalDist
import unittest

import numpy as np

from probability_examples import (
    check_distribution,
    column_given_row,
    cross_entropy,
    entropy,
    joint_from_counts,
    kl_divergence,
    mean_nll,
    variance_of_records,
)


class ProbabilityChecks(unittest.TestCase):
    def test_joint_marginals_and_bayes(self):
        counts = np.array([[9, 3], [2, 6]])
        joint = joint_from_counts(counts)
        np.testing.assert_allclose(joint.sum(axis=1), [3 / 5, 2 / 5])
        np.testing.assert_allclose(joint.sum(axis=0), [11 / 20, 9 / 20])
        self.assertAlmostEqual(column_given_row(counts, 0, 0), 3 / 4)
        self.assertAlmostEqual(column_given_row(counts.T, 0, 0), 9 / 11)
        self.assertAlmostEqual((3 / 4) * (3 / 5) / (11 / 20), 9 / 11)
        self.assertNotAlmostEqual(joint[0, 0], (3 / 5) * (11 / 20))

    def test_conditioning_and_count_boundaries(self):
        with self.assertRaises(ValueError):
            column_given_row([[0, 0], [2, 6]], 0, 0)
        for counts in ([], [1, 2], [[0, 0]], [[-1, 2]], [[0.5, 1]], [[np.nan]]):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                joint_from_counts(counts)
        for row, column in ((-1, 0), (0, 2), (0.0, 0), (True, 0)):
            with self.subTest(index=(row, column)), self.assertRaises(ValueError):
                column_given_row([[9, 3], [2, 6]], row, column)

    def test_rare_base_rate_and_negative_result(self):
        flags = np.array([[9, 1], [99, 891]])
        self.assertAlmostEqual(column_given_row(flags.T, 0, 0), 1 / 12)
        self.assertAlmostEqual(column_given_row(flags.T, 1, 0), 1 / 892)

    def test_independence_is_not_disjointness(self):
        cards = set(range(1, 7))
        a = {2, 4, 6}
        b = {1, 2, 3, 4}
        self.assertEqual(len(a & b) / len(cards), len(a) * len(b) / len(cards) ** 2)
        self.assertNotEqual(0, (1 / 6) * (1 / 6))

    def test_population_and_sample_variance(self):
        self.assertAlmostEqual(variance_of_records([0, 1, 1, 2]), 1 / 2)
        self.assertAlmostEqual(variance_of_records([0, 1, 1, 2], True), 2 / 3)
        self.assertEqual(variance_of_records([2, 4]), 1)
        self.assertEqual(variance_of_records([2, 4], True), 2)
        self.assertEqual(variance_of_records([7]), 0)
        for values in ([], [np.inf], [[0, 1]]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                variance_of_records(values)
        with self.assertRaises(ValueError):
            variance_of_records([7], True)

    def test_n_minus_one_by_enumerating_all_samples(self):
        samples = list(product([0, 1], repeat=2))
        naive = [variance_of_records(s) for s in samples]
        corrected = [variance_of_records(s, True) for s in samples]
        self.assertEqual(sum(naive) / len(samples), 1 / 8)
        self.assertEqual(sum(corrected) / len(samples), 1 / 4)

    def test_variance_shift_scale_and_covariance(self):
        x = np.array([0, 1, 1, 2], dtype=np.float64)
        self.assertEqual(variance_of_records(x + 5), 0.5)
        self.assertEqual(variance_of_records(-5 * x), 12.5)
        z = np.array([-1, 0, 1], dtype=np.float64)
        self.assertEqual(np.mean((z - z.mean()) * (z ** 2 - np.mean(z ** 2))), 0)
        self.assertEqual(np.mean([0, 1, 0]), 1 / 3)  # P(Y=0), whereas P(Y=0|X=0)=1.

    def test_density_and_interval_probability(self):
        distribution = NormalDist(0, 0.1)
        self.assertGreater(distribution.pdf(0), 1)
        self.assertAlmostEqual(distribution.cdf(0.1) - distribution.cdf(-0.1),
                               0.6826894921370859)
        self.assertAlmostEqual(2 * (0.4 - 0.2), 0.4)

    def test_log_product_and_underflow(self):
        probabilities = [0.8, 0.5, 0.25]
        self.assertAlmostEqual(-math.log(math.prod(probabilities)),
                               -sum(math.log(p) for p in probabilities))
        self.assertEqual(math.prod([0.01] * 1000), 0.0)
        self.assertAlmostEqual(-sum(math.log(0.01) for _ in range(1000)),
                               1000 * math.log(100), places=7)

    def test_entropy_cross_entropy_and_units(self):
        p = [0.75, 0.25]
        self.assertAlmostEqual(entropy(p, 2), 0.8112781244591328)
        self.assertEqual(cross_entropy(p, [0.5, 0.5], 2), 1)
        self.assertAlmostEqual(cross_entropy(p, [0.99, 0.01], 2), 1.6718387247150175)
        self.assertAlmostEqual(entropy(p), entropy(p, 2) * math.log(2))
        self.assertEqual(entropy([0.25] * 4, 2), 2)

    def test_zero_probability_is_not_an_invalid_distribution(self):
        self.assertEqual(entropy([1, 0]), 0)
        self.assertTrue(math.isinf(cross_entropy([0.75, 0.25], [1, 0])))
        self.assertAlmostEqual(kl_divergence([1, 0], [0.5, 0.5]), math.log(2))
        self.assertTrue(math.isinf(kl_divergence([0.5, 0.5], [1, 0])))

    def test_kl_direction_identity_and_zero_terms(self):
        p, q = [0.75, 0.25], [0.5, 0.5]
        self.assertAlmostEqual(kl_divergence(p, q), 0.13081203594113697)
        self.assertAlmostEqual(kl_divergence(q, p), 0.14384103622589042)
        self.assertNotAlmostEqual(kl_divergence(p, q), kl_divergence(q, p))
        self.assertAlmostEqual(cross_entropy(p, q), entropy(p) + kl_divergence(p, q))
        self.assertEqual(kl_divergence([0, 1], [0, 1]), 0)
        self.assertLess(0.25 * math.log(0.25 / 0.5), 0)

    def test_invalid_distributions_shapes_and_bases(self):
        for values in ([], [[0.5, 0.5]], [0.7, 0.4], [-0.1, 1.1],
                       [np.nan, 0], [np.inf, 0], [2, 1]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                check_distribution(values)
        with self.assertRaises(ValueError):
            cross_entropy([1], [0.5, 0.5])
        for base in (0, 1, -2, np.nan, np.inf):
            with self.subTest(base=base), self.assertRaises(ValueError):
                cross_entropy([1], [1], base)

    def test_per_record_nll_and_duplicate_invariance(self):
        rows = [[0.8, 0.2], [0.7, 0.3], [0.9, 0.1], [0.4, 0.6]]
        labels = [0, 0, 0, 1]
        expected = -math.log(0.8 * 0.7 * 0.9 * 0.6) / 4
        self.assertAlmostEqual(mean_nll(rows, labels), expected)
        self.assertAlmostEqual(mean_nll(rows * 2, labels * 2), expected)
        constant = [[0.75, 0.25]] * 4
        self.assertAlmostEqual(mean_nll(constant, labels),
                               cross_entropy([0.75, 0.25], [0.75, 0.25]))
        self.assertNotAlmostEqual(mean_nll(rows, labels), mean_nll(constant, labels))

    def test_target_validation_and_zero_target_loss(self):
        self.assertTrue(math.isinf(mean_nll([[1, 0]], [1])))
        for rows, labels in (([], []), ([0.5, 0.5], [0]),
                             ([[0.5, 0.5]], []), ([[0.5, 0.5]], [0.0]),
                             ([[0.5, 0.5]], [-1]), ([[0.5, 0.5]], [2]),
                             ([[0.7, 0.4]], [0]), ([[np.nan, 0]], [0])):
            with self.subTest(rows=rows, labels=labels), self.assertRaises(ValueError):
                mean_nll(rows, labels)

    def test_sampling_counts_remain_counts(self):
        rng = np.random.default_rng(2026)
        draws = rng.choice(3, size=1000, replace=True, p=[0.5, 0.3, 0.2])
        counts = np.array([(draws == i).sum() for i in range(3)])
        self.assertEqual(int(counts.sum()), 1000)
        self.assertTrue(np.isin(draws, [0, 1, 2]).all())
        # This checks bookkeeping, not a guarantee that frequency equals probability.
        self.assertAlmostEqual(float((counts / 1000).sum()), 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

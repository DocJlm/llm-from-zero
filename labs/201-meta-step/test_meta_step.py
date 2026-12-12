from fractions import Fraction as Q
from unittest import TestCase

import meta_step as lab


class AdaptationTests(TestCase):
    def test_derivative_against_closed_form(self):
        for a in lab.RATES:
            for n in lab.STEPS:
                with self.subTest(alpha=a, steps=n):
                    row = lab.inspect(a, n)
                    b = (1 - 4*a)**n
                    self.assertEqual(row["adapted"], (1-b)/2)
                    self.assertEqual(row["central"], -b * (1+b)/2)
                    self.assertEqual(row["first"]["gradient"], -(1+b)/2)

    def test_same_forward_opposite_updates(self):
        row = lab.inspect(Q(2, 5), 1)
        self.assertEqual(row["full"]["start"], Q(-3, 50))
        self.assertEqual(row["first"]["start"], Q(1, 10))
        self.assertEqual(row["full"]["loss"], Q("0.013448"))
        self.assertEqual(row["first"]["loss"], Q("0.0338"))

    def test_reset_per_shop(self):
        for m in lab.HELD_OUT:
            for start in (Q(2, 3), Q(8, 5)):
                expected = m + Q(1, 2) + (start-m-Q(1, 2)) * Q(-3, 5)**10
                self.assertEqual(lab.adapt(start, m, Q(2, 5), 10), expected)
        book = lab.evaluate(Q(2, 3), lab.HELD_OUT)
        reverse = lab.evaluate(Q(2, 3), lab.HELD_OUT[::-1])
        for left, right in zip(book["scores"], reverse["scores"], strict=True):
            self.assertEqual(left["losses"], right["losses"][::-1])
            self.assertEqual(left["mean"], right["mean"])

    def test_train_only_optima(self):
        self.assertFalse(set(lab.TRAIN) & set(lab.HELD_OUT))
        for group in (lab.TRAIN, (Q(-1), Q(3)), (Q(0),)):
            mean = sum(group)/len(group)
            self.assertEqual(lab.fit(group, False), mean + Q(3, 5))
            self.assertEqual(lab.fit(group, True), mean - Q(1, 3))

    def test_ranking_changes_with_budget(self):
        out = lab.report()["held_out_results"]
        meta, ordinary = (out[k]["scores"] for k in ("meta", "pooled"))
        self.assertEqual(meta[1]["mean"], Q("0.045"))
        self.assertEqual(ordinary[1]["mean"], Q("0.2018"))
        self.assertEqual([m["mean"] < p["mean"] for m, p in zip(meta, ordinary, strict=True)],
                         [False, True, False, True, False])

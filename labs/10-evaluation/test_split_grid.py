"""Independent checks for the four-out-of-eight exercise."""
from collections import Counter
import unittest

from split_grid import cases, summary


class SplitChecks(unittest.TestCase):
    def test_train_and_validation_partition(self):
        rows = list(cases())
        all_ids = {d + i for d in "ABCD" for i in "12"}
        choices = [tuple(r["train"]) for r in rows]
        self.assertEqual(len(set(choices)), 70)
        self.assertEqual(choices, sorted(choices))
        for n, r in enumerate(rows, 1):
            self.assertEqual(n, r["case"])
            train = set(r["train"])
            valid = [v["id"] for v in r["checks"]]
            self.assertEqual(len(train), 4)
            self.assertEqual(valid, sorted(all_ids - train))
            self.assertEqual(r["shared"], sorted({x[0] for x in train} & {x[0] for x in valid}))

    def test_predictions_without_calling_the_lookup_again(self):
        for r in cases():
            docs = [v[0] for v in r["train"]]
            fallback = int(sum(d in "BC" for d in docs) > 2)
            self.assertEqual(r["fallback"], fallback)
            correct = 0
            for x in r["checks"]:
                d = x["id"][0]
                actual = int(d in "BC")
                guess = actual if d in docs else fallback
                self.assertEqual((x["lookup"], x["truth"], x["guess"], x["correct"]),
                                 (d in docs, actual, guess, actual == guess))
                correct += int(actual == guess)
            self.assertEqual(r["correct"], correct)

    def test_joint_counts_and_equal_weight(self):
        counts = summary(cases())
        self.assertEqual(counts, Counter({(0, 0): 2, (0, 2): 4, (2, 2): 40, (2, 4): 8, (4, 4): 16}))
        self.assertEqual(sum(correct * n for (_, correct), n in counts.items()), 184)


if __name__ == "__main__":
    unittest.main()

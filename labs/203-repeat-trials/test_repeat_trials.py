"""Independent checks of the fixed-sum experiment."""
from itertools import product
from math import sqrt
from statistics import stdev
import unittest

from repeat_trials import allocate, measure, sweep


class RepeatTrials(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(allocate(0), [7]*5+[8]*65)
        self.assertEqual(allocate(55), [0]*7+[4]+[8]*34+[9]+[10]*27)
        self.assertEqual(allocate(110), [0]*14+[5]+[10]*55)
        self.assertEqual([measure(allocate(i))["by_task"] for i in (0, 55, 110)],
                         [0.31, 3.4432, 4.8254])

    def test_one_move_at_a_time(self):
        old = allocate(0)
        for i in range(1, 111):
            new = allocate(i)
            changes = [b-a for a,b in zip(old,new) if b != a]
            self.assertEqual(changes, [-1, 1])
            self.assertEqual(new, sorted(new))
            self.assertEqual(sum(new), 555)
            old = new

    def test_sweep_from_histogram(self):
        rows = sweep()["rows"]
        self.assertEqual(len(rows), 111)
        previous = 0
        for i, (moves, task_se, naive_se, *hist) in enumerate(rows):
            self.assertEqual(moves, i)
            ordered = [k for k,n in enumerate(hist) for _ in range(n)]
            self.assertEqual(ordered, allocate(i))
            self.assertEqual(naive_se, 1.5317)
            self.assertEqual(task_se, round(10 * stdev(ordered) / sqrt(70), 4))
            self.assertGreater(task_se, previous)
            previous = task_se

    def test_extremes_on_four_questions(self):
        # With fixed sum, sum of squares orders the task variance.
        bounds = {}
        for row in product(range(11), repeat=4):
            bounds.setdefault(sum(row), set()).add(sum(v*v for v in row))
        self.assertEqual(len(bounds), 41)
        for total, scores in bounds.items():
            q, r = divmod(total, 4)
            full, rest = divmod(total, 10)
            self.assertEqual(min(scores), (4-r)*q*q + r*(q+1)**2)
            self.assertEqual(max(scores), full*100 + rest**2)

    def test_hand_examples(self):
        a = measure([5,5])
        b = measure([0,10])
        self.assertEqual(a["percent"], b["percent"])
        self.assertEqual(a["by_attempt"], b["by_attempt"])
        self.assertEqual((a["by_task"], b["by_task"]), (0,50))
        self.assertEqual(measure([0,0])["by_attempt"], 0)
        self.assertEqual(measure([3,3], 3)["by_task"], 0)
        self.assertEqual(measure([1,9]), measure([9,1]))

    def test_invalid(self):
        for x in (-1,111,1.1,True,None):
            with self.assertRaises(ValueError):
                allocate(x)
        for row in ([],[4],[4,11],[True,8],[0,-1],[8,0.5]):
            with self.assertRaises(ValueError):
                measure(row)
        for trials in (0,-1,True,1.2):
            with self.assertRaises(ValueError):
                measure([0,1],trials)


if __name__ == "__main__":
    unittest.main()

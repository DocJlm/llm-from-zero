import itertools
import json
from functools import lru_cache
import unittest

from tool_queues import costs, schedule, best, execute, reference, REFERENCE


def by_ticks(slots, recheck):
    """Second solver. One tick at a time, including feasible deliberate idle periods."""
    @lru_cache(None)
    def next_tick(left):
        if not any(left):
            return 0
        active = [i for i, v in enumerate(left) if 0 < v < initial[i]]
        allowed = [i for i, v in enumerate(left) if v == initial[i] and (i != 3 or left[1] == 0)]
        remaining = []
        for k in range(min(slots-len(active), len(allowed))+1):
            for start in itertools.combinations(allowed, k):
                if active or start:
                    remaining.append(next_tick(tuple(v-int(i in active or i in start) for i,v in enumerate(left))))
        return 1 + min(remaining)

    initial = (6, 4, 3, recheck)
    return 2 + next_tick(initial) + 2


class QueuesTest(unittest.TestCase):
    def test_manual(self):
        self.assertEqual(schedule(2, 'BCED')['finish'], 13)
        self.assertEqual(schedule(2, 'BDCE')['finish'], 16)
        self.assertEqual(schedule(2, 'BCDE')['finish'], 15)
        self.assertEqual(schedule(1, 'EDBC')['finish'], 22)
        self.assertEqual(schedule(10, 'EDBC')['finish'], 13)
        self.assertEqual(schedule(2, 'BCDE', 1)['lower'], 10)
        self.assertEqual(best(2, 1), 11)
        self.assertEqual(best(2, 2), 12)

    def test_each_schedule(self):
        for slots in range(1, 11):
            for e in range(1, 10):
                optimum = best(slots, e)
                self.assertEqual(optimum, by_ticks(slots, e))
                for order in itertools.permutations('BCDE'):
                    x = schedule(slots, ''.join(order), e)
                    self.assertLessEqual(x['lower'], optimum)
                    self.assertLessEqual(optimum, x['finish'])
                    self.assertEqual(x['work'], 17 + e)
                    plan = x['plan']
                    self.assertEqual(sorted(plan), list('ABCDEF'))
                    self.assertEqual(plan['F'][2], x['finish'])
                    for n,(s,a,b) in plan.items():
                        self.assertTrue(1 <= s <= slots)
                        self.assertEqual(b-a, costs(e)[n])
                    for p,q in ['AB','AC','AD','CE','BF','DF','EF']:
                        self.assertLessEqual(plan[p][2],plan[q][1])
                    for x,y in itertools.combinations(plan.values(),2):
                        if x[0] == y[0]:
                            self.assertTrue(x[2] <= y[1] or y[2] <= x[1])

    def test_table(self):
        rows = reference()
        self.assertEqual(len(rows), 108)
        self.assertEqual(rows, json.loads(REFERENCE.read_bytes()))

    def test_bad_inputs(self):
        for bad in (True, 0, 11, 1.5, '2'):
            with self.assertRaises(ValueError):
                schedule(bad, 'BCED')
        for bad in (False, 10, -1, 0, 2.0):
            with self.assertRaises(ValueError):
                costs(bad)
        for bad in ('BCEB', 'bcde', 'BCD', '', 'EBCDF', ['B','C','D','E']):
            with self.assertRaises(ValueError):
                schedule(1, bad)

    def test_threads(self):
        for n in (1,2,3,10):
            for order in ('BCED', 'BDCE', 'EDCB'):
                r = execute(n, order)
                self.assertEqual(r['conclusion'], '校对表 v1，件数合计 11')
                self.assertEqual(r['blocked'], [])
                rows = r['events_ns']
                self.assertEqual(set(rows), set('ABCDEF'))
                for p,q in ['AB','AC','AD','CE','BF','DF','EF']:
                    self.assertLessEqual(rows[p][2],rows[q][1])
                if n >= 2:
                    a, b = [rows[x] for x in order if x != 'E'][:2]
                    self.assertNotEqual(a[0],b[0])
                    self.assertLess(max(a[1],b[1]),min(a[2],b[2]))

    def test_missing_never_becomes_zero(self):
        for n in (1,2,10):
            r = execute(n, 'BCED', True)
            self.assertEqual(r['blocked'], ['E','F'])
            self.assertEqual(set(r['events_ns']),set('ABCD'))
            self.assertEqual(r['events_ns']['C'][3], 'missing')
            self.assertIsNone(r['conclusion'])


if __name__ == '__main__':
    unittest.main()

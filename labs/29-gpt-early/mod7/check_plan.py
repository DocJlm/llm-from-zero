"""Verify the split and prompts before starting training, using the standard library."""
from collections import Counter
from itertools import product
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from protocol import HERE, MODES, evaluation, example, inputs, solve


class ProtocolChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec,cls.batches = inputs(HERE/"frozen")

    def test_42_tasks_disjoint(self):
        groups = [self.spec[k] for k in ["train","validation","test"]]
        self.assertEqual(list(map(len,groups)),[30,6,6])
        self.assertEqual({tuple(t) for group in groups for t in group},set(product(range(1,7),range(7))))

    def test_support_holdout_and_query(self):
        counts = Counter()
        for batch in self.batches:
            self.assertEqual(len(batch),16)
            sizes = set()
            for t,q,xs in batch:
                sizes.add(len(xs))
                a,b = self.spec["train"][t]
                ids,gold = example((a,b),q,xs)
                self.assertNotIn(q,xs)
                self.assertEqual(len(set(xs)),len(xs))
                self.assertEqual(ids[::2],xs+[q])
                self.assertNotIn(gold+7,ids)
                if xs:
                    self.assertNotEqual(set(xs), set(self.spec["support_by_query"][q][:len(xs)]))
            self.assertEqual(len(sizes),1)
            counts[sizes.pop()] += 1
        self.assertEqual(counts,{0:500,1:500,2:500,4:500})

    def test_controls_and_solver(self):
        for mode,k in MODES:
            rows = list(evaluation(self.spec,mode,k))
            self.assertEqual(len(rows),294)
            for split,a,b,q,ids,y in rows:
                self.assertEqual((a*q+b)%7,y)
                self.assertEqual(ids[-1],q)
                self.assertEqual(len(ids),2*k+1)
                support = self.spec["support_by_query"][q][:k]
                pairs = [(x,(a*x+b)%7) for x in support]
                prompt = list(zip(ids[:-1:2],[z-7 for z in ids[1::2]],strict=True))
                if mode=="reverse":
                    self.assertEqual(prompt,pairs[::-1])
                if mode=="clean":
                    self.assertEqual(prompt,pairs)
                if mode=="rotate_y":
                    self.assertEqual([x for x,_ in prompt],support)
                    self.assertEqual(sorted(v for _,v in prompt),sorted(v for _,v in pairs))
                    self.assertTrue(all(v != (a*x+b)%7 for x,v in prompt))
                elif k>=2:
                    self.assertEqual(solve(prompt,q),y)

    def test_invalid(self):
        for xs in ([1,1],[0],[7],[1,2,3]):
            with self.assertRaises(ValueError):
                example((1,2),0,xs)
        with self.assertRaises(ValueError):
            solve([(1,2),(1,3)],0)


if __name__=="__main__":
    unittest.main()

import copy
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check import check, decode, solve, winner
from pairs import HERE, encode, read


class Comparisons(unittest.TestCase):
    def test_swap_distinct_or_shared(self):
        self.assertEqual(solve([(3,3),(5,6)]),[(5,2)])
        self.assertEqual(solve([(3,6),(5,3)]),[(2,0)])
        self.assertEqual(solve([(4,0),(1,1)]),[(2,6)])
        self.assertEqual((5*6+2)%7,(2*6+6)%7)

    def test_rotation_on_all_normalized_inputs(self):
        for count in (2,4):
            for xs in permutations(range(7),count):
                pairs=list(zip(xs,xs[1:]+xs[:1]))
                self.assertEqual(len(solve(pairs)),1 if count==2 else 0)

    def test_reject_bad_inputs(self):
        for sequence in ([1,7,1,8,2], [0,7,1,8,1], [0,2,1,8,4], [1,9,2,9,5]):
            with self.assertRaises(AssertionError):
                decode(sequence)
        for scores in ([0]*7, [1,2], [0]*6+[float('nan')]):
            with self.assertRaises(ValueError):
                winner(scores)

    def test_saved_first_group_and_summary(self):
        summary,display=check(HERE/'observed.json')
        self.assertEqual(encode(summary),(HERE/'summary.json').read_bytes())
        first=display['groups'][0]
        self.assertEqual((first['support'],first['q']),([0,5],1))
        self.assertEqual(first['predictions'],[[3,3,3,3]]*5)
        self.assertEqual(display['groups'][12]['predictions'][2],[5,6,6,5])
        self.assertEqual(summary['paired']['different']['both'],6)
        self.assertEqual(summary['paired']['same']['pairs'],90)

    def test_reject_damaged_row_and_unpaired_seed(self):
        data=read(HERE/'observed.json')
        with TemporaryDirectory() as directory:
            path=Path(directory)/'copy.json'
            for field in ('query','order','seed','weight','checkpoint','logits'):
                row=copy.deepcopy(data)
                seed=row['results'][0]
                if field=='query':
                    row['ids'][0][-1]=2
                elif field=='order':
                    row['ids'].reverse()
                elif field=='seed':
                    seed['seed']=23
                elif field=='weight':
                    seed['after']='invalid'
                elif field=='checkpoint':
                    seed['checkpoint']='invalid'
                else:
                    seed['logits'].pop()
                path.write_bytes(encode(row))
                with self.assertRaises(AssertionError,msg=field):
                    check(path)


if __name__=='__main__':
    unittest.main()

"""Independent known cases and invalid input boundaries for the companion."""
import unittest
from scoring import score,parse,InvalidProgram
from mechanisms import edits,distance
from data import build
class Checks(unittest.TestCase):
    def test_known_polynomials(self):
        good='def f(x):\n    return -2*x+4\n';expected=[10,8,6,4,2,0,-2]
        self.assertTrue(score(good,expected)['all_points'])
        self.assertEqual(score(good.replace('+4','+5'),expected)['passed_points'],0)
        self.assertEqual(score('def f(x):\n    return x*x\n',[9,4,1,0,1,4,9])['passed_points'],7)
    def test_reject_programs(self):
        bad=['import os\ndef f(x): return x','def f(x): return abs(x)','def f(x): return x.__class__','def f(x): return x**2','def f(x): return True','def f(x): return 0.5','def f(x): return 1001','def f(x=1): return x','def f(x,y): return x','def f(x):\n x=1\n return x','def f(x): return y','def g(x): return x','@hello\ndef f(x): return x','def f(x: int): return x','def f(x): return [x]','def f(x): return 1/0','def f(x): return '+('x+'*20)+'1','def f(x): return "x"','def f(x): return x\nprint(1)','def f(x): return (x for x in [])']
        for source in bad:
            with self.subTest(source=source):self.assertFalse(score(source,[0]*7)['valid_contract'])
        self.assertFalse(score('def f(x): return '+('1000*'*6)+'1000',[0]*7)['valid_contract'])
    def test_reference_validation(self):
        for ref in [[],[0]*6,[False]*7,[.1]*7]:
            with self.assertRaises(ValueError):score('def f(x): return x',ref)
    def test_exact_groups(self):
        inputs,targets,groups=build();self.assertEqual(len(inputs),704);self.assertEqual(sum(t['authored_correct'] for t in targets),352)
        self.assertEqual([sum(g['split']==s for g in groups) for s in ['train','validation','test']],[64,8,16])
        for g in groups:self.assertEqual(sum(i['group']==g['group'] for i in inputs),8)
    def test_edit_boundaries(self):
        self.assertEqual(distance('kitten','sitting'),3)
        self.assertEqual(distance('温度','温暖'),1)
        for op in [{'kind':'delete','position':0,'text':'z'},{'kind':'insert','position':3,'text':'a'},{'kind':'replace','position':-1,'text':'a'},{'kind':'insert','position':0,'text':'ab'}]:
            with self.assertRaises(ValueError):edits({'initial':'ab','operations':[op]})
if __name__=='__main__':unittest.main()

"""Test the recording and replay against closed-form expectations, with no imports beyond stdlib and the example."""
from pathlib import Path
import json
import unittest

from episode_stop import compare, examples, trace


class TestStops(unittest.TestCase):
    def test_full_grid(self):
        cases = examples()
        self.assertEqual(len(cases),18)
        self.assertEqual(len({(x["rule"],x["cap"],x["separate"]) for x in cases}),18)
        for x in cases:
            k = x["cap"]
            n = {"either":min(k,2),"limit":k,"past":k+1}[x["rule"]]
            self.assertEqual(x["expected_steps"],min(k,2))
            self.assertEqual(x["expected_score"],1 if k==1 else 3)
            self.assertEqual(x["within_budget"],n<=k)
            self.assertEqual(x["exact_end"],n==2)
            self.assertEqual(x["same_next"],x["separate"] or n<=2)
            for path,length in (("collected",n),("replay",min(n,2))):
                row = x[path]
                self.assertEqual(row["first"],3)
                self.assertEqual(row["score"],2*length-1)
                self.assertEqual(row["next_prompt"],6 if x["separate"] else [2,6,1,5][length-1])
                self.assertEqual(row["at_eos"],length==2)
                numbers = [8,2,1,5] if x["separate"] else [8,2,6,1]
                self.assertEqual(len(row["events"]),length)
                for i,e in enumerate(row["events"],1):
                    self.assertEqual(e,dict(step=i,draw=numbers[i-1],reward=1 if i==1 else 2,
                                          action="answer" if i==1 else "EOS",after_eos=i>2,over_budget=i>k))

    def test_lab59_rewards(self):
        fixture = json.loads(Path(__file__).with_name("fixture.json").read_bytes())
        valid = compare(2,"either")["collected"]["events"]
        self.assertEqual([e["reward"] for e in valid],fixture["boundary"]["rewards"])

    def test_same_score_incomplete(self):
        x = compare(1,"either")
        self.assertEqual(x["collected"],x["replay"])
        self.assertFalse(x["exact_end"])
        self.assertTrue(x["within_budget"])

    def test_matches_despite_excess_step(self):
        x = compare(1,"past")
        self.assertEqual(x["collected"],x["replay"])
        self.assertTrue(x["exact_end"])
        self.assertFalse(x["within_budget"])

    def test_separation_alone_does_not_fix_award(self):
        a,b = compare(),compare(separate=True)
        self.assertFalse(a["same_next"])
        self.assertTrue(b["same_next"])
        for x in (a,b):
            self.assertEqual((x["collected"]["score"],x["replay"]["score"]),(7,3))

    def test_invalid_settings(self):
        for cap in (0,4,-1,1.5,True):
            with self.assertRaises(ValueError):
                compare(cap)
        for args in ((2,"other",True),(2,"limit",None),(3,"either",True,[]),(3,"either",True,["EOS"])):
            with self.assertRaises(ValueError):
                trace(*args)


if __name__=="__main__":
    unittest.main()

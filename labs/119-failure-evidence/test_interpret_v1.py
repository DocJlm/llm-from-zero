from pathlib import Path
from statistics import NormalDist
import copy,json,math,tempfile,unittest
from interpret_v1 import analyze,normal_case,run,strictly_inside
BASE=Path(__file__).parent
DATA=json.loads((BASE/"normal-scenarios-v1.json").read_bytes())
class InterpretationChecks(unittest.TestCase):
    def test_four_logical_quadrants_and_negative_case(self):
        r=analyze(DATA)
        self.assertEqual([x["quadrant"] for x in r],[
            "undetermined","equivalent_not_nonzero","nonzero_and_equivalent",
            "nonzero_not_equivalent","nonzero_not_equivalent"])
        self.assertLess(r[-1]["zero_test"]["interval"][1],0)
    def test_critical_values_and_hand_interval(self):
        r=normal_case(0,0.05)
        self.assertAlmostEqual(r["zero_test"]["critical"],1.959963984540054,places=12)
        self.assertAlmostEqual(r["equivalence_test"]["critical"],1.6448536269514722,places=12)
        self.assertAlmostEqual(r["zero_test"]["interval"][1],0.0979981992270027,places=12)
        self.assertAlmostEqual(r["equivalence_test"]["interval"][1],0.0822426813475736,places=12)
    def test_both_one_sided_tests_are_required(self):
        r=normal_case(0.4,0.05)
        self.assertLess(r["equivalence_test"]["p_lower"],0.05)
        self.assertGreater(r["equivalence_test"]["p_upper"],0.05)
        self.assertFalse(r["equivalence_test"]["reject_union_null"])
    def test_p_rule_and_interval_rule_agree_away_from_cutoffs(self):
        for mean in [-0.41,-0.1,0,0.09,0.38]:
            for se in [0.027,0.071,0.19]:
                r=normal_case(mean,se,(-0.2,0.3),0.05)
                self.assertFalse(r["near_numeric_boundary"])
                self.assertEqual(r["equivalence_test"]["reject_union_null"],r["equivalence_test"]["p_max"]<0.05)
                self.assertEqual(r["zero_test"]["reject"],r["zero_test"]["p"]<0.05)
    def test_sign_reversal_and_tail_stability(self):
        a,b=normal_case(0.4,0.05),normal_case(-0.4,0.05)
        self.assertEqual(a["zero_test"]["p"],b["zero_test"]["p"])
        self.assertEqual(a["equivalence_test"]["p_lower"],b["equivalence_test"]["p_upper"])
        self.assertGreater(a["zero_test"]["p"],0)
        self.assertAlmostEqual(a["zero_test"]["p"]/1.244192114854364e-15,1,places=12)
    def test_boundary_is_not_silently_rounded_to_equivalence(self):
        self.assertFalse(strictly_inside([-0.2,0.1],[-0.2,0.2]))
        self.assertFalse(strictly_inside([-0.1,0.2],[-0.2,0.2]))
        r=normal_case(0.2-NormalDist().inv_cdf(0.95)*0.05,0.05)
        self.assertTrue(r["near_numeric_boundary"])
        self.assertIsNone(r["equivalence_test"]["reject_union_null"])
    def test_invalid_assumptions_are_rejected(self):
        for mean,se in [(True,0.1),(math.nan,0.1),(0,math.inf),(0,0),(0,-1),(1e308,1e-308),(0,1e308)]:
            with self.assertRaises(ValueError):normal_case(mean,se)
        for alpha in [0,1,True,1e-300]:
            with self.assertRaises(ValueError):normal_case(0,0.1,alpha=alpha)
        d=copy.deepcopy(DATA);d["cases"].append(d["cases"][0])
        with self.assertRaisesRegex(ValueError,"unique"):analyze(d)
    def test_cli_output_identity_and_no_overwrite(self):
        with tempfile.TemporaryDirectory(prefix="lab119-contract-") as tmp:
            out=Path(tmp)/"run";r=run(BASE/"normal-scenarios-v1.json",out)
            before=(out/"report.json").read_bytes()
            self.assertEqual((out/"input.json").read_bytes(),(BASE/"normal-scenarios-v1.json").read_bytes())
            self.assertFalse(r["observations_collected"]);self.assertFalse(r["model_executed"])
            with self.assertRaises(FileExistsError):run(BASE/"normal-scenarios-v1.json",out)
            self.assertEqual(before,(out/"report.json").read_bytes())
if __name__=="__main__":unittest.main(verbosity=2)

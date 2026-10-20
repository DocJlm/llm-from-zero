from pathlib import Path
from fractions import Fraction
import copy,json,random,tempfile,unittest
from compare_v1 import summarize,rng_demo,run
BASE=Path(__file__).parent
DATA=json.loads((BASE/"author-table-v1.json").read_bytes())
class ComparisonChecks(unittest.TestCase):
    def test_hand_computed_four_cells_and_conditional_effects(self):
        r=summarize(DATA)
        self.assertEqual(r["means"],{"00":"1/2","10":"5/8","01":"5/8","11":"7/8"})
        self.assertEqual(r["contrasts"]["a_at_b0"],"1/8")
        self.assertEqual(r["contrasts"]["a_at_b1"],"1/4")
        self.assertEqual(r["contrasts"]["interaction_difference_of_differences"],"1/8")
        self.assertEqual(r["contrasts"]["a_balanced_average"],"3/16")
        self.assertEqual(r["contrasts"]["sum_of_full_model_drops"],"1/2")
        self.assertEqual(r["contrasts"]["joint_vs_base"],"3/8")
    def test_parent_weighting_changes_question_and_interaction(self):
        r=summarize(DATA,"parent")
        self.assertEqual(r["means"],{"00":"1/2","10":"3/4","01":"7/12","11":"11/12"})
        self.assertEqual(r["contrasts"]["interaction_difference_of_differences"],"1/12")
        self.assertEqual(r["contrasts"]["a_balanced_average"],"7/24")
        self.assertEqual(sum(Fraction(x) for x in r["weights"].values()),1)
    def test_identity_and_additive_counterexample(self):
        d=copy.deepcopy(DATA)
        for c in d["cells"]:c["scores"]={q["id"]:int(q["id"] in ["Q1","Q2"]) for q in d["questions"]}
        self.assertEqual(set(summarize(d)["contrasts"].values()),{"0"})
        # Three cells alone permit two different fourth-cell means.
        y00,y10,y01=Fraction(1,2),Fraction(5,8),Fraction(5,8)
        self.assertEqual(Fraction(3,4)-y01-y10+y00,0)
        self.assertEqual(Fraction(1)-y01-y10+y00,Fraction(1,4))
    def test_pairing_uses_ids_not_dictionary_or_row_order(self):
        d=copy.deepcopy(DATA);d["cells"].reverse();d["questions"].reverse()
        for c in d["cells"]:c["scores"]=dict(reversed(list(c["scores"].items())))
        self.assertEqual(summarize(d),summarize(DATA))
    def test_missing_or_duplicate_cells_do_not_create_estimates(self):
        d=copy.deepcopy(DATA);d["cells"].pop()
        with self.assertRaisesRegex(ValueError,"four_conditions"):summarize(d)
        d["cells"].append(d["cells"][0])
        with self.assertRaisesRegex(ValueError,"duplicate_condition"):summarize(d)
    def test_missing_invalid_scores_or_duplicate_questions(self):
        for value in [None,True,0.5,-1,float("nan")]:
            d=copy.deepcopy(DATA);d["cells"][0]["scores"]["Q1"]=value
            with self.assertRaisesRegex(ValueError,"complete_binary"):summarize(d)
        d=copy.deepcopy(DATA);d["cells"][0]["scores"].pop("Q1")
        with self.assertRaisesRegex(ValueError,"unmatched"):summarize(d)
        d=copy.deepcopy(DATA);d["questions"].append(d["questions"][0])
        with self.assertRaisesRegex(ValueError,"duplicate_question"):summarize(d)
    def test_rng_consumption_and_private_state(self):
        before=random.getstate();r=rng_demo()
        self.assertFalse(r["shared_next_stream_equal"]);self.assertTrue(r["separate_next_stream_equal"])
        self.assertEqual(r["shared_two_draws"]["augmentation_draws"][0],0.420571580830845)
        self.assertEqual(r["shared_three_draws"]["augmentation_draws"][0],0.25891675029296335)
        self.assertEqual(r["separate_two_draws"]["augmentation_draws"][0],0.13436424411240122)
        self.assertEqual(random.getstate(),before)
    def test_output_refusal_and_bad_input_leave_no_report(self):
        with tempfile.TemporaryDirectory(prefix="lab118-contract-") as tmp:
            out=Path(tmp)/"run";run(BASE/"author-table-v1.json",out)
            first=(out/"report.json").read_bytes()
            with self.assertRaises(FileExistsError):run(BASE/"author-table-v1.json",out)
            self.assertEqual(first,(out/"report.json").read_bytes())
            d=copy.deepcopy(DATA);d["cells"].pop()
            bad=Path(tmp)/"bad.json";bad.write_text(json.dumps(d),encoding="utf-8")
            with self.assertRaises(ValueError):run(bad,Path(tmp)/"bad-output")
            self.assertFalse((Path(tmp)/"bad-output").exists())
if __name__=="__main__":unittest.main(verbosity=2)

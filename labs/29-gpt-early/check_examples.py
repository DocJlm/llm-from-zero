"""Behavior and numerical checks; all default checks use only the standard library."""
from __future__ import annotations
import json
import math
from pathlib import Path
import unittest

import early_gpt as lab
from tokenizer_probe import prompt


class Checks(unittest.TestCase):
    def test_gpt2018_pretrained_count(self):
        self.assertEqual(lab.parameter_parts(40478, 512, 768, 12, final_norm=False)["total"], 116534784)

    def test_all_gpt2_release_counts(self):
        for layers, width, expected in [(12,768,124439808), (24,1024,354823168),
                                        (36,1280,774030080), (48,1600,1557611200)]:
            with self.subTest(width=width):
                actual = lab.parameter_parts(50257,1024,width,layers,final_norm=True)
                formula = (50257+1024)*width + layers*(12*width**2+13*width)+2*width
                self.assertEqual(actual["total"], expected)
                self.assertEqual(actual["total"], formula)

    def test_final_norm_only_adds_gain_and_bias(self):
        a = lab.parameter_parts(7, 9, 2, 1, final_norm=False)
        b = lab.parameter_parts(7, 9, 2, 1, final_norm=True)
        self.assertEqual(b["total"] - a["total"], 4)

    def test_parameter_dimensions_are_positive_integers(self):
        for bad in [0, -1, True, 2.0]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                lab.parameter_parts(7, 9, bad, 1, final_norm=False)
        with self.assertRaises(ValueError):
            lab.parameter_parts(7, 9, 2, 1, final_norm=1)

    def test_ce_extreme_logits(self):
        self.assertEqual(lab.cross_entropy([1000.,-1000.],0), 0.)
        self.assertEqual(lab.cross_entropy([1000.,-1000.],1), 2000.)
        self.assertAlmostEqual(lab.cross_entropy([-1000.,-1000.],0), math.log(2))

    def test_ce_shift_invariant(self):
        self.assertAlmostEqual(lab.cross_entropy([2.,1.],0), lab.cross_entropy([1002.,1001.],0))

    def test_ce_rejects_invalid_inputs(self):
        for scores in [[], [math.nan], [math.inf], [-math.inf]]:
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                lab.cross_entropy(scores,0)
        for target in [-1,2,True,1.0]:
            with self.subTest(target=target), self.assertRaises(ValueError):
                lab.cross_entropy([1.,2.],target)

    def test_classification_head_gradient(self):
        example = lab.objective_example()
        def objective(w):
            scores = [sum(x*y for x,y in zip(h,w)) for h in example["hidden"]]
            return lab.cross_entropy(scores,0)
        h = 1e-5
        for i, expected in enumerate(example["head_gradient_from_classification_only"]):
            a, b = example["head_weight"][:], example["head_weight"][:]
            a[i] += h
            b[i] -= h
            numerical = (objective(a)-objective(b))/(2*h)
            self.assertAlmostEqual(numerical, expected, places=9)

    def test_one_actual_head_update_reduces_loss(self):
        example = lab.objective_example()
        self.assertLess(example["classification_loss_after_one_head_step"], example["classification_loss"])

    def test_auxiliary_mean_and_combined_loss(self):
        example = lab.objective_example()
        self.assertAlmostEqual(example["lm_mean_nll"], 1.5*math.log(2))
        self.assertAlmostEqual(example["combined_mean_loss"], math.log1p(math.exp(-1))+.75*math.log(2))

    def test_scoring_rank_reversal(self):
        example = lab.score_candidates()
        self.assertEqual((example["average_winner"],example["ratio_winner"]),("A","B"))
        self.assertAlmostEqual(example["candidates"][0]["log_ratio"], .2)
        self.assertAlmostEqual(example["candidates"][1]["log_ratio"], 1.8)

    def test_square_causal_mask(self):
        self.assertEqual(lab.attention_mask(3,3), [[1,0,0],[1,1,0],[1,1,1]])

    def test_cached_single_and_multi_queries(self):
        self.assertEqual(lab.attention_mask(1,4), [[1,1,1,1]])
        self.assertEqual(lab.attention_mask(2,5), [[1,1,1,1,0],[1,1,1,1,1]])

    def test_invalid_mask_sizes(self):
        for q,k in [(0,3),(4,3),(True,3),(1,0),(1,2.5)]:
            with self.subTest(q=q,k=k), self.assertRaises(ValueError):
                lab.attention_mask(q,k)

    def test_budget_boundary_and_overflow(self):
        self.assertTrue(lab.prompt_budget(896,128,1024)["fits"])
        self.assertFalse(lab.prompt_budget(897,128,1024)["fits"])
        self.assertEqual(lab.prompt_budget(950,100,1024)["remaining_tokens"], -26)

    def test_invalid_budgets(self):
        for p,r,c in [(-1,10,1024),(1,-1,1024),(True,10,1024),(1,1.5,1024),(1,10,0)]:
            with self.subTest(p=p,r=r,c=c), self.assertRaises(ValueError):
                lab.prompt_budget(p,r,c)

    def test_prompt_builder_no_query_answer(self):
        for k in range(5):
            text = prompt(k)
            self.assertEqual(text.count("问："),k+1)
            self.assertTrue(text.endswith("问：5+2等于几？\n答："))
        for bad in [-1,5,True,2.0]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                prompt(bad)

    def test_saved_tokenization_input_consistency(self):
        fixture = json.loads((Path(__file__).parent/"data/prompt-fixture.json").read_text(encoding="utf-8"))
        self.assertEqual(fixture["vocabulary"],50257)
        for case in fixture["cases"]:
            self.assertEqual(case["text"],case["decoded"])
            self.assertEqual(case["tokens"],len(case["ids"]))
            self.assertEqual(case["utf8_bytes"],len(case["text"].encode("utf-8")))
            self.assertTrue(all(type(x) is int and 0 <= x < 50257 for x in case["ids"]))
            if case["K"] is not None:
                self.assertEqual(case["text"],prompt(case["K"]))

    def test_6NT_and_all_reported_scopes(self):
        data = lab.build_report()
        self.assertEqual(data["gpt3_6NT"][-1]["PF_days"],3637.5)
        self.assertEqual(len(data["gpt3_6NT"]),8)
        self.assertEqual([r["prompt_tokens"] for r in data["actual_GPT2_tokenizer_prompt_budget"]],[66,93,135,218])
        self.assertEqual(data["packed_documents"]["alternative_isolated"][3],[0,0,0,1,0,0])


if __name__ == "__main__":
    unittest.main(verbosity=2)

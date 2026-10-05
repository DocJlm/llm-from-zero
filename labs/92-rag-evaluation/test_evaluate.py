"""Behaviour and independent saved-arithmetic cross-checks; no inference."""
import copy
import itertools
import unittest
from pathlib import Path

from evaluate import Evaluation, EvaluationError, ROOT, read, score_math_case, score_ranking, validate_math, verify_file


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evaluator = Evaluation()
        cls.report = cls.evaluator.run()

    def test_all_frozen_negative_cases_and_source_integrity(self):
        rows = self.report["invalid_inputs"]
        self.assertEqual(len(rows), 24)
        self.assertTrue(all(r["passed"] for r in rows))
        self.assertEqual(len(self.report["source_file_hashes"]), 68)
        self.assertFalse(self.report["model_execution"])
        self.assertFalse(self.report["automatic_judge"])

    def test_saved_decimal_arithmetic_crosscheck(self):
        # Oracle from pre-frozen hand inputs and a separately written Fraction/Decimal80 path.
        old = read(ROOT / "research/results/application-rag-eval-hand-v1.json")
        current = {r["case_id"]: r for r in self.report["math_cases"]}
        for expected in old["cases"]:
            actual = current[expected["case_id"]]
            self.assertEqual(actual["status"], expected["status"])
            if expected["status"] != "scored":
                continue
            for a, b in zip(actual["results"], expected["results"]):
                self.assertEqual(a["k"], b["k"])
                self.assertEqual(a["ranking_prefix"], b["ranking_prefix"])
                for key in ["precision", "recall", "rr"]:
                    self.assertEqual(a[key]["fraction"], b[key]["fraction"] if b[key] is not None else None)
                for mode in ["exp2_minus_one", "linear"]:
                    for key in ["dcg", "idcg", "ndcg"]:
                        av, bv = a["gain_results"][mode][key], b["gain_results"][mode][key]
                        if bv is None:
                            self.assertIsNone(av)
                        else:
                            self.assertAlmostEqual(av, bv, delta=1e-12)
        aggregation = self.report["math_aggregation"]
        self.assertEqual(aggregation["macro_precision"]["fraction"], "1/2")
        self.assertEqual(aggregation["macro_recall"]["fraction"], "5/6")
        self.assertEqual(aggregation["macro_rr"]["fraction"], "3/4")
        self.assertEqual(aggregation["micro_recall"]["fraction"], "3/4")

    def test_actual_saved_stages_and_separate_universes(self):
        cases = {r["case_id"]: r for r in self.report["case_results"]}
        q01 = cases["C01"]
        row = next(r for r in q01["ordered_stages"]["final"] if r["k"] == 3)
        self.assertEqual(row["ranking_prefix"], ["T05", "T06", "T03"])
        self.assertEqual(row["recall"]["fraction"], "1/2")
        self.assertEqual(row["precision"]["fraction"], "1/3")
        self.assertEqual(row["rr"]["fraction"], "1")
        self.assertEqual(q01["set_stages"]["rerank_pool"]["support_recall"]["fraction"], "1")
        self.assertIsNone(q01["set_stages"]["rerank_pool"]["ranking_metrics"])
        teacher = cases["C05"]["ordered_stages"]["final"][1]
        self.assertEqual(teacher["relevant_ids"], ["T01", "T05", "T10"])
        self.assertEqual(teacher["recall"]["fraction"], "1/3")
        self.assertIsNone(cases["C05"]["set_stages"]["packet_registry"])
        self.assertIsNone(cases["C07"]["ordered_stages"])
        self.assertIsNone(cases["C10"]["set_stages"]["packet_registry"])
        self.assertIsNone(cases["C12"]["ordered_stages"])
        self.assertEqual(cases["C12"]["set_stages"]["authored_candidates"]["hits"], 2)
        self.assertEqual(self.report["aggregation"]["eligible"], ["C01", "C02", "C03"])
        self.assertEqual(self.report["aggregation"]["exclusions"], {"C04": "zero_relevant_items"})

    def test_semantic_units_and_protocol_are_not_conflated(self):
        responses = {r["response_id"]: r for r in self.report["responses"]}
        f03 = responses["F03"]
        self.assertEqual(f03["claim_metrics"]["provided_context"]["fraction"], "1")
        self.assertEqual(f03["claim_metrics"]["cited_evidence"]["fraction"], "0")
        self.assertTrue(f03["task"]["appropriately_addressed"])
        self.assertFalse(f03["semantic_acceptance"])
        self.assertTrue(responses["F06"]["semantic_acceptance"])
        self.assertEqual(responses["F06"]["claim_metrics"]["provided_context"]["null_reason"], "no_claims")
        self.assertEqual(responses["F19"]["claim_metrics"]["provided_context"]["fraction"], "0")
        self.assertEqual(responses["F19"]["secondary_atomic_demonstration"]["provided_context_support"]["fraction"], "1/2")
        for fid in ["F07", "F08", "F14", "F15", "F29", "F30", "F34", "F42", "F43", "F44"]:
            self.assertIsNone(responses[fid]["semantic_acceptance"])
            self.assertIsNone(responses[fid]["claim_metrics"])
        expectations = read(Path(__file__).parent / "expectations.json")
        self.assertEqual([r["response_id"] for r in responses.values() if r["semantic_acceptance"] is True],
                         expectations["semantic_accept"])
        self.assertEqual([r["response_id"] for r in responses.values() if r["semantic_acceptance"] is False],
                         expectations["semantic_reject"])

    def test_controls_do_not_leak_or_claim_generation(self):
        controls = self.evaluator.controls
        self.assertEqual([r["record_id"] for r in controls["C01-oracle_author_selected"]["evidence"]], ["T01", "T05"])
        self.assertEqual([r["id"] for r in controls["C01-oracle_author_selected"]["evidence"]], ["E04", "E01"])
        self.assertEqual([r["id"] for r in controls["C01-remove_support"]["evidence"]], ["E02", "E03"])
        self.assertEqual(controls["C04-oracle_author_selected"]["evidence"], [])
        self.assertEqual(controls["C04-oracle_author_selected"]["oracle_scope"], "no_support_in_scope")
        for c in controls.values():
            self.assertFalse(c["generation_executed"])
            self.assertIsNone(c["input_tokens"])
            self.assertNotEqual(c["design_id"], c["parent_packet_id"])
        self.assertEqual(len(self.report["controls"]), 24)

    def test_unit_threshold_and_empty_boundaries(self):
        variants = {r["case_id"]: r for r in self.report["math_policy_variants"]}
        group = variants["H08_group_first_then_cutoff"]["results"][0]
        self.assertEqual(group["ranking_prefix"], ["G1", "G3"])
        self.assertEqual(group["recall"]["fraction"], "1/2")
        self.assertEqual(variants["H05_unjudged_zero"]["results"][0]["rr"]["fraction"], "1/2")
        empty = score_math_case({"case_id": "empty", "grades": {}, "ranking": [], "cutoffs": [3]})["results"][0]
        self.assertIsNone(empty["recall"]["fraction"])
        self.assertIsNone(empty["gain_results"]["linear"]["ndcg"])
        self.assertEqual(empty["precision"]["fraction"], "0")
        low = score_math_case({"case_id": "low", "grades": {"A": 1}, "ranking": ["A"],
                               "cutoffs": [1], "binary_relevance_threshold": 2})["results"][0]
        self.assertEqual(low["rr"]["fraction"], "0")
        self.assertIsNone(low["recall"]["fraction"])
        self.assertEqual(low["gain_results"]["exp2_minus_one"]["ndcg"], 1)
        late_duplicate = {"case_id": "late", "grades": {"A": 1}, "ranking": ["A", "A"], "cutoffs": [1]}
        self.assertEqual(score_math_case(late_duplicate)["status"], "duplicate_id_rejected")

    def test_rank_discount_properties(self):
        # All permutations of a known universe: ideal maximizes; higher gain moving
        # earlier cannot lower DCG. This does not assert qrels' semantic validity.
        grades = {"A": 3, "B": 2, "C": 1, "D": 0}
        for order in itertools.permutations(grades):
            ranking = list(order)
            validate_math({"grades": grades, "ranking": ranking, "cutoffs": [4]})
            result = score_ranking(grades, ranking, 4)
            for mode in ["exp2_minus_one", "linear"]:
                self.assertGreaterEqual(result["gain_results"][mode]["ndcg"], 0)
                self.assertLessEqual(result["gain_results"][mode]["ndcg"], 1)
            for i in range(3):
                if grades[ranking[i]] < grades[ranking[i+1]]:
                    improved = ranking[:]
                    improved[i], improved[i+1] = improved[i+1], improved[i]
                    better = score_ranking(grades, improved, 4)
                    for mode in ["exp2_minus_one", "linear"]:
                        self.assertGreaterEqual(better["gain_results"][mode]["dcg"], result["gain_results"][mode]["dcg"])
        ideal = score_ranking(grades, ["A", "B", "C", "D"], 4)
        self.assertEqual(ideal["gain_results"]["linear"]["ndcg"], 1)

    def test_missing_dependency_and_no_eligible_queries(self):
        missing = "labs/92-rag-evaluation/.nonexistent-source-for-test"
        self.assertFalse((ROOT / missing).exists())
        with self.assertRaises(EvaluationError) as caught:
            verify_file({"path": missing, "bytes": 0, "sha256": "0" * 64})
        self.assertEqual(caught.exception.code, "source_missing")
        simulated = copy.deepcopy({c["case_id"]: c for c in self.report["case_results"]})
        for case in simulated.values():
            case["positive_reference_macro_eligible"] = False
        result = self.evaluator.aggregate(simulated)
        self.assertEqual(result["eligible"], [])
        for rows in result["stages"].values():
            for row in rows:
                self.assertEqual(row["eligible_count"], 0)
                for metric in ["macro_precision", "macro_recall", "macro_rr", "micro_recall"]:
                    self.assertIsNone(row[metric]["fraction"])
                    self.assertEqual(row[metric]["null_reason"], "no_eligible_queries")
                self.assertTrue(all(value is None for value in row["macro_ndcg"].values()))


if __name__ == "__main__":
    unittest.main(verbosity=2)

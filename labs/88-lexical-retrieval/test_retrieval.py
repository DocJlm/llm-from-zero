"""Behavior checks from frozen original inputs, not from generated result goldens."""
import copy
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import retrieval as r

HERE, ROOT = r.HERE, r.ROOT


class LexicalRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.expected = r.read_json(HERE / "expectations.json")
        cls.scenarios = {row["case_id"]: row for row in r.read_lines(HERE / "scenarios.jsonl")}
        cls.bindings = r.read_json(HERE / "lab87-inputs.json")
        cls.actual = {}

    def case(self, name):
        if name not in self.actual:
            row = self.scenarios[name]
            self.actual[name] = r.paired_run(r.Retriever.from_input(row["input"]), row["request"])
        return self.actual[name][0]

    def rejected(self, code, callback):
        with self.assertRaises(r.RetrievalRejected) as caught:
            callback()
        self.assertEqual(caught.exception.code, code)

    def test_01_analysis_boundaries_and_source_surfaces(self):
        for row in r.read_lines(HERE / "analysis-inputs.jsonl"):
            with self.subTest(case=row["case_id"]):
                actual = r.analyze(row["text"], row["analyzer"])
                self.assertEqual(actual, self.expected["analysis"][row["case_id"]])
                for token in actual:
                    self.assertEqual(row["text"][token["start"]:token["end"]], token["surface"])
        source = copy.deepcopy(self.scenarios["main"]["input"])
        retriever = r.Retriever.from_input(source)
        signature = retriever.state_signature()
        source["snapshot"]["documents"][0]["text"] = "unrelated replacement"
        source["analyzer"]["lexicon"].append("更新次数")
        self.assertEqual(retriever.state_signature(), signature)

    def test_02_statistics_and_independent_rational_scores(self):
        for name, expected in self.expected["scenarios"].items():
            with self.subTest(case=name):
                actual = self.case(name)
                for key in ["N", "total_length", "average_length", "lengths", "df", "cf"]:
                    if key in expected:
                        self.assertEqual(actual["view"]["statistics"][key], expected[key])
                ranked = {row["doc_id"]: row for row in actual["response"]["ranked"]}
                for doc_id, hand_rows in expected.get("hand_scores", {}).items():
                    positive = {row["term"]: row for row in ranked[doc_id]["contributions"] if row["tf"]}
                    self.assertEqual(set(positive), {row["term"] for row in hand_rows})
                    hand_contributions = []
                    for hand in hand_rows:
                        a, b = hand["idf_log_argument"]
                        n, d = hand["tf_factor"]
                        idf, factor = math.log(a / b), n / d
                        self.assertTrue(math.isclose(positive[hand["term"]]["idf"], idf, rel_tol=1e-12, abs_tol=1e-12))
                        self.assertTrue(math.isclose(positive[hand["term"]]["tf_factor"], factor, rel_tol=1e-12, abs_tol=1e-12))
                        hand_contributions.append(idf * factor)
                    self.assertTrue(math.isclose(ranked[doc_id]["score"], math.fsum(hand_contributions), rel_tol=1e-12, abs_tol=1e-12))
        main = self.case("main")["view"]
        self.assertEqual(main["postings"]["更新"], [
            {"doc_id": "D1", "tf": 1}, {"doc_id": "D2", "tf": 3}, {"doc_id": "D4", "tf": 1}])
        self.assertEqual(sum(map(len, main["postings"].values())), 8)

    def test_03_scan_agreement_order_empty_states_and_visible_statistics(self):
        for name, expected in self.expected["scenarios"].items():
            with self.subTest(case=name):
                actual = self.case(name)
                self.assertEqual(actual["response"]["status"], expected["status"])
                self.assertEqual([row["doc_id"] for row in actual["response"]["ranked"]], expected["ranked_ids"])
                self.assertEqual([row["doc_id"] for row in actual["response"]["top"]], expected["top_ids"])
                self.assertTrue(self.actual[name][1]["same_view_and_response"])
                for key in ["allowed_count", "excluded_empty"]:
                    if key in expected:
                        self.assertEqual(actual["view"][key], expected[key])
        for pair in self.expected["comparison_pairs"]:
            first, second = self.case(pair["before"]), self.case(pair["after"])
            self.assertEqual(first["view"]["statistics"], second["view"]["statistics"])
            self.assertEqual(first["response"]["ranked"], second["response"]["ranked"])
            for key in pair.get("different", []):
                one = first["view"]["retrieval_id"] if key == "retrieval_id" else first["view"]["descriptor"][key]
                two = second["view"]["retrieval_id"] if key == "retrieval_id" else second["view"]["descriptor"][key]
                self.assertNotEqual(one, two)

    def test_04_lab87_original_boundary_current_and_historical_views(self):
        for row in self.bindings["cases"]:
            with self.subTest(case=row["case_id"]):
                corpus = r.Lab87Corpus(self.bindings, row["stage"])
                retriever = r.Retriever(corpus, row["analyzer"], row["scoring"])
                actual, comparison = r.paired_run(retriever, row["request"])
                expected = self.expected["lab87"][row["case_id"]]
                self.assertEqual(sorted(actual["view"]["documents"]), sorted(expected["allowed_ids"]))
                self.assertEqual(actual["view"]["statistics"]["N"], expected["N"])
                self.assertEqual(actual["response"]["status"], expected["status"])
                self.assertTrue(comparison["same_view_and_response"])
                for doc in actual["view"]["documents"].values():
                    source = doc["provenance"]["body"]["source"]
                    self.assertNotIn(source["doc_id"], expected["forbidden_source_doc_ids"])
                    if source["doc_id"] == "C01":
                        self.assertEqual(source["source_revision"], expected["c01_revision"])
                if row["case_id"] == "S3-learner":
                    self.assertEqual(actual["view"]["statistics"]["df"]["学习率"], 3)
        old = next(row for row in self.bindings["cases"] if row["case_id"] == "S0-learner")
        current = r.Retriever(r.Lab87Corpus(self.bindings), old["analyzer"], old["scoring"])
        before = current.corpus.engine.state_signature()
        self.rejected("stale_index", lambda: current.search(old["request"]))
        self.assertEqual(before, current.corpus.engine.state_signature())
        self.assertEqual(current.corpus.engine.history, [])  # restoration did not run advance

    def test_05_rejections_keep_state_and_real_binding_fault(self):
        for row in r.read_lines(HERE / "invalid-inputs.jsonl"):
            with self.subTest(case=row["case_id"]):
                actual = r.run_invalid(row, self.bindings)
                self.assertEqual(actual["status"], "rejected")
                self.assertEqual(actual["error"], self.expected["invalid"][row["case_id"]])
                self.assertTrue(actual["state_unchanged"])
                if row["operation"] == "binding":
                    self.assertNotEqual(actual["fault_trace"]["before_sha256"], actual["fault_trace"]["after_sha256"])
        # Additional source-review boundaries: avoid int->float overflow and None-as-noop.
        base = self.scenarios["main"]["input"]
        retriever = r.Retriever.from_input(base)
        before = retriever.state_signature()
        self.rejected("invalid_scoring", lambda: retriever.replace(scoring={**base["scoring"], "k1": 2**2048}))
        self.rejected("invalid_analyzer", lambda: retriever.replace(analyzer=None))
        self.assertEqual(before, retriever.state_signature())
        # Apply a real analyzer update, then reject the formerly current retrieval ID.
        retriever.replace(analyzer=self.scenarios["analyzer-v2"]["input"]["analyzer"])
        self.rejected("stale_retrieval", lambda: retriever.search(self.scenarios["main"]["request"]))
        r.verify_bindings(self.bindings)  # fault changed a temporary copy, not actual Lab87

    def test_06_frozen_input_bytes_and_cli_rejects_overwrite_and_ambiguous_args(self):
        freeze = r.read_json(ROOT / "research/application-sparse-fixtures-freeze-v1.json")
        for record in freeze["fixtures"]:
            raw = (ROOT / record["path"]).read_bytes()
            self.assertEqual(len(raw), record["bytes"])
            self.assertEqual(r.sha(raw), record["sha256"])
        with tempfile.TemporaryDirectory(prefix="llm-lab88-cli-") as temp:
            temporary = Path(temp).resolve()
            self.assertTrue(temporary.is_relative_to(Path(tempfile.gettempdir()).resolve()))
            commands = [
                (["--out", temp], "output_exists"),
                (["--out", str(temporary/"one"), "--out", str(temporary/"two")], "may only appear once"),
                (["--o", str(temporary/"short")], "--out"),
            ]
            for args, message in commands:
                process = subprocess.run([sys.executable, "-X", "utf8", "-B", str(HERE/"retrieval.py"), *args],
                                         capture_output=True, text=True, encoding="utf-8", timeout=20)
                self.assertEqual(process.returncode, 2, process.stdout + process.stderr)
                self.assertIn(message, process.stderr)
            self.assertEqual(list(temporary.iterdir()), [])


if __name__ == "__main__":
    unittest.main()

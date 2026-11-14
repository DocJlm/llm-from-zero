"""Behavior checks against independently frozen author inputs, no model run."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import sys
import tempfile
import time
import unittest

from controller import Controller, RecordTools, run_authored, run_workflow
from inputs import ROOT, LAB, InputError, apply_diagnostic, load_bundle
from protocol import byte_identity, canonical, authored_encoding
from replay import attach_review, execute


class ControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_bundle()
        cls.expected = {e["scenario_id"]: e for e in json.loads(cls.bundle.input_bytes["expectations.json"])["runs"]}
        cls.results, cls.raw, cls.body_spies = {}, {}, {}
        find_impl, read_impl = RecordTools.find_next, RecordTools.read_record
        for specs, runner in [(cls.bundle.data["scenarios.json"], run_authored),
                              (cls.bundle.data["workflow-cases.json"], run_workflow)]:
            for spec in specs:
                calls = []
                def spy_find(self, query):
                    calls.append(("find_next", query))
                    return find_impl(self, query)
                def spy_read(self, doc_id, revision):
                    calls.append(("read_record", doc_id, revision))
                    return read_impl(self, doc_id, revision)
                with patch.object(RecordTools, "find_next", spy_find), patch.object(RecordTools, "read_record", spy_read):
                    result, raw = runner(cls.bundle, spec)
                cls.results[spec["scenario_id"]] = result
                cls.raw[spec["scenario_id"]] = raw
                cls.body_spies[spec["scenario_id"]] = calls

    def test_all_frozen_outcomes_and_accounting(self):
        self.assertEqual(set(self.results), set(self.expected))
        for sid, expected in self.expected.items():
            with self.subTest(run=sid):
                actual = self.results[sid]
                for key in ["stop_reason", "final_check", "deliverable", "counters",
                            "evidence_doc_ids", "processed_step_codes", "step_reasons"]:
                    self.assertEqual(actual[key], expected[key], (sid, key))
                self.assertEqual(len(self.body_spies[sid]), actual["counters"]["tool_body_calls"])
                for event in actual["events"]:
                    before, after = event["counters_before"], event["counters_after"]
                    for key in after.keys() - {"consecutive_no_progress"}:
                        self.assertGreaterEqual(after[key], before[key])
                    if not event["processed"] and event["reason"] not in {"logical_deadline"}:
                        self.assertEqual(before, after)

    def test_fixed_policy_matches_bytes_without_golden_input(self):
        golden = json.loads(self.bundle.input_bytes["workflow-golden.json"])["cases"]
        for row in golden:
            sid = row["scenario_id"]
            for event in row["golden_proposals"]:
                n = event["decision_index"]
                self.assertEqual(self.raw[sid][n], self.bundle.input_bytes[event["raw_file"]["path"]])
        poisoned = deepcopy(self.bundle)
        # Runtime workflow must not consult any frozen response, even if available.
        poisoned.raw = {name: b"not a decision" for name in poisoned.raw}
        for spec in poisoned.data["workflow-cases.json"]:
            result, raw = run_workflow(poisoned, spec)
            self.assertEqual(raw, self.raw[spec["scenario_id"]])
            self.assertEqual(result["evidence_doc_ids"], self.expected[spec["scenario_id"]]["evidence_doc_ids"])

    def test_retry_replay_and_unknown_never_reveal_hidden_results(self):
        self.assertEqual(self.results["S13"]["counters"]["tool_body_calls"], 1)
        self.assertEqual(self.results["S16"]["counters"]["retry_attempts_started"], 1)
        self.assertEqual(self.results["S08"]["evidence_doc_ids"], ["T01"])
        self.assertEqual(self.results["S11"]["evidence_doc_ids"], ["T02"])
        lost = self.results["S67"]
        self.assertEqual(lost["tool_attempts"][0]["fault_diagnostics"]["backend_cursors"], {"甲组": 1})
        self.assertEqual(lost["accepted_cursors"], {})
        self.assertEqual(lost["evidence"], [])
        self.assertEqual(len(lost["requests"]), 1)
        self.assertEqual(lost["events"][1]["code"], "not_processed")
        for sid in ["S17", "S28", "S39", "S40", "S41", "S67"]:
            self.assertEqual(self.results[sid]["evidence"], [])
            self.assertEqual(self.results[sid]["counters"]["tool_body_returns"], 1)
            self.assertEqual(self.results[sid]["counters"]["observations_accepted"], 0)

    def test_request_boundaries_and_public_state(self):
        forbidden = {"fault_diagnostics", "backend_return", "availability_reason", "source_pointer",
                     "author_review", "task_accepted", "claim_support", "expected_error"}
        def inspect(value):
            if isinstance(value, dict):
                self.assertTrue(forbidden.isdisjoint(value))
                for item in value.values():
                    inspect(item)
            elif isinstance(value, list):
                for item in value:
                    inspect(item)
        for result in self.results.values():
            for request in result["requests"]:
                self.assertEqual(byte_identity(canonical(request["messages"])), request["message_identity"])
                self.assertEqual(byte_identity(canonical({k: request[k] for k in
                    ["request_id", "source_scope_id", "messages"]}))["sha256"], request["state_id"])
                view = json.loads(request["messages"][1]["content"])
                inspect(view)
                self.assertGreater(view["budget"]["remaining"]["decisions"], 0)
                if result["actor_id"] == "learner":
                    self.assertTrue(all(e["doc_id"] not in {"T10", "T11"} for e in view["evidence"]))
                if result["actor_id"] == "visitor":
                    self.assertFalse(view["evidence"])
            if result["requests"]:
                view = json.loads(result["requests"][0]["messages"][1]["content"])
                self.assertEqual(view["evidence"], [])
                self.assertEqual(view["observations"], [])
        self.assertEqual(self.results["S21"]["stop_reason"], "final_submitted")
        self.assertEqual(self.results["S22"]["counters"]["tool_attempts_started"], 6)
        self.assertEqual(self.results["S23"]["requests"], [])
        self.assertEqual(self.results["S24"]["counters"]["decisions_started"], 1)
        self.assertEqual(self.results["S25"]["evidence"], [])
        self.assertEqual(self.results["S64"]["counters"]["logical_elapsed_ms"], 4999)

    def test_citation_positions_and_manual_review_are_separate(self):
        reviews = {r["scenario_id"]: r for r in json.loads(self.bundle.input_bytes["manual-reviews.json"])["reviews"]}
        for sid, result in self.results.items():
            evidence = {e["evidence_id"]: e for e in result["evidence"]}
            for citation in result["citation_checks"]:
                text = evidence[citation["evidence_id"]]["text"]
                start, end = citation["codepoint_range"]
                bs, be = citation["utf8_field_range"]
                self.assertEqual(text[start:end], citation["quote"])
                self.assertEqual(text.encode("utf-8")[bs:be], citation["quote"].encode("utf-8"))
                self.assertEqual(citation["support_review"], "not_checked")
            evaluation = attach_review(result, self.raw[sid], reviews.get(sid))
            if sid in reviews:
                self.assertEqual(evaluation["status"], "author_review_applied")
        for sid in ["S11", "S48"]:
            self.assertEqual(self.results[sid]["final_check"], "needs_support_review")
            self.assertFalse(attach_review(self.results[sid], self.raw[sid], reviews[sid])["task_accepted"])
        for sid in ["S03", "S04"]:
            self.assertIsNone(attach_review(self.results[sid], self.raw[sid], reviews[sid])["claim_support_ratio"])
        altered = dict(self.raw["S01"])
        altered[3] += b" "
        self.assertEqual(attach_review(self.results["S01"], altered, reviews["S01"])["status"], "not_scored")

    def test_all_twenty_invalid_input_designs(self):
        cases = json.loads(self.bundle.input_bytes["invalid-inputs.json"])["cases"]
        self.assertEqual(len(cases), 20)
        for case in cases:
            with self.subTest(case=case["id"]):
                with self.assertRaises(InputError) as error:
                    apply_diagnostic(self.bundle, case)
                self.assertEqual(error.exception.code, case["expected_error"])
        # All diagnostic mutations must leave the frozen source bundle unchanged.
        self.assertEqual(self.bundle.data["corpus.json"]["documents"][0]["text"],
                         "甲组训练记录：更新次数为8，学习率为0.1。")

    def test_raw_preservation_freeze_drift_and_no_output_overwrite(self):
        for scenario in self.bundle.data["scenarios.json"]:
            for event in scenario["events"]:
                self.assertEqual(self.raw[scenario["scenario_id"]][event["decision_index"]],
                                 self.bundle.raw[event["raw_file"]["path"]])
        parent = (ROOT / ".references").resolve()
        parent.mkdir(exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix="lab93-input-guard-", dir=parent)).resolve()
        self.assertTrue(temporary.is_relative_to(parent))
        for name, raw in self.bundle.input_bytes.items():
            path = temporary / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        (temporary / "config.json").write_bytes(self.bundle.input_bytes["config.json"] + b" ")
        with self.assertRaises(InputError) as error:
            load_bundle(lab=temporary)
        self.assertEqual(error.exception.code, "input_identity")
        before = {p.relative_to(temporary).as_posix(): byte_identity(p.read_bytes())
                  for p in temporary.rglob("*") if p.is_file()}
        with self.assertRaises(FileExistsError):
            execute(temporary)
        after = {p.relative_to(temporary).as_posix(): byte_identity(p.read_bytes())
                 for p in temporary.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        # Preserve this bounded ignored diagnostic directory; do not delete source inputs.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    if args.report.exists():
        raise FileExistsError(args.report)
    start = time.perf_counter()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ControllerTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {"suite": "Lab93 controller behavior", "groups": result.testsRun,
              "successful": result.wasSuccessful(), "failures": [{"test": str(t), "traceback": msg} for t, msg in result.failures],
              "errors": [{"test": str(t), "traceback": msg} for t, msg in result.errors],
              "wall_seconds": time.perf_counter() - start, "model_execution": False,
              "frozen_runs_executed_in_memory": len(getattr(ControllerTests, "results", {})),
              "input_mutation_designs": 20, "independent_review": False}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("xb") as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()

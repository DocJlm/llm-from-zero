import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import replay


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.rows = replay.load_inputs()
        cls.expected = json.loads((replay.LAB / "expectations.json").read_text(encoding="utf-8"))

    def execute(self, row, task=None, run_id="test-run"):
        saved = {}
        runner = replay.Runner(task or self.config["task.json"], self.config["cards.json"],
                               self.config["parameters.json"], self.config["answer.schema.json"], row, run_id)

        def sink(index, raw):
            saved[index] = bytes(raw)
            return f"memory/{index:02}.txt"

        result = runner.run(sink)
        return result, runner, saved

    def scenario(self, index, steps=None):
        row = copy.deepcopy(self.rows[index - 1])
        if steps is not None:
            row["steps"] = steps
        return row

    def proposal(self, scenario=1, index=0):
        return json.loads(self.rows[scenario - 1]["steps"][index]["raw_proposal"])

    @staticmethod
    def step(proposal, **control):
        return {"raw_proposal": json.dumps(proposal, ensure_ascii=False, allow_nan=False), "control": control}

    def test_01_fixed_scenarios_and_raw_preservation(self):
        self.assertEqual(len(self.rows), 34)
        runs = 0
        for row in self.rows:
            expectation = self.expected[row["scenario_id"]]
            self.assertEqual(row["repeat_runs"], expectation["repeat_runs"])
            for repeat in range(row["repeat_runs"]):
                with self.subTest(scenario=row["scenario_id"], repeat=repeat):
                    result, runner, saved = self.execute(row, run_id=f'{row["scenario_id"]}-{repeat}')
                    for key in ("run_status", "deliverable", "human_review"):
                        self.assertEqual(result[key], expectation[key])
                    self.assertEqual([event["code"] for event in result["events"]], expectation["event_codes"])
                    for key in ("adaptation_attempts_started", "tool_body_calls", "tool_body_returns",
                                "successful_observations", "replays"):
                        self.assertEqual(result["counts"][key], expectation[key])
                    for index, step in enumerate(row["steps"], 1):
                        self.assertEqual(saved[index], step["raw_proposal"].encode("utf-8"))
                        self.assertEqual(result["events"][index - 1]["raw"]["sha256"], replay.digest(saved[index]))
                    with self.assertRaises(ValueError):
                        runner.run(lambda index, raw: "unused")
                runs += 1
        self.assertEqual(runs, 35)

    def test_02_tool_boundaries_and_untrusted_proposals(self):
        args = {"loss": "squared_distance", "target": 3, "initial_w": 5, "learning_rate": 0.25}
        self.assertEqual(replay.gradient_step(**args),
                         {"rule_version": "squared-distance-step-v1", "gradient": 4, "updated_w": 4})
        for value in (True, False, float("nan"), float("inf"), "0.25", -0.1, 1.1):
            with self.subTest(value=repr(value)), self.assertRaises(replay.ToolFailure):
                replay.gradient_step(**{**args, "learning_rate": value})
        for field in ("target", "initial_w"):
            for value in (-1000001, 1000001, True):
                with self.assertRaises(replay.ToolFailure):
                    replay.gradient_step(**{**args, field: value})
        for rate in (0, 1):
            result = replay.gradient_step(**{**args, "learning_rate": rate})
            self.assertEqual(result["updated_w"], 5 - rate * 4)
        for card_id in ("../C01", "C01\n", "C001"):
            with self.assertRaises(replay.ToolFailure):
                replay.get_course_card(self.config["cards.json"], card_id=card_id, version="card-v1")
        card = replay.get_course_card(self.config["cards.json"], card_id="C01", version="card-v1")
        card["record"]["initial_w"] = 99
        self.assertEqual(self.config["cards.json"]["C01"]["card-v1"]["record"]["initial_w"], 5)
        with patch.object(replay, "get_course_card", side_effect=AssertionError("must not read C02")):
            result, _, _ = self.execute(self.rows[7])
            self.assertEqual(result["events"][0]["code"], "task_card_not_allowed")
        with patch.object(replay, "get_course_card", side_effect=AssertionError("unknown tool cannot dispatch")):
            self.execute(self.rows[1])
        proposal = self.proposal()
        for raw in ('{"kind":"tool_call","kind":"final"}', '{"x":"\\ud800"}', '{"x":Infinity}',
                    "[]", json.dumps({**proposal, "allowed": True})):
            row = self.scenario(1, [{"raw_proposal": raw, "control": {}}])
            result, _, _ = self.execute(row)
            self.assertEqual(result["counts"]["tool_body_calls"], 0)
        oversized = " " * (replay.MAX_RAW_BYTES + 1)
        result, _, saved = self.execute(self.scenario(1, [{"raw_proposal": oversized, "control": {}}]))
        self.assertEqual(result["events"][0]["code"], "input_rejected")
        self.assertEqual(len(saved[1]), replay.MAX_RAW_BYTES + 1)
        # Persistence must happen before the actual tool body is reached.
        seen = []
        runner = replay.Runner(self.config["task.json"], self.config["cards.json"],
                               self.config["parameters.json"], self.config["answer.schema.json"], self.rows[26], "order-check")
        original = replay.get_course_card
        def spy(*args, **kwargs):
            self.assertEqual(len(seen), 1)
            return original(*args, **kwargs)
        with patch.object(replay, "get_course_card", side_effect=spy):
            runner.run(lambda index, raw: seen.append(raw) or "saved")

    def test_03_identity_cache_and_source_binding(self):
        lookup, calculate, final = [self.proposal(index=n) for n in range(3)]
        float_args = copy.deepcopy(calculate)
        float_args["arguments"]["target"] = 3.0
        result, _, _ = self.execute(self.scenario(1, [self.step(lookup), self.step(calculate), self.step(float_args)]))
        self.assertEqual(result["events"][-1]["code"], "call_id_conflict")
        self.assertEqual(result["counts"]["tool_body_calls"], 2)
        # A rejected proposal keeps its identity; later context doesn't turn a replay into a new attempt.
        result, _, _ = self.execute(self.scenario(1, [self.step(calculate), self.step(lookup), self.step(calculate)]))
        self.assertEqual(result["events"][-1]["code"], "missing_card_observation")
        self.assertTrue(result["events"][-1]["replayed"])
        self.assertEqual(result["counts"]["tool_body_calls"], 1)
        first, _, _ = self.execute(self.rows[33], run_id="independent-a")
        second, _, _ = self.execute(self.rows[33], run_id="independent-b")
        self.assertEqual(first["counts"]["tool_body_calls"], second["counts"]["tool_body_calls"])
        self.assertEqual(second["counts"]["replays"], 0)
        self.assertNotEqual(first["events"][0]["execution"]["execution_id"], second["events"][0]["execution"]["execution_id"])
        corrupted = copy.deepcopy(self.config["cards.json"]["C01"]["card-v1"])
        corrupted["version"] = "card-v2"
        with patch.object(replay, "get_course_card", return_value=corrupted):
            result, runner, _ = self.execute(self.rows[0])
        self.assertEqual(result["events"][0]["code"], "invalid_tool_result")
        self.assertIsNone(runner.card)
        self.assertEqual(result["events"][1]["code"], "missing_card_observation")
        # Use two actual lookups to prove the final can't stitch the wrong observation ID to a calculation.
        another = {**lookup, "call_id": "call_lookup_2"}
        task = copy.deepcopy(self.config["task.json"])
        task["budgets"]["max_execution_attempts"] = 3  # Explicit test task, not a model override.
        result, _, _ = self.execute(self.scenario(1, [self.step(lookup), self.step(another),
                                                    self.step(calculate), self.step(final)]), task=task)
        self.assertEqual(result["events"][-1]["code"], "answer_evidence_not_bound")
        self.assertEqual(result["counts"]["tool_body_calls"], 3)

    def test_04_budget_and_unknown_result_boundaries(self):
        lookup = self.proposal()
        for duration, state in ((999, "succeeded"), (1000, "unknown"), (1001, "unknown")):
            result, _, _ = self.execute(self.scenario(1, [self.step(lookup, simulated_call_duration_ms=duration)]))
            self.assertEqual(result["events"][0]["execution"]["status"], state)
            self.assertEqual(result["counts"]["logical_ms"], duration)
        zero = self.scenario(1)
        zero["budget_overrides"] = {"logical_call_deadline_ms": 0}
        result, _, _ = self.execute(zero)
        self.assertEqual(result["counts"]["adaptation_attempts_started"], 0)
        self.assertEqual(result["run_status"], "budget_exhausted")
        for index in (19, 22, 23, 24):
            result, runner, _ = self.execute(self.rows[index - 1])
            if index == 19:
                self.assertEqual(result["counts"]["tool_body_calls"], 0)
            else:
                unknown = next(event for event in result["events"] if event["execution"]["status"] == "unknown")
                self.assertNotIn("result", unknown["observation"])
                hidden = [item for item in runner.env.diagnostics if "hidden_actual_return" in item]
                self.assertEqual(len(hidden), 1)
                self.assertNotIn("hidden_actual_return", json.dumps(result))
            self.assertEqual(result["events"][-1]["code"], "not_processed")
        with patch.object(replay, "get_course_card", side_effect=AssertionError("injection precedes tool body")):
            result, _, _ = self.execute(self.rows[20])
            self.assertEqual(result["counts"]["adaptation_attempts_started"], 1)
            self.assertEqual(result["counts"]["tool_body_calls"], 0)

    def test_05_final_answer_and_human_boundary(self):
        lookup, calculate, final = [self.proposal(index=n) for n in range(3)]
        for field, value, code in [
            ("gradient", True, "answer_schema_rejected"),
            ("material_version", "card-v2", "answer_material_mismatch"),
            ("updated_w", 40, "answer_numeric_mismatch"),
        ]:
            modified = copy.deepcopy(final)
            modified["answer"][field] = value
            result, _, _ = self.execute(self.scenario(1, [self.step(lookup), self.step(calculate), self.step(modified)]))
            self.assertEqual(result["events"][-1]["code"], code)
            self.assertEqual(result["run_status"], "answer_rejected")
        for index in (1, 31, 33):
            result, _, _ = self.execute(self.rows[index - 1])
            self.assertEqual(result["run_status"], "needs_human_review")
            self.assertFalse(result["deliverable"])
            self.assertEqual(result["human_review"], "not_checked")
        result, _, saved = self.execute(self.rows[32])
        self.assertEqual(len(saved), 4)
        self.assertEqual(result["events"][3]["execution"]["status"], "not_started")
        self.assertEqual(result["counts"]["tool_body_calls"], 2)

    def test_06_output_evidence_and_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory(prefix="lab86-test-") as temporary:
            out = Path(temporary).resolve() / "run"
            original_read = Path.read_bytes
            def read_without_expectations(path):
                if path.name == "expectations.json":
                    raise AssertionError("execution must not load expectations")
                return original_read(path)
            with patch.object(Path, "read_bytes", read_without_expectations):
                report = replay.run_all(out)
            self.assertEqual(report["scenarios"], 34)
            self.assertEqual(report["runs"], 35)
            for artifact in report["artifacts"]:
                raw = (out / artifact["path"]).read_bytes()
                self.assertEqual(len(raw), artifact["bytes"])
                self.assertEqual(replay.digest(raw), artifact["sha256"])
            for name in replay.PINNED:
                self.assertEqual((out / "sources" / name).read_bytes(), (replay.LAB / name).read_bytes())
            self.assertFalse((out / "sources" / "expectations.json").exists())
            before = (out / "report.json").read_bytes()
            for args in (["--out", str(out)], ["--ou", str(out / "bad")],
                         ["--out", str(out / "one"), "--out", str(out / "two")]):
                process = subprocess.run([sys.executable, "-X", "utf8", "-B", str(replay.LAB / "replay.py"), *args],
                                         capture_output=True, text=True, encoding="utf-8", timeout=30)
                self.assertEqual(process.returncode, 2, process.stdout + process.stderr)
                self.assertEqual((out / "report.json").read_bytes(), before)
            self.assertFalse((out / "bad").exists())
            self.assertFalse((out / "one").exists())
            self.assertFalse((out / "two").exists())


if __name__ == "__main__":
    unittest.main()

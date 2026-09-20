"""Offline unit fixtures only: no real socket, subprocess, thread pool or model.

The author has not run this file. Execution is separately recorded by the reviewer.
Artificial numbers below are test oracles, never performance measurements.
"""

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


driver = module("lab81_driver", "run.py")
reader = module("lab81_reader", "summary.py")


class OfflineBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.context = self.base / "context.json"
        # Every test fails immediately if an unmocked real launch is attempted.
        self.no_child = patch.object(driver.subprocess, "run", side_effect=AssertionError("real child forbidden"))
        self.no_pool = patch.object(driver, "ThreadPoolExecutor", side_effect=AssertionError("real pool forbidden"))
        self.no_child.start()
        self.no_pool.start()
        self.addCleanup(self.no_child.stop)
        self.addCleanup(self.no_pool.stop)
        driver.write_new(self.context, {"kind": "artificial unit fixture", "cache": "unknown"})
        self.attempt, self.plan = driver.prepare(self.base / "attempt", self.context)

    def task(self, index=0):
        return self.plan["tasks"][index]

    def write_completion(self, index, reason="stop", first=1.0, exit_code=0, status=None):
        task = self.task(index)
        directory = self.attempt / task["path"]
        client = directory / "client"
        client.mkdir()
        payload = driver.read_json(directory / "payload.json")
        actual = dict(payload, stream=True, stream_options={"include_usage": True})
        driver.write_new(client / "request.json", actual)
        inner = {"fixture_kind": "artificial unit fixture", "status": status or "completed_" + reason,
                 "http_status": 200, "done": True, "finish_reason": reason, "error": None,
                 "response_id": "fixture-response", "request_id_sent": "fixture-request",
                 "model": "llm0-qwen3-06b", "text": "人工测试文本，不是模型答案。",
                 "client_elapsed_seconds": 5.0, "client_headers_seconds": 0.5}
        if first is not None:
            inner["client_first_content_seconds"] = first
        driver.write_new(client / "result.json", inner)
        driver.write_new(directory / "outer-result.json", {
            "task_id": task["id"], "state": "child_exited", "child_started": True,
            "exit_code": exit_code, "child_outer_seconds": 6.0, "queue_seconds": 0.0,
            "task_total_seconds": 6.0, "inner_result_identity": driver.identity(client / "result.json")})

    def grades(self, changes):
        document = driver.read_json(self.attempt / "grades.json")
        for index, state in changes.items():
            row = document["rows"][index]
            row.update(review_state=state, reason="人工单元测试判分依据", reviewer="unit-fixture",
                       reviewed_utc="2000-01-01T00:00:00+00:00")
            if state == "pass":
                row.update(criteria=[True, True, True], quality_pass=True)
            elif state == "fail":
                row.update(criteria=[True, False, True], quality_pass=False)
        # This edits only the deliberately mutable human grade fixture.
        (self.attempt / "grades.json").write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")

    def test_prepare_fixed_plan_and_exclusive_output(self):
        self.assertEqual(len(self.plan["tasks"]), 24)
        self.assertEqual([x["concurrency"] for x in self.plan["rounds"]], [1, 2, 2, 1])
        self.assertEqual([x["question_id"] for x in self.plan["tasks"][:6]], driver.QUESTION_IDS)
        grade_rows = driver.read_json(self.attempt / "grades.json")["rows"]
        self.assertTrue(all(x["review_state"] == "unreviewed" and x["quality_pass"] is None
                            and x["criteria"] == [None, None, None] for x in grade_rows))
        self.assertTrue(all(not (self.attempt / x["path"] / "client").exists() for x in self.plan["tasks"]))
        with self.assertRaises(FileExistsError):
            driver.prepare(self.attempt, self.context)

    def test_one_mocked_cli_and_outer_timing(self):
        task = self.task()
        with patch.object(driver.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as fake:
            with patch.object(driver.time, "perf_counter", side_effect=[1.0, 2.0, 3.0, 4.0]):
                driver.run_one(self.attempt, task, 0.0, 0.0, threading.Event())
        fake.assert_called_once()
        argv = fake.call_args.args[0]
        self.assertEqual(argv[:4], [driver.sys.executable, "-B", "-X", "utf8"])
        self.assertEqual(argv[-5:], ["--port", "8000", "--timeout", "30", "--stream"])
        self.assertFalse(fake.call_args.kwargs["shell"])
        self.assertEqual(fake.call_args.kwargs["timeout"], 60)
        outer = driver.read_json(self.attempt / task["path"] / "outer-result.json")
        self.assertEqual(outer["queue_seconds"], 1.0)
        self.assertEqual(outer["child_outer_seconds"], 1.0)
        self.assertEqual(outer["task_total_seconds"], 4.0)
        self.assertIsNone(outer["inner_result_identity"])
        self.assertTrue(fake.call_args.kwargs["stdout"].closed)
        self.assertTrue(fake.call_args.kwargs["stderr"].closed)

    def test_mock_timeout_keeps_partial_files(self):
        task = self.task()
        directory = self.attempt / task["path"]

        def timeout(argv, **kwargs):
            client = directory / "client"
            client.mkdir()
            (client / "response.body").write_bytes(b"artificial partial prefix")
            kwargs["stdout"].write(b"partial fixture text")
            raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

        with patch.object(driver.subprocess, "run", side_effect=timeout) as fake:
            with patch.object(driver.time, "perf_counter", side_effect=[1.0, 2.0, 63.0, 64.0]):
                driver.run_one(self.attempt, task, 0.0, 0.0, threading.Event())
        fake.assert_called_once()
        outer = driver.read_json(directory / "outer-result.json")
        self.assertEqual(outer["state"], "child_timeout")
        self.assertIsNone(outer["inner_result_identity"])
        self.assertEqual((directory / "client/response.body").read_bytes(), b"artificial partial prefix")
        self.assertFalse(outer["server_cleanup_observed"])

    def test_interrupt_preserves_current_unknown_and_later_unstarted(self):
        def interrupted(out, plan, info, stop):
            driver.write_new(out / info["path"] / "round-start.json", {"round_id": info["id"]})
            raise KeyboardInterrupt

        with patch.object(driver, "run_round", side_effect=interrupted):
            self.assertEqual(driver.execute(self.attempt, self.plan), 130)
        states = [driver.read_json(self.attempt / x["path"] / "outer-result.json")["state"]
                  for x in self.plan["tasks"]]
        self.assertEqual(states[:6], ["outer_record_missing"] * 6)
        self.assertEqual(states[6:], ["not_started_after_interrupt"] * 18)

    def test_r7_empty_single_and_tail(self):
        self.assertIsNone(reader.r7([], 0.95))
        self.assertEqual(reader.r7([3], 0.5), 3)
        self.assertEqual(reader.r7([6, 1, 5, 2, 4, 3], 0.5), 3.5)
        self.assertEqual(reader.r7([6, 1, 5, 2, 4, 3], 0.95), 5.75)
        for bad in (True, -1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                reader.r7([bad], 0.5)

    def test_full_denominators_and_first_content_subset(self):
        self.write_completion(0)
        self.write_completion(1, reason="length", first=2.0)
        driver.write_new(self.attempt / self.task(2)["path"] / "outer-result.json", {
            "task_id": self.task(2)["id"], "state": "child_timeout", "child_started": True,
            "exit_code": None, "child_outer_seconds": 61.0})
        driver.idle_record(self.attempt, self.task(3), "cancelled_before_start")
        self.write_completion(4, first=None)
        self.write_completion(5, status="client_error", exit_code=1)
        self.grades({0: "pass", 1: "fail", 2: "unscorable", 3: "unscorable", 4: "pass", 5: "unscorable"})
        before_finish = reader.summarize(self.attempt)["rounds"][0]
        self.assertEqual(before_finish["known_effective_passes"], 2)
        self.assertIsNone(before_finish["effective_passes_final"])
        driver.write_new(self.attempt / self.plan["rounds"][0]["path"] / "round-finish.json", {
            "round_id": "R01", "state": "finished", "duration_seconds": 120.0})
        report = reader.summarize(self.attempt)
        self.assertEqual(len(report["tasks"]), 24)
        row = report["rounds"][0]
        self.assertEqual(row["protocol_completed"], 3)
        self.assertEqual(row["graded_pass_or_fail"], 3)
        self.assertEqual(row["grade_counts"]["unscorable"], 3)
        self.assertEqual(row["effective_rate_of_planned_final"], 2 / 6)
        self.assertEqual(row["effective_requests_per_second_final"], 2 / 120)
        self.assertEqual(row["protocol_complete_first_content"]["n"], 2)
        self.assertEqual(row["first_content_missing_within_protocol_complete"][0]["id"], "R01/Q05")
        self.assertIsNone(report["rounds"][1]["duration_seconds"])
        path = self.attempt / self.task(3)["path"] / "outer-result.json"
        outer = driver.read_json(path)
        outer.update(state="outer_record_missing", child_started=None)
        path.write_text(json.dumps(outer), encoding="utf-8")
        unfinished = reader.summarize(self.attempt)["rounds"][0]
        self.assertEqual(unfinished["known_effective_passes"], 2)
        self.assertIsNone(unfinished["effective_passes_final"])
        self.assertIn("R01/Q04", unfinished["terminal_classification_unknown"])

    def test_unreviewed_keeps_quality_pending_and_invalid_grades_visible(self):
        self.write_completion(0)
        self.grades({0: "pass"})
        row = reader.summarize(self.attempt)["rounds"][0]
        self.assertEqual(row["known_effective_passes"], 1)
        self.assertIsNone(row["effective_requests_per_second_final"])
        grades = driver.read_json(self.attempt / "grades.json")
        grades["rows"][1]["task_id"] = grades["rows"][0]["task_id"]
        (self.attempt / "grades.json").write_text(json.dumps(grades), encoding="utf-8")
        report = reader.summarize(self.attempt)
        self.assertEqual(len(report["tasks"]), 24)
        self.assertTrue(report["grade_errors"])
        self.assertEqual(report["rounds"][0]["grade_counts"]["invalid"], 6)
        veto = {"review_state": "fail", "criteria": [True, True, True], "quality_pass": False,
                "reason": "三点均满足，但另称本例存在非零量化误差，构成实质矛盾。",
                "reviewer": "unit-fixture", "reviewed_utc": "2000-01-01T00:00:00+00:00"}
        self.assertEqual(reader.grade_state(veto), ("fail", None))

    def test_missing_done_and_changed_inner_identity_are_not_complete(self):
        self.write_completion(0)
        directory = self.attempt / self.task()["path"]
        self.assertTrue(reader.summarize(self.attempt)["tasks"][0]["protocol_complete"])
        inner = driver.read_json(directory / "client/result.json")
        inner["done"] = False
        (directory / "client/result.json").write_text(json.dumps(inner), encoding="utf-8")
        self.assertFalse(reader.summarize(self.attempt)["tasks"][0]["protocol_complete"])
        outer = driver.read_json(directory / "outer-result.json")
        outer["inner_result_identity"] = driver.identity(directory / "client/result.json")
        (directory / "outer-result.json").write_text(json.dumps(outer), encoding="utf-8")
        self.assertFalse(reader.summarize(self.attempt)["tasks"][0]["protocol_complete"])
        inner["done"] = True
        (directory / "client/result.json").write_text(json.dumps(inner), encoding="utf-8")
        outer["inner_result_identity"] = driver.identity(directory / "client/result.json")
        outer["task_id"] = "R01/Q06"
        (directory / "outer-result.json").write_text(json.dumps(outer), encoding="utf-8")
        self.assertFalse(reader.summarize(self.attempt)["tasks"][0]["protocol_complete"])
        outer["task_id"] = self.task()["id"]
        outer["child_started"] = False
        (directory / "outer-result.json").write_text(json.dumps(outer), encoding="utf-8")
        self.assertFalse(reader.summarize(self.attempt)["tasks"][0]["protocol_complete"])

if __name__ == "__main__":
    unittest.main()

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from practice_io import load_records_jsonl, parse_json
from practice_tools import summarize

FOLDER = Path(__file__).resolve().parent


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(FOLDER / "audit.py"), *map(str, arguments)],
            cwd=self.folder,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
            check=False,
        )

    def write_data(self, text):
        path = self.folder / "input.jsonl"
        path.write_text(text, encoding="utf-8")
        return path

    def test_default_works_from_another_directory(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        self.assertEqual(report["summary"], {
            "record_count": 4, "total_correct": 28, "total_questions": 40,
            "met_count": 2, "accuracy": 0.7,
        })

    def test_weighted_accuracy_is_not_mean_of_record_rates(self):
        report = summarize([
            {"id": "a", "learner": "甲", "question_count": 10, "correct": 8},
            {"id": "b", "learner": "甲", "question_count": 5, "correct": 1},
        ])
        self.assertAlmostEqual(report["accuracy"], 9 / 15)
        self.assertNotEqual(report["accuracy"], (0.8 + 0.2) / 2)

    def test_one_short_is_not_a_pass_even_if_accuracy_rounds_up(self):
        total = 10**17
        for target, needed in [(0.8, 8 * 10**16), (1, total), (0.5, total // 2)]:
            for delta, passed in [(-1, 0), (0, 1)]:
                with self.subTest(target=target, delta=delta):
                    row = dict(id="r", learner="甲", question_count=total, correct=needed + delta)
                    report = summarize([row], target)
                    self.assertEqual(report["accuracy"], target)
                    self.assertEqual(report["met_count"], passed)

    def test_decimal_target_as_shown_in_the_report(self):
        data = self.write_data(json.dumps(dict(
            id="r", learner="甲", question_count=10**17, correct=8 * 10**16 - 1
        )) + "\n")
        for text, passed in [("0.8", 0), ("8e-1", 0), ("0.7999999999999999", 1)]:
            with self.subTest(text=text):
                result = self.run_cli("--input", data, "--target-rate", text)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["target_rate"], float(text))
                self.assertEqual(report["summary"]["met_count"], passed)
        equality = summarize([dict(id="r", learner="甲", question_count=10, correct=8)])
        self.assertEqual(equality["met_count"], 1)

    def test_filter_empty_and_zero_target_override(self):
        selected = self.run_cli("--learner", "小林")
        self.assertEqual(selected.returncode, 0, selected.stderr)
        report = json.loads(selected.stdout)
        self.assertEqual(report["learner"], "小林")
        self.assertEqual(report["input_record_count"], 4)
        self.assertEqual(report["summary"]["accuracy"], 0.9)
        empty = self.run_cli("--learner", "没有这个姓名")
        self.assertEqual(empty.returncode, 0, empty.stderr)
        self.assertIsNone(json.loads(empty.stdout)["summary"]["accuracy"])
        zero = self.run_cli("--target-rate", "0")
        self.assertEqual(zero.returncode, 0, zero.stderr)
        self.assertEqual(json.loads(zero.stdout)["summary"]["met_count"], 4)

    def test_paths_and_config_precedence(self):
        data_dir = self.folder / "资料"
        data_dir.mkdir()
        (data_dir / "记录.jsonl").write_text(
            '{"id":"a","learner":"甲","question_count":10,"correct":9}\n',
            encoding="utf-8",
        )
        config_dir = self.folder / "设置"
        config_dir.mkdir()
        config = config_dir / "run.json"
        config.write_text('{"input":"../资料/记录.jsonl","target_rate":1}', encoding="utf-8")
        result = self.run_cli("--config", "设置/run.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["summary"]["met_count"], 0)
        overridden = self.run_cli("--config", config, "--target-rate", "0.5")
        self.assertEqual(overridden.returncode, 0, overridden.stderr)
        self.assertEqual(json.loads(overridden.stdout)["summary"]["met_count"], 1)
        # CLI 路径依据 cwd，不能错误地再次拼到配置目录里。
        direct = self.run_cli("--config", config, "--input", "资料/记录.jsonl")
        self.assertEqual(direct.returncode, 0, direct.stderr)

    def test_bad_data_is_checked_before_filter_and_writes_nothing(self):
        output = self.folder / "result.json"
        result = self.run_cli(
            "--input", FOLDER / "data/invalid-type.jsonl",
            "--learner", "小林", "--output", output,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("第 2 行", result.stderr)
        self.assertIn("correct", result.stderr)
        self.assertFalse(output.exists())

    def test_duplicate_id_reports_both_locations(self):
        result = self.run_cli("--input", FOLDER / "data/duplicate-id.jsonl")
        self.assertEqual(result.returncode, 1)
        self.assertIn("第 2 行", result.stderr)
        self.assertIn("第 1 行", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_json_extensions_and_duplicate_keys_are_rejected(self):
        for text in [
            '{"correct":1,"correct":2}', '{"x":NaN}', '{"x":Infinity}',
            '{"x":-Infinity}', '{"x":1e999}', '{"nested":{"x":1,"x":2}}',
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_json(text)

    def test_blank_empty_and_malformed_files_are_distinct(self):
        self.assertEqual(load_records_jsonl(self.write_data("")), [])
        for text in [" \n", "not json\n", "[]\n"]:
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "第 1 行"):
                load_records_jsonl(self.write_data(text))

    def test_output_utf8_and_no_overwrite(self):
        output = self.folder / "report.json"
        result = self.run_cli("--learner", "小林", "--output", "report.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        before = output.read_bytes()
        self.assertEqual(before.decode("utf-8"), result.stdout)
        again = self.run_cli("--output", output)
        self.assertEqual(again.returncode, 1)
        self.assertEqual(again.stdout, "")
        self.assertEqual(output.read_bytes(), before)

    def test_bad_arguments_config_and_missing_file_fail(self):
        invalid_number = self.run_cli("--target-rate", "hello")
        self.assertEqual(invalid_number.returncode, 2)
        abbreviation = self.run_cli("--target", "0.8")
        self.assertEqual(abbreviation.returncode, 2)
        for value in ["-1", "1.1", "nan", "inf"]:
            with self.subTest(value=value):
                invalid_range = self.run_cli("--target-rate", value)
                self.assertEqual(invalid_range.returncode, 1)
                self.assertEqual(invalid_range.stdout, "")
        config = self.folder / "bad.json"
        config.write_text('{"input":"input.jsonl","target_arte":0.5}', encoding="utf-8")
        result = self.run_cli("--config", config)
        self.assertEqual(result.returncode, 1)
        self.assertIn("未知配置字段", result.stderr)
        missing = self.run_cli("--input", "not-there.jsonl")
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(missing.stdout, "")


if __name__ == "__main__":
    unittest.main()

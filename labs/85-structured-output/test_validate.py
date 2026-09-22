"""Six bounded groups of checks for the authored offline experiment."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import validate


HERE = Path(__file__).resolve().parent


class StructuredChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshots, cls.task, cls.validator, cls.rows = validate.load_sources(HERE)
        cls.expected = json.loads((HERE / "expectations.json").read_text(encoding="utf-8"))["cases"]

    def inspect(self, raw, event="stop"):
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        return validate.inspect_answer(raw, event, self.validator, self.task)

    def case(self, number):
        row = self.rows[number - 1]
        return self.inspect(row["raw_text"], row["protocol_event"])

    def test_1_layer_routes_against_authored_expectations(self):
        self.assertEqual(len(self.rows), 29)
        self.assertEqual([r["case_id"] for r in self.rows],
                         [r["case_id"] for r in self.expected])
        for row, expected in zip(self.rows, self.expected):
            with self.subTest(case=row["case_id"]):
                result = self.inspect(row["raw_text"], row["protocol_event"])
                layers = result["layers"]
                failed = [name for name in validate.LAYERS if layers[name]["status"] == "failed"]
                self.assertEqual(failed[0] if failed else None, expected["first_failed_layer"])
                self.assertEqual(result["application_state"], expected["application_state"])
                self.assertIs(result["deliverable"], False)
                self.assertEqual(layers["human_review"]["status"], "not_checked")
                for name, state in expected["required_layer_states"].items():
                    self.assertEqual(layers[name]["status"], state)
                if failed:
                    later = validate.LAYERS[validate.LAYERS.index(failed[0]) + 1:]
                    self.assertTrue(all(layers[name]["status"] == "not_checked" for name in later))

    def test_2_original_names_and_error_coordinates(self):
        for number in (13, 14):
            location = self.case(number)["layers"]["duplicate_keys"]["errors"][0]["location"]
            self.assertEqual(location["instance_path"], [])
            self.assertEqual(location["member_name"], "updated_w")
            self.assertEqual((location["first_index"], location["repeated_index"]), (4, 5))
        nested = self.case(29)["layers"]["duplicate_keys"]["errors"][0]["location"]
        self.assertEqual(nested["instance_path"], ["batch"])
        self.assertEqual(nested["member_name"], "value")
        self.assertEqual(self.case(28)["layers"]["duplicate_keys"]["status"], "not_checked")
        text = '{"说明":"中文",}'
        location = self.inspect(text)["layers"]["json_syntax"]["errors"][0]["location"]
        # A decoder can point at the trailing comma or the following closing
        # delimiter. The wrapper must preserve that actual position and its
        # character/byte distinction, not invent a different token coordinate.
        self.assertIn(text[location["char_index"]], ",}")
        self.assertEqual(location["byte_index"], len(text[:location["char_index"]].encode("utf-8")))
        self.assertGreater(location["byte_index"], location["char_index"])
        self.assertEqual((location["line"], location["column"]), (1, location["char_index"] + 1))
        array = self.inspect('[["updated_w",4],["updated_w",5]]')
        self.assertEqual(array["layers"]["duplicate_keys"]["status"], "passed")
        self.assertEqual(array["layers"]["schema"]["status"], "failed")

    def test_3_types_range_and_human_boundary(self):
        for number in (5, 6):
            errors = self.case(number)["layers"]["schema"]["errors"]
            self.assertTrue(any(e["keyword"] == "type" for e in errors))
        self.assertEqual(self.case(26)["layers"]["schema"]["status"], "passed")
        self.assertEqual(self.case(26)["layers"]["business"]["status"], "failed")
        self.assertEqual(self.case(15)["layers"]["json_syntax"]["errors"][0]["code"], "non_json_constant")
        self.assertEqual(self.case(16)["layers"]["json_syntax"]["status"], "passed")
        self.assertEqual(self.case(16)["layers"]["finite_numbers"]["status"], "failed")
        for number in (1, 12, 25, 27):
            self.assertEqual(self.case(number)["application_state"], "needs_human_review")
            self.assertIs(self.case(number)["deliverable"], False)

    def test_4_events_never_inferred_from_content(self):
        raw = self.rows[0]["raw_text"]
        for event, state in [("stop", "needs_human_review"), ("length", "incomplete"),
                             ("refusal", "refused"), ("service_error", "service_error")]:
            result = self.inspect(raw, event)
            self.assertEqual(result["application_state"], state)
            if event in {"refusal", "service_error"}:
                self.assertTrue(all(result["layers"][name]["status"] == "not_checked"
                                    for name in validate.LAYERS[1:]))
            else:
                self.assertEqual(result["layers"]["business"]["status"], "passed")
        self.assertEqual(self.inspect("不能回答", "stop")["application_state"], "content_rejected")
        with self.assertRaises(validate.ContractError):
            self.inspect(raw, "guessed_refusal")
        with self.assertRaises(validate.ContractError):
            self.inspect(raw, [])

    def test_5_files_hashes_no_overwrite_and_failure_evidence(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            source = root / "source"
            source.mkdir()
            for filename, raw in self.snapshots.items():
                (source / filename).write_bytes(raw)
            self.assertFalse((source / "expectations.json").exists())
            out = root / "run"
            report = validate.run(source, out)
            self.assertEqual(report["case_count"], 29)
            for artifact in report["artifacts"]:
                raw = (out / artifact["file"]).read_bytes()
                self.assertEqual(len(raw), artifact["bytes"])
                self.assertEqual(validate.sha256(raw), artifact["sha256"])
            for row in self.rows:
                self.assertEqual((out / "raw" / (row["case_id"] + ".txt")).read_bytes(),
                                 row["raw_text"].encode("utf-8"))
            sentinel = (out / "report.json").read_bytes()
            with self.assertRaises(validate.ContractError):
                validate.run(source, out)
            self.assertEqual((out / "report.json").read_bytes(), sentinel)
            real_write, call_count = validate.write_new, 0

            def fail_on_third(path, raw):
                nonlocal call_count
                call_count += 1
                if call_count == 3:
                    raise OSError("authored injected write failure")
                real_write(path, raw)

            failed = root / "interrupted"
            with mock.patch.object(validate, "write_new", side_effect=fail_on_third):
                with self.assertRaises(OSError):
                    validate.run(source, failed)
            self.assertTrue((failed / "sources/schema.json").is_file())
            self.assertFalse((failed / "report.json").exists())

    def test_6_input_limits_and_configuration(self):
        exact = b'"' + b'a' * 4094 + b'"'
        self.assertEqual(len(exact), 4096)
        self.assertEqual(self.inspect(exact)["layers"]["input"]["status"], "passed")
        self.assertEqual(self.inspect(exact + b" ")["application_state"], "input_rejected")
        for raw in (b"\xff", b"\xef\xbb\xbf{}"):
            self.assertEqual(self.inspect(raw)["application_state"], "input_rejected")
        self.assertEqual(self.inspect(r'"\ud800"')["layers"]["unicode_strings"]["status"], "failed")
        deep = "[" * 66 + "0" + "]" * 66
        self.assertEqual(self.inspect(deep)["application_state"], "checker_error")
        self.assertEqual(self.inspect(deep)["layers"]["schema"]["status"], "not_checked")
        for argv in (["--out", "x", "--out", "y"], ["--ou", "x"]):
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    validate.main(argv)
                self.assertEqual(exc.exception.code, 2)
        with tempfile.TemporaryDirectory() as name:
            source = Path(name) / "source"
            source.mkdir()
            for filename, raw in self.snapshots.items():
                (source / filename).write_bytes(raw)
            with self.assertRaises(validate.ContractError):
                validate.validate_output(source, source)
            with self.assertRaises(validate.ContractError):
                validate.validate_output(source, source / "new-files")
            path = source / "fixtures.jsonl"
            path.write_bytes(self.snapshots["fixtures.jsonl"] + self.snapshots["fixtures.jsonl"].splitlines()[0] + b"\n")
            with self.assertRaises(validate.ContractError):
                validate.load_sources(source)
            path.write_bytes(self.snapshots["fixtures.jsonl"])
            invalid_event = dict(self.rows[0], protocol_event=[])
            path.write_bytes((json.dumps(invalid_event) + "\n").encode("utf-8"))
            with self.assertRaises(validate.ContractError):
                validate.load_sources(source)
            path.write_bytes(self.snapshots["fixtures.jsonl"])
            (source / "task.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(validate.ContractError):
                validate.load_sources(source)


if __name__ == "__main__":
    unittest.main(verbosity=2)

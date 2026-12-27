"""Finite contract tests, including failure specimens; never an accuracy score."""
import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import unittest

from answers import (Engine, ROOT, HERE, Rejected, binding, canonical, identity,
                     json_bytes, read_frozen, strict_response_json)
from replay import fixture_check, invalid_check, load_replay_inputs


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        cls.requests, cls.fixtures, cls.invalid = load_replay_inputs()
        cls.packets = {r["request_id"]: cls.engine.prepare(r) for r in cls.requests}
        cls.checks = {f["fixture_id"]: fixture_check(cls.engine, cls.packets, f) for f in cls.fixtures}

    def test_frozen_response_matrix(self):
        expected = json.loads(read_frozen("expectations.json"))
        self.assertEqual(set(self.checks), {e["fixture_id"] for e in expected})
        for e in expected:
            with self.subTest(fixture=e["fixture_id"]):
                self.assertEqual(self.checks[e["fixture_id"]]["status"], e["expected_mechanical_status"])
                self.assertFalse(self.checks[e["fixture_id"]]["deliverable"])

    def test_complete_budget_and_exclusions(self):
        p = self.packets
        self.assertEqual(p["R01"]["base_encoding"]["input_tokens"], 193)
        self.assertEqual(p["R01"]["encoding"]["input_tokens"], 360)
        self.assertEqual([r["record_id"] for r in p["R01"]["registry"]], ["T05", "T06", "T03"])
        self.assertEqual([r["id"] for r in p["R14"]["registry"]], ["E02"])
        self.assertEqual(p["R14"]["packing_trials"][0]["decision"], "exclude_over_budget")
        self.assertEqual(p["R19"]["status"], "base_input_over_budget")
        self.assertEqual(p["R20"]["status"], "empty_after_budget")
        self.assertEqual(p["R21"]["encoding"]["input_tokens"], 360)
        self.assertEqual([r["id"] for r in p["R22"]["registry"]], ["E01", "E02"])
        for packet in p.values():
            if packet["encoding"] is not None:
                self.assertLessEqual(packet["encoding"]["input_tokens"], packet["request"]["input_token_limit"])
                self.assertEqual(packet["encoding"]["attention_mask"], [1] * packet["encoding"]["input_tokens"])

    def test_quotation_ranges_and_original_bytes(self):
        self.assertEqual(self.checks["F20"]["citations"][0]["codepoints"], [6, 9])
        self.assertEqual(self.checks["F24"]["citations"][0]["codepoints"], [1, 3])
        self.assertEqual(self.checks["F26"]["status"], "citation_rejected")
        cross = self.checks["F51"]["citations"][0]
        self.assertEqual([p["kind"] for p in cross["parts"]], ["raw_file", "synthetic_separator", "raw_file"])
        self.assertIsNone(cross["parts"][1]["raw_coordinates"])
        for result in self.checks.values():
            for citation in result["citations"]:
                packet = self.packets[result["request_id"]]
                row = next(r for r in packet["registry"] if r["id"] == citation["evidence_id"])
                a, b = citation["codepoints"]
                u, v = citation["utf8_text_bytes"]
                self.assertEqual(row["text"][a:b], citation["quote"])
                self.assertEqual(row["text"].encode("utf-8")[u:v].decode("utf-8"), citation["quote"])
                self.assertEqual("".join(p["text"] for p in citation["parts"]), citation["quote"])
                for part in citation["parts"]:
                    if part["kind"] == "raw_file":
                        raw = (ROOT / part["file"]["path"]).read_bytes()
                        a, b = part["raw_bytes"]
                        self.assertEqual(raw[a:b].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n"),
                                         part["text"])
        # Actual selected originals use LF. This separate authored diagnostic exercises
        # CRLF, CR, multibyte characters and a combining mark with the same normalizer.
        raw = "甲\r\n乙\rCafe\u0301".encode("utf-8")
        norm = self.engine.normalize(raw, len(raw))
        self.assertEqual(norm["text"], "甲\n乙\nCafe\u0301")
        self.assertEqual(norm["boundaries"][:5], [0, 3, 5, 8, 9])
        self.assertEqual(norm["boundaries"][-1], len(raw))

    def test_scope_and_semantic_nonclaims(self):
        for fid in ("F02", "F03", "F19"):
            self.assertEqual(self.checks[fid]["status"], "needs_support_review")
            self.assertEqual(self.checks[fid]["semantic_support"], "not_reviewed")
        self.assertEqual(self.packets["R07"]["request"]["query"], "学习率")
        self.assertEqual(self.packets["R08"]["status"], "historical_source")
        self.assertEqual(self.packets["R05"]["status"], "no_visible_evidence")
        self.assertEqual(self.packets["R18"]["candidates"], [])
        self.assertEqual(self.packets["R06"]["status"], "retrieval_rejected")
        self.assertEqual(self.packets["R17"]["status"], "reserved_role_delimiter")
        core = (HERE / "answers.py").read_text(encoding="utf-8")
        self.assertNotIn("expectations.json", core)
        self.assertNotIn("author_observation", core)

    def test_invalid_matrix_preserves_state(self):
        for case in self.invalid:
            with self.subTest(case=case["id"]):
                result = invalid_check(self.engine, self.packets, self.requests, self.fixtures, case)
                self.assertTrue(result["matches_expected"], result)
                self.assertTrue(result["state_unchanged"], result)

    def test_envelope_and_hash_are_bound_to_issued_packet(self):
        original = self.packets["R01"]
        altered = copy.deepcopy(original)
        altered["registry"][0]["text"] += "new text"
        altered["packet_id"] = identity({k: v for k, v in altered.items() if k != "packet_id"})
        with self.assertRaises(Rejected) as ctx:
            self.engine.validate_packet(altered)
        self.assertEqual(ctx.exception.code, "packet_hash_mismatch")
        raw = self.fixtures[0]["raw_response"].encode("utf-8")
        checked = self.engine.check(original, raw, "stop", "R01", self.packets["R02"]["packet_id"])
        self.assertEqual(checked["status"], "response_binding_rejected")

    def test_occurrence_uses_exact_json_number(self):
        fixture = next(f for f in self.fixtures if f["fixture_id"] == "F20")
        packet = self.packets[fixture["request_id"]]
        field = '"occurrence":2'
        self.assertEqual(fixture["raw_response"].count(field), 1)

        def run(number):
            raw = fixture["raw_response"].replace(field, '"occurrence":' + number)
            return self.engine.check(packet, raw.encode("utf-8"), "stop",
                                     fixture["request_id"], packet["packet_id"])

        for n in ("0.99999999999999999", "1.99999999999999999",
                  "2.00000000000000001", "199999999999999999e-17",
                  "1e-900", "0.0", "65.0", "true", '"2"'):
            with self.subTest(number=n):
                result = run(n)
                self.assertEqual(result["status"], "schema_rejected")
                self.assertEqual(result["citations"], [])
                json_bytes(result)
        for n, span in (("1.0", [0, 3]), ("2.0", [6, 9]), ("20e-1", [6, 9]),
                        ("2.00000000000000000000000000000000000", [6, 9])):
            with self.subTest(number=n):
                result = run(n)
                self.assertEqual(result["status"], "needs_support_review")
                self.assertEqual(result["citations"][0]["codepoints"], span)
                json_bytes(result)
        self.assertEqual(run("3.0")["status"], "citation_rejected")
        self.assertEqual(run("2e9999")["status"], "finite_numbers_rejected")

    def test_parser_limits_integral_number_and_rendering(self):
        self.assertEqual(strict_response_json('{"n":1.0}', 64), {"n": 1.0})
        raw = self.fixtures[0]["raw_response"].replace('"occurrence":1', '"occurrence":1.0').encode("utf-8")
        packet = self.packets["R01"]
        result = self.engine.check(packet, raw, "stop", "R01", packet["packet_id"])
        self.assertEqual(result["status"], "needs_support_review")
        self.assertEqual(type(result["citations"][0]["occurrence"]), int)
        for checked in self.checks.values():
            if checked["status"] != "needs_support_review":
                continue
            for span in checked["claim_spans"]:
                a, b = span["codepoints"]
                u, v = span["utf8_text_bytes"]
                text = checked["parsed"]["claims"][span["claim_index"]]["text"]
                self.assertEqual(checked["rendered_plaintext"][a:b], text)
                self.assertEqual(checked["rendered_plaintext"].encode("utf-8")[u:v].decode("utf-8"), text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error("report exists; choose a new path")
    started = datetime.now(timezone.utc).isoformat()
    start = time.perf_counter()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ContractTests))
    if args.report:
        record = {
            "started_utc": started, "elapsed_seconds": time.perf_counter() - start,
            "tests_run": result.testsRun, "successful": result.wasSuccessful(),
            "errors": [{"test": str(t), "traceback": s} for t, s in result.errors],
            "failures": [{"test": str(t), "traceback": s} for t, s in result.failures],
            "files": [binding(HERE / n) for n in ("answers.py", "replay.py", "test_answers.py")],
            "scope": "eight bounded contract groups; actual tokenizer, authored responses, no model generation",
        }
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with args.report.open("xb") as stream:
            stream.write(json_bytes(record))
    raise SystemExit(0 if result.wasSuccessful() else 1)

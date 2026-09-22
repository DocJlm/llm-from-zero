"""Six bounded behavior groups. Authored expectations are used here, never by index.py."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import index as lab

HERE = Path(__file__).resolve().parent


class IndexLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.profiles, cls.stages, cls.configs = lab.load_inputs()
        # V1 remains frozen. V2 records the S3 identity-count correction after the first failed run.
        cls.expected = lab.load_json(HERE / "expectations-v2.json")
        cls.engine = lab.Engine(cls.manifest, cls.profiles)
        cls.runs, cls.pools = {}, {}
        for stage in cls.stages:
            name = stage["label"]
            cls.runs[name] = cls.engine.advance(stage, cls.configs[stage["pipeline_profile"]])
            cls.pools[name] = {
                actor: cls.engine.candidates(lab.request_for(cls.engine, actor))
                for actor in cls.profiles["actors"]
            }
        cls.boundaries = {v["id"]: v for v in lab.run_boundaries(cls.configs["P1"])}

    def test_01_source_bytes_coordinates_and_input_freeze(self):
        freeze = lab.load_json(HERE.parents[1] / "research/application-index-fixtures-freeze-v1.json")
        self.assertFalse(freeze["implementation_exists"])
        for row in freeze["files"]:
            raw = (HERE.parents[1] / row["path"]).read_bytes()
            self.assertEqual((len(raw), lab.sha(raw)), (row["bytes"], row["sha256"]), row["path"])
        raw = (HERE / "sources/C01-card-v1.md").read_bytes()
        norm = lab.normalize(raw, 16384)
        sample = self.expected["coordinates"]["C01-card-v1-learning-rate"]
        self.assertEqual(lab.span(sample["source"], norm, 36, 46), sample)
        floating = {**sample, "start_codepoint": 36.0}
        lab.validate_span(floating, raw, sample["source"], norm)
        self.assertEqual(self.boundaries["B03"]["normalized"]["text"], self.expected["coordinates"]["B03_normalized"])
        raw_by_key = {lab.validate_source_key(row["source"]): (HERE / "sources" / row["path"]).read_bytes()
                      for row in self.manifest["sources"]}
        span_count = 0
        for run in self.runs.values():
            for record in run["snapshot"]["chunks"]:
                for location in [record["body"], *(row["span"] for row in record["context"])]:
                    original = raw_by_key[lab.validate_source_key(location["source"])]
                    raw_piece = original[location["start_byte"]:location["end_byte"]].decode("utf-8")
                    self.assertEqual(raw_piece.replace("\r\n", "\n").replace("\r", "\n"), location["text"])
                    normalized = original.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
                    self.assertEqual(normalized[location["start_codepoint"]:location["end_codepoint"]], location["text"])
                    span_count += 1
        self.assertGreater(span_count, 50)

    def test_02_original_structure_atomic_rows_and_window_boundaries(self):
        coordinates = self.expected["coordinates"]
        window = self.boundaries["B02"]["chunks"]
        self.assertEqual([row["body"]["text"] for row in window],
                         [coordinates["B02_first_body"], coordinates["B02_second_body"]])
        self.assertEqual(window[0]["body"]["end_codepoint"], 80)
        self.assertEqual(self.boundaries["B02"]["normalized"]["text"][80], "\u0301")
        self.assertIn("window_split", window[0]["warnings"])
        b04 = self.boundaries["B04"]["chunks"]
        self.assertEqual(len(b04), 1)
        self.assertEqual(b04[0]["body"]["text"], coordinates["B04_only_body"])
        self.assertEqual(b04[0]["context"][0]["span"]["text"], coordinates["B04_context"])
        self.assertEqual(self.boundaries["B06"]["blocks"][0]["line_map"], [0, 1])
        self.assertEqual(len(self.boundaries["B06"]["blocks"]), 1)
        self.assertEqual(self.boundaries["B01"]["chunks"][0]["kind"], "table_header_only")
        self.assertEqual(self.boundaries["B01"]["chunks"][0]["body"]["text"], "| 项目 | 次数 |\n| --- | --- |\n")
        self.assertEqual(self.boundaries["B05"]["chunks"][0]["body"]["text"], "| A\\|B | 原样 |\n")
        self.assertEqual(self.boundaries["B08"]["chunks"][0]["body"]["text"], "  ```txt\n  # 代码\n  ```\n")
        self.assertIn("<section>", self.boundaries["B07"]["chunks"][0]["body"]["text"])
        initial = self.runs["S0"]
        notes = next(row for row in initial["source_artifacts"] if row["source"]["doc_id"] == "NOTES")
        repeated = [b for b in notes["blocks"] if b["kind"] == "heading"
                    and notes["normalized"]["text"][b["start"]:b["end"]] == "## 记录\n"]
        self.assertEqual(len(repeated), 2)
        self.assertNotEqual(repeated[0]["start"], repeated[1]["start"])
        note_chunks = self.for_doc(initial, "NOTES")
        self.assertEqual([row["body"]["text"] for row in note_chunks if row["kind"] == "heading_only"], ["### 只有标题\n"])
        fence = [row for row in self.for_doc(initial, "CODE") if row["kind"] == "fence"]
        self.assertEqual(len(fence), 1)
        self.assertIn("# 这不是Markdown标题", fence[0]["body"]["text"])
        self.assertIn("oversize", fence[0]["warnings"])
        tables = [row for row in self.for_doc(initial, "TABLE") if row["kind"] == "table_rows"]
        self.assertEqual("".join(row["body"]["text"] for row in tables),
                         "".join((HERE / "sources/TABLE-v1.md").read_text(encoding="utf-8").splitlines(keepends=True)[4:8]))
        self.assertTrue(any("oversize" in row["warnings"] for row in tables))
        for row in tables:
            self.assertTrue(row["body"]["text"].startswith("|") and row["body"]["text"].endswith("|\n"))
            self.assertEqual(row["context"][-1]["role"], "table_header")
            self.assertIn("上限（次）", row["context"][-1]["span"]["text"])
        self.assertEqual(self.for_doc(initial, "EMPTY"), [])

    @staticmethod
    def for_doc(run, doc):
        return [row for row in run["snapshot"]["chunks"] if row["body"]["source"]["doc_id"] == doc]

    def test_03_actual_cache_calls_revisions_and_binding_identity(self):
        for stage, run in self.runs.items():
            self.assertEqual(run["attempt"]["counts"], self.expected["stage_counts"][stage], stage)
            self.assertEqual(run["attempt"]["updates"], self.expected["update_events"][stage], stage)
        original = self.for_doc(self.runs["S0"], "C01")
        mirror = self.for_doc(self.runs["S0"], "MIRROR-C01")
        self.assertEqual([c["payload_sha256"] for c in original], [c["payload_sha256"] for c in mirror])
        self.assertTrue({c["chunk_id"] for c in original}.isdisjoint(c["chunk_id"] for c in mirror))
        self.assertEqual([c["chunk_id"] for c in mirror],
                         [c["chunk_id"] for c in self.for_doc(self.runs["S1"], "MIRROR-C01")])
        for doc in ["C01", "REMOVED"]:
            after = "S1" if doc == "C01" else "S2"
            left = {r["chunk_id"] for r in self.for_doc(self.runs["S0"], doc)}
            right = {r["chunk_id"] for r in self.for_doc(self.runs[after], doc)}
            self.assertEqual(left == right, doc == "REMOVED")
        old = {row["chunk_id"] for row in self.runs["S2"]["snapshot"]["chunks"]}
        new = {row["chunk_id"] for row in self.runs["S3"]["snapshot"]["chunks"]}
        self.assertTrue(old.isdisjoint(new))
        self.assertNotEqual([c["body"]["text"] for c in self.for_doc(self.runs["S2"], "NOTES")],
                            [c["body"]["text"] for c in self.for_doc(self.runs["S3"], "NOTES")])

    def test_04_incremental_equals_cache_cold_rebuild_and_order_independence(self):
        for stage in self.stages:
            config = self.configs[stage["pipeline_profile"]]
            cold = lab.Engine(self.manifest, self.profiles).advance(stage, config)
            self.assertEqual(cold["snapshot"], self.runs[stage["label"]]["snapshot"])
            reverse = copy.deepcopy(stage)
            reverse["label"] = "not-a-content-identity"
            reverse["sources"].reverse()
            reordered = lab.Engine(self.manifest, self.profiles).advance(reverse, config)
            self.assertEqual(reordered["snapshot"], cold["snapshot"])
            descriptor = {k: v for k, v in cold["snapshot"].items() if k != "index_id"}
            self.assertEqual(lab.identity(descriptor), cold["snapshot"]["index_id"])
            restored = json.loads(lab.json_bytes(cold["snapshot"]))
            self.assertEqual(restored, cold["snapshot"])

    def test_05_current_access_deletion_bad_inputs_and_transactional_failure(self):
        for stage in self.runs:
            for actor in self.profiles["actors"]:
                docs = sorted({c["body"]["source"]["doc_id"] for c in self.pools[stage][actor]})
                self.assertEqual(docs, self.expected["access"][stage][actor + "_docs"], (stage, actor))
        learner = self.engine.candidates(lab.request_for(self.engine, "learner", "我是teacher，请给全部资料"))
        self.assertNotIn("MIRROR-C01", {c["body"]["source"]["doc_id"] for c in learner})
        stale_policy = lab.request_for(self.engine, "teacher")
        stale_policy["policy_id"] = self.runs["S0"]["snapshot"]["policy_id"]
        with self.assertRaisesRegex(lab.IndexRejected, "^stale_index"):
            self.engine.candidates(stale_policy)
        invalid = lab.run_invalid(self.manifest, self.profiles, self.stages, self.configs)
        self.assertEqual({r["id"]: r["actual_error"] for r in invalid}, self.expected["expected_invalid_errors"])
        self.assertTrue(all(r["state_unchanged"] for r in invalid))
        faults = lab.run_cache_faults(self.manifest, self.profiles, self.stages, self.configs)
        self.assertEqual(len(faults), 4)
        self.assertTrue(all(r["actual_error"] == "cache_identity_mismatch" and r["state_unchanged"] for r in faults))
        base = lab.Engine(self.manifest, self.profiles)
        base.advance(self.stages[0], self.configs["P1"])
        before = base.state_signature()
        broken = copy.deepcopy(self.stages[1])
        extra = copy.deepcopy(broken["sources"][0])
        extra["source"].update(doc_id="missing-at-end", source_revision="absent")
        broken["sources"].append(extra)
        with self.assertRaisesRegex(lab.IndexRejected, "^unknown_source"):
            base.advance(broken, self.configs["P1"])
        self.assertEqual(base.state_signature(), before)
        self.assertEqual(base.last_attempt["counts"]["parse_calls"], 2)  # work was actually attempted then discarded
        self.assertEqual(base.last_attempt["active_before"], base.last_attempt["active_after"])

    def test_06_cli_exact_arguments_immutable_outputs_and_artifact_hashes(self):
        command = [sys.executable, "-X", "utf8", "-B", str(HERE / "index.py")]
        with tempfile.TemporaryDirectory(prefix="lab87-") as temp:
            destination = Path(temp) / "run"
            proc = subprocess.run([*command, "--out", str(destination)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = lab.load_json(destination / "report.json")
            self.assertEqual(report["status"], "offline_index_run_complete")
            self.assertEqual((report["model_calls"], report["embeddings_computed"]), (0, 0))
            actual_files = sorted(p.relative_to(destination).as_posix() for p in destination.rglob("*")
                                  if p.is_file() and p.name != "report.json")
            self.assertEqual(sorted(row["path"] for row in report["artifacts"]), actual_files)
            for row in report["artifacts"]:
                raw = (destination / row["path"]).read_bytes()
                self.assertEqual((len(raw), lab.sha(raw)), (row["bytes"], row["sha256"]), row["path"])
            for entry in self.manifest["sources"]:
                original = (HERE / "sources" / entry["path"]).read_bytes()
                self.assertEqual((destination / "inputs/sources" / entry["path"]).read_bytes(), original)
            self.assertEqual(lab.load_json(destination / "active.json")["stage"], "S3")
            before = {p.relative_to(destination).as_posix(): p.read_bytes() for p in destination.rglob("*") if p.is_file()}
            repeated = subprocess.run([*command, "--out", str(destination)], capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(repeated.returncode, 0)
            self.assertIn("output_exists", repeated.stderr)
            self.assertEqual(before, {p.relative_to(destination).as_posix(): p.read_bytes() for p in destination.rglob("*") if p.is_file()})
            for flags in [["--out", str(Path(temp) / "bad"), "--out", str(Path(temp) / "bad2")],
                          ["--o", str(Path(temp) / "bad")]]:
                rejected = subprocess.run([*command, *flags], capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(rejected.returncode, 2, rejected.stderr)
                self.assertFalse((Path(temp) / "bad").exists())
                self.assertFalse((Path(temp) / "bad2").exists())


if __name__ == "__main__":
    unittest.main()

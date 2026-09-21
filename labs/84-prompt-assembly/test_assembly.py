"""Offline contract checks: temporary authored files, no network or subprocess."""

from contextlib import redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import assemble


# Independent literal from the course's complete V0 message, not from build_messages.
V0_USER = (
    "任务：PROMPT-C01\n\n## 当前材料\n"
    "记录卡 C01（card-v1）：\n"
    "这份小练习采用L(w)=(w−3)²，初值w=5，学习率0.25。没有记录批大小或数据来源。"
    "\n\n## 当前问题\n"
    "依据当前卡片，按一次普通梯度下降，写出当前位置梯度、更新算式与更新后的w。\n"
    "再说明能否从卡片确定batch大小；若不能，指出还应补哪类记录。\n"
    "只用当前卡片判断该次练习的实际设置；可以使用求导和基本算术。"
)


class AssemblyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lab84-contract-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        lab = Path(__file__).resolve().parent
        self.original = {name: (lab / name).read_bytes() for name in assemble.SOURCE_NAMES}
        for name, raw in self.original.items():
            (self.source / name).write_bytes(raw)

    def test_three_variants_and_source_preservation(self):
        out = self.root / "assembled"
        returned = assemble.assemble_run(self.source, out)
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(returned, report)
        self.assertEqual(report["model_execution"], "not_performed")
        self.assertEqual(report["tokenizer_execution"], "not_performed")
        self.assertEqual(report["split"], "public_dev")
        self.assertEqual(report["data_origin"], "authored")
        inputs = json.loads(self.original["input.json"])
        template = json.loads(self.original["template.json"])
        examples = {item["id"]: item["text"] for item in inputs["examples"]}
        expected_plans = {"V0": [], "V1": ["D1"], "V2": ["D1", "D2"]}
        self.assertEqual([v["variant_id"] for v in report["variants"]], list(expected_plans))
        current_suffix = V0_USER[V0_USER.index("\n\n## 当前材料\n"):]
        for record in report["variants"]:
            variant_id = record["variant_id"]
            selected = expected_plans[variant_id]
            raw = (out / record["messages_file"]).read_bytes()
            messages = json.loads(raw)
            self.assertEqual(len(messages), 2)
            self.assertEqual([m["role"] for m in messages], ["system", "user"])
            self.assertTrue(all(set(m) == {"role", "content"} for m in messages))
            self.assertEqual(messages[0]["content"], template["system"])
            user = messages[1]["content"]
            self.assertTrue(user.startswith("任务：PROMPT-C01\n\n"))
            self.assertTrue(user.endswith(current_suffix))
            self.assertFalse(user.endswith("\n"))
            if variant_id == "V0":
                self.assertEqual(user, V0_USER)
                self.assertNotIn("## 演示", user)
            else:
                self.assertEqual(user.count("## 演示\n"), 1)
            for item_id in ("D1", "D2"):
                self.assertEqual(user.count(examples[item_id]), int(item_id in selected))
            if variant_id == "V2":
                self.assertLess(user.index(examples["D1"]), user.index(examples["D2"]))
            self.assertEqual(record["example_ids"], selected)
            self.assertEqual(record["example_count"], len(selected))
            self.assertEqual(record["messages_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(record["messages_json_bytes"], len(raw))
            for measurement, message in zip(record["content_measurements"], messages):
                self.assertEqual(measurement["unicode_codepoints"], len(message["content"]))
                self.assertEqual(measurement["utf8_bytes"], len(message["content"].encode("utf-8")))
        for name, raw in self.original.items():
            self.assertEqual((self.source / name).read_bytes(), raw)
            record = next(r for r in report["source_files"] if r["repository_path"].endswith("/" + name))
            self.assertEqual((out / record["snapshot_file"]).read_bytes(), raw)
            self.assertEqual(record["sha256"], hashlib.sha256(raw).hexdigest())

    def test_reference_change_does_not_change_messages(self):
        baseline = self.root / "baseline"
        changed = self.root / "changed-reference"
        first = assemble.assemble_run(self.source, baseline)
        reference = json.loads(self.original["reference.json"])
        for point in reference["checkpoints"]:
            point["text"] = "REFERENCE_SENTINEL_" + point["id"]
        (self.source / "reference.json").write_bytes(assemble.json_bytes(reference))
        second = assemble.assemble_run(self.source, changed)
        for variant_id in ("V0", "V1", "V2"):
            name = variant_id + ".messages.json"
            self.assertEqual((baseline / name).read_bytes(), (changed / name).read_bytes())
            self.assertNotIn(b"REFERENCE_SENTINEL_", (changed / name).read_bytes())
        first_ref = next(r for r in first["source_files"] if r["snapshot_file"].startswith("reference/"))
        second_ref = next(r for r in second["source_files"] if r["snapshot_file"].startswith("reference/"))
        self.assertNotEqual(first_ref["sha256"], second_ref["sha256"])
        self.assertEqual(
            (changed / "reference/reference.json").read_bytes(),
            (self.source / "reference.json").read_bytes(),
        )

    def test_existing_output_is_not_overwritten(self):
        out = self.root / "existing"
        assemble.assemble_run(self.source, out)
        before = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}
        with self.assertRaises(assemble.ContractError):
            assemble.assemble_run(self.source, out)
        after = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_answer_field_and_duplicate_key_are_rejected(self):
        bad = json.loads(self.original["input.json"])
        bad["task"]["answer"] = "SHOULD_NOT_ENTER_MESSAGES"
        (self.source / "input.json").write_bytes(assemble.json_bytes(bad))
        out = self.root / "bad-answer"
        with self.assertRaises(assemble.ContractError):
            assemble.assemble_run(self.source, out)
        self.assertFalse(out.exists())
        (self.source / "input.json").write_bytes(self.original["input.json"])
        template = self.original["template.json"].decode("utf-8")
        duplicate = template.replace('{', '{"system":"DUPLICATE",', 1)
        (self.source / "template.json").write_bytes(duplicate.encode("utf-8"))
        out = self.root / "bad-duplicate"
        with self.assertRaises(assemble.ContractError):
            assemble.assemble_run(self.source, out)
        self.assertFalse(out.exists())

    def test_unknown_cli_option_is_rejected(self):
        out = self.root / "bad-option"
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                assemble.main(["--out", str(out), "--model", "no-model"])
        self.assertEqual(raised.exception.code, 2)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()

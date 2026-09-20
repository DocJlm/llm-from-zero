"""Receive the bounded HELM reading; no paper code, benchmark or model execution."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/evaluation-task-helm-acceptance.json"
assert not OUT.exists()


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": sha256(raw).hexdigest()}


name = "research/manifests/evaluation-task-helm.json"
manifest_identity = identity(name)
assert manifest_identity["sha256"] == "74afce664ac043fe1893f0b0252b3b56e01c3a5b8865b58cf8b76b6cfc04af68"
manifest = json.loads((ROOT / name).read_text(encoding="utf-8"))
rows = manifest["files"] + manifest["deliverables"]
for row in rows:
    actual = identity(row["path"])
    assert actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"], row["path"]
assert len(rows) == 202
ledger = json.loads((ROOT / "research/reading/evaluation-task-helm-ledger.json").read_text(encoding="utf-8"))
assert len(ledger["entries"]) == 35 and sum(bool(row["visual"]) for row in ledger["entries"]) == 32
report = {
    "recorded_utc": datetime.now(timezone.utc).isoformat(),
    "manifest": manifest_identity, "all_manifest_file_identities_verified": True,
    "records_verified": len(rows), "research_artifacts": manifest["deliverables"],
    "source_scope": {"pdf_pages": 162, "text_pages_read_by_named_reader": 35,
                     "contents_only_pages": [11, 12, 13], "images_viewed_by_named_reader": 32,
                     "full_paper_read": False},
    "root_reading": "Read the complete final Chinese note. Read manifest scope metadata and all 35 ledger page scopes/observations, with unread ranges. Verified all 202 file identities without treating extraction, hashes or receipt as root reading the original paper or viewing its page images.",
    "adoption": ["Separate task/scenario, model adaptation, and metrics; keep visible inputs apart from scoring references.",
                 "Coverage of separate dimensions does not prove coverage of every combination; report missing or inapplicable cells.",
                 "Record prompt, decoding, truncation, repetitions and exact outputs. Historical 5-shot/3-run conditions are not universal current defaults.",
                 "Report task-specific numerators, denominators and declared weights; task package details remain our own design."],
    "not_adopted": "No current HELM implementation behavior, model ranking, full-paper reading, software metric edge handling or new empirical results inferred.",
    "activity": "File/JSON/hash receipt only; no model, statistics, benchmark, installation or test."
}
OUT.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
path = ROOT / "research/evaluation-progress.md"
path.write_bytes(path.read_bytes() + "\n## HELM有限来源接收\n\n7726f6a已备份HELM阶段记录。最终采用的方法范围现已封版：指定代理实际读35页文字（含3页目录）并看32页图；162页全文未读，未采用章节和边界段分别列明。root全文接收最终中文笔记、逐页范围/观察与未读边界，核manifest的202项文件身份，没有把全文提取算通读。资料已足够支撑1401的任务、适配、指标、覆盖与透明报告；不再为本章扩查所有榜单或当前HELM源码。\n\nroot另写六道完整练习详解，已push fcfc247；逐题与任务等权的反转是给定条件的纸面推导，没有新模型结果。前四节候选和Lab82任务包继续写入，仍未构成1401整章或网站验收。\n".encode("utf-8"))
print(json.dumps({"records_verified": len(rows), "research_artifacts": manifest["deliverables"], "full_paper_read": False}, ensure_ascii=False))

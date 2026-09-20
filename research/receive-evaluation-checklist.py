"""Receive the completed CheckList reading record; no paper code or model execution."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/evaluation-task-checklist-acceptance.json"
assert not OUT.exists()


def identity(name):
    data = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(data), "sha256": sha256(data).hexdigest()}


manifest_path = "research/manifests/evaluation-task-checklist.json"
manifest = json.loads((ROOT / manifest_path).read_text(encoding="utf-8"))
verified = []
for row in manifest["cache_files"] + manifest["research_artifacts"]:
    actual = identity(row["path"])
    assert actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"], row["path"]
    verified.append(actual)
assert len(verified) == 27
record = {
    "recorded_utc": datetime.now(timezone.utc).isoformat(),
    "manifest": identity(manifest_path), "verified": verified,
    "root_reading": "Read the complete Chinese note in two bounded outputs, then the full manifest and page ledger. Did not reread all 11 original paper pages or view their images; the named reader's actual whole-PDF and visual scope is retained in its ledger.",
    "adoption": ["Capabilities versus test types; task blueprint is our outer organization, not the paper's original axes.", "MFT gold-label requirements, INV label-preserving assumptions, DIR direction/target conditions.", "Coverage limits and historical experiment conditions; the questionable exceptional/Yes label is excluded from our gold answers."],
    "not_inferred": ["No present-day model quality results", "No reproduction of paper code", "No invented appendix, per-test sample count or definition of Table 4 uncertainty"],
    "activity": "File hashes, JSON receipt and progress update only."
}
OUT.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
progress = ROOT / "research/evaluation-progress.md"
progress.write_bytes(progress.read_bytes() + "\n## CheckList来源接收\n\nCheckList官方ACL版11页正文、脚注、图表和参考条目已由指定代理逐页实读并看完页图，该会议版没有附录。root全文接收中文笔记和逐页台账，核27项缓存/研究产物身份，没有冒称root重读全部原页。可采用能力×测试类型、三类测试的前提和覆盖限制；原表的疑似标签笔误不作金标，历史18人用户研究不外推为本书教学成效。HELM仍在按限定方法范围阅读，尚待最终接收。\n\n1401前四节候选与12项公开演示任务包已分别开始编写；任务包是文档、题目和明确标记的人工判分例，不增加真实模型请求、训练或新runner。未完成项会以草稿状态继续私有备份。\n".encode("utf-8"))
print(json.dumps({"records_verified": len(verified), "manifest": record["manifest"], "whole_book_complete": False}, ensure_ascii=False))

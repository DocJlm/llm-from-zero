"""One-time formal integration after Lab81's recorded offline check."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def identity(name):
    data = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


candidate = "research/reading/inference-benchmark-course-candidate.md"
formal = "docs/zh-cn/course/13-inference-deployment/benchmark.md"
service = "docs/zh-cn/course/13-inference-deployment/model-service.md"
report_path = ROOT / "research/inference-benchmark-integration.json"
assert not report_path.exists()
assert identity(candidate)["sha256"] == "380ec5c6ca4a156aaee80204daab02a600da85a301ed6388639844f283388d25"
test = json.loads((ROOT / "research/inference-benchmark-lab-test.json").read_text(encoding="utf-8"))
assert test["passed"] and "Ran 8 tests" in test["stderr"]
raw = (ROOT / candidate).read_bytes()
marker = "<!-- 作者状态：".encode("utf-8")
assert raw.count(marker) == 1
article, comment = raw.split(marker)
assert comment.rstrip().endswith(b"-->")
article = article.rstrip() + b"\n"
if (ROOT / formal).exists():
    assert (ROOT / formal).read_bytes() == article
before = identity(service)
raw = (ROOT / service).read_bytes()
newline = b"\r\n" if b"\r\n" in raw else b"\n"
marker = b"related:" + newline
assert raw.count(marker) == 1
raw = raw.replace(marker, marker + b"  - course-inference-benchmark" + newline, 1)
(ROOT / formal).write_bytes(article)
(ROOT / service).write_bytes(raw)
report = {
    "recorded_utc": datetime.now(timezone.utc).isoformat(),
    "candidate": identity(candidate), "formal": identity(formal),
    "formal_only_changes": ["Removed hidden author handoff comment; teaching text, commands, formulas and answers otherwise byte-preserved."],
    "backlinks": [{"before": before, "after": identity(service), "scope": "Only related metadata; prior 1310 body and Lab80 unchanged."}],
    "root_reading": "Root read all 12 sections and six answers across the candidate revisions, then the complete final diff. Read final author and independent code-review notes and checked source identities. Does not claim rereading every upstream source.",
    "lab_test": identity("research/inference-benchmark-lab-test.json"),
    "lab_review": identity("research/reading/inference-benchmark-lab-independent-review.md"),
    "author_note": identity("research/reading/inference-benchmark-lab-author-note.md"),
    "status": "Formal text integrated; static build and browser acceptance pending.",
    "integration_note": "Initial attempt copied the article then stopped before the backlink because its newline guard assumed CRLF. Resumed only after confirming existing formal bytes exactly match the candidate-derived text; preserved the previous article's actual LF newline convention. No lab rerun.",
    "scope": "1311 and Lab81 only; whole first edition incomplete, repository private, no model performance measurements.",
}
report_path.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
progress = ROOT / "research/inference-benchmark-progress.md"
addition = "\n## 实现与候选收口\n\nd51dc18已备份完整候选和实验草稿。Lab81最终五文件与作者交接经过独立静态审查；三项问题已闭合：完整满足必需点仍可因额外错误判失败、外层身份/启动状态矛盾不得算完成、坏文件与缺文件分开。root接收最终全文审查和候选差异，并唯一执行八项离线测试，全部通过（unittest报告0.434秒）。人工文件和替身调用用于检查计数、评分、分位数与保存，不是真实服务运行；Labs1–81至此保持冻结。\n\n1311正式正文已接入benchmark.md，并给1310增加related链接。正文不包含作者维护注释，其余教学内容保持候选字节。正式静态、构建和网页验收仍待执行，整书未完成。\n"
progress.write_bytes(progress.read_bytes() + addition.encode("utf-8"))
print(json.dumps(report, ensure_ascii=False, indent=2))

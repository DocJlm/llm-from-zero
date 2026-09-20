"""Integrate the complete reviewed 1401 text; no lab or model execution."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def identity(name):
    data = (root / name).read_bytes()
    return {"path": name, "bytes": len(data), "sha256": sha256(data).hexdigest()}


candidate = "research/reading/evaluation-task-course-candidate.md"
formal = "docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md"
previous = "docs/zh-cn/course/13-inference-deployment/benchmark.md"
review = "research/reading/evaluation-task-course-independent-review.md"
receipt = root / "research/evaluation-task-integration.json"
assert not receipt.exists() and not (root / formal).exists()
assert (root / review).exists()
assert identity(candidate)["sha256"] == "b31d6a354bb452e6dda1ebd9c8c05b643938acd478cc6300e55048f67bcdb7bc"
raw = (root / candidate).read_bytes()
marker = "<!-- 制作与阅读边界：".encode("utf-8")
assert raw.count(marker) == 1
body, comment = raw.split(marker)
assert comment.rstrip().endswith(b"-->")
body = body.rstrip() + b"\n"
old = (root / previous).read_bytes()
before = identity(previous)
assert before["sha256"] == "a11b78e98079294efa665966e28f39c3024df213cb813381c8c685681954b487"
old_sentence = "要点是导数为2x、当前位置梯度为4；更新到1.6；最低点为0，因此还没到。把梯度4当作下一位置、改成沿正梯度走，或声称已经到最低点，都不能通过。".encode("utf-8")
new_sentence = "要点是导数为2x、当前位置梯度为4；写出2−0.1×4=1.6或等价的文字更新过程；最低点为0，因此还没到。只报终值1.6，还没有满足题目明确要求的计算过程。把梯度4当作下一位置、改成沿正梯度走，或声称已经到最低点，都不能通过。".encode("utf-8")
assert old.count(old_sentence) == 1
updated = old.replace(old_sentence, new_sentence, 1)
newline = b"\r\n" if b"\r\n" in old else b"\n"
assert updated.count(b"related:" + newline) == 1
updated = updated.replace(b"related:" + newline, b"related:" + newline + b"  - course-designing-task-evaluation" + newline, 1)
(root / formal).parent.mkdir(parents=True, exist_ok=True)
(root / formal).write_bytes(body)
(root / previous).write_bytes(updated)
report = {
    "recorded_utc": datetime.now(timezone.utc).isoformat(),
    "candidate": identity(candidate), "formal": identity(formal),
    "formal_only_changes": ["Removed trailing hidden production/reading handoff; teaching content preserved."],
    "previous_chapter": {"before": before, "after": identity(previous), "scope": "Added related metadata link and clarified Q01's already requested update process. Original Lab81 cases and code unchanged; no repeat of the prior eight offline tests."},
    "root_reading": "Read all eight sections and six solutions across saved candidate revisions and the final source/inheritance clarification diff. Read the full manual task pack and both task-pack reviews, then the bounded chapter review.",
    "chapter_review": identity(review),
    "lab_pack_acceptance": identity("research/evaluation-task-pack-acceptance.json"),
    "source_receipts": [identity("research/evaluation-task-checklist-acceptance.json"), identity("research/evaluation-task-helm-acceptance.json")],
    "status": "Formal 1401 integrated; static/build/bounded browser checks pending. Entire book incomplete and repository private.",
    "execution_scope": "Text integration only; no scoring, training, model requests, statistical or lab tests."
}
receipt.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"formal": report["formal"], "previous": report["previous_chapter"]["after"], "status": report["status"]}, ensure_ascii=False))

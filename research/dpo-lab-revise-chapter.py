"""Apply the six reviewed editorial fixes, retaining the exact author candidate."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "research/reading/dpo-drafts/direct-preference-optimization.md"
ARCHIVE = ROOT / "research/reading/dpo-lab-chapter-author-v1.md"
AUDIT = ROOT / "research/reading/dpo-lab-chapter-revision-changes.json"
EXPECTED = "28bd14857c6360a610ac346965c5e0c0a6abd276233ab296c7aa37b3cf1f5082"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    original = DRAFT.read_bytes()
    assert sha(original) == EXPECTED, "Draft no longer matches the reviewed author version"
    assert not ARCHIVE.exists() and not AUDIT.exists(), "Revision artifacts already exist"
    edits = [
        ("policy_symbol", r"$pi(y\mid x)$", r"$\pi(y\mid x)$"),
        ("opening_names", "> A：先给例子，再练习。\n>\n> B：好。", "> 回答一：先给例子，再练习。\n>\n> 回答二：好。"),
        ("opening_preference", "假设我们这次更喜欢 A。上一章的办法是给回答打一个标量分数，让 A 的分数高于 B；", "假设我们这次更喜欢回答一。上一章的办法是给回答打一个标量分数，让回答一的分数高于回答二；"),
        ("opening_probabilities", "语言模型本来就能算出 A、B 的生成概率。", "语言模型本来就能算出这两个回答的生成概率。"),
        ("net_probability_transfer", "参考分布中 A 占一半，现在一半概率移到了 C；B 仍为四分之一。", "A 的概率从1/2降到1/4，C 从1/4升到1/2，B 仍为1/4。净转移的概率是1/4。"),
        ("given_prefix", "这里用老师给定的回答前缀预测下一个token", "这里用偏好数据中给定的回答前缀预测下一个token"),
        ("time_axis_print", "首行prompt预测的梯度总量:", "所有样本位置0的梯度总量:"),
        ("time_axis_prose", "、首行梯度总量0。", "、所有样本位置0的梯度总量0。"),
        ("softplus_bridge", "它们的log odds恰为 $2\\theta$，所以：", "它们的log odds恰为 $2\\theta$。定义 $\\operatorname{softplus}(z)=\\log(1+e^z)$，则 $\\operatorname{softplus}(-2\\theta)=-\\log\\sigma(2\\theta)$，所以："),
    ]
    text = original.decode("utf-8")
    changes = []
    for name, before, after in edits:
        assert text.count(before) == 1, (name, text.count(before))
        text = text.replace(before, after, 1)
        changes.append({"name": name, "before": before, "after": after})
    # Preserve the original byte stream before replacing the live candidate.
    with ARCHIVE.open("xb") as handle:
        handle.write(original)
    revised = text.encode("utf-8")
    DRAFT.write_bytes(revised)
    audit = {
        "date": "2026-09-20",
        "source_review": "research/reading/dpo-chapter-review-editor.md",
        "original_archive": ARCHIVE.relative_to(ROOT).as_posix(),
        "original_sha256": sha(original),
        "revised_draft": DRAFT.relative_to(ROOT).as_posix(),
        "revised_sha256": sha(revised),
        "review_items": 6,
        "literal_replacements": changes,
        "scope": "Editorial chapter changes only. Existing experimental code, outputs and the initial author freeze remain unchanged. New chapter checks pending.",
    }
    with AUDIT.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(audit, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"archived_sha256": sha(original), "revised_sha256": sha(revised), "review_items": 6}, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""Draw the exact lab10 split membership from a saved report, not model scores."""
import argparse
from collections import Counter
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("report", type=Path, help="lab10 report.json containing all original rows")
parser.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc")
args = parser.parse_args()
report = json.loads(args.report.read_text(encoding="utf-8"))
rows = {row["id"]: row for row in report["documents"]}
assert len(rows) == len(report["documents"]) == 8
assert Counter(row["doc"] for row in rows.values()) == {"A": 2, "B": 2, "C": 2, "D": 2}

def majority(labels):
    votes = Counter(labels)
    return min(votes, key=lambda value: (-votes[value], value))

for mode, expected in (("paragraph", 1.0), ("document", .5)):
    split = report["splits"][mode]
    train = [rows[key] for key in split["train_ids"]]
    valid = [rows[key] for key in split["validation_ids"]]
    assert len(train) == len(valid) == 4
    assert not set(split["train_ids"]) & set(split["validation_ids"])
    assert set(split["train_ids"] + split["validation_ids"]) == set(rows)
    train_docs = {r["doc"] for r in train}
    valid_docs = {r["doc"] for r in valid}
    assert train_docs & valid_docs == ({"A", "B", "C", "D"} if mode == "paragraph" else set())
    fallback = majority([r["label"] for r in train])
    lookup = {doc: majority([r["label"] for r in train if r["doc"] == doc]) for doc in train_docs}
    predicted = [lookup.get(r["doc"], fallback) for r in valid]
    accuracy = sum(p == r["label"] for p, r in zip(predicted, valid)) / len(valid)
    assert predicted == split["predictions"]
    assert accuracy == split["metrics"]["accuracy"] == expected

font = FontProperties(fname=args.font)
plt.rcParams.update({"font.family": font.get_name(), "font.size": 13,
                     "savefig.facecolor": "white"})
fig, axes = plt.subplots(2, 1, figsize=(6.2, 8.3), constrained_layout=True)
for ax, mode, title, footer in zip(
    axes, ("paragraph", "document"),
    ("按段落打乱：四份文档都出现在两边", "按文档隔离：验证文档没有进入查表"),
    ("验证：查到 4 个文档编号，答对 4 / 4", "验证：只用回退标签 0，答对 2 / 4"),
):
    split = report["splits"][mode]
    ax.set(xlim=(0, 6.2), ylim=(-.9, 5.25))
    ax.axis("off")
    ax.set_title(title, fontsize=14, pad=10, loc="left")
    for x, label, color in ((2.15, "训练 · 4 段", "#176b63"), (4.75, "验证 · 4 段", "#9d4b24")):
        ax.text(x, 4.55, label, ha="center", va="center", color=color, weight="bold")
    ax.plot([3.45, 3.45], [-.02, 4.13], color="#c9ced1", lw=1.1)
    for position, doc in enumerate("ABCD"):
        y = 3.65 - position
        labels = {r["label"] for r in rows.values() if r["doc"] == doc}
        assert len(labels) == 1
        label = labels.pop()
        ax.text(.02, y, f"文档 {doc}\n标签 {label}", fontsize=11, va="center", color="#414c59")
        for x, key, color, fill in (
            (2.15, "train_ids", "#176b63", "#e8f3f0"),
            (4.75, "validation_ids", "#9d4b24", "#faf0e9"),
        ):
            members = sorted(k for k in split[key] if rows[k]["doc"] == doc)
            if members:
                ax.add_patch(FancyBboxPatch((x-1.02, y-.34), 2.04, .68,
                                            boxstyle="round,pad=.04,rounding_size=.1",
                                            edgecolor=color, facecolor=fill, lw=1.0))
                ax.text(x, y, "   ".join(members), ha="center", va="center", color=color, weight="bold")
            else:
                ax.text(x, y, "无", ha="center", va="center", color="#777f85", fontsize=11)
    ax.text(3.1, -.5, footer, ha="center", va="center", fontsize=12, color="#252e3b")
output = ROOT / "docs/public/images/math/document-split-comparison.png"
output.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(output, dpi=180)
plt.close(fig)
print("Checked all eight IDs, train/validation membership, document overlap and both lookup accuracies; drew the original-data split diagram.")

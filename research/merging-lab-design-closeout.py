"""Record design reading and freeze proposed inputs; no model evaluation."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "merging-lab-"
READING = ROOT / "research/reading"

READ_NOTES = {
    "merging-primary-handoff.md": "全文继承root的Soups研究范围；未将其34页通读计为本轮自己全文。",
    "merging-primary-model-soups-root.md": "全文读逐页笔记；采用共享起点、平均/ensemble、greedy、选择与OOD边界。",
    "merging-primary-code-root.md": "全文读源码观察；实际严格>、成员计数、别名与旧环境范围，未重新运行。",
    "task-arithmetic-primary-handoff.md": "全文读本人已冻旧研究交接；不把继承当作重新全文研究。",
    "task-arithmetic-primary-notes.md": "全文复读旧笔记，任务增量/仿射组合/共同坐标/控制任务和成本是本章采用点。",
    "dare-primary-paper-root.md": "全文读root逐页研究；线性固定输入期望、删delta不删base、任务与尺寸限制。",
    "dare-primary-code-root.md": "全文读代码研究，分清论文rescale、历史CLI默认及选择数据实际范围。",
    "dare-primary-mechanism-plan.md": "全文读预先构造例，避免再次完整复制旧检查；Lab另定三坐标枚举。",
    "ties-primary-handoff.md": "全文读已冻结交接，确认完整原始证据来自read_foundations而非本轮自身通读。",
    "ties-primary-paper-notes.md": "全文读正式及历史附录笔记；正文采用trim/elect/disjoint、调参与限制。",
    "ties-primary-code-notes.md": "全文读具体代码记录；本Lab明确选择自己的数量/平票边界，不伪称复刻源码。",
}
PAGES = [
    (".references/merging-primary/model-soups-v3", 3, "完整TXT+整页PNG；Table2、Recipe1、logit ensemble、共同起点与验证选择。"),
    (".references/ties-primary/neurips-2023", 4, "完整TXT+整页PNG；Fig3/4及Algorithm1，任务增量和逐坐标分母。"),
    (".references/ties-primary/neurips-2023", 5, "完整TXT+整页PNG；§4全部公式，幅度选符号与disjoint mean忽略零。"),
    (".references/dare-primary/paper", 3, "完整TXT+整页PNG；§3公式1、固定线性输入期望及gamma=1/(1-p)。"),
]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def item(p):
    return {"path": p.relative_to(ROOT).as_posix(), "sha256": sha(p), "bytes": p.stat().st_size}


def write_new(path, obj):
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def source_use():
    entries = [{**item(READING/name), "read_scope": "full_research_note", "observation": note} for name, note in READ_NOTES.items()]
    for folder, page, note in PAGES:
        for ext in ("txt", "png"):
            entries.append({**item(ROOT/folder/f"page-{page:03d}.{ext}"), "read_scope": "full_selected_original_page", "observation": note})
    # These are source dependency identities. Their hashes do not mean full rereading.
    for name in ("merging-primary", "task-arithmetic-primary", "dare-primary", "ties-primary", "mergekit-engineering"):
        entries.append({**item(READING/f"{name}-freeze.json"), "read_scope": "dependency_freeze_identity", "observation": "沿用已冻研究；只复核本设计用到的直接条目，不重复执行旧探针。"})
    for name in ("notes", "handoff"):
        entries.append({**item(READING/f"mergekit-engineering-{name}.md"), "read_scope": "inherited_own_frozen_research", "observation": "本代理刚完成的已冻工程研究，范围见原台账，不重新计全文。"})
    entries.append({**item(ROOT/"research/curriculum-adaptation.md"), "read_scope": "full_curriculum_design", "observation": "实际全文读第十编任务安排，确认1009和前后章节职责；本文件仍是阶段设计。"})
    entries += [
        {**item(READING/"distillation-drafts/learning-from-a-teacher.md"), "read_scope": "lines_1_45_only", "observation": "仅读frontmatter及开头定位1008链接，不算正文审校。"},
        {**item(ROOT/"docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md"), "read_scope": "lines_1_36_only", "observation": "仅读frontmatter定位1004链接，不算本轮全文阅读。"},
    ]
    payload = {"status": "design_evidence_not_lab_execution", "date": "2026-09-20", "entries": entries, "counts": {"research_notes_full": len(READ_NOTES), "selected_original_pages_txt_and_png": len(PAGES)}, "limits": ["No new whole-paper reading claim; collaborating researchers' original readings remain attributed to their records.", "No source-model forward, merge, candidate score, training, or Lab implementation.", "Fixture generator only materialized predeclared inputs and checked IDs/counts/base metadata."]}
    write_new(READING/f"{PREFIX}source-use.json", payload)
    print(json.dumps({"source_use_entries": len(entries), "actual_original_pages": len(PAGES)}))


def freeze():
    files = [p for folder in (ROOT/"research", READING) for p in folder.glob(PREFIX+"*") if p.is_file() and p.name != PREFIX+"design-freeze.json"]
    sources = json.loads((READING/f"{PREFIX}source-use.json").read_text(encoding="utf-8"))["entries"]
    payload = {"schema": "lab57-design-freeze-v1", "status": "proposal_awaiting_root_design_review_not_implemented", "date": "2026-09-20", "artifacts": [item(p) for p in sorted(files)], "sources": [{k:r[k] for k in ("path", "sha256", "bytes")} for r in sources], "scope": "1009 chapter and Lab57 design only, explicit synthetic fixture, no candidate results"}
    path = READING/f"{PREFIX}design-freeze.json"
    write_new(path, payload)
    verify()


def verify():
    path = READING/f"{PREFIX}design-freeze.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    for key in ("artifacts", "sources"):
        for r in d[key]:
            p=ROOT/r["path"]
            assert p.stat().st_size == r["bytes"] and sha(p) == r["sha256"], r["path"]
    print(json.dumps({"status": "design_freeze_verified", "artifacts": len(d["artifacts"]), "sources": len(d["sources"]), "sha256": sha(path)}))


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action", choices=["source-use", "freeze", "verify"])
    args=p.parse_args()
    {"source-use": source_use, "freeze": freeze, "verify": verify}[args.action]()

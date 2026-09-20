"""Record the already-written, actually read K2/Muon notes; hash bounded files.

This does not read papers for the agent or infer a reading status from a download.
The page-by-page notes were written after full text and image inspection.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
READING = ROOT / "research/reading"
CACHE = ROOT / ".references/moonshot-primary/Kimi-K2"
MANIFESTS = ROOT / "research/manifests"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def page_notes(path, expected):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("| "):
            cells = [cell.strip() for cell in line.split("|")[1:-1]]
            if cells and cells[0].isdigit():
                rows.append(cells)
    assert [int(row[0]) for row in rows] == list(range(1, expected + 1))
    return rows


def main():
    records = []
    specifications = [
        ("kimi-k2-primary.md", 32, "2507.20534v2", CACHE / "arxiv-2507.20534v2", {21, 22, 23, 24, 25}, "Kimi K2；MuonClip；MoE；数据工程；Agent后训练；训练系统与评测"),
        ("kimi-k2-muon-primary.md", 19, "2502.16982v1", CACHE / "muon-sources/moonlight-2502.16982v1", {12, 13}, "优化器；矩阵形状与谱；训练稳定性；预训练与微调消融"),
    ]
    for note, count, version, directory, metadata_pages, mapping in specifications:
        for row in page_notes(READING / note, count):
            page = int(row[0])
            content = row[2]
            caveat = row[3] if len(row) == 4 else content
            txt = directory / f"page-{page:03d}.txt"
            png = directory / f"page-{page:03d}.png"
            records.append({
                "repository": f"arxiv:{version}", "commit": version,
                "path": relative(directory / "source.pdf"), "page": page,
                "status": "non_tutorial" if page in metadata_pages else "full_text_read",
                "read_scope": f"物理页{page}全部提取文字与整页PNG图像实际阅读；{row[1]}；非被引用外链全文",
                "knowledge_points": [content], "writing_observations": [caveat],
                "technical_caveats": [caveat], "course_mapping": [mapping],
                "notes": relative(READING / note), "source_sha256": sha(directory / "source.pdf"),
                "text_sha256": sha(txt), "image_sha256": sha(png),
                "record_basis": "Written page-specific notes after actual text and page-image reading, not download inventory.",
            })

    extras = [
        ("MoonshotAI/Kimi-K2", "1b4022bbb7187cf4011a8bdf0b4cd10e2daa26c4", CACHE / "1b4022bbb7187cf4011a8bdf0b4cd10e2daa26c4/README.md",
         "全部README文字、HTML表格、Python示例、BibTeX；不含logo/banner图或guide/LICENSE外链",
         "hidden7168、expert2048、160k词表、MLA/SwiGLU与128k；SWE single65.8与多候选71.6；工具返回call id循环。",
         "用常量Sunny天气函数解释示例桩与真实执行之差；token预算与Avg@k条件跟着评测数字讲。",
         "若干README基线数值与报告v2不相同，未取得v1差分来确认原因；工具示例没有最大轮数/完整异常处理。",
         "K2模型家族、Agent接口、评测条件", "kimi-k2-primary.md"),
        ("Keller Jordan author blog", "snapshot-2026-09-20", CACHE / "muon-sources/author-blog/source.html",
         "全部article文字、公式、代码/算法、参考段以及8张内嵌图；外链训练日志/X/其他论文未读",
         "动量矩阵极分解、有限NS多项式、隐藏矩阵与embedding/head例外；step/s与达到目标loss的总时长不同。",
         "先用矩形单位阵一侧正交解释形状，再从奇异值多项式看五步只是近似。",
         "博客2024初发但含2025后加内容；零奇异值不被多项式变成1；FLOP占比不是实际墙钟；原日志未读。",
         "优化器矩阵视角、计算效率证据", "kimi-k2-muon-primary.md"),
        ("KellerJordan/Muon", "5bc6993fe1506fd39d5defe80b5c18c0244100a7", CACHE / "muon-sources/author-code/5bc6993fe1506fd39d5defe80b5c18c0244100a7/muon.py",
         "muon.py完整代码/注释/docstring；没有执行，没有把其余仓库算通读",
         "bf16五步NS、EMA和Nesterov、√max(1,n/m)缩放、distributed/single-device、辅助Adam及decoupled weight decay。",
         "把动量定义、矩阵变换、缩放和参数组逐项对齐报告，显示方法名相同仍需锁具体实现。",
         "这不是K2训练源码；形状缩放与Moonlight报告不同；whole-parameter分配不同于报告ZeRO1还原矩阵；gradNone补零仍可能有更新。",
         "优化器源码与可复现条件", "kimi-k2-muon-primary.md"),
    ]
    for repo, commit, path, scope, knowledge, writing, caveat, mapping, note in extras:
        records.append({"repository": repo, "commit": commit, "path": relative(path), "status": "full_text_read", "read_scope": scope,
                        "knowledge_points": [knowledge], "writing_observations": [writing], "technical_caveats": [caveat],
                        "course_mapping": [mapping], "notes": relative(READING / note), "source_sha256": sha(path)})
    assert len(records) == 54
    assert Counter(record["status"] for record in records) == {"full_text_read": 47, "non_tutorial": 7}
    ledger = READING / "kimi-k2-reading.jsonl"
    ledger.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")

    outputs = sorted([p for p in READING.glob("kimi-k2-*") if p.is_file()] + [p for p in MANIFESTS.glob("kimi-k2-*") if p.is_file() and p.name != "kimi-k2-freeze.json"])
    source_files = sorted(p for p in CACHE.rglob("*") if p.is_file() and "git-metadata" not in p.parts)
    manifest = {
        "date": "2026-09-20", "state": "frozen_bounded_research_complete",
        "reading_records": len(records), "record_status_counts": dict(Counter(row["status"] for row in records)),
        "pages_actually_read_text_and_image": {"2507.20534v2": 32, "2502.16982v1": 19},
        "additional_scopes": [row[3] for row in extras],
        "cpu_checks": 36,
        "reproduce": ".venv/Scripts/python.exe research/reading/kimi-k2-evidence.py",
        "not_read_or_not_done": ["K2 README images, deployment/tool-call guides and LICENSE", "K2 v1 versus v2 full diff", "Adam original paper", "Author blog linked run logs, X discussions and all other papers", "All Moonlight/Muon repository files beyond the one fixed core muon.py", "K2 full training source/data and unpublished settings", "No upstream code execution, model weights, full-model training, GPU, API, throughput or capability benchmark"],
        "history_note": "Acquisition manifests retain acquired_not_read as their acquisition-time state; actual later reading is recorded in the ledger.",
        "outputs": [{"path": relative(p), "bytes": p.stat().st_size, "sha256": sha(p)} for p in outputs],
        "reference_cache": [{"path": relative(p), "bytes": p.stat().st_size, "sha256": sha(p)} for p in source_files],
        "excluded_cache": "author-code/git-metadata (history lookup only, not claimed read)",
    }
    target = MANIFESTS / "kimi-k2-freeze.json"
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for row in manifest["outputs"] + manifest["reference_cache"]:
        assert sha(ROOT / row["path"]) == row["sha256"]
    print(json.dumps({"records": len(records), "status": manifest["record_status_counts"], "output_files": len(outputs), "reference_files": len(source_files), "freeze_sha256": sha(target), "handoff_sha256": sha(READING / "kimi-k2-handoff.md"), "evidence_sha256": sha(READING / "kimi-k2-evidence.py")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

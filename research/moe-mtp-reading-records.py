"""Serialize already-written, attributed reading notes; this script does not read papers."""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/modern-architectures/moe-mtp/mtp-v1"
NOTES = ROOT / "research/reading/moe-mtp-mtp-v1-pages.md"

writing = {
1: "先画各head看到的共同前缀，再区分百分点与相对改善。",
2: "shape从prefix到head再到共享输出投影；原文未写的分母标教学约定。",
3: "把detach叶子与trunk桥接画完整，特别保留共享输出参数梯度。",
4: "并排给改善与退步任务，不把选温度的oracle分数写成固定部署成绩。",
5: "先解释微调后评价，再讲预训练目标的影响，不能省略训练阶段。",
6: "用具体归纳测试定义讲能力，不把准确率直接叫电路证据。",
7: "说清有限域任务和OOD难度，保留低绝对正确率。",
8: "先枚举选择点涉及的项数，再讲解释假说，避免把计数当定理。",
9: "明确哪些是作者未来工作，不把研究全部GPU小时当单run资源。",
10: "书目仅作后续定位，不能代替本项目通读记录。",
11: "按模型训练目标和推理算法分开追源，不把相关工作都计原创。",
12: "文献表读完并不代表读过所有引用。",
13: "加速数字前先给基线、长度、batch与greedy条件。",
14: "对照图分别画parallel与串接结构，说明等参数与加层不是同预算。",
15: "训练顺序的机制证明与实测通信开销分开。",
16: "用13B原表手算相对比例，解释测试温度选择。",
17: "分项任务与均值构成不明之处分开，未核数目不补猜。",
18: "先展示有退步的数据集，再解释平均数的含义。",
19: "分清平均F1改善和precision/recall变化，不用一项替代整体。",
20: "读温度曲线时带上断轴和样本数，反转结果也写出。",
21: "更换数据混合后的反例用于说明机制解释依赖条件。",
22: "pause训练和测试一同变化，不能包装成临时prompt技巧。",
23: "小均值和低绝对OOD正确率不能改写成普遍收益。",
24: "熵与交叉熵先定义数据分布和模型分布，避免同名混用。",
25: "恒等式的联合一致性与有限量前提须随公式解释。",
26: "用有限episode解释选择点，MTP不是这里的RL算法。",
27: "潜在构造顺序不同于输出顺序，不等于推理能读取真实未来。",
28: "明确batch单位是token与论文取整，字节模型输出矩阵另列。",
29: "attention头与预测head分清，非embedding参数和总参数分列。",
}
rows = []
for line in NOTES.read_text(encoding="utf8").splitlines():
    if re.match(r"^\|\d+\|", line):
        pieces = re.split(r"(?<!\\)\|", line)[1:-1]
        assert len(pieces) == 3, (line, pieces)
        n = int(pieces[0])
        text = BASE / f"page-{n:02d}.txt"
        visual = BASE / f"page-{n:02d}.png"
        rows.append({
            "repository": "Gloeckle et al. / arXiv:2404.19737",
            "commit": "arXiv:2404.19737v1 (not Git)",
            "path": text.relative_to(ROOT).as_posix(),
            "status": "full_text_read",
            "reader": "/root/read_foundations/review_lab48",
            "record_serialized_by": "/root/read_foundations",
            "date": "2026-09-20",
            "provenance": "Existing delegated reader's page-specific written ledger; serialization is not a new reading",
            "read_scope": pieces[1].replace("\\|", "|"),
            "knowledge_points": [pieces[2].replace("\\|", "|")],
            "writing_observations": [writing[n]],
            "technical_caveats": ["Only the fixed report page is fully read; official gated training/inference source is not read. Page-specific qualifications are retained verbatim in knowledge_points."],
            "course_mapping": ["course-multi-token-prediction"],
            "text_sha256": hashlib.sha256(text.read_bytes()).hexdigest(),
            "visual_path": visual.relative_to(ROOT).as_posix(),
            "visual_sha256": hashlib.sha256(visual.read_bytes()).hexdigest(),
        })
assert len(rows) == 29 and [int(Path(r["path"]).stem[-2:]) for r in rows] == list(range(1, 30))
for name, scope, facts in [
    ("official-readme-page.html", "Public README model list, quickstart and format sections", "return_all_heads documents [B,L,K,V] versus [B,L,1,V]; README displayed last-change commit 6580f46982ea783120bfe10796717e5c139144b3 is not verified repository HEAD"),
    ("official-code-tree-page.html", "Public llama directory listing and access-gated notice only", "model.py/generation.py/tokenizer.py/__init__.py filenames visible; file content and exact code revision remain unread/unverified"),
]:
    path = BASE / name
    rows.append({
        "repository": "huggingface.co/facebook/multi-token-prediction",
        "commit": "Public HTML snapshot SHA256 (not a verified code Git commit)",
        "path": path.relative_to(ROOT).as_posix(),
        "status": "partial",
        "reader": "/root/read_foundations/review_lab48",
        "record_serialized_by": "/root/read_foundations",
        "date": "2026-09-20",
        "read_scope": scope,
        "knowledge_points": [facts],
        "writing_observations": ["Use public format documentation only; do not describe unread source algorithms as verified."],
        "technical_caveats": ["No terms acceptance, authentication, code, tokenizer or weights download; commit endpoint returned401."],
        "course_mapping": ["course-multi-token-prediction"],
        "text_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    })
target = ROOT / "research/reading/moe-mtp-mtp-v1-reading.jsonl"
target.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf8")
print(json.dumps({"records": len(rows), "full_text_pages": 29, "partial_public_web": 2, "reader": rows[0]["reader"]}, ensure_ascii=False))

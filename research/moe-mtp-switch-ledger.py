"""Persist manually authored, actually read page observations; no auto summaries."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "research/manifests/moe-mtp-switch-v3.json").read_text(encoding="utf8"))
OBSERVATIONS = [
"元数据、摘要、CCBY4许可、两个官方代码脚注；报告是T5式稀疏模型，不是聊天模型。",
"完整目录含附录A–F及参考文献，安排正文与负结果/伪代码一起读。",
"图1左TestLoss与右负logPPL不同单位/方向；固定算量与参数增加是条件。",
"贡献列表区分7×同质量时间、蒸馏保留质量增益、设备权重分布；非普适推理加速。",
"图2/式1–2：softmax全E后TopK保留原p_i乘专家输出；Top1不自动重新归一为1。",
"图3容量buffer与padding槽/overflow；离散选人与连续gate路径区别。",
"容量公式与辅助alpha*E*sum(fP)；f是argmax比例，P可导，overflow经残差继续。",
"alpha=.01扫参、均匀标量alpha；span corruption15%与负lnPPL指标。",
"表1固定100k与达阈值时间分列，32TPUv3/128experts；容量对速度非单调。",
"表2router局部FP32，表3初始化s除10意味着std除sqrt10；3seeds早期证据。",
"表4expertdropout.4/其他.1并非每项严格提高；router计算仍随E增长。",
"图4专家数与参数曲线；60k对450k同质量为步数比例，不是单位步吞吐。",
"图5指定32TPUv3同质量时间7×，不能宣称所有稀疏模型每步快7×。",
"图6对T5Large3.5×FLOPs/2.5×到达质量；修订C4与原T5来源要分。",
"576B预训预算、微调validation峰值/每200step；下游各类metric定义完整。",
"表5ARC有退步；蒸馏非专家权重初始化和硬软标签mix条件。",
"表6gain是填补teacher与dense差距的比例；3.8B/223M不等于caption100×。",
"表7更大teacher同小student收益饱和；表8SuperGLUE2/6.7约30%增益保留。",
"图7/8全部多语对照，101语言107脚本task；5×是step速度口径。",
"B=batchtoken,N=n*m设备；FFN模型并行中间轴归约，DP梯度归约时点不同。",
"图9五种数据/权重分片，同色代表复制，同面积分配并不意味相同参数总量。",
"派发[n,B/n,E,C]与alltoall；专家并行和模型并行可同时引入通信。",
"表9全部模型配置/训练数；C与XXL稳定性不同、250k差值文字与表有差异。",
"XXL503B下游并非全胜；PPL到reasoning/knowledge迁移需实证，相关工作仅索引。",
"讨论稀疏权重与稀疏attention不同；小专家与蒸馏是特定任务/硬件报告。",
"未来工作明确XXL不稳尚未解决；固定PPL的下游差异，异构专家未采用。",
"结论/致谢/附录A，attention专家化是试验不属于最终配置。",
"图10表10，attention专家float32早期好而BF16发散，速度与100k/16h分开。",
"NoTokenLeftBehind未获实证收益；四探索策略与输入jitter；低算力附录起点。",
"图11重派仍可溢出；表11captionlowerbetter与负logPPL方向冲突。",
"图12两/四/八专家曲线，2专家末段小改善不证明任意CPU稀疏有益。",
"图13PPL与SuperGLUE/TriviaQA关系方向不同，作者要求进一步统计。",
"图14辅助项per-core tokenmean后mean*E²；group平均与全局统计不自动相同。",
"图15伪码logit加噪与正文input乘抖动不同；cumsum未写exclusive的下标待源码核。",
"图16派发回收shape全读，最后reduce_dims印tokens_per_core不能直接当正确einsum实现。",
"完整参考条目Abadi至Gray；相关系统/稀疏论文入口不算其论文全文阅读。",
"完整参考条目Guu至Kwiatkowski；蒸馏/并行/规模关系是来源入口。",
"完整参考条目Lample至Robbins；GShard/T5/ZeRO等未本轮独立全文读。",
"完整参考条目Roberts至Taylor；MoE2017/MTF2018是历史入口并非本轮已读。",
"完整末页参考条目Vaswani至Zaheer；当前版本的引用列表结束，未追全部外链。",
]
VISUAL = {3,5,6,9,10,11,12,13,14,16,17,18,19,21,23,28,30,31,32,33,34,35}
assert len(OBSERVATIONS) == len(MANIFEST["pages"]) == 40
rows = []
for p, observation in zip(MANIFEST["pages"], OBSERVATIONS):
    assert hashlib.sha256((ROOT/p["text"]).read_bytes()).hexdigest() == p["text_sha256"]
    assert hashlib.sha256((ROOT/p["image"]).read_bytes()).hexdigest() == p["image_sha256"]
    rows.append(dict(repository="Switch Transformers / JMLR", commit="arXiv:2101.03961v3 (not Git)",
        path=p["text"], status="full_text_read", reader="/root/read_foundations", date="2026-09-20",
        read_scope=f"complete page {p['page']} text including footnotes/caption/reference items; " +
            ("actual110dpi rendered page inspected" if p["page"] in VISUAL else "plain-text page; generated PNG not counted as viewed"),
        knowledge_points=[observation], writing_observations=["Use this page-specific distinction in907; do not replace explanation with paper title"],
        technical_caveats=["Cited references are not themselves read; this is paper evidence, not our hardware measurement"],
        course_mapping=["course-mixture-of-experts"], text_sha256=p["text_sha256"],
        visual_path=p["image"] if p["page"] in VISUAL else None,
        visual_sha256=p["image_sha256"] if p["page"] in VISUAL else None))
code = json.loads((ROOT/"research/manifests/moe-mtp-switch-code.json").read_text(encoding="utf8"))
for s in code["sources"][:2]:
    scope = "moe.py380–423,476–561,1303–1442: complete_switch_gating and selected capacity/dispatch/recombine" if s["path"].endswith("moe.py") else "ops.py2767–2788 completecumsum and adjacent declaration"
    rows.append(dict(repository=s["repository"], commit=s["commit"], path=s["path"], status="partial",
        reader="/root/read_foundations", date="2026-09-20", read_scope=scope,
        knowledge_points=["Actual switch uses exclusive cumsum and original Top1gate; selected scopes preserved in primary notes"],
        writing_observations=["Correct zero-based slot numbers and explicit output shape before implementation"],
        technical_caveats=["2023-11-17commit later thanpaper; no upstream execution/full-file reading claim"],
        course_mapping=["course-mixture-of-experts"], sha256=s["sha256"], url=s["url"]))
target = ROOT/"research/reading/moe-mtp-switch-reading.jsonl"
target.write_text("".join(json.dumps(row, ensure_ascii=False)+"\n" for row in rows), encoding="utf8")
print(json.dumps({"page_entries":40,"viewed_pages":len(VISUAL),"partial_source_entries":2},ensure_ascii=False))

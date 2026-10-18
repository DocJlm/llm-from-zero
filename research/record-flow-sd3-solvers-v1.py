"""Write observations for source pages/files actually read during this goal turn."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ".references/multimodal-flow/sd3-solvers-v1/"
OUT = ROOT / "research/reading/multimodal-flow-sd3-solvers-v1-ledger.json"
assert not OUT.exists()


def ident(path):
    b = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


paper_notes = """1|正式ICML/PMLR版本28页；拼图是作者选例；发布措辞不能作为全部权重/数据已公开证据。
2|数据0噪声1与本章时钟相反；方法同时改目标、骨干、数据；一步一次NFE只适用于相应采样器。
3|以噪声为条件推CFM；lambda是log功率SNR；时间权重不改变理想逐点最优但改变有限网络优化。
4|logit-normal/mode/CosMap是抽样密度，不改变线性路径；端点最优速度不能只写分布均值而遗漏已知端点项。
5|双流各自权重、联合QKV注意力；depth控制宽64d与头d；61种目标比较的FID基于CLIP特征。
6|EMA验证选checkpoint，24设置非支配排序平均名次；5步/50步或CLIP/FID排序可不一致。
7|16通道重建优势与生成模型容量相关；50/50说明混合总体提升但颜色/单对象子项有下降。
8|图像256平方batch4096/500k；depth38学习率例外；视频FLOPs不含图像预训练，不把曲线混比。
9|GenEval部分行含DPO和高分辨率；路径长度/少步CLIP退化不等于完整质量；历史SOTA不当现状。
10|影响说明与参考文献起页；作者指向综述，不声称本项目已读所引综述。
11|参考文献续页，包含多种求解器/指标；条目不计源论文全文阅读。
12|参考文献含Multisample/SiT/DiT，仍需分别读取才能采用详细结论。
13|参考文献尾页；没有据这些引用扩张当前课程范围。
14|高分辨率样例及提示已逐页看；不对选例作独立统计或逐图标注。
15|更多选例可说明目标外观，但不替代失败率、选择流程或偏好评价。
16|同提示多样例展示；不能由拼图判断总体多样性和复现相同seed。
17|补充背景明确RF不保证最优传输；连续性方程关系仍需要条件。
18|CFM差常数；VAE f8；CLIP池化2048、上下文77x2048补零后与T5拼154x4096。
19|全局batch1024、AdamW1e-4、EMA每100步.99；独立drop .464约全空.1；1K样本CLIP特征FID与50K Inception不同。
20|预编码冻结输出，固定裁切限制增强；表7作者硬件费用不是本项目实测；QK logit增长与稳定设置分开。
21|图9是logit增长/熵坍缩，与p20熵增长文字不一致；按图与机制讲。常图估计均值需1/n，推shift有严格简化假设。
22|shift实证选择3不等于任意分辨率的理论最优；logSNR降低2logalpha；DPO另一个训练阶段。
23|DPO2B/8B对比选图与偏好比例，不能当纯骨干消融。
24|rank128 LoRA的4k/2k更新、128提示约三票；drop写46.3与p19的46.4不同，保留两值；去T5影响文字能力更大。
25|编辑为额外微调任务；去重SSCD16000簇；提取分析是专门训练的SD2.1骨干，不是已证明SD3完全不记忆。
26|35万高重复提示各500候选是作者实验；clique代理与潜在记忆需谨慎区分；5倍减少不是零风险。
27|簇内range-search去重算法与阈值曲线；数据移除比例依赖阈值，不泛化为固定清洗率。
28|生成相似图clique与阈值分析；540到95是该协议下潜在记忆代理，不替代逐张训练集归因。"""
paper_rows = []
for entry in paper_notes.splitlines():
    page, observation = entry.split("|", 1)
    p = int(page)
    prefix = BASE + f"sd3-pmlr2024/page-{p:02}"
    paper_rows.append({"page": p, "text": ident(prefix + ".txt"), "image": ident(prefix + ".png"),
                       "status": "full_page_text_and_image_read", "observation": observation})

guide_notes = {
    11: "局部Lipschitz只保证局部存在唯一，完整时段仍需条件；Euler是向量场求解而非新训练目标。",
    12: "中点法代码num_steps100不是100次函数调用；输出时间点和内部求解应分开。",
    13: "质量守恒含局部Lipschitz和可积性；终点开放区间与紧支撑目标要分清。",
    14: "瞬时变量替换负散度；Hutchinson用满足EzzT=I的向量；原文矩阵维度写法不直接抄；VJP缩写和脚注方向要核。",
    15: "反向积分符号与源密度；Code3 Normal.log_prob未归约为每样本一个值；有限积分不保证无偏。",
}
guide_rows = [{"page": p, "text": ident(f".references/multimodal-flow/rf-guide-v1/guide-v1/page-{p:02}.txt"),
               "image": ident(BASE + f"guide-page-{p:02}.png"), "status": "full_page_text_and_image_read",
               "observation": note} for p, note in guide_notes.items()]

sd_notes = {
    "README.md": "推理参考而非训练器；完整MIT声明在README，other_impls另有HF Apache2来源；8B注释与medium路径不当权重身份。",
    "requirements.txt": "依赖未锁版本，列cu118索引且numpy重复；不把这份清单当已复现环境；未全局安装。",
    "sd3_infer.py": "三编码器拼接轴、FP16 CUDA入口、CPU噪声播种、时间网格/追加0；init-image VAE抽样先于get_noise播种，完整恢复待C协议。",
    "sd3_impls.py": "CFG总拼两路含g0/1；x-sigma*v再to_d恢复速度；latent.process_out实际在decode前；timestep不是偏移逆函数；VAE编码随机、未执行。",
    "mmdit.py": "独立两流modulation/QKV，联合attention再切回；末层context pre_only；输出16默认不学sigma；qk_norm可选但BaseModel未传。",
}
ode_notes = {
    "README.md": "接口t是输出位置；固定rk4为3/8；两引用图未看；adjoint/事件范例未执行。",
    "FURTHER_DOCUMENTATION.md": "固定步step_size为空直接走t；自适应容差、RMS/mixed norm、callback和step_t/jump_t均有明确边界。",
    "LICENSE": "MIT Ricky Tian Qi Chen；源码缓存原样保存；本轮不把上游代码复制进公开正文。",
    "setup.py": "版本来自包__init__；torch/scipy依赖；本轮仅固定源目录插入当前进程sys.path，无安装全局包。",
    "torchdiffeq/__init__.py": "自报版本0.2.5不足以唯一标实现，另固定Git提交；导出odeint/adjoint/event/dense。",
    "torchdiffeq/_impl/__init__.py": "导入求解与adjoint入口；导入不算所有实现通读或执行信用。",
    "torchdiffeq/_impl/fixed_grid.py": "Euler1、中点2、Heun2两阶段；RK4调用3/8助手；f0由入口求值后传下去。",
    "torchdiffeq/_impl/solvers.py": "固定网格与输出网格分离；cubic每输出点额外f1，不能简单N乘阶段；event分支未执行。",
    "torchdiffeq/_impl/dopri5.py": "六个新阶段加可复用f0；误差系数与插值系数分开，不能假定接受步才计费。",
    "torchdiffeq/_impl/odeint.py": "求解器注册/输入归一/tuple恢复；事件和dense已读未执行；所有求值由入口包装计数。",
    "torchdiffeq/_impl/rk_common.py": "拒绝时不推进状态仍消耗函数评估；first_step省一次初步选取；_advance可越过输出终点后插值；隐式类已读未采用。",
    "torchdiffeq/_impl/misc.py": "张量默认RMS、tuple混合范数；逆时钟改t与函数符号；扰动/类型转换及回调转发；误差范数受批组织影响。",
    "torchdiffeq/_impl/interp.py": "四阶多项式插值在已有区间内取输出，不额外求网络；源系数存储顺序与说明标签分开核。",
}


def file_rows(manifest, notes):
    rows = []
    for f in manifest["files"]:
        name = f.get("upstream_path")
        if name not in notes:
            continue
        assert ident(f["path"])["sha256"] == f["sha256"]
        rows.append({"source": ident(f["path"]), "upstream_path": name, "lines_read": [1, f["lines"]],
                     "status": "full_selected_text_read", "observation": notes[name]})
    assert len(rows) == len(notes)
    return rows


sdmanifest = json.loads((ROOT / "research/manifests/multimodal-flow-sd3-solvers-v1.json").read_text(encoding="utf-8"))
odemanifest = json.loads((ROOT / "research/manifests/multimodal-flow-ode-runtime-v1.json").read_text(encoding="utf-8"))
sdrows = file_rows(sdmanifest, sd_notes)
oderows = file_rows(odemanifest, ode_notes)
report = {
    "recorded_at": datetime.now(timezone.utc).isoformat(), "scope": "manual observations after actual text/page/source reading",
    "SD3_paper": {"version": "ICML2024 PMLR235 esser24a formal PDF", "source": sdmanifest["files"][0],
                  "pages": paper_rows, "full_paper_text_and_images_read": True,
                  "text_tools": ["b61fde (pages1,2,4,5; page3 was truncated)", "239791 (page3 repair and pages6-8)",
                                 "d6dfa5", "6863af", "0d228f", "41b880", "0ce2d0"],
                  "arxiv_v1_full_read": False, "selected_example_images_are_project_results": False},
    "Guide_new_pages": guide_rows, "Guide_new_text_tool": "a8f596",
    "Guide_cumulative_read_pages": [1, 2, 3] + list(range(11, 16)) + list(range(25, 35)) + list(range(71, 76)),
    "Guide_cumulative_count": 23, "Guide_full_paper_read": False,
    "SD3_code": {"commit": sdmanifest["commit"], "files": sdrows, "lines": sum(x["lines_read"][1] for x in sdrows),
                 "text_tools": ["a09ba3", "ce2d17", "ff63cd", "f81724"],
                 "whole_repository_read": False, "not_read": ["other_impls.py and tokenizer internals", "weights and model cards", "external dependencies"]},
    "ODE_code": {"commit": odemanifest["commit"], "files": oderows, "lines": sum(x["lines_read"][1] for x in oderows),
                 "text_tools": ["758b03", "9411fc", "ad62d7", "2ee806", "f80451"],
                 "whole_repository_read": False, "acquired_file_count": 23,
                 "not_read": ["ten other acquired source files", "README images", "FAQ/examples/tests"]},
    "prior_Guide_code_reinspection_tool": "57ad70 (no new full-text credit)",
    "bounded_execution": {"first_tool": "4cca37/f57ebc", "first_report": ident("labs/111-flow-matching/results/a-solvers-sd3-v1.json"),
                          "first_passed": 15, "first_failed": 1, "readback": "7090a1 all case results and failure trace",
                          "targeted_tool": "47b7bd", "targeted_report": ident("labs/111-flow-matching/results/a-likelihood-fp32-v1.json"),
                          "targeted_passed": 1, "targeted_readback": "6e5647", "failure_preserved": True,
                          "runtime_source_only_import": True, "global_install": False, "learned_weights": False,
                          "optimizer_updates": 0, "GPU": False, "SD3_sampler_CUDA_autocast_removed_for_toy_CPU": True},
    "new_Datawhale_credit": False, "historical_author_experiments_reproduced": False}
assert len(paper_rows) == 28 and len(guide_rows) == 5
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"paper_pages": 28, "Guide_added": 5, "Guide_total": 23,
                  "SD3_files": len(sdrows), "SD3_lines": report["SD3_code"]["lines"],
                  "ODE_files": len(oderows), "ODE_lines": report["ODE_code"]["lines"]}))

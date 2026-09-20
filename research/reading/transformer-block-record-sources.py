"""Serialize the explicitly recorded reading scopes; never infer reading from downloads."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
items = [
    ("layernorm-v1", "partial", "物理1—4页全部文字；2页图像；5—14页未读", ["式3按H个隐藏特征求方差", "RNN逐时间步统计，gain/bias跨步共享"], "把统计轴讲清再介绍参数；605采用三维手算", "理论式略去eps；5.2.1只读到p4末，几何分析未完成"),
    ("rmsnorm-v1", "partial", "物理1—4页全部文字；3、4页图像；5—14页未读", ["式4无中心化", "式6需正缩放，eps工程实现削弱严格不变性"], "同输入与加10反例区分LN和RMS", "原文式5含后续bias，不能误称所有RMS网络无bias；速度实验未核"),
    ("prenorm-v1", "partial", "物理1—5页文字；2、4、5页图像；6—17页未读", ["图1/表1 Pre-LN残差内归一化和最终LN", "p5单头及Q/K零初始化的理论条件"], "零子分支检验比位置名称更直观", "梯度条件上界不等于任意模型保证；不泛化取消warmup"),
    ("residual-v3", "partial", "物理1—4页文字；2、3页图像；5—15页未读", ["式3—5恒等跳线与加法后的恒等条件", "式8非恒等skip再次引入导数乘积"], "用F=-x演示直接梯度项仍可能抵消", "视觉实验不能当语言模型性能证据；变宽unit不严格满足恒等推导"),
    ("glu-v1", "full_text_read", "物理1—5页全部文字和页面图像，表1—4、脚注、结论和参考文献；外链未继续阅读全文", ["式6 SwiGLU三矩阵、逐项相乘", "3072到2048匹配预算", "表1是log-PPL，短4次长训练不是同样4次"], "先拆gate/up/down再算预算；指出不同任务没有统一冠军", "T5去噪与微调，非纯decoder next-token；预训练dropout差异影响跨论文比较"),
    ("nanogpt-model", "partial", "固定提交model.py第1—204行；重复前批部分范围作为核查；205行以后未读", ["LN eps1e-5、两次Pre-Norm残差、4C GELU", "wte/wpe、head共享、最终LN", "forward接收已错位targets，推理只投最后位置"], "把完整decoder数据流逐模块映射到实际源码", "旧注释不代表PyTorch2.8限制；SDPA可用不等于必用CUDA FlashAttention；未执行上游代码"),
    ("torch-layernorm", "full_text_read", "PyTorch2.8官方API主文章：签名、公式、轴、参数、形状、全部示例；不含导航与链接目标", ["最后normalized_shape维，biased variance", "train/eval当前输入统计，bias可关闭"], "明确eps在根号内、C而非C-1", "未读底层C++ kernel；同站其他文章未计全文"),
    ("torch-rmsnorm", "full_text_read", "PyTorch2.8官方API主文章：签名至reset_parameters条目，含公式、轴、参数、形状、示例", ["eps=None为finfo(input dtype).eps", "只有weight，无bias参数"], "对照实验显式相同eps", "未读底层kernel；不能把默认eps当固定1e-5"),
]
records = []
for label, status, scope, knowledge, writing, caveat in items:
    source = json.loads((root / f"research/manifests/transformer-block-{label}.json").read_text(encoding="utf-8"))
    records.append({"source": label, "url": source["url"], "sha256": source["sha256"],
                    "date": "2026-09-20", "status": status, "read_scope": scope,
                    "knowledge_points": knowledge, "writing_observations": writing,
                    "technical_caveats": caveat, "course_mapping": ["605", "606", "lab28"]})
source = json.loads((root / "research/manifests/multihead-position-attention-v7.json").read_text(encoding="utf-8"))
records.append({"source": "attention-v7-reuse", "url": source["url"], "sha256": source["sha256"],
                "date": "2026-09-20", "status": "partial", "read_scope": "复用已记录v7物理3—6、8—9页文字图像；本批不重复计新阅读",
                "knowledge_points": ["原始encoder-decoder与交叉注意力", "postnorm/ReLU与本教学模型不同"],
                "writing_observations": "解释decoder-only的组成，避免把本小模型称原论文完整机器翻译复现",
                "technical_caveats": "仍是原v7局部阅读状态；其余页未补读", "course_mapping": ["606"]})
destination = root / "research/reading/transformer-block-source-records.jsonl"
destination.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in records), encoding="utf-8")
print(f"Recorded {len(records)} explicit scopes")

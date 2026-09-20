"""Materialize notes only for passages actually read, with their frozen hashes."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
manifest_dir = ROOT / "research/manifests"

def manifest(name):
    return json.loads((manifest_dir / f"attention-{name}.json").read_text(encoding="utf-8"))

paper = manifest("attention-is-all-you-need-v1")
# Individually authored observations from the actual page text + rendered image reads.
notes = [
    (1, "摘要任务是序列转换及WMT14翻译；28.4/41.0是作者报告。", "从已知问题进入架构，不能将2017当注意力发明年。"),
    (2, "RNN同序列递推限制位置并行；原有attention与RNN兼容。", "明确训练位置并行、样本并行、生成顺序三个范围。"),
    (3, "encoder-decoder图1、六层postnorm、右移目标嵌入与mask；式1单头缩放点积。", "图不是现代decoder-only图；标签移位和mask要同时讲。"),
    (4, "图2分数/缩放/mask/softmax/V及多头投影；h8dk64。", "v1多头式漏输出W^O但图有Linear；缩放正文没有后版iid方差脚注。"),
    (5, "decoder允许自身及此前；非法分数负无穷；逐位置FFN、共享Embedding、正弦位置。", "FFN正文2048与表3base1024冲突；不当成统一配置照抄。"),
    (6, "表1比较算量/顺序操作/最长路径；En-De450万句对、37000BPE。", "注意力O(1)路径不是O(1)总成本；表忽略投影等其它运算。"),
    (7, "8P100；base100k步12h与big300k步3.5天；Adam/warmup/dropout/标签平滑。", "label smoothing伤PPL却改善BLEU，指标与任务表现需分开。"),
    (8, "表2作者FLOPs估计；checkpoint平均与beam4；表3另用dev不平均。", "不能混比测试集主结果与开发集消融；单头降0.9BLEU有条件。"),
    (9, "完整核表3头数/宽度/正则和表4parsing；PPL按wordpiece。", "表3base d_ff1024、正文2048及C行参数对照存在不一致；记录而不私订。"),
    (10, "结论把减少生成顺序依赖列未来工作；参考1—14有Bahdanau/LSTM入口。", "列入参考不代表本批读过引用原论文；注意力与Transformer起源区分。"),
    (11, "参考15—33包括Luong、BPE、seq2seq、MoE、dropout、label smoothing。", "这一页是书目，不能新增这些原文全文已读状态。"),
    (12, "参考34—36，图像核实排版大空隙而非缺页。", "下载页数完整；参考外链仍未追读。"),
    (13, "图3只显示making查询，在encoder第5层读远处more/difficult，多色多头。", "这是双向encoder示例，不可用来证明decoder因果mask；相关图不等于因果解释。"),
    (14, "图4上部head5全图，下部its在head5/6的尖锐连线分别通Law/application。", "原文apparently说法保留证据强度，没有做干预试验。"),
    (15, "图5绿色与红色两个encoder第5层头呈不同结构模式。", "不凭一例定义普遍语法头，不移植原句或图到原创实验。"),
]
records = []
for page, points, caveat in notes:
    records.append({"source": "Attention Is All You Need", "version": "1706.03762v1",
                    "url": paper["url"], "sha256": paper["sha256"], "status": "full_text_read",
                    "read_scope": f"Physical page {page}/15: complete extracted text and rendered page image",
                    "knowledge_points": points, "technical_caveats": caveat,
                    "course_mapping": ["course-sequence-models", "course-causal-attention"]})
for name, status, scope, points, caveat in [
    ("nanogpt-model", "partial", "model.py lines1-90 including complete CausalSelfAttention class lines29-77; remaining GPT methods not reread",
     "Fused QKV linear split, B/H/T/D reshapes, SDPA and manual scale-mask-softmax-V, output projection.",
     "flash variable tests API existence not actual chosen kernel; own lab omits heads/dropout/output projection."),
    ("pytorch-rnn-2.8", "full_text_read", "Complete cached API article: definition, recurrence, reference forward, arguments, shapes, initialization, notes, final example; no linked internal sources",
     "Same-layer previous-time hidden state; parameters shared across sequence, input/output/hidden shapes distinct.",
     "Weight storage uses transposes; two biases can combine for one-layer arithmetic. Document previous-layer wording requires care."),
    ("pytorch-sdpa-2.8", "full_text_read", "Complete cached API article: reference code, masks, dropout, backends, shapes, GQA, numerical notes, examples; no linked internal kernels",
     "Bool True is allowed; float masks add to scores; dropout_p explicit; scale1/sqrt(E); value width may differ.",
     "Non-square causal mask is upper-left aligned; no cache-offset generalization. GPU backend speed not tested."),
]:
    source = manifest(name)
    records.append({"source": name, "url": source["url"], "sha256": source["sha256"],
                    "commit": source.get("commit"), "status": status, "read_scope": scope,
                    "knowledge_points": points, "technical_caveats": caveat,
                    "course_mapping": ["course-sequence-models", "course-causal-attention"]})
destination = ROOT / "research/reading/attention-source-records.jsonl"
destination.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8")
print(f"Recorded {len(records)} individually scoped actual reads.")

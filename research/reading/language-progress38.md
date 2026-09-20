# 第38批：base PDF 321—370

新增50物理页全文与视觉，累计文字1—370/600、视觉4—370，仍partial。6段详细笔记追加language-base-pdf-segments.jsonl；1557路径总数不变。完整静态复核C8 Trainer/early_stop/logger/05_train及C11 Pythia、数据生成、Qwen测试三Notebook。

更正影响范围：普通CE训练入口直接用PyTorch，37批发现的pad分母问题只在NerLoss默认分支。早停在持平时重置，checkpoint未恢复随机数和早停状态。AdaLoRA文字称不确定性低更重要，却前文用乘积评分；图11-9的Wf2多为低秩，不支持两个FFN都更高的结论。LoRA/QLoRA参数、速度及性能结果应带原实验条件，不能当普遍保证。

Pythia单条训练名句续写不能证明微调泛化；Qwen教师改写14问得到183条主要增加表达变体，需按来源组划分。PDF标题regex与Notebook不同，源码格式解析不在重试内。可支撑本书PEFT推导、量化资源、合成数据、基线与续训验收章节。未执行模型、API或训练。

下一段371起，补完Qwen微调后继续后续章节。引用原论文只计入口，尚须独立原文核查。

# 单独打分与联合比较的同题核对

固定 OpenAssistant/reward-model-deberta-v3-base 的发布权重、配置、分词器和完整模型卡。卡片用 tokenizer(question, answer) 编码，再读取分类器的原始 logit。卡片 WebGPT、Summary、SyntheticGPT 三列下，base 行分别是 59.07、66.84、99.85，均为作者报告的验证划分结果。正文把最后一列较高的表现与潜在表面模式联系起来，未证明具体原因。没有把这三个数字套给本书两道题。[固定模型卡](https://huggingface.co/OpenAssistant/reward-model-deberta-v3-base/blob/7dab4156e63944834c3aae169c3fe83955672cff/README.md)

CPU float32 上，按 Lab187 的八份相同英文原文逐条打分，又按每道题四条填充成批打分。模型含 12 层、宽度 768，只有一个标签 REWARD。最后一层首个位置过池化层线性变换和 GELU，再过最终线性层，八条复算值与单条原始输出完全相同。批量与单条最大绝对差为 0.00000358 以内，独立从 tokenizer.json 编码所得非填充编号逐条一致。加载器没有缺失、多余或形状不匹配参数。[发布配置](https://huggingface.co/OpenAssistant/reward-model-deberta-v3-base/blob/7dab4156e63944834c3aae169c3fe83955672cff/config.json)

两题十二对非自比比较中，OpenAssistant 的单条分之差与 PairRM 正反方向的平均优势，在杯子 C/D、维修台 A/C 和 B/C 上异号。后两项均涉及擅自加地点的 C。另九对同号也不能代替逐项检查事实与指令。模型分差的数值没有共同量尺，此处仅比较方向。详 research/scalar-reward-v1/comparison.json。

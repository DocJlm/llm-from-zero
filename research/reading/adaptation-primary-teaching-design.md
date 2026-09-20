# 第十编 LoRA / QLoRA：后续制作建议（尚未创建章节或Lab）

2026-09-20，依据两篇完整原论文及固定代码必要范围。论文台账 `adaptation-primary-lora-reading.jsonl`、`adaptation-primary-qlora-reading.jsonl`；源码台账 `adaptation-primary-code-reading.jsonl`。本文件仅设计，具体100x编号待根代理统一安排。

## 依赖与章节分工

先修应包含：已发布矩阵乘法/梯度与链式法则；nn.Module/参数冻结；训练与eval/dropout；有效token分母；检查点完整恢复；本编SFT的数据格式和回答loss mask。不要在LoRA章节首次悄悄引入全部SFT概念。

建议一章“只改一小部分参数：把任务变化写成低秩增量”：

1. 中文学习助手同一基座需要两种反馈语气。全量副本与每任务小增量的存储问题；不假设它们训练后效果相同。
2. 从W0[3,4]、x[4]、A[2,4]、B[3,2]手算两个分支；增量参数14，原矩阵12，直接告诉读者小矩阵时LoRA反而可能参数更多，低rank须相对维度讨论。
3. 维度推广到r(k+d)与dk；方阵节省条件r<d/2。GQA非方阵/fusedQKV按矩阵真实尺寸枚举，解释target_modules是结构选择，不是神奇字符串。
4. 从上游g推dA/dB/dx；随机A/零B首步为什么A没动；两因子都零为什么卡住；frozen W0仍传输入梯度。
5. alpha/r、rank、dropout三个变量分开；rank上限不等于模型能力排序。论文r1例与QLoRA all-linear r64来自不同任务/预算/超参，不能以一篇推翻另一篇。
6. 无dropout同任务merge等价；训练dropout、换adapter、bias和完整保存/恢复；指出PEFT与loralib版本行为有区别。
7. 读表时比较训练参数、训练预算、验证选择、指标波动。保留基座+adapter，不把adapter体积当完整部署占用。

建议下一章“让基座省些内存：4bit保存怎样接上反向传播”：

1. 仍是上一张固定W0，先把一个数映射为16个代表值之一。NF4索引/码本/scale/4bit打包一一对应；不用先堆量化术语。
2. 明确W_hat是反量化近似，不等于原W0；y=W_hat x+sBAx的浮点计算与梯度。基础码固定、只学A/B。
3. 64权重一scale；二次量化scale：写出.5→.126953bit的算式、offset与尾块。小张量DQ可能更贵，理论渐近账≠实际峰值。
4. BF16/FP16/FP32不是NF4的另一个名字。参数、梯度、Adam32状态、激活、临时解量化、workspace、KV分别列账；训练通常use_cache=False，不把推理KV缓存默认加入每种训练方法。
5. 分页只谈状态驻留和CPU/GPU传输，不虚构速度或OOM保证。gradient checkpointing改变激活保存/重算，与量化和LoRA分别组合。
6. 原文表3/4/限制段：小规模全量对照，大规模LoRA对照；65B48GB必须带作者长度/batch/方法背景；99.3%只作指定评测解释。
7. 实践选择：CPU机制验证；有合适GPU后才采用固定依赖、基座许可和小模型SFT。不开收费云；旧脚本不能直接当当前安装教程，编写时另核当前兼容矩阵。

完整模型微调效果、量化感知训练QAT、GPTQ/AWQ、DoRA/rsLoRA/LoftQ等未作为本批已读内容；后续若采用须单独补一手资料，不能用方法名填充深度。

## 可复用的原创CPU机制实验

### A. LoRA梯度与保存模式

主fixture直接从已运行research probe发展：CPU float64，X[2,4]、W0[3,4]、A[2,4]、B[3,2]，scale1.5，独立G[2,3]。先用L=sum(Y*G)让梯度手算明确，无隐藏mean；进入SFT后换成有效目标CE总和/有效token数，但别混两种分母。

oracle用标准库三重求和，分别验证22个X/A/B标量的中心差分；对W0不设参数梯度，X梯度必须非零。固定非零A/B验证eval merge；零B验证A首步0/B非零；双零反例；固定dropout掩码验证训练态不能无条件merge。固定W0、A/B、scale、dtype、target全名保存在状态中。新对象重载需分别测adapter-only+原base、完整未merge、完整已merge部署产物，禁止base已merge又自动合并一遍。

额外值得做的target布局小fixture：一个d=4的fused QKV[12,4]，启用Q/V各r=1，参数16；K增量应严格0。另做GQA Q[8,8]/K[4,8]/V[4,8]/O[8,8] r2，按r(in+out)逐项32+24+24+32=112；用独立列表计算oracle。所有target应唯一，不重数tied参数。无需搭整台Transformer或训练能力曲线。

### B. NF4码本、存储与反传

采用附录E完整16值、block64，固定包含0/端点/正负/奇数尾项的数据。实现nearest-code教学规则、明确tie选较低索引；高半先值/低半后值、odd尾项补0码7，解码按原长度截去padding。独立oracle穷举16候选最小误差，不照搬CUDA二叉分支当唯一验证。

覆盖全零块（explicit scale0处理）、非有限拒绝、多个block和尾块，检查误差、形状、字节数。把W_hat设固定，重复A/B/X梯度检查，量化编码无梯度。比较W_hat+delta和Q(W0+delta)解码，两者一般不同；这回答“QLoRA训练完随便merge回4bit是否完全一样”。只量化重建误差，不由一个MSE或tiny loss推模型能力保持。

DQ机制若扩展：用固定、明确说明的8bit动态码本（官方0.40.0必要实现已读）或仅做字节账；不能偷偷用现代E4M3再宣称复现原实现。若实现DQ，先固定多组不相同scale，否则全相同scale会让去均值后全0、掩盖误差；分开记录权重量化误差与scale再量化增量。当前probe只算DQ存储，没有伪称实现该量化器。

### C. 条件完整的资源表

公式：M≈4.126953125 Nq/8 + bf Nfloat + ba Nadapter + bg Nadapter + 8 Nadapter（明确Adam32双状态）+ 可选master + activation + transient + workspace。前两项只描述冻结base。将activation/transient未知项保留范围与实验变量，不能把相加的静态权重账叫峰值显存。

表中分别列context、microbatch、有效token、gradient accumulation、dtype、optimizer、checkpointing、target/r。CPU只复算元素和字节。GPU实测和paged迁移速度留有设备后验证，不设置伪硬件曲线。

## 已完成的研究算术，不是未来实验成绩

`research/adaptation-primary-probe.py` 与 `research/reading/adaptation-primary-probe.json` 已真正运行：22元素差分最大2.662e-10、独立解析梯度最大1.111e-16，merge差1.666e-16；固定dropout反例差1.7109375，量化再merge反例矩阵最大差.10447175。NF4小矩阵MSE .0002876825只属于给定12个数。无训练、无预训练权重。

DQ权重+scale预算渐近4.126953125bit；N3时独立scale方案6B、DQ11B（offset与尾块占比高），65B时约36.5625GB→33.531494148GB；这是单大张量简化账，排除码本/框架/非量化层/adapter等。GPT3 QV r4精确18,874,368个参数、BF16 36MiB。LLaMA7B假设32层d4096/f11008，7矩阵全部r64为159,907,840 adapter参数；这是指定形状的推算，不能用来强行纠正图6的另一个配置。

## 当前未完成与禁止外推

本批未做任何SFT质量比较、低rank拟合训练、NF4 GPU kernel运行、BF16梯度实测、分页、真实显存/速度或作者模型复现。没有新建课程稿、Lab编号和公开页面。实际sources与计算可供根代理审读后决定制作范围。

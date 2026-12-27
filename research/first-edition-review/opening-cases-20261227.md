# 第 103、104、106、108 课逐篇复读

以私有作者 `8c338fe4a45e65bb25ebebfa406c66bdd781e636` 为起点。逐篇读过这四份完整 Markdown，含题目、示范、表格和答案。103、104、106 随后有正文修改。108 的原稿保留。[本次程序](opening-cases-20261227.py)与[复算记录](opening-cases-20261227.json)中的页面摘要对应修改后的版本。来源核查限于下文列出的段落和文件，没有新增四篇论文通读记录。

## 103 · 哪里读问题，哪里算分

[从基础模型到助手](../../docs/zh-cn/course/01-understanding-models/from-base-to-assistant.md)最容易引起误解的地方是“只训练助手回答”。初学者可能把它理解为在输入里删掉用户问题。改用三个预测位置分别写出刚读到什么、接下来要猜什么和是否计分，同时明确切块与标记是为演示指定的。把选择哪些位置计分与选择哪些参数可以更新区分开来，补上 LoRA 的中文和英文名称。

按示范顺序给三列分数，三个候选依次用“助手开始”“80”“%”表示。人为给定第 2 行正确项概率 0.75，第 3 行正确项概率 0.5。CPU 计算交叉熵时忽略第一行，平均损失为约 0.490415。只改第一行输出分数，损失不变。去掉忽略标记后，同一个改动会改变结果。第一行**输出分数**的梯度为零，不代表在一个真实的因果模型里问题部分使用的共享参数没有梯度。此处只检查损失和对分数的求导。

材料依据为 [TRL 助手消息与模板条件](https://huggingface.co/docs/trl/sft_trainer#train-on-assistant-messages-only)、[PEFT 定义](https://huggingface.co/docs/peft/index)及 [LoRA 方法摘要](https://arxiv.org/abs/2106.09685v2)。另复核 [InstructGPT 摘要](https://arxiv.org/abs/2203.02155v1)、[DPO 第三版摘要与日期](https://arxiv.org/abs/2305.18290v3)和 [R1 的训练顺序](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#2-model-summary)。课中第一对偏好回答并未提供难度匹配的质量评测，验证器的奖励也只涉及最终值。

## 104 · 两条路为何会得到同样的旧资料

[手册练习](../../docs/zh-cn/course/01-understanding-models/prompt-retrieval-finetuning.md#handbook-budget)以前把查到 v2 后答错时间放在“生成没有忠实使用材料”一行。检索返回值、实际输入、原始输出和界面显示之间还可能丢内容。现在将四处都列出来，并说明前面答疑格式示例里的教室不能用来答讲评地点。

| 顺序 | 50 格 | 56 格 | 70 格 |
| --- | --- | --- | --- |
| v1、v2、报名 | v1、报名 | v1、v2 | 三份都进 |
| v2、v1、报名 | v2、报名 | v2、v1 | 三份都进 |
| v1、报名 | v1、报名 | v1、报名 | v1、报名 |

第一行和第三行在 50 格时得到完全相同的两段资料。只比较模型收到的文字，找不出是哪一步出了问题。[规则](../../docs/.vitepress/theme/utils/handbook-context.mjs)只按给定顺序放整段。[测试](../../tests/handbook-context.test.mjs)检查预算恰好放满、差一格、缺失和状态隔离。三种顺序各试 0 至 71，另拒绝负数、小数和非数字等。没有对任何真实分词器、检索服务或生成模型报出效果。

核对了 [RAG 原始摘要](https://arxiv.org/abs/2005.11401)和 [Transformers 的文档编号与上下文输入](https://huggingface.co/docs/transformers/model_doc/rag)，以及 [R1 固定版文件提示模板](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#official-prompts)。以上放入规则由本书设定。

## 106 · 型号、激活路径和要保存的权重

[模型规格](../../docs/zh-cn/course/01-understanding-models/model-size-and-openness.md#qwen-weight-bytes)原文已有八选二的教学模型，但开头提出的真实两种型号还需翻到别处才能对照。补入同一精度下两份权重的载荷与分片数，按[实际分片头](qwen-weights-20261227.md)核对。还把“梯度表示调整方向”改回参数变化对损失的局部影响，保留更新规则决定具体步长和方向的区别。

[Qwen3 首发表](https://qwenlm.github.io/blog/qwen3/)和 [30B-A3B 模型卡](https://huggingface.co/Qwen/Qwen3-30B-A3B/blob/ad44e777bcd18fa416d9da3bd8f70d33ebb85d39/README.md)分别支持近似型号和激活说明。复查 [OSI 的数据说明要求](https://opensource.org/ai/open-source-ai-definition)与 [Transformers 存储分项](https://huggingface.co/docs/transformers/main/en/model_memory_anatomy)。没有为某个发布者做开源认证，未由参数数值推算真实运行时间。Lab24 的 16 项测试另行通过。

## 108 · 用同样的两行数据换三种步长

[学习与设备](../../docs/zh-cn/course/01-understanding-models/choose-learning-route.md#rate-comparison)给了足够条件重建这次对照。两条记录的均方误差为 5(w−2)²/2，导数为 5(w−2)。初值 0，学习率 η，第 t 步后的参数为 2[1−(1−5η)ᵗ]。用有理数独立计算，再调用 Lab01 的命令行三次，逐步核参数、损失、梯度和最终输出。

| 学习率 | 第一步 w | 第四步 w | 输入 3 的预测 |
| ---: | ---: | ---: | ---: |
| 0.1 | 1 | 1.875 | 5.625 |
| 0.2 | 2 | 2 | 6 |
| 0.5 | 5 | −8.125 | −24.375 |

两个 8 GB 设备各保留全量 10 GB 权重时均装不下。均分后每个设备平时只留 5 GB，并不能推知临时收集时的峰值。核对[主机与设备之间的数据传输](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html#data-transfer-between-host-and-device)、[PyTorch 缓存分配器](https://docs.pytorch.org/docs/2.9/notes/cuda.html#memory-management)、[数据并行](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)和[全分片训练](https://docs.pytorch.org/docs/2.9/distributed.fsdp.fully_shard.html)的相关说明。这里实跑的是 CPU 上的一个参数，设备示例只做算术。

在保留相应版本和依赖的仓库根目录执行下列命令。复算程序使用已经核对过的分片记录，不联网下载张量。

```powershell
python -B -X utf8 research/first-edition-review/opening-cases-20261227.py
python -B -X utf8 labs/24-qwen3/check_examples.py
node --test tests/handbook-context.test.mjs
```

# 人工智能附录的十篇译本与实算边界

2026-12-10。沿用 datawhalechina/easy-vibe 的[来源和文件清单](../manifests/datawhalechina--easy-vibe.json)、上游许可记录和本地快照 `130e9b75b28b524e8cc74e615fd9733a4e2b330d`。与 `b870c50e0` 时的[待核清单](../reading-audit-20261108/text-queue.json)逐条比对仓库、提交、路径和 blob，移出 79 条，队列由 613 条降至 534 条。下列译本均是已有简中通读篇目的重复版本，本次只作选段对读，独立通读计数仍为 1,287。

| 各版范围与观察 | 简中通读记录 | 译本数 | 选读非空行位置 | 文件与行结构 |
|---|---|---:|---:|---|
| [智能体与工具](easy-vibe-ai-ai-agents-20261210.jsonl) | [03 第 2 行](easy-vibe-root-03.jsonl#L2) | 9 | 324 | [核验](easy-vibe-ai-ai-agents-20261210.json) |
| [能力词典](easy-vibe-ai-ai-capability-dictionary-20261210.jsonl) | [dictionary 第 1 行](easy-vibe-root-dictionary.jsonl#L1) | 8 | 182 | [核验](easy-vibe-ai-ai-capability-dictionary-20261210.json) |
| [人工智能简史](easy-vibe-ai-ai-history-20261210.jsonl) | [03 第 6 行](easy-vibe-root-03.jsonl#L6) | 9 | 98 | [核验](easy-vibe-ai-ai-history-20261210.json) |
| [AI 原生应用](easy-vibe-ai-ai-native-app-design-20261210.jsonl) | [02 第 2 行](easy-vibe-root-02.jsonl#L2) | 7 | 119 | [核验](easy-vibe-ai-ai-native-app-design-20261210.json) |
| [智能体协议](easy-vibe-ai-ai-protocols-20261210.jsonl) | [02 第 4 行](easy-vibe-root-02.jsonl#L4) | 9 | 180 | [核验](easy-vibe-ai-ai-protocols-20261210.json) |
| [上下文工程](easy-vibe-ai-context-engineering-20261210.jsonl) | [03 第 1 行](easy-vibe-root-03.jsonl#L1) | 7 | 278 | [核验](easy-vibe-ai-context-engineering-20261210.json) |
| [大语言模型原理](easy-vibe-ai-llm-principles-20261210.jsonl) | [首批 第 2 行](easy-vibe-root.jsonl#L2) | 7 | 259 | [核验](easy-vibe-ai-llm-principles-20261210.json) |
| [多模态模型](easy-vibe-ai-multimodal-models-20261210.jsonl) | [03 第 5 行](easy-vibe-root-03.jsonl#L5) | 7 | 190 | [核验](easy-vibe-ai-multimodal-models-20261210.json) |
| [神经网络](easy-vibe-ai-neural-networks-20261210.jsonl) | [首批 第 4 行](easy-vibe-root.jsonl#L4) | 7 | 112 | [核验](easy-vibe-ai-neural-networks-20261210.json) |
| [提示词工程](easy-vibe-ai-prompt-engineering-20261210.jsonl) | [02 第 3 行](easy-vibe-root-02.jsonl#L3) | 9 | 261 | [核验](easy-vibe-ai-prompt-engineering-20261210.json) |

选读记录合计 2,003 个非空行位置，包含不同语言版本重复的代码。展示合并连续空白，相同行用首次展示的内容对照。`reviewed_nonempty` 给出每版登记的原行号，`observation_lines` 是对应观察的主要依据。程序检查不增加阅读计数。上游组件、未登记的其余译文和外链不计通读，没有执行上游提示、示例代码或云端服务。

[复核程序](easy_vibe_ops_review.py)核文件长度、SHA-256、Git blob 与历史台账。简史的标题位于前置信息之后，提示词篇还在四反引号的外层围栏内嵌三反引号，内层不能提前关闭外层。结构差异记录比较行的种类，未按句判定翻译质量。

能力词典尤需小心。简中、英文、阿拉伯文各有 63 个一级或二级标题，德文 5 个，西文 3 个，法、日、韩、越文各 2 个。后四者仍能在正文前部找到情感分类和目标检测段。为此另按原顺序抽取三字符以上、含内部大写字母或数字等特征的拉丁字串，用 SequenceMatcher 对位。简中有 1,946 个位置，各版匹配到其中 1,358 至 1,905 个。词语重复、大小写和标题缺失都会影响这一数值。保留每百项的首末行对与全序列摘要，仅辅助辨认同源正文，不能换算成翻译覆盖率。

## 从调用计划到参数

智能体篇有些译文改了示例句，取城市的方法仍依赖关键词前的文字。英文问句把城市放到后面，日文的前缀还带着助词。规划示例即使进入分支，直接调用时也只传入计划所列的参数。把前一步输出放入列表后，若不去读列表并选择字段，就不会凭空把占位字符串替换成结果。[第 1511 节](../../docs/zh-cn/course/15-applications/agent-control-loop.md#bind-result)改用本书自己的工具与请求，另见[从读者包复跑的证据](../first-edition-review/bind-result-data.json)。

上下文示例写保留十轮，切片实际取末十个元素。若每轮是两条消息，自编十二轮输入只会留下第八至十二轮。再假定未缓存的整轮费用是 100 单位，重复输入占 70 且全命中，这部分费用减九成，其余 20 与 10 不变，则新费用为 37。实际单位需要先核对，选段中有按字、词或 token 表述的差别。未采用上游价格作为报价。

## 一张分词表，至少要查两件事

[分词核验脚本](easy-vibe-ai-tokens-20261210.py)先按 [tiktoken 0.12.0 的模型名称映射](https://github.com/openai/tiktoken/blob/0.12.0/tiktoken/model.py)确定本次用 `cl100k_base`。核本地词表 SHA-256，再按每个编号还原单项字节，与该行标出的文字比较。然后从输入重新编码，核完整编号序列和所有字节的往返。[逐版结果](easy-vibe-ai-tokens-20261210.json)还记录了输入散列。

| 例句后半段 | 保留空格后换行 | 保留空格、反斜线和字母 n | 去掉空格后换行 |
|---|---:|---:|---:|
| 简中原文和德、西、日、阿、越译本的简体句子 | 20 | 21 | 19 |
| 繁中 | 21 | 22 | 20 |
| 韩文 | 26 | 27 | 25 |

这些版本的表都列了同一组 16 个编号。每版都有 7 项的编号还原字节与标示内容不符，三种输入解释也都没有得到原表那串编号。例如编号 171 只给出一个十六进制字节 EF，不能单独表示完整的全角叹号。假设拆字的段落另算，单独编码“今”得到一个编号 37271。这里严格限于指定编码和输入，不推断服务端版本或账单。读者可接着看[分词与 BPE](../../docs/zh-cn/course/05-text-language/tokenizers-and-bpe.md)。

## 两组 CPU 对照

[程序](easy-vibe-ai-cpu-20261210.py)与[输出](easy-vibe-ai-cpu-20261210.json)使用 PyTorch 2.9.1+cpu。按[分块操作说明](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.unfold.html)处理三通道坐标编号张量，宽高均为 224，无重叠、无填充。另用变形和换轴逐项比对，逆向折叠可恢复全部 150,528 个值。

| 块边长 | 网格 | 位置数 | 每块原始值 | 选列到 768 维后 |
|---|---|---:|---:|---|
| 16 | 14 × 14 | 196 | 768 | 维数相同 |
| 14 | 16 × 16 | 256 | 588 | 增加 180 维 |

选列矩阵只检查形状和顺序，输入没有物体内容，不能据此判断模型学会了视觉表征。另见[第十六编的视觉序列](../../docs/zh-cn/course/16-multimodal/visual-sequences.md)。

标量例用损失 `(ReLU(2w) - 1)²`。当 w 为 1，[反向传播](https://docs.pytorch.org/docs/2.9/generated/torch.Tensor.backward.html)给出梯度 4，权重仍为 1。执行一次学习率 0.125、无动量也无权重衰减的 SGD 后，权重才变成 0.5，损失变成 0。当 w 为 −1，起始损失同为 1，梯度却为 0，执行相同更新后损失仍为 1。对应[训练一步](../../docs/zh-cn/course/04-neural-networks/training-step.md)。

## 三项定点回查

- 简史里 2022 年 11 月的表述容易误读成首次提出 RLHF。[InstructGPT 论文](https://arxiv.org/abs/2203.02155)在 2022 年 3 月 4 日已提交，摘要介绍了人类示范和偏好反馈。[ChatGPT 的发布说明](https://openai.com/index/chatgpt/)日期为 11 月 30 日，并说明方法与 InstructGPT 的关联。此处只核这两段历史依据，未采信“核心智力的 99%”这一无测量定义的说法。
- 能力词典把 ATSS 与检测器并列，后面又提到分配样本。按 [CVPR 2020 原论文第 4 节](https://openaccess.thecvf.com/content_CVPR_2020/papers/Zhang_Bridging_the_Gap_Between_Anchor-Based_and_Anchor-Free_Detection_via_Adaptive_CVPR_2020_paper.pdf#page=5)，主要问题是如何选择训练用的正负样本。应把样本分配与是否预设锚框分开讨论。
- 协议表把 JSON-RPC 和 HTTP 加 JSON 并列。核 [MCP 2025-06-18 传输说明](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)和本日访问的 [A2A 规范中协议绑定一节](https://a2a-protocol.org/latest/specification/)，前者区分消息格式、标准输入输出与流式 HTTP，后者列出 JSON-RPC、gRPC、HTTP/REST 等绑定。后一个链接会更新，未做客户端互操作验证。

## 复跑

保留上游快照和固定词表。分词脚本使用 tiktoken 0.12.0 及已有本地缓存，CPU 命令指向本次已有环境。两个算例重写同名结果。

```powershell
python -B -X utf8 research/reading/easy_vibe_ops_review.py
python -B -X utf8 research/reading/easy-vibe-ai-tokens-20261210.py
.venv-dense/Scripts/python.exe -B -X utf8 research/reading/easy-vibe-ai-cpu-20261210.py
```

# 给混元的回答多接了哪一个词元？

用同一句“天空通常是什么颜色？”做训练题，系统要求只说颜色，答案写“蓝色。”。把最后三个编号揭开，手写格式是 `107385 1811 127961`，固定模型模板是 `107385 1811 127960`。前两项能还原相同的回答文字，最后一项却改变了这次训练要模型接着预测的内容。

## 先看标签，再看注释

[混元 A13B 教程](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Hunyuan-A13B-Instruct)第 05 课笔记本第 9 格（从 0 起）和 Markdown 第 85–90 行都说要加 EOS，实际接入的是 pad_token_id。这个位置的 attention_mask 是 1，标签也保留了该 ID。第 12 格打印的监督区末尾就有 `<|pad|>`。

取腾讯指令模型固定版本 290ddb9 的[模板](https://huggingface.co/tencent/Hunyuan-A13B-Instruct/blob/290ddb9a56ed23c2c83a1c8081533e58925df952/tokenizer_config.json)、[分词表](https://huggingface.co/tencent/Hunyuan-A13B-Instruct/blob/290ddb9a56ed23c2c83a1c8081533e58925df952/tokenizer.json)与[生成设置](https://huggingface.co/tencent/Hunyuan-A13B-Instruct/blob/290ddb9a56ed23c2c83a1c8081533e58925df952/generation_config.json)。PAD 是 127961，模板给回答收尾用的 EOS 是 127960，生成设置列出的停止 ID 是 127960、127967。照手写写法学习到末尾时，模型会被要求预测一个没有列入这组停止 ID 的标记。这个观察还不足以断言生成一定不会停止。

[离线分词脚本](self-hunyuan-a13b-20261214-cpu.py)以 Python 3.13.7、Transformers 4.57.3、tokenizers 0.22.1 构造 PreTrainedTokenizerFast。只用已核对的 JSON 和模板，按第 9 格的拼接与裁剪方法另写对照。没有导入上游 Python 或加载权重。

- 将 [84c3486 版本的数据](https://github.com/datawhalechina/self-llm/blob/84c3486aeee22cd6585c21771924cd538a081295/dataset/huanhuan.json)和 e0fe14a 版本按 instruction、input、output 三元组计数，含重复次数全等。旧版第 0、1、2 条在新版首次出现于 1234、2426、2086。按旧顺序能重现笔记本第 11 格输入和第 12 格标签的解码。两格用的是不同样本。样本集合一致不能说明训练顺序相同。
- 逐条对照 3,729 组，手写序列长 56–274，模板序列长 17–235。没有一条达到 1024 的裁剪上限。手写格式做移位后每条有 3–153 个监督目标，3,729 条末位全为 PAD。模型模板的 3,729 条末位全为 EOS。
- 对同样的三条消息，模型模板的提示 ID、回答 ID 与 EOS 直接相接，逐条等于完整渲染后再分词的结果。手写方案的完整编号序列与模板相同的有 0 条。开头也有差异，单独编码 `<s>` 用两个编号，`<|im_start|>` 用六个。示例题的完整输入分别为 54 和 15 个编号。孤立片段不宜直接相加，邻接标点和换行会影响分词。
- 脚本跑了两遍，输出字节一致。原作者当时用的权重快照和运行环境未锁定。以上是固定分词器对两种写法的重构，不能外推到所有分词器。修订实验时要先核模板、再检查移位目标和生成停止设置。见[对话模板和标签](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md)。

## 为什么每次选 8 个，预算却要数到 65 个？

第 01 课前面写 64 选 8，末表又提 16 选 1。对照[指令配置](https://huggingface.co/tencent/Hunyuan-A13B-Instruct/blob/290ddb9a56ed23c2c83a1c8081533e58925df952/config.json)和第 14 格的模型结构，32 层各有 64 个路由专家，moe_topk 每层都是 8，另有一个共享专家。一次经过哪些专家跟整个模型里有哪些专家是两个问题。路由实现的其他差别见[混元 A13B 专题](../../docs/zh-cn/models/hunyuan-a13b.md)。

第 18 格指定秩 8，目标是四个注意力投影和三个前馈投影。按每个矩阵新增 8 × (入宽 + 出宽) 计算。

|计数对象|计算方法|新增参数|
|---|---|---:|
|32 层注意力|32 × 8 × [2 × (4096 + 4096) + 2 × (4096 + 1024)]|6,815,744|
|每层取一个前馈分支，共 32 层|32 × 8 × 3 × (4096 + 3072)|5,505,024|
|把每层误计成只有 8 + 1 个分支|6,815,744 + 9 × 5,505,024|56,360,960|
|把每层的所有分支计入|6,815,744 + 65 × 5,505,024|364,642,304|

原模型还要计每层的 4096 × 64 路由矩阵。输入和输出共享一张词表，查询和键的归一化向量各长 128，见[固定实现第 544–569 行](https://huggingface.co/tencent/Hunyuan-A13B-Instruct/blob/290ddb9a56ed23c2c83a1c8081533e58925df952/modeling_hunyuan.py#L544)。把表中各项合起来，可按下面的整数式独立复算。

```python
h = 4096
attention = 2*h*(4096 + 1024)
one_expert = 3*h*3072
layer = attention + 65*one_expert + h*64 + 2*h + 2*128
base = 128167*h + 32*layer + h
assert base == 80_393_183_232
assert base + 364_642_304 == 80_757_825_536
```

两项与第 20 格打印的可训练数和总数吻合。小批次里哪些专家真收到了梯度，还需要该批的路由和反向记录。

## 损失曲线到哪一步

图 403 的横轴 0 到 250，纵轴用 3 和 5.25 两条刻度线标定。按第 25 格每十步一个记录的坐标，固定横坐标，查最近的绿色像素。23 处最大纵向距离约 0.472 像素。分辨率只够说明图与表相容，无法从图上读出四位小数。

首行 10 步 4.9140，最低在 180 步 3.0541，末行 230 步 3.1394。单进程按每批 4 条、尾批保留、每 4 批更新一次，可得 933 个小批、233 次完整更新。932/933 ≈ 0.998928，与保存的 epoch 相合。TrainOutput 的 233 步汇总损失约 3.31322，不能把它补画在曲线末尾当单点。

第 27 格挂载 checkpoint-233。末格定义了中文 prompt，实际发送给模板的是英文身份问句，没有训练用的角色要求。输出正则只取第一对 answer 标签，匹配为空时取首项还会失败。缺少同题、同提示的基线对照和留出集，不能从这次英文自述判定角色任务的改进。

## 两个服务画面能核对什么

图 401 同屏给出词元池 3661 和上下文长度 32768。图 402 有两段解码统计，手录 23 组词元计数与占用率。若按“当前计数 ÷ 固定容量，显示两位小数”解释，2044/3661 ≈ 0.5583，790/3661 ≈ 0.2158，分别能对上 0.56 和 0.22。把全部 23 组都代入，3659–3671 的 13 个整数容量都相容。仅凭显示精度无法唯一确定容量，也不能断定两张图来自同一次启动。后段每次采样时都只有一个运行请求，解码吞吐不足以代表并发性能。

图 405 是 vLLM 启动日志，图 406 展示较早的工具解析说明。教程第 02 课明确更正解析器名称。按文中 vLLM 0.10.0 查[工具注册](https://github.com/vllm-project/vllm/blob/v0.10.0/vllm/entrypoints/openai/tool_parsers/hunyuan_a13b_tool_parser.py#L23)和[推理注册](https://github.com/vllm-project/vllm/blob/v0.10.0/vllm/reasoning/hunyuan_a13b_reasoning_parser.py#L16)，两处内置名称确为 hunyuan_a13b。只核对注册与导入，没跑服务或外部工具。

## 范围与复查

[逐图笔记](self-hunyuan-a13b-20261214.jsonl)还覆盖[通用贡献指南](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/General-Setting)的八张图。其中四张未登记正文引用，画面来自另一个习题库。只核界面位置与原文关系。另五幅为混元图，404 已按同图登记在 299。沿用此前文字台账。self-llm 固定 e0fe14a，仓库报告 Apache-2.0。混元采用资料的[许可与范围](hunyuan-dense-a13b-intake-v1.md)另列，未分发上游分词表、图片和样本。

固定快照和依赖齐备时，先运行 `python -B research/reading/self-hunyuan-a13b-20261214-cpu.py`，再用含 Pillow 的 Python 运行 [核查器](self-hunyuan-a13b-20261214.py)。[结果清单](../manifests/self-hunyuan-a13b-20261214.json)保留原文件摘要、完整示例 ID、参数计算、曲线校验和两段日志转录。

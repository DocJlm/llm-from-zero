# Lab21：把 token 编号接到 Embedding 和下一 token 损失

本实验沿用 Lab20 的两个 BPE 合并，给三条原创短文本构造输入和目标，再执行一次真实的 SGD 更新。它帮助核对张量与梯度：没有预训练权重、API、外部语料或完整 Transformer。

小模型只根据当前 token 预测下一个 token。它没有使用更早的上下文；一次损失下降也不能证明学会了语言。

## 环境与文件

固定检查环境为 Python 3.12.10、PyTorch 2.8.0+cpu、NumPy 2.5.3，float64 CPU，PyTorch 计算线程为 1。代码依赖标准库、Torch 和 NumPy，以及同一份实验包中的 `labs/20-text-tokenization/text_tokenization.py`。应保留 Lab20 目录，不能只复制本文件夹。

已有这个课程环境时无需重新安装。若要新建环境，请按第 402 课选对应平台的安装方法。已有 Python 3.12 的 Windows 或 Linux CPU 环境时，也可在解压后能看到 `labs` 的目录执行下面的命令。

```text
python -m pip install -r labs/21-language-objectives/requirements.txt
```

固定依赖采用 PyTorch 官方 CPU wheel 索引。安装包名称不代表所有 Python、系统或处理器架构都受支持；若当前平台没有对应 wheel，应使用官方支持的 Python 与平台环境，而不是把报错包强行替换后仍声称使用同一版本。

文件用途：

| 文件 | 内容 |
|---|---|
| `corpus.json` | 三条带独立 ID 的原创短文本 |
| `tokenizer.json` | Lab20 的固定分词器配置，没有用本批数据重新拟合 |
| `language_objectives.py` | 查表、权重绑定探针、标签/掩码与一次更新 |
| `check_examples.py` | 22 组有明确预期的行为和数值检查 |
| `requirements.txt` | 本实验的固定依赖 |
| `verify_step.py` | 用 NumPy 检查自己保存的那份报告 |
| `shifted_blocks.py` | 列出分块后每个目标的有效前文 |

## 数据与编号

三条文本依次为 `AI`、`AI A` 和 `我学AI`。分词器保留全部 256 个基础字节，EOS 的编号为 256，两条合并规则是：

1. `(65,73) → 257`，即 `AI`。
2. `(257,32) → 258`，即末尾带空格的 `AI `。

本实验在模型数据协议中额外安排 PAD=259、BOS=260，模型输出词表大小为 261。它们没有改写 BPE 的合并表。Lab20 的 `decode` 不认识这两个新增编号；若解码模型序列，必须先依据数据协议处理 BOS/PAD 等特殊标记，不能直接传进去。

每份文档先构成 `[BOS]+正文token+[EOS]`，再以 `doc[:-1]` 为输入、`doc[1:]` 为目标。前两份补齐后是：

```text
输入 [[260,257,259],
      [260,258, 65]]
标签 [[257,256,-100],
      [258, 65, 256]]
```

- 259 是可查表的填充编号。
- -100 只在标签中表示忽略，不是合法输入编号。
- 每文档有效目标数依次为 2、3、8，全批 shape 为 `(3,8)`，有效目标总数 13。
- 第三条中文文本首先编码为 UTF-8 字节；这里的 8 个目标不是“8 个汉字”。

本实验没有训练/验证/测试切分来选择模型，因为它只核对一个明确计算。分词器保持 Lab20 的训练结果；没有用本批文本重新选词表。报告不提供语言能力或泛化结论。

## 运行和保存

在能看到 `labs` 文件夹的目录运行下面两条命令。

```text
python -X utf8 labs/21-language-objectives/language_objectives.py
python -X utf8 labs/21-language-objectives/check_examples.py
```

默认只向终端打印，不写结果。想保留报告，指定一个尚不存在的目录：

```text
python -X utf8 labs/21-language-objectives/language_objectives.py --output labs/runs/language-objectives-first
```

目录已存在时程序拒绝覆盖。再次运行需换新名称。成功后其中的 `report.json` 保存：

- 实际 Python/Torch/NumPy 版本、数据/分词器/两个实验源码的 SHA256；
- 手工嵌入表、lookup 与 one-hot 结果、重复编号的累计梯度；
- 输入 padding 梯度与绑定输出头后的梯度差别；
- 逐位置 CE、有效目标分母、忽略位置与上下文梯度反例；
- 补齐与打包的全部输入、标签、文档编号及可见性矩阵；
- 一次 SGD 的更新前后参数、logits、损失与所有参数梯度。

目录保存采用新建与独占写入；它不是复杂作业的事务式检查点或训练续跑协议。

## 一次更新可以怎样复算

模型为 `Embedding(261,3,padding_idx=259)` 和无偏置 `Linear(3,261)`，两张表**不绑定**，共有 1566 个参数。程序虽然固定随机种子 42，但随后用确定公式覆盖全部参数；数值不依赖随机初始化分布。

将 `a=arange(261*3).reshape(261,3)`：

- 输入表为 `(a % 11 - 5) / 10`，再把 PAD 行置零。
- 输出表为 `(a % 7 - 3) / 10`。
- 所有值均采用 float64，普通 SGD 学习率 0.1，没有动量、衰减、梯度裁剪或其他变换。
- 无类别加权、无标签平滑；损失为 13 个有效目标 CE 的平均。

参考输出：

```text
lookup_shape: [2,3,2]
batch_shape: [3,8]
valid_positions: 13
loss_before: 5.604626351770514
loss_after:  5.60132337479518
packed_targets: [257,256,-100,258,65,256]
```

均匀预测 261 类的平均损失为 `log(261)=5.564520407322694`，仍低于这次更新后的损失。程序显示一次正确更新，不把它包装成有效训练成果。

## 复算自己刚才保存的更新

保持当前目录不变。如果自己换过输出目录名，下一行最后的路径也要跟着换。

```text
python -X utf8 labs/21-language-objectives/verify_step.py labs/runs/language-objectives-first/report.json
```

这个程序只读报告和配套文件。它按本实验固定的两条合并规则重建三篇文档，核对补齐、前两篇打包后的标签和可见性矩阵。随后按公式重建参数，用 NumPy 逐个位置计算分数、损失和梯度，再走一次 SGD。它不导入训练程序，也不调用 PyTorch。先查形状再比较数值，不能把同一个数广播到整列蒙混过关。

检查输出里的 `valid_targets`、`parameter_count` 和前后两次损失。再找 `input_bos_count` 和 `input_bos_gradient`。三个文档各查一次编号 260，三份梯度都加到同一行。

想试一次故障排查，可另存一份 `report.json`，只把副本里 `one_step` 下的 `count` 从 13 改成 12，改用副本路径运行。即使损失小数没有变化，程序也会指出 `one_step.count` 不符。它只核这组固定数据的一步更新，其他小例子由 `check_examples.py` 检查。

## 两种 mask 不要合并成一个含糊开关

将前两份独立文档连在一起，会产生 `EOS→下一文档BOS`。`packed_batch` 明确把这一项标签设为 -100。它还单独返回 `allowed_context[i,j]`：仅当 `j<=i` 且二者属于同一文档时为 True。

本实验 True 明确表示“允许访问”；并未调用 Attention API。矩阵用来核查下一阶段网络应遵守的条件，不是假装已经实现上下文注意力。

仅屏蔽跨文档标签，并不能阻止上下文网络读到前一份文档。仅屏蔽某位置损失，也不阻止该位置作为其他位置的上下文收到梯度。报告中的二位置求和例子就是一个可核对反例。

此外，`ignore_index=-100` 忽略目标位置，不从 softmax 移除候选列。PAD 和 BOS 在本实验的 261 个候选中仍参与分母。输入 `padding_idx` 控制的是查表路径的特定行梯度；共享输出头或优化器状态等路径须另行判断。

## 排错与边界

- 出现越界：核对表有 261 行，输入没有 -100；不要混用 Lab20 与扩展后模型的编号空间。
- 有效目标数不是 13：逐文档打印包装后完整序列；别漏 EOS、重复移位或把 PAD 当标签。
- 损失比预期缩小：不要把 `reduction="none"` 中忽略后留下的零也算入 `mean()` 分母。
- 所有标签都忽略：本实验直接报错；没有监督信号的 batch 应显式处理，不能冒充一次有效训练。
- 标签类型：使用 `torch.long`，不是浮点或 one-hot。源码入口还会拒绝 shape 不匹配、非有限 logits 或越界目标。
- 原始 logits 应是 `(B,T,V)`；送 CE 前使用 `reshape(-1,V)`，不把时间轴误作类别轴。也检查了转置后的非连续张量。
- 空字符串仍包装为 `[BOS,EOS]`，产生一个目标。本实验不做长度截断；真实截断位置不能一律伪造 EOS。

这个规模可以直接在 CPU 上计算，无需 GPU 或云资源。没有测大模型吞吐、显存或长序列训练；更换设备后的数值一致性也不在本实验结论内。

## 技术依据

查表与 padding 路径依据 [PyTorch 2.8 Embedding](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Embedding.html)，权重布局依据 [Linear](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Linear.html)，位置忽略和平均口径依据 [CrossEntropyLoss](https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html)。权重绑定的分析参考 [Press 与 Wolf 2017](https://aclanthology.org/E17-2025/) 的相关章节；本实验数字和语料为原创，未复现其论文任务或性能表。

长文本需要切块时，可用同一组短文[数满块、尾块以及补回的上下文](shifted-blocks.md)。每个目标都能回到原始位置，补作上下文的输入不重复计分。

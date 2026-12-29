---
id: course-first-lm-training
title: 第一次真正训练语言模型：从学习笔记到参数更新
description: 把原创中文笔记按文档划分，建立训练集字符词表与文档内目标，再连接微型decoder、AdamW、验证和可恢复检查点。
kind: course
part: 第七编 · 从零训练小模型
order: 701
prerequisites:
  - id: course-decoder-block
    title: 一个完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
  - id: course-language-model-evaluation
    title: 先数对token、字节和上下文
    link: /zh-cn/course/05-text-language/perplexity
  - id: course-checkpoints-resume
    title: 检查点与训练恢复
    link: /zh-cn/course/04-neural-networks/checkpoints-and-resume
related:
  - course-next-token-objective
  - course-optimizers-learning-rate
  - course-reading-lm-training-results
goals:
  - 把文档划分、训练词表、未知字符与目标位置接成可检查的数据流程
  - 在同一批数据上追踪输入、logits、有效损失、反传与更新
  - 区分完整续训状态与供生成使用的最佳权重
  - 用连续200步与77步后恢复的逐步对照检查训练是否接得上
code: labs/30-first-lm-training/train.py
sources:
  - title: PyTorch AdamW
    url: https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html
    version: 2.8，更新公式、参数、state_dict与zero_grad；本章采用明确固定的教学配置
  - title: PyTorch clip_grad_norm_
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.utils.clip_grad_norm_.html
    version: 2.8，完整API主体；全局梯度范数与非有限值检查
  - title: PyTorch serialization semantics
    url: https://docs.pytorch.org/docs/2.8/notes/serialization.html
    version: 沿用第411章实际核查的state_dict与weights_only相关范围
---

# 第一次真正训练语言模型：从学习笔记到参数更新

学习助手积累了一些笔记，其中一条是：

> 今天我练习列表。第一个元素的下标是零，最后一个元素也可以从后面数。访问前先检查列表长度。

这一次，我们不把它发给一个已经训练好的模型。我们把文字变成编号，交给[上一编写出的微型解码器](/zh-cn/course/06-transformer/decoder-block)，让程序反复预测下一个字符，并真的修改参数。

这份实验要回答的是：一份文本怎样成为一次参数更新？它只有 24 条原创笔记，不足以培养一个会回答问题的助手。笔记是练习素材，模型学的是字符接续。

## 先分文档，再决定哪些字符有编号

Lab 30 的 `data/notes.jsonl` 每行存一条完整笔记，有三个字段：`id` 是文档编号，`split` 指定训练、验证或测试，`text` 存正文。原始数据已经把 24 条笔记分成 16、4、4 条，后续程序不再把切出来的片段随机分到不同集合。

假如一条笔记的前半段进入训练、后半段进入验证，验证结果很容易受到相同措辞和主题的帮助。先分完整文档，至少能避免同一文档的片段直接串入两边。它不能保证这 24 条同一作者、相近主题的笔记代表真实读者的语言。

随后只扫描 16 条训练文档，收集出现过的字符，按 Unicode 码点排序。这里“一字符一编号”指 Python 迭代字符串得到的码点，不是对所有文字都适用的字素簇切分，也不是第 502 章的 BPE。

词表最前面保留四项：

| ID | 记号 | 本实验的用途 |
|---|---|---|
| 0 | PAD | 同批短片段在右侧补齐 |
| 1 | UNK | 验证或测试中，训练词表没有的字符 |
| 2 | BOS | 一篇文档开始之前的输入 |
| 3 | EOS | 一篇文档最后需要预测的结束标记 |

训练文档一共含 279 个不同字符，所以词表大小是 $V=283$。程序没有为了得到一个好看的整数而删字。

验证文档里的“僻”不在训练字符集中。我们不能偷偷给它分配一个新编号，同时声称词表仅从训练集建立。本实验将它编码成 UNK，并另存原字符和位置，供检查使用。验证集共 194 个有效目标，其中 20 个是 UNK；测试集是 198 个目标，其中 34 个是 UNK。

**UNK 仍然是需要预测的目标，PAD 对应的补齐位置才被忽略。** 两者混在一起，会把最难处理的未知字符从分母里悄悄删掉。

这也意味着本实验报告的是“映射为这一词表后的序列损失”。不同原字符可能变成同一个 UNK，分数不能还原成完整原文的概率。要扩大真实文字覆盖，可以换用[字节回退或其他分词方案](/zh-cn/course/05-text-language/tokenizers-and-bpe)，然后重新训练和评估；不能直接给旧词表添字而不管 Embedding 与输出层。

## 一篇文档怎样切出目标

先用“甲乙丙丁”这份手算材料，不使用它训练。加上边界后，序列是：

```text
BOS 甲 乙 丙 丁 EOS
```

假设每个片段最多容纳 3 个输入位置，需要取最多 4 项才能同时得到输入和下一项标签：

| 片段 | 输入 | 标签 |
|---|---|---|
| 第一个 | BOS 甲 乙 | 甲 乙 丙 |
| 第二个 | 丙 丁 | 丁 EOS |

“丙”既是第一段的最后一个目标，又是第二段的第一个输入。这没有重复评分“丙”：第一段负责预测它，第二段用它预测“丁”。全部目标恰好是“甲、乙、丙、丁、EOS”，各出现一次。

第二段不再拥有“甲乙”的上下文，也没有重新插入 BOS。我们明确选择了这种简单的文档内分块协议，并接受它丢弃较早上下文的代价。正式实验把长度 3 换成 32。

下面代码可独立运行，打印刚才的两行：

```python
sequence = ["BOS", "甲", "乙", "丙", "丁", "EOS"]
context = 3
target_positions = []
for offset in range(0, len(sequence) - 1, context):
    window = sequence[offset:offset + context + 1]
    print("输入:", window[:-1], "标签:", window[1:])
    target_positions.extend(range(offset + 1, offset + len(window)))

assert target_positions == [1, 2, 3, 4, 5]
```

每篇文档独立做这件事，绝不把后一篇的首字当作前一篇 EOS 后面的目标。训练文档总计 766 个码点，加上 16 个 EOS，得到 782 个有效目标；BOS 是输入，不再额外当作标签。切完共有 32 个训练片段。

## 短片段补齐，但不能多算损失

假设两个片段分别有 3 个和 1 个输入。为让它们进入同一个矩形张量，我们补成：

```text
inputs  = [[BOS, 甲, 乙], [BOS, PAD, PAD]]
targets = [[甲,  乙, EOS], [EOS, -100, -100]]
```

`inputs` 与 `targets` 都是形状 `[2,3]` 的整数张量。模型输出 `[2,3,V]`，每个有效位置都有 $V$ 个未归一化分数。六个位置中只有四个参与损失，因此应除以 4，不能除以 $2\times3=6$。

这里的 `-100` 不是词表编号，而是交叉熵函数约定忽略的标签值。它只能出现在标签里，不能拿去查 Embedding。对于一个有效目标，softmax 仍覆盖完整的 $V$ 个输出类别，包括 PAD 和 BOS；“忽略一个位置”与“从词表分母删除一个类别”是两件事。

用全零分数检查分母：每个类别的概率相同，词表为 8 时，每个有效位置的损失应是 $\ln8$。

```python
import math
import torch
from torch.nn import functional as F

logits = torch.zeros(2, 3, 8, dtype=torch.float64, requires_grad=True)
targets = torch.tensor([[4, 5, 3], [3, -100, -100]])
loss_sum = F.cross_entropy(
    logits.reshape(-1, 8), targets.reshape(-1),
    ignore_index=-100, reduction="sum",
)
valid_count = int((targets != -100).sum())
loss = loss_sum / valid_count
loss.backward()
assert valid_count == 4
assert math.isclose(float(loss.detach()), math.log(8))
assert torch.equal(logits.grad[1, 1:], torch.zeros(2, 8, dtype=torch.float64))
print(valid_count, round(float(loss.detach()), 6))  # 4 2.079442
```

Lab 28 的注意力只有因果掩码，没有另一个 padding 掩码。当前协议仍能工作：PAD 全在有效序列的右边，有效位置看不到未来的 PAD；同一个 batch 中不同样本也互不注意。补齐位置自身的输出被标签掩码忽略。

这个理由不能用于左侧 padding。把 PAD 放在有效词之前，它就进入了后续位置可以读取的历史，还改变绝对位置编号。实验检查的是当前“右补齐＋因果注意力”的组合。

## 真正的一步更新，接上此前学过的部件

固定配置如下。不要先花时间寻找“最优设置”，先让整条路径可解释、可检查。

| 项目 | 本次配置 |
|---|---|
| 词表与上下文 | 283 项；最多 32 个输入位置 |
| 网络 | 2 个 decoder block；宽度 32；4 个头；FFN 隐藏宽度 128 |
| 输入和计算精度 | ID 为 `torch.long`；参数及浮点计算为 CPU `float64` |
| 输入/输出词表权重 | 两份独立参数，不绑定 |
| 每批片段 | 最多 4 个；每轮打乱片段顺序；末批保留 |
| AdamW | 学习率 0.003；betas=(0.9,0.95)；eps=1e-8；weight_decay=0.01 |
| 梯度裁剪 | 所有参数梯度合在一起，二范数上限 1 |
| 更新及评估 | 固定 200 步；第 0 步以及每 20 步评估完整训练集和验证集 |

模型沿用 Lab 28 的初始化规则，线性层和 Embedding 的权重标准差是 0.1。它是本组实验的教学约定，不是所有模型的默认最佳初始化。

每一步严格按下面的关系走：

1. 从当前排列取最多四个片段，右补齐后得到 `inputs`、`targets`。
2. `zero_grad(set_to_none=True)` 清除旧梯度。
3. `model(inputs)` 产生 `[B,T,283]` 的 logits，尚未转成概率。
4. 将 logits 展平为 `[B*T,283]`、标签展平为 `[B*T]`，计算有效目标的平均交叉熵。
5. `loss.backward()` 得到参数梯度。
6. 检查梯度有限并裁剪，然后执行 `optimizer.step()`，最后清空梯度，进入可保存的步边界。

裁剪大致把梯度向量 $g$ 变为 $\min(1,1/\lVert g\rVert_2)g$；实现使用微小数值保护项。它改变过大梯度的整体尺度，不是逐元素截断，也不是把 loss 强行改小。日志记录的是**裁剪前**范数。非有限梯度会直接报错。[官方接口说明](https://docs.pytorch.org/docs/2.8/generated/torch.nn.utils.clip_grad_norm_.html)

AdamW 的衰减与梯度矩估计分开处理。本实验为了保留一份简单明确的配置，对所有参数使用同一个衰减值，包括偏置和归一化参数；没有声称这就是大模型常用的参数分组方案。本次学习率恒定，因此没有调度器，也不保存一个虚构的调度器状态。[AdamW 2.8 文档](https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html)

先下载本课下方的实验包，解压后在能看到 `labs` 的目录运行以下小程序。它独立新建模型，实际更新一步，不改任何正式日志；导入路径只是为了找到 Lab 30。

```python
from pathlib import Path
import sys
import torch

sys.path.insert(0, str(Path("labs/30-first-lm-training").resolve()))
from train import Trainer

trainer = Trainer()
trainer.start()
before = trainer.model.head.weight.detach().clone()
trainer.train_until(1)
entry = trainer.history[-1]
assert not torch.equal(before, trainer.model.head.weight)
print("更新步:", entry["step"])
print("输入形状:", entry["batch_shape"])
print("有效目标:", entry["valid_targets"])
print("更新前这批的平均损失:", round(entry["batch_mean_nll_before_update"], 6))
```

### 第一批的 128 格里，为什么只算 94 格？ {#first-batch-count}

打开随包的 `outputs/formal-20260920/report.json`，在 `history` 第一项找到 `sample_indices`。这里从 0 开始编号，10 指第 11 个片段。训练笔记各切成两段，所以它来自第 6 篇。

| 片段编号 | 笔记 | 从哪个输入位置起 | 有效目标 | 补齐的格子 |
| ---: | --- | ---: | ---: | ---: |
| 10 | train-06 | 0 | 32 | 0 |
| 13 | train-07 | 32 | 16 | 16 |
| 5 | train-03 | 32 | 14 | 18 |
| 6 | train-04 | 0 | 32 | 0 |

四行合计 94 个目标，另有 34 个标签是 `-100`。模型照样给 128 格各算 283 个分数。求这批的平均损失时，只把 94 个正确标签对应的负对数概率相加，再除以 94。对照上面程序的输出，应当看到约 `5.785858`。

`history` 中这一行的 loss 是更新前、当前小批的损失。验证文件中的第 20 步 loss 则是完成 20 次更新后，对完整验证集计算的损失。比较两者之前，先检查参数时点和数据是否相同。

## 跑完一次，再真的中断一次

环境使用 Python 3.12 与固定的 PyTorch 2.8 CPU 包。依赖文件在 `labs/30-first-lm-training/requirements.txt`；已完成第四编环境安装的读者可以直接使用该环境。完整独立环境命令、文件清单和错误解释见该实验目录的 README。

下载[第七编实验包](/labs/first-training/first-training.zip)，解压后在能看到 `labs` 的目录打开终端。包里有这次用到的 24 篇笔记和上一编的解码器。第一条命令检查数据和训练程序，第二条从头训练。

```bash
python -X utf8 labs/30-first-lm-training/check_examples.py
python -X utf8 labs/30-first-lm-training/train.py --output labs/30-first-lm-training/outputs/my-first-run
```

`--output` 必须指定新目录。命令结束时打印实际词表、参数量、最后一次评估、验证选中的步数和最终测试结果。不加 `--output` 也会执行训练，但只打印结果，不写文件。

也可以分开两个进程执行 77＋123 步：

```bash
python -X utf8 labs/30-first-lm-training/train.py --until-step 77 --output labs/30-first-lm-training/outputs/my-step77
python -X utf8 labs/30-first-lm-training/train.py --resume labs/30-first-lm-training/outputs/my-step77/last.pt --until-step 200 --output labs/30-first-lm-training/outputs/my-resumed
```

恢复后先看第 78 步，别急着翻到最后一行。一轮 8 步，77 步刚好跑完 9 轮再加 5 步，第 10 轮的排列已经用去 20 个片段。第 78 步应接着取 `[2, 30, 31, 0]`，这一批有 118 个有效目标。若编号先变了，查排列和游标。若编号和更新前损失都对得上，更新后的权重却不同，再查 AdamW 的矩估计和计数。

`--until-step 200` 表示恢复后走到总第 200 步，并非额外训练 200 步。正式复核还提供 `--audit-resume`，自动比较连续 200 步与保存、序列化、加载后的 77＋123 步。比较范围含每步 loss、模型参数、AdamW 状态、采样排列与游标、随机状态、验证记录和最佳快照，不只是两个最终数字“差不多”。

这组固定 CPU 运行逐项相等。相等结论限于这份代码、环境和运算顺序，不保证换平台、版本或并行方式后仍逐位一致。

## 两个 `.pt` 文件保存的不是同一件事

`last.pt` 是完整续训状态：

- 当前模型、优化器、配置、更新步数与训练模式。
- 当前片段排列、已读到的位置、已完成的轮次，以及用于下一轮洗牌的独立随机数发生器状态。
- Python 与 PyTorch 的全局随机状态、训练日志、固定时点评估记录。
- 已选中的最佳验证值与相应模型快照。
- 数据、词表、训练程序和 Lab 28 decoder 的校验值。

文件里的随机状态是“当前走到哪里”，仅重设最初的 seed 无法替代。当前网络没有 Dropout；仍需恢复洗牌发生器，否则跨到下一轮后会换一批数据顺序。

`best-for-generation.pt` 只保存验证选中时的模型和必要配置，供预测使用。它不包含那个时刻的完整优化器和采样进度，不能冒充可精确续训的文件。恢复函数会拒绝把它当 `last.pt` 使用。

程序先重建模型和优化器，再装入保存状态，最后恢复随机状态，避免初始化时消耗随机数扰乱后续过程。评估不抽随机小批；生成有独立的发生器，因此多展示一条样例也不会改变下一步训练。当前采样完全在主进程同步完成，没有 worker 或预取队列需要额外保存。异步数据加载、多 GPU 和混合精度都需要扩展状态合同，不能直接从这个实验推出。

加载采用 `torch.load(..., map_location="cpu", weights_only=True)`。此限制仍允许保存需要的张量和基本容器；只读取自己生成或明确可信的检查点。它不是任意文件都安全的保证。

## 需要多少资源，出错先查哪里

本模型参数量可写成：

$$
N=26\,496+64V=44\,608.
$$

$64V$ 来自输入 Embedding 与独立输出头各 $32V$。在 float64 下，单份权重是 $8N$ 字节；加上梯度和 AdamW 的两份矩估计，四份原始参数形状张量约为 1.36 MiB。它不是程序峰值内存：激活、注意力矩阵、运行库、日志和最佳权重副本尚未计入。

32 个训练片段、每批 4 个，所以每遍数据有 8 次更新。固定的 200 步是 25 遍，共呈现 19,550 个有效目标；这是重复使用 782 个目标，不是收集了 19,550 个不同语料目标。

| 现象 | 先核对什么 |
|---|---|
| 找不到 `train` 或 Lab 28 | 是否在解压后含 `labs` 的目录运行；是否保留完整目录结构 |
| `output directory already exists` | 换一个新目录；程序有意拒绝覆盖 |
| 检查点哈希不一致 | 是否修改了语料、词表或程序；回到匹配版本，或明确开始新实验 |
| 有效目标数不对 | EOS 是否漏算、PAD 是否参与、输入标签是否错位了两次 |
| 恢复后 loss 改变 | 优化器状态、当前排列、游标和下一轮洗牌状态是否全部恢复 |
| 生成前缀含未知字符 | 默认严格报出字符和位置；不要静默当作已知输入 |

若只想检查流程，可以用 `--until-step 20` 保存短运行，不会进行最终测试评估。它仍使用相同数据、模型和总预算定义，随后可以接着恢复。当前 Lab 28 明确检查 CPU/float64；把命令末尾改成“cuda”并不能迁移。扩大实验时，需要一起改设备合同、数据搬运、浮点精度、随机状态和验证测试；先说明升级是为了更长上下文、更多数据还是更大网络，再估算资源。

## 练习

### 1. 五个字符，长度上限是 3

文档是“甲乙丙丁戊”，输入位置上限为 3。写出每段输入与标签，并数总目标数。

<details>
<summary>查看解答</summary>

完整序列为 BOS、甲、乙、丙、丁、戊、EOS。第一段输入 BOS、甲、乙，标签甲、乙、丙；第二段输入丙、丁、戊，标签丁、戊、EOS。目标数为 5 个字符加 1 个 EOS，共 6 个。无需再创建一个以 EOS 为输入、没有标签的空片段。

</details>

### 2. 为什么验证集出现一个新字时不扩词表

如果验证文档出现“僻”，直接把它加到现有词表，会同时改变哪些东西？当前实验怎样处理？

<details>
<summary>查看解答</summary>

会改变词表大小、字符与 ID 的对应合同、输入 Embedding 和输出头所需的行数。即使只追加一行，新增参数也未经过原训练。若还用验证文本决定这些行，词表就不再是仅由训练数据建立。当前方案映射成 UNK，保留原字符位置，并把 UNK 算入验证损失与未知比例。这是有损表示，应如实解释，不是完整原字符预测。

</details>

### 3. 8 个目标应除以多少

两个输入片段长度为 5 和 3，补齐到 `[2,5]`。四个类别的 logits 全为零。平均损失是多少？UNK 若出现在其中，应删除吗？

<details>
<summary>查看解答</summary>

10 个矩形位置中有 8 个有效目标。每个有效位置损失为 $\ln4$，总和为 $8\ln4$，平均仍为 $\ln4\approx1.386294$。不能除以 10。UNK 是有效类别，不应删除；只忽略对应补齐的两个标签位置。

</details>

### 4. 200 步看过多少数据

32 个片段、每批 4 个、每遍 782 个目标，训练 200 步。求轮数与目标呈现次数，并解释它们是否代表新数据。

<details>
<summary>查看解答</summary>

每轮 8 步，所以共 25 轮；目标呈现次数为 $25\times782=19\,550$。因为每轮遍历同样的片段，独立目标仍是 782 个。增加轮数会让模型反复练习已有样本，不会自动增加知识覆盖。

</details>

### 5. 为什么有相同权重还不够

恢复到第 77 步时，权重完全正确，但重新创建了空状态的 AdamW。下一步输入也相同，结果为什么可能不同？

<details>
<summary>查看解答</summary>

AdamW 的更新还依赖以前累计的一阶矩、二阶矩和更新计数。当前梯度相同，不代表经矩估计及偏差修正后的步长相同。实际反例在只做下一步更新后，已有参数差异。若再丢了数据游标，连下一批输入都可能改变。`best-for-generation.pt` 只有选中的权重，适合生成，不能承担这一恢复承诺。

</details>

### 6. 词表再加 100 项会怎样

保持其余结构不变、不绑定输入输出权重，参数增加多少？四份 float64 参数形状张量增加多少原始字节？

<details>
<summary>查看解答</summary>

输入表与输出头各增加 $100\times32$ 项，共增加 6,400 个参数。权重、梯度和两个矩估计合计增加 $6\,400\times8\times4=204\,800$ 字节，即 200 KiB。它仍只是这些张量的算术，不包括更宽 logits 与交叉熵中间量带来的激活开销，也不是实测峰值。

</details>

训练文件生成后，先不要从一条通顺的句子下结论。[下一章](./reading-training-results)会把这次运行的损失、基线、未知字符和全部固定生成样例放在一起看。

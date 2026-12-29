---
id: course-checkpoints-resume
title: 保存了权重，为什么还接不上：检查点与训练恢复
description: 用连续六步与三步后恢复的真实对照，逐项保存优化器、调度器、随机数、数据排列和游标，区分预测权重与续训状态。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 411
prerequisites:
  - id: course-validation-modes-regularization
    title: 验证时模型会变吗：train、eval、Dropout 与 BatchNorm
    link: ./validation-modes-and-regularization
related:
  - course-optimizers-learning-rate
  - course-data-and-batches
goals:
  - 区分恢复预测与恢复训练分别需要的状态
  - 区分 seed、RNG 当前状态、数据排列和游标
  - 按正确顺序恢复模型、优化器、调度器与随机状态
  - 比较每一步记录，查明只保存部分状态为何出错
sources:
  - title: Serialization semantics
    url: https://docs.pytorch.org/docs/2.8/notes/serialization.html
    version: PyTorch 2.8，state_dict 与 weights_only 相关小节
  - title: torch.load
    url: https://docs.pytorch.org/docs/2.8/generated/torch.load.html
    version: PyTorch 2.8，完整 API 主体
  - title: Optimizer.load_state_dict
    url: https://docs.pytorch.org/docs/2.8/generated/torch.optim.Optimizer.load_state_dict.html
    version: PyTorch 2.8.0+cpu，本地完整实现与 docstring
  - title: Reproducibility
    url: https://docs.pytorch.org/docs/2.8/notes/randomness.html
    version: PyTorch 2.8，完整技术正文
---

# 保存了权重，为什么还接不上：检查点与训练恢复

训练做到一半，要关掉程序。保存模型参数，下次读回来，是不是就能接着走？

如果目的只是让这个快照给出预测，模型参数和必要的缓冲区往往是核心。但要让训练的**下一步也和不中断时相同**，还要找回优化器记忆、学习率走到了哪一步、下一批样本是谁，以及下一次随机抽样从哪里继续。

把这些状态一起保存，称为**检查点**（checkpoint）。检查点不是一个特别的模型结构，而是一份“程序走到这里时，继续计算所需的记录”。

## 相同权重，下一步仍能走向不同位置

假设当前一个参数 $w=1$，学习率 $\eta=0.1$，新梯度 $g=3$。使用[第 409 课的动量 SGD](./optimizers-and-learning-rate)，动量系数为 0.9，上一步缓冲值为 2：

$$
\begin{aligned}
v_{\rm next}&=0.9\times2+3=4.8,\\
w_{\rm next}&=1-0.1\times4.8=0.52.
\end{aligned}
$$

若只加载 $w=1$，却让优化器从空状态开始，它第一次会用新梯度初始化缓冲值，得到：

$$
w_{\rm next}=1-0.1\times3=0.7.
$$

加载后先做一次预测，两边结果可能完全一样；再更新一次，参数就不同了。所以只检查“权重成功加载”“第一张预测相同”，不能验证续训正确。

## 该保存哪些东西

先写清继续计算需要哪些输入，再决定文件内容：

| 状态 | 本例保存什么 | 丢失后会怎样 |
|---|---|---|
| 模型 | `model.state_dict()` | 权重或 BN 缓冲区不同 |
| 优化器 | 动量、参数组、当前 lr | 下一次更新方向或步幅不同 |
| 调度器 | 时间计数与调度配置 | 学习率在错误时刻变化 |
| 训练进度 | 已完成更新数 | 记录和停止条件错位 |
| 数据位置 | 当前排列、游标、轮次 | 重复或跳过样本 |
| RNG | 各随机数生成器的当前状态 | Dropout 或后续排列不同 |
| 配置与数据标识 | 结构、精度、缩放、数据摘要 | 加载到了不兼容的实验 |

`state_dict()` 是“状态字典”。模型的字典包括注册参数及持久缓冲区，例如 BN 的运行均值、方差和计数；它不自动包含优化器、数据流或所有 Python 属性。模型当前的训练/评估标记也应明确设置，不能假设读取权重会替你恢复模式。

用于预测的最优模型快照，与用于恢复的最近检查点也要区分。验证在第 20 步最好，第 30 步意外中断：部署可能选第 20 步权重，继续第 30 步训练则需要第 30 步配套的优化器、数据和 RNG 状态。把第 20 步模型与第 30 步动量混起来，没有对应的原始轨迹。

另外，`best = model.state_dict()` 通常不是独立的历史快照，里面的张量可能仍共享模型存储。需要保存在内存里时可用 `copy.deepcopy`；需要保存在磁盘时及时序列化。本实验对整个检查点做深复制，随后继续训练不会改动这份快照。[模型状态保存的官方说明](https://docs.pytorch.org/docs/2.8/notes/serialization.html#saving-and-loading-torch-nn-modules)

## seed 是起点，状态是当前读到的位置 {#resume-randomness}

随机数生成器（random number generator，RNG）根据内部状态生成一串数。“固定随机种子”是在指定这串数的起点，不是在保存训练中途的位置。

假设已经抽过三个数，暂停后又设置同一个 seed，会重新从第一个数开始。应该保存的是抽完第三个数之后的 RNG 状态：

```python
import torch

torch.manual_seed(7)
first_three = torch.rand(3)
state_after_three = torch.get_rng_state().clone()
expected_next = torch.rand(2)

torch.manual_seed(7)
wrong_restart = torch.rand(2)
torch.set_rng_state(state_after_three)
correct_next = torch.rand(2)

print("前面已经抽过：", first_three.tolist())
print("真正的后两个：", expected_next.tolist())
print("重新设种子后：", wrong_restart.tolist())
assert torch.equal(expected_next, correct_next)
assert not torch.equal(expected_next, wrong_restart)
```

本例的 Dropout 使用 CPU Torch 的默认 RNG；随机排列使用自己创建的 `torch.Generator`。两者都要处理。Python 的 `random`、NumPy 以及额外创建的 Generator 也各有状态，不会被一个 `torch.manual_seed` 全部控制。本实验还保存 Python/NumPy 全局 RNG 并检查下一次抽样相同；当前训练实际依赖的是 Torch 默认 RNG 和两个数据 Generator。

## 数据顺序不能只靠“第几轮”描述

继续使用四条训练记录。第二轮假设排列为：

```text
排列：[3, 2, 1, 0]
样本：[t4, t3, t2, t1]
```

每批两个。已经做完这一轮第一批后，游标 `cursor=2`，表示前两个位置已经消费。下一批应该是 `[1,0]`，即 t2、t1。

如果恢复时只知道“正在第二轮”，就从排列开头读，会把 t4、t3 又训练一次。如果重新生成排列，问题可能更难看出来：每条数据最终都出现过，但更新顺序已经改变。

需要同时保存当前排列和当前位置。只保存排列生成器的当前 RNG 状态也不够：这个状态通常已经越过“生成当前排列”那次抽样，下一次调用会生成下一轮排列。

下面单独核对“当前剩余部分”和“下一轮排列”：

```python
import torch

generator = torch.Generator().manual_seed(901)
permutation = torch.randperm(4, generator=generator).tolist()
cursor = 2
saved = {
    "permutation": permutation.copy(),
    "cursor": cursor,
    "rng": generator.get_state().clone(),
}
expected_remaining = permutation[cursor:]
expected_next_epoch = torch.randperm(4, generator=generator)

restored_generator = torch.Generator()
restored_generator.set_state(saved["rng"])
remaining = saved["permutation"][saved["cursor"]:]
next_epoch = torch.randperm(4, generator=restored_generator)
print("本轮剩余索引：", remaining)
assert remaining == expected_remaining
assert torch.equal(next_epoch, expected_next_epoch)
```

配套代码的 `BatchStream` 明确管理排列、游标和轮次，再用 `DataLoader(batch_sampler=[indices], num_workers=0)` 加载指定的一批。每批新建一次迭代器是方便看清保存边界的教学选择，不是高吞吐写法。

可以做一下[创建迭代器前后的状态比较](./validation-modes-and-regularization#loader-seed)。PyTorch 2.8 的 DataLoader 即使 `num_workers=0`，创建迭代器时也会抽内部 base seed。本例传入独立的 `loader_generator` 并保存状态，让这次抽样不挤占 Dropout 的 RNG。数据变换没有随机增强，也没有后台预取，因此“已消费游标”能直接对应完成的更新。

## 恢复顺序也属于算法

把状态都写进文件，仍可能在加载时把它弄错。例如：

1. 恢复 Dropout 的 RNG。
2. 新建一个 Linear，构造函数随机初始化权重。
3. 用保存的权重覆盖初始化值。

虽然随机初始化的权重被覆盖，RNG 已经向前走了。下一次 Dropout 的掩码因此不同。

本实验按下面的顺序恢复：

1. 根据相同配置重建模型、优化器、调度器和数据流。
2. 加载模型状态，严格检查参数名称与 shape。
3. 加载调度器，再加载优化器。
4. 恢复数据排列、游标、轮次和数据 Generator。
5. 恢复步数与模式。
6. **最后恢复 CPU Torch、Python、NumPy RNG**，随后开始下一次训练。

优化器加载前应先构造调度器，避免其初始化覆盖已读回的学习率。[PyTorch 的顺序说明和示例](https://docs.pytorch.org/docs/2.8/generated/torch.optim.Optimizer.load_state_dict.html) 另外，优化器状态依赖参数组和参数位置，加载器不会只凭变量名字自动理解“这是同一个模型”。改变模型结构、重排参数组时需要专门迁移，不能当作本章的原样恢复。

本例的检查点总在同一个边界保存：

```text
取 batch → 前向 → loss.backward()
→ optimizer.step() → scheduler.step()
→ 清空梯度 → 更新完成步数 → 记录验证 → 保存
```

因此“完成 3 步”意味着三次更新和三次调度都已发生，下一步所用 lr 也已确定。若在梯度累积中间保存，还需保存未应用的梯度、已累计的有效样本数及 microbatch 位置。本程序只支持完整更新边界，发现未清空梯度就拒绝保存。

同一份加载结果用于多条对照时也要隔离：优化器加载的状态张量可能被后续更新复用。实验的 `restore` 先深复制传入检查点，避免前一条对照修改后一条要读的动量。

## 做一次真正的“六步”和“三加三”

实验保留原来的四条课程构造记录，并补两个验证点：

| 用途 | 题数 | 用时 / 分钟 |
|---|---|---|
| 训练 | 1、2、4、5 | 3、5、8、11 |
| 验证 | 3、6 | 6.5、12.5 |

它们不是实际学习者样本。输入除以 5、目标除以 10，是提前确定的单位换算，不是从验证集拟合预处理。输入和目标 shape 均为 `(batch,1)`。

模型是 `Linear(1,4) → ReLU → Dropout(0.25) → Linear(4,1)`，共 13 个参数。隐藏层 shape 为 `(batch,4)`。采用 CPU float64，batch=2，SGD 动量 0.9，初始 lr=0.02，StepLR 每两次更新减半。六步所用学习率依次是：

```text
0.02, 0.02, 0.01, 0.01, 0.005, 0.005
```

主程序记录每步 Dropout 的 0 或 4/3 缩放、更新前参数、预测、MSE、梯度、动量和更新后参数。为让掩码可见，先对同形状的全 1 张量应用 Dropout，再乘隐藏激活，执行的仍是同一类逐元素随机缩放。

完整程序和说明在 [第四编实验包](/labs/neural-networks/neural-networks-v1.zip)的 `labs/16-validation-checkpoints`。准备好课程环境后，进入解压后能直接看到 `labs` 文件夹的那一层。若使用教材源码，就在仓库根目录。先运行下面两条命令。

```bash
python -X utf8 labs/16-validation-checkpoints/validation_checkpoints.py
python -X utf8 labs/16-validation-checkpoints/check_examples.py
```

这里的 `python` 指已安装本实验依赖的解释器。若在[张量一章](./torch-tensors)单建了 `.venv-torch`，可以先在学习目录里激活它，再切到刚才选好的目录运行上面的命令。原实验记录使用 Python 3.12.10、torch 2.8.0+cpu、NumPy 2.5.3。默认打印摘要，不保存文件。

把下面这段保存为与 `labs` 同级的 `resume_demo.py`，在刚才的目录运行 `python -X utf8 resume_demo.py`。数据、模型及恢复方法都来自已交付的实验文件；没有下载权重：

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("labs/16-validation-checkpoints").resolve()))
from validation_checkpoints import (
    Trainer, configure, serialize, deserialize, restore,
)

configure()
continuous = Trainer().run_until(6)

first = Trainer()
prefix = first.run_until(3)
checkpoint_bytes = serialize(first.checkpoint())
# 这里真的经过 torch.save / torch.load，不是复用原来的模型对象。
loaded = deserialize(checkpoint_bytes)
second = restore(loaded)
suffix = second.run_until(6)

assert continuous == prefix + suffix
print("六步逐项一致：", continuous == prefix + suffix)
print("保存时游标：", loaded["stream"]["cursor"])
print("恢复后样本：", suffix[0]["ids"])
```

序列化是把对象状态编码成可保存的字节；反序列化是从字节恢复这些数据。这个小例在内存里做完整序列化往返，打印游标 2、下一批 `['t2','t1']`。下面再验证实际磁盘文件。

## 磁盘文件怎么保存，怎么加载

选择尚不存在的输出目录：

```bash
python -X utf8 labs/16-validation-checkpoints/validation_checkpoints.py --output labs/runs/lab16-run-a
python -X utf8 labs/16-validation-checkpoints/validation_checkpoints.py --resume labs/runs/lab16-run-a/checkpoint-step3.pt --output labs/runs/lab16-resumed-a
```

第一个目录包含真实第 3 步检查点、完整 JSON 报告和 6 行 CSV。第二个目录记录从该文件恢复后的第 4–6 步。程序拒绝覆盖已有目录；想做下一次实验就换新名字。写入过程中断可能留下不完整的新目录，本例没有实现大型训练系统的原子写入与远程容错。

加载用的是：

```text
torch.load(..., map_location="cpu", weights_only=True)
```

`map_location="cpu"` 指定张量存储加载到 CPU。`weights_only=True` 限制反序列化能够构造的类型，但这个名字**不表示文件里只能有模型权重**：普通字典、数字、列表和张量组成的优化器/调度器/RNG 状态同样可以加载。

因此本实验把 NumPy RNG 的数组转成普通列表，把版本号转成普通字符串。它不保存任意自定义模型对象，也不需要为了加载自己的检查点而关闭限制。

仍然只加载自己生成或来源可信、内容未被篡改的文件。遇到 unsupported global，先检查保存格式和来源，不要条件反射地设置 `weights_only=False`；不受限的 pickle 加载可能执行任意代码。[torch.load 的官方参数与安全说明](https://docs.pytorch.org/docs/2.8/generated/torch.load.html)

## 漏一项状态，具体从哪一步分开

本实验固定环境中的实际结果如下。“参数差”指同名参数逐元素绝对差的最大值：

| 恢复方式 | 首次参数不同的更新 | 第 6 步最大参数差 |
|---|---:|---:|
| 完整恢复 | 无 | 0 |
| 不恢复动量，仍保留当前 lr | 4 | 0.057381 |
| 不恢复调度器计数 | 5 | 0.014222 |
| 不恢复全局 RNG | 4 | 0.012549 |
| 游标重设为 0 | 4 | 0.017273 |

漏调度器时，第 4 步仍能使用优化器保存的 0.01，所以参数暂时一致。若你在第 4 步末尾先查下次学习率，会看到完整恢复的一边已降到 0.005，漏掉调度器的一边仍是 0.01。第 5 步才会从参数值看出差别。“加载后看起来差不多”容易漏掉这种延迟出现的错误。

![四种遗漏状态对照：完成第3步时参数相同，恢复训练后陆续与连续训练分开；完整恢复始终相同](/images/neural-networks/checkpoint-divergence.png)

图来自这次六步实验的逐步记录。纵轴是相对连续训练的参数差，不是损失，也不是模型能力：某条线更低，只说明这一组参数更接近参考轨迹。四个小图使用相同坐标范围，便于看到漏调度器后的延迟。

完整恢复不仅最终参数相同，所有中间记录都相同。独立验证器还用 NumPy 重新计算保存日志的前向、解析梯度和 SGD 更新，不只让同一段训练程序和自己比较。JSON 报告保存了原始数据、配置与程序摘要，可以追溯这些数值。

验证也可能破坏复现：若忘记 `eval()`，即使包着 `no_grad()`，验证仍会多抽 Dropout 掩码。本例正确验证与完全不运行验证的训练轨迹相同；故意只用 no_grad 的对照，第 6 步参数最大差约 0.0535212492。前一章解释的模式选择，在这里变成了可以测出的续训差异。

这六步没有独立测试集，也没有挑选“最佳步”。验证数值只是用于检查记录与计算一致；不能据此证明模型泛化，更不能把“文件能恢复”当成“训练方法有效”。

## 留哪一步评测，从哪一步续训？ {#choose-and-resume}

换回第三编的九条练习请求，做一个能从头交给别人复查的分类项目。三列关键词计数送入 `3 → 8 → 3` 的网络，预测概念、数学或代码。九条请求用于训练，原来的三条验证请求用于选权重，另留六条新请求用于最后评测。开跑前先写下规则：总共更新 48 步，每步后查看验证题答对几道，命中数打平就保留较早的一步。另记交叉熵，供读者观察置信程度。

<TopicCheckpointLab />

把滑杆移到第 10 步，再用右方向键走一步。第 11 步首次让三道验证题全对。移到第 17 步，手边已有两份不同用途的模型：如果现在让别人做留出评测，交付第 11 步的权重；如果现在关机，明天需要继续第 18 步，第 17 步的参数、优化器动量和数据进度就都要保留。恢复包还带着截至停点的最佳权重，否则训练后半段会忘记第 11 步曾经入选。

停在第 17 步，先选“入选时复制”，再选“只留引用”。**两份权重都答对三题，为什么有 48 个参数值不同？** 看交叉熵就能找到线索。第 11 步为 0.4957，第 17 步为 0.1232。猜中的类别一样，给这些类别的分数已经变了。再退到第 13 步，只留引用会让重新读出的权重只答对两题。

程序用 `model.state_dict()` 拿到一个字典。里面的张量可以和模型共用同一块存储。你记下“第 11 步”，优化器仍会往这块存储里写。到第 17 步才把字典存到磁盘，文件里就装着更新后的值。实验里的两种做法可以留下第 11 步的值，一种是当场序列化，另一种是当场用 `copy.deepcopy` 复制，过后再存。已经写好的文件不会随下一次更新而变化。[状态字典的返回约定](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html#torch.nn.Module.state_dict)

[下载第四编实验包](/labs/neural-networks/neural-networks-v1.zip)。解压、进入 `labs/17-training-diagnostics`，用[第 402 节](./torch-tensors)准备的解释器运行，每条命令都单独启动 Python。输出目录名选择尚未使用的名字。

```text
python -X utf8 train_topics.py --out full
python -X utf8 train_topics.py --until 17 --out cut
python -X utf8 train_topics.py --resume cut/latest.pt --out joined
python -X utf8 check_selection.py cut
python -X utf8 check_selection.py joined
python -X utf8 evaluate_topics.py joined/best.pt
```

先比较 `full/history.json` 与 `joined/history.json`。两份记录的第 18 步都读取 t9、t7、t5；一直比到第 48 步，批次、损失和验证结果逐条相同。这里用动量 SGD，每个 epoch 按事先确定的种子重排，给定步号就能重建下一批；模型没有 Dropout。前面六步回归实验里的随机掩码则需要保存随机状态。复现实验时，两种训练器各有自己的恢复条件。

两次 `check_selection.py` 都会重放训练，逐项检查目录里的权重、动量和记录。看到 `verified` 为 `true`，再读 `selected` 和 `last`。前者都是 11，后者分别是 17 和 48。`changed` 的 48 和 49 来自故意只留引用的对照。训练器实际写出的 `best.pt` 用了独立副本。程序不会覆盖你的文件，也不读取留出题。

最后一个进程只拿选中的模型、特征处理程序和固定测试题评分。参考结果是模型答对 5/6。只按训练集多数类猜时，三类刚好打平，按约定统一猜“概念”，答对 2/6。可以打开 `topic-test.json`，把 s2 和 s4 的原文与预测中的 `features` 放在一起看。前者问矩阵的定义，后者请人计算并解释步骤，标签分别为概念和数学，输入向量却同为 `[1,1,0]`。这个确定性网络对两者只能给出同一组分数。这六条是固定的原创示例，若要据此改词表，应另留新题做下一次独立评测。

::: details 如果恢复后第 18 步的训练损失相同，是否已经验证完整恢复？
先核输入编号和更新前的参数，再核这一步的梯度、动量和更新后参数。还要检查全部后续记录以及最终选中的权重。两个不同的状态可能在一个批次上碰巧得到相同损失。结业项目的复核比较了两条路线的 48 步完整日志、最终权重、优化器状态和保留的最佳快照。
:::

想试一次真正关掉终端后再继续的训练，可以做[第 512 步停机的练习](/zh-cn/labs/index-pool#keep-winner)。它用 CPU 跑一个小模型。第 513 步的日志即使完全相同，参数也可能已经不同。先找出日志里哪些量是在更新之前记录的。

## 从这个小程序推广时，要补哪些状态

本例把数据留在单进程内，没有预取，保存点也没有未完成梯度。实际系统如果用了以下机制，就要继续追踪它们的状态：

- 多 worker 与随机数据增强：worker RNG、已经预取但尚未训练的数据不能只靠主进程游标猜。
- 多 GPU：每个进程/设备 RNG、数据分片进度、模型和优化器分片需要协调。
- 混合精度：动态梯度缩放器会影响哪些更新被执行。
- 中途梯度累积：未应用的梯度和实际分母也属于恢复状态。

这些不是本实验已支持的功能。相同 seed 也不保证不同 PyTorch 版本、平台或 CPU/GPU 给出逐位一致结果。[官方复现边界](https://docs.pytorch.org/docs/2.8/notes/randomness.html) 检查时先固定数据、版本、设备、dtype 和操作顺序，再判断是漏状态、数值差异还是算法差异。

## 练习

### 1. 权重相同为何下一步不同

当前参数为 2，学习率 0.1，新梯度为 1；SGD momentum=0.9，旧缓冲值为 3。完整恢复与丢失动量各得到什么参数？

<details>
<summary>展开解答</summary>

完整恢复的缓冲值为 $0.9\times3+1=3.7$，参数为 $2-0.1\times3.7=1.63$。丢失动量后新缓冲值为 1，参数为 1.9。比较只加载后的预测看不出这个区别，需要至少继续一次更新。

</details>

### 2. 为什么不能在恢复 RNG 后新建模型

模型初始化的随机权重反正会被检查点覆盖，为什么仍要求先新建模型、最后恢复 RNG？

<details>
<summary>展开解答</summary>

初始化不仅产生临时权重，也会消耗随机数。权重被覆盖不会让 RNG 自动倒退。如果在恢复后才初始化，下一次 Dropout 就从错误的位置抽掩码。先完成对象构造和加载，再恢复 RNG，能保留检查点之后真正的下一次随机调用。

</details>

### 3. 排列与游标

排列是 `[2,0,3,1]`，batch=2，游标为 2。恢复后的下一批是什么？只保存排列生成器的状态是否足够？

<details>
<summary>展开解答</summary>

下一批是剩余位置 `[3,1]`。生成器状态不能替代当前排列和游标：生成当前排列已经消费过随机数，恢复后再生成通常得到下一轮排列。要同时保存当前排列、当前位置和生成器状态，分别处理本轮剩余部分与未来排列。

</details>

### 4. 第 3 步保存，下一步用多大学习率

初始 lr=0.02，每两次更新之后减半。完成第 3 步优化器和调度后保存。第 4、5 步应分别用多少？

<details>
<summary>展开解答</summary>

第 1、2 步用 0.02，第 2 步之后变为 0.01。第 3、4 步用 0.01，第 4 步之后变为 0.005，所以第 5 步用 0.005。文件既要保存优化器当前 lr，也要保存调度器已经计了几次更新；仅保存其中一个不一定能正确继续。

</details>

### 5. weights_only 能加载优化器吗

检查点含模型张量、动量张量、配置数字、普通字典和列表。是否一定要设 `weights_only=False` 才能加载？

<details>
<summary>展开解答</summary>

不需要。weights_only 限制可以构造的对象类型，不按字典键名判断“是不是模型权重”。本章用这些受限类型完成完整续训。若混入自定义对象或 NumPy 特殊类型，应先改成明确的状态数据；更不能为了打开未知来源文件而随意关闭安全限制。

</details>

### 6. 六步相同，就能保证任何训练都可恢复吗

本实验已经通过六步逐项比较。现在换成四个 worker、随机增强和两张 GPU，直接保存同一组字段能否保证逐位一致？

<details>
<summary>展开解答</summary>

不能。新数据流程有 worker 随机状态、预取队列，多 GPU 有各设备/进程 RNG 与分片。还要检查算子的确定性和版本环境。已有实验验证的是一个明确边界内的程序；推广需要先列出新增状态，再设计不中断与中断恢复的对照，不能只把 CPU 检查点文件放大。

</details>

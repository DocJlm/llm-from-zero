---
id: course-training-plan-and-recovery
title: 选一套能训练、也能接着训练的方案
description: 固定同一份工作，逐项核内存、通信、墙钟和设备秒，再从更新边界说明分片保存、异步完成与改变设备数后的恢复条件。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1215
prerequisites:
  - id: course-sharded-training-state
    title: 把训练状态分开存，怎样完成同一次更新
    link: /zh-cn/course/12-training-systems/sharded-training-state
  - id: course-data-parallel-training
    title: 两份数据，怎样合成同一次更新
    link: /zh-cn/course/12-training-systems/data-parallel-training
  - id: course-training-profiling
    title: 一次更新慢在哪里，怎样把时间量清楚
    link: /zh-cn/course/12-training-systems/training-profiling
related:
  - course-small-language-model-project
  - course-linking-results-runs-and-resources
  - course-training-memory-lifecycle
  - course-activation-recompute
  - course-tensor-sequence-context-parallel
  - course-pipeline-parallel-training
  - course-checkpoints-resume
goals:
  - 在相同目标与工作量下比较三份明确假设的训练配置
  - 分开每设备状态容量、通信载荷、墙钟时间与设备占用时间
  - 区分权重可用、逻辑训练状态完整与有限轨迹重放
  - 解释分布式保存的参与者、目标布局和完成条件
  - 正确区分异步保存的staging完成与最终保存成功
  - 为改变设备数后的数据、随机性与更新语义制定检查方法
sources:
  - title: Getting Started with Distributed Checkpoint
    url: https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/recipes_source/distributed_checkpoint_recipe.rst
    version: 固定教程提交；完整AppState、保存和加载示例，需保留名称层级
  - title: Asynchronous Saving with Distributed Checkpoint
    url: https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/recipes_source/distributed_async_checkpoint_recipe.rst
    version: 固定教程提交；正文采用经审读修正的Future收尾原则
  - title: PyTorch 2.8 Distributed Checkpoint
    url: https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html
    version: 2.8版本页面快照，save、async_save、load和Stateful采用条目
  - title: PyTorch checkpoint saver and staging
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_saver.py
    version: 2.8固定实现，结合同提交staging.py与线程executor
  - title: PyTorch filesystem checkpoint writer
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/filesystem.py
    version: 2.8固定实现，写入完成、metadata与覆盖条件
---

<script setup>
import TrainingBudget from '../../../.vitepress/theme/components/TrainingBudget.vue'
import ResumeCursor from '../../../.vitepress/theme/components/ResumeCursor.vue'
</script>

# 选一套能训练、也能接着训练的方案

学习助手已经能分片、分层、分配数据。现在有人给你两份方案：一份用了两张卡，单步更快；另一份省下很多状态，能处理更长的输入。你该选哪份？

先别看方案名字。两份程序是否处理同样多的有效目标，是否使用同一个 loss，是否把保存和等待算进时间，都会改变答案。还要再问一句：训练进行到一半，机器停了，留下的文件够不够接着做下一步？

本章用一份小小的资源题把这些问题放到一起。数值是题目给定的假设，便于手算；它们不是某张 GPU 的成绩。随后再看真实保存接口怎样处理分片，以及应用必须自己保存什么。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)。第 6 节可以先[用一个权重试着恢复](#resume-cursor)，第 10 节再[核对实际记录](#resume-records)。Lab72 记录了两个进程各做了哪些工作，Lab73 记录了分片里的参数和动量。

## 1. 先约定大家完成的是同一份工作

假设模型有 $N=1\,048\,576=2^{20}$ 个独立参数标量。它们放在 $K=16$ 个等大的 Parameter 对象里，再分成四个等大的参数组。没有共享别名、额外 buffer 或尾部 padding。

这里的三个数回答不同问题：$N$ 数标量，$K$ 数参数对象，四组决定每次聚集多少参数。一块矩阵里可能有很多标量，却只对应一个 Parameter 对象。若输入和输出 embedding 共享同一个参数对象，不能因为有两个名字就把参数数目加倍；共享情况已在[分片状态一章](/zh-cn/course/12-training-systems/sharded-training-state)解释，这道题先不加入。

所有配置完成相同的十次有效更新。每次使用同样的32条序列，每条提供128个有效预测目标。这128已经是 shift 和有效掩码之后的数量，不是直接拿原始输入长度充数。

令 $U$ 为更新数，$B$ 为每次更新的全局序列数，$L$ 为每条序列的有效目标数，则总工作量是：

$$
\begin{aligned}
Q&=UBL\\
 &=10\times32\times128\\
 &=40\,960\text{ 个有效目标}.
\end{aligned}
$$

loss 也统一：先把全部有效目标的交叉熵相加，再除以全局有效目标数。两张设备分别处理一半数据时，局部缩放与梯度归约必须组合成这个目标。不能把 batch 改大一倍，得到更高吞吐，再说只是换了并行方式。

初始状态、词表、样本顺序、超参数均保持一致。本题没有 dropout，也不启用 AMP。十步只是用于核账的固定工作量，不能推断模型已经学会了什么；达到目标质量还需要另一份评测和训练计划。

## 2. 三份配置，先列持有什么，再算容量

参数、梯度、Adam 的一阶矩与二阶矩都用 FP32，每个标量占 $b=4$ byte。每个 Parameter 对象还有一个 FP32 的 step 标量。

三份配置如下：

| 配置 | 设备数 | 状态怎样保存 | 给定激活容量，每设备 | 给定工作区，每设备 |
|---|---:|---|---:|---:|
| A | 1 | 全部参数、梯度和两份 Adam 矩 | 8 MiB | 2 MiB |
| B | 2 | DDP式复制，每台仍有完整训练状态；数据各一半 | 4 MiB | 2 MiB |
| C | 2 | 参数、梯度和两份矩均分；四组依次聚集与重分片 | 4 MiB | 2 MiB |

1 MiB 是 $2^{20}$ byte。激活与工作区容量都是本题给定的假设，不是用上一章的 CPU 对象数估出显存。B 的数据减半也不保证现实中所有激活严格减半；这里把它作为题目条件写明。

### 基础状态，哪些能除以设备数

在梯度已形成的阶段，A和B的每设备基础状态为：

$$
M_A=M_B=4bN+bK.
$$

前面的4分别对应参数、梯度、一阶矩、二阶矩。后面的 $bK$ 是16个 step 标量，总共64 byte。参数矩阵大小与 step 标量个数不能混在一起。

C假设每个 Parameter 都被两台设备均分，各台保留自己的对象及 step，因此：

$$
M_C=\frac{4bN}{P}+bK,\qquad P=2.
$$

前面的标量数组分片，step数量仍是每设备16个。它不是把任何状态一律除以二。

### 分片还要留出“此刻聚集起来”的空间

C在一组 forward 后重分片，backward 前重新聚集。四组等大，每组参数数目：

$$
G=\frac{N}{4},\qquad bG=1\text{ MiB}.
$$

本题假设本地分片仍保留，同时额外持有一组完整参数，因此要另外加 $bG$。没有预取下一组，也没有两组重叠。

反向还会形成当前组的完整参数梯度。它也不能凭空消失：C的2 MiB工作区明确分成两份 $bG$，一份存这组完整梯度，一份留给单独的 reduce-scatter 输入副本。归约输出直接写入 $M_C$ 已预留的梯度分片，不另建一份输出。实际框架的缓冲安排可以不同，这里只讨论这份明确的安排。

于是每设备的假设同时持有上界为：

$$
\begin{aligned}
H_A&=M_A+A_A+W_A,\\
H_B&=M_B+A_B+W_B,\\
H_C&=M_C+A_C+W_C+bG.
\end{aligned}
$$

这里 $A_j$ 是配置 $j$ 的激活容量，$W_j$ 是工作区。不要把下标A的配置名和激活符号混淆。

代入得到：

| 配置 | 基础状态 | 激活与工作区 | 额外完整组参数 | 每设备上界 |
|---|---:|---:|---:|---:|
| A | 16 MiB + 64 B | 10 MiB | 0 | 26 MiB + 64 B |
| B | 16 MiB + 64 B | 6 MiB | 0 | 22 MiB + 64 B |
| C | 8 MiB + 64 B | 6 MiB | 1 MiB | 15 MiB + 64 B |

这些相加项构成题目中的上界。某个阶段可能还没产生所有梯度，我们仍把完整梯度分片容量预留在内，避免用暂时没出现的值制造过低估算。

现实还可能有 allocator保留、库工作区、不同dtype的转换、额外通信bucket和碎片。它们在这道题中设为零，在真实部署中是待查项。表中小于设备容量，只表示通过本题的容量条件；实际仍要按[状态生命周期](/zh-cn/course/12-training-systems/training-memory-lifecycle)观察一次完整更新与保存阶段。

## 3. 省下状态，也要数搬运的东西

设完整参数或梯度载荷为 $D=bN=4$ MiB。通信列使用同一个口径：每个rank向远端**发送**的有效载荷，接收不再重复相加，不含协议头和索引，也不等于网卡测得的字节数。

环算法中，$P$个rank的一次all-reduce发送量是 $2(P-1)D/P$；all-gather或reduce-scatter各为 $(P-1)D/P$。这些关系来自前面的[集合通信](/zh-cn/course/12-training-systems/distributed-collectives)，不是新的速度测量。

| 配置 | 每步做什么 | 每rank每步发送量 |
|---|---|---:|
| A | 没有跨设备通信 | 0 |
| B | 一次完整梯度all-reduce | $2(P-1)D/P=4$ MiB |
| C | forward参数AG、backward参数AG、梯度RS | $3(P-1)D/P=6$ MiB |

C虽然分四组执行，每次处理的只是四分之一。把四组加起来才是一个完整 $D$，不能在上式外再乘四。

这张表说明C在给定条件下拿更多搬运换更少常驻状态。它不能直接说明C比B慢多少。传输是否和计算重叠、链路延迟、消息大小和设备拓扑都还没给出。

若改变策略，forward后继续留住完整参数，backward或许少一次AG，但保留容量也要同时改。不能把一种策略的低通信和另一种策略的低容量拼成一个不存在的方案。

## 4. 墙钟短，设备占用也一定少吗

继续给出一组**假设时间**：A完成全部工作用12秒，B用8秒，C用10秒。这些时间直接来自题目，不由上面的通信字节推算，也不是运行出来的结果。

时间区间从设备被这份作业占用开始，到十次更新及最后一次checkpoint成功完成、设备释放为止。它包括初始化、输入等待、计算、通信和保存等待。这份假想作业没有额外编译、预热或验证；真实作业若有这些阶段，应明确加在哪里。

定义有效吞吐 $R=Q/T$，设备占用时间 $E=PT$。乘法成立是因为本题全部设备在整个区间都由这个作业占用；若设备分时加入，应逐台累加实际占用时间。

[第 1204 节的读者包复跑](./training-profiling#updates-and-targets)里，T8 的十次更新比 T4 用时长，有效目标吞吐却更高，因为目标总数也多了一倍。本题三种配置的目标总数相同，所以耗时最短的方案一定有最高的有效吞吐。再往下看，算上设备数，答案会不会变？

| 配置 | 墙钟 $T$，假设秒 | 设备数 $P$ | 有效目标/秒 $Q/T$ | 设备秒 $PT$ |
|---|---:|---:|---:|---:|
| A | 12 | 1 | 约3413.33 | 12 |
| B | 8 | 2 | 5120 | 16 |
| C | 10 | 2 | 4096 | 20 |

B最早结束，但占用的设备秒多于A。C容量更低，在这组假设中却既没有B快，也没有A省设备秒。这个结论只属于这道题；不同硬件的每秒费用、能效、可用容量和任务质量还没比较。

### 两张卡用了八秒，按几秒计费？ {#device-seconds}

如果要给 B 算费用，还要看报价单的单位。假设每张卡每小时收费 9 元，两张卡用 8 秒，按秒计费就是 `16 × 9 / 3600 = 0.04` 元。若 9 元是整台双卡机器每小时的价格，计费时间就是 8 秒，结果为 0.02 元。这里假设没有最低计费时长和其他费用，只为练习换算。

若表里的时间要靠训练日志反推，先核对[速率有没有数完整次更新](./training-profiling#count-whole-update)。例如每次更新要累积四轮，日志却只拿一轮的数量除以整步时间，用这个偏小的速度估总时长就会高估。还要另外计入训练计时区间以外的设备占用。

现在给两种约束：

- 每设备可用24 MiB，并且11秒内结束：A既超容量也超时间，B和C符合题目条件。若目标是尽早结束，选B；若还要留更多容量余地，可继续考虑C。
- 每设备仍可用24 MiB，但设备秒最多15：A虽然只用12设备秒，却放不下；B与C都超设备秒。**这组候选没有可行方案。**

遇到后一种情况，答案不必硬选一个。可以重新设计更小的任务、精度、累积或重计算方式，再重新列条件。这样会改变容量或时间，必须重算相应项；不能只把预算不合适的数字删掉。

### 只差 64 字节，放得下吗？ {#training-budget}

先把每台设备的上限调到 15 MiB，保留 11 秒的截止时间。C 只要 10 秒，为什么还选不了？再把容量增加 64 B。最后用 24 MiB，依次试试 15 和 18 设备秒，看看哪一项限制起了作用。

<TrainingBudget />

这里用字节比较容量，等于上限也算符合。刚好放下只代表满足题面。上真机前还要给没有列进来的开销留余量。

## 5. 保存一份权重，离“接着训练”还差什么

假设刚完成第100次更新，准备进行第101次。

只保存模型参数，重新加载后通常可以推理。但Adam原来的动量没有回来，第101次更新的方向就可能变了。保存了动量，学习率调度器却从头计数，仍会改变更新。两者都恢复，数据又从第一条重读，也没有回到相同的位置。

最好把“能恢复”拆成三层：

| 层次 | 要求 | 单凭什么不能推出 |
|---|---|---|
| 权重可用 | 模型定义、权重和必要buffer匹配，能执行目标推理 | 文件存在、张量数量相近 |
| 逻辑训练状态完整 | 应用定义的模型、优化器、更新号、数据和随机性等共同对应同一边界 | 只加载model和optimizer |
| 有限轨迹相符 | 给定输入、软件、算法和布局下，恢复后若干步与事先参照相符 | 一次保存再读回相等 |

实验73保存并读回固定分片状态，检查数值和共享对象身份，支持它的状态往返结论；没有在恢复后继续更新，就不能称为训练轨迹验证。前面的性能观察实验还保存了限定的S3到S5继续过程，但也不能替任意随机或分布式任务作保证。

这里的“逻辑”指同一模型和优化过程应持有的状态；“物理布局”则指它们分在哪些rank、存成哪些片。布局改变后，逻辑目标可以保持，浮点加法顺序却仍可能变化。

## 6. 挑一个容易说清楚的保存边界

初次实现恢复，优先在一次有效更新完成后保存。此时应能按顺序说清楚：

1. 本轮所有有效目标已经处理，必要的梯度归约完成。
2. 是否真正执行optimizer更新已确定；启用scaler时不能把跳过的更新照常计数。
3. scheduler和scaler按程序约定完成相应动作。
4. 这次更新消费的数据位置已经提交。
5. 清理无需保留的梯度，得到共同对应一个更新号的状态。

这是一份应用合同。DCP不会替你在任意代码行自动找出这个边界。

若要在累积到一半时保存，还得记录已有梯度、已处理微批、全局分母、是否同步等信息。复杂度来自真实状态更多，不是多存一个step字段就够。本章的完整设计选择更新边界，不加入半轮恢复实验。

### 保存清单应贴着程序写

| 状态 | 要回答的具体问题 |
|---|---|
| 模型与buffer | 哪个模型定义，哪些名称/全局形状/dtype，哪些参数共享同一对象？ |
| optimizer | 参数组、超参数、动量、二阶矩、step与模型名称是否匹配？ |
| scheduler | 已经跟随几次有效更新，恢复后下一次调用会不会重复推进？ |
| scaler | 是否启用；若启用，缩放与增长状态怎样保存？ |
| RNG | 实际用了哪些Python/CPU/CUDA或自建generator，由谁持有？ |
| 数据 | 数据和预处理版本、顺序、epoch、已提交游标、各rank分配规则是什么？ |
| 运行协议 | 有效更新号、精度、group/mesh、软件版本和保存完成标记是什么？ |

本题没有scaler，填“不适用”是准确的；填一个从未出现的scale值就是造状态。即使没有dropout，也仍应检查数据打乱或采样是否使用随机数，不能从“模型没有随机层”跳到“程序没有RNG”。

数据加载器可能提前取出下一批，但取出不等于这批已经用于更新。恢复游标若按prefetch最远位置保存，就可能跳过从未训练的样本。先定义“提交到哪条数据”，再选择加载器的状态接口。

### 两处错误碰巧抵消了 {#resume-cursor}

接着训练后，权重和动量都跟连续训练一样，能放心去睡觉了吗？先只看一步，再多看一步。

暂时放下上面的 Adam 和大模型。这里的模型只有一个数，叫权重 `w`，无论给它哪条记录，它都预测 `w`。从 0 号开始，每次依次取两条。八条记录的目标值是 `2, 6, 1, 3, 3, 5, -1, 1`。**游标指向下一条还没用于更新的记录**。游标等于 8 时已经读完。

每条记录的损失是预测误差的平方除以 2，两条损失取平均。因此梯度就是当前权重减去两条目标的平均值。每次更新只做三笔计算。

1. 梯度 `g = w - 目标均值`。
2. 把上一次动量留一半，加上本次梯度，得到新动量 `v = 旧动量 / 2 + g`。
3. 用新动量调整权重，`w = 旧权重 - v / 2`。

开始时权重、动量都是 0。第 1 步用 0、1 号，目标均值为 4，梯度为 −4，动量变成 −4，权重变成 2。假设加载器已把 2、3 号也取到手里，但还没用它们训练。保存时应该写入游标 2。若按预取进度写入 4，重启后这两条就没机会参与更新了。

先分别勾选两种错误，观察第 2 步的权重偏向哪边。再同时勾选，看哪一步才露出差异。

<ResumeCursor />

<details class="check-question">
<summary>为什么两种错误一起出现，第 2 步反而对上了？</summary>

正常接着读时，2、3 号的目标是 1 和 3，均值正好等于权重 2，梯度为 0。旧动量留下的 −2 让权重从 2 走到 3。

同时犯两个错时，4、5 号的均值是 4，梯度变成 −2。旧动量被清空，这次的新动量仍是 −2，权重仍是 3。**相同的 −2，一次来自历史，一次来自读错的那批数据。** 此时两边的游标已经分别到了 4 和 6。

第 3 步，正常路径读 4、5 号，梯度为 −1，动量为 −2，权重升到 4。错误路径读 6、7 号，梯度为 3，动量为 2，权重降到 2。只核第 2 步的权重和动量会漏掉这个错误，逐步核样本编号和梯度就能更早发现。

</details>

### 关掉进程再接着算 {#resume-process}

在一个新目录里把这段代码保存成 `resume_pair.py`。只用 Python 标准库。每行数字依次是**更新号、两条样本的编号、梯度、新动量、新权重**。这道题的数据顺序和更新规则已经写死在程序里，没有其他随机状态。

```python
import json
import sys
from pathlib import Path

targets = [2, 6, 1, 3, 3, 5, -1, 1]
file = Path("step1.json")


def advance(state):
    i = state["cursor"]
    a, b = targets[i:i + 2]
    g = state["w"] - (a + b) / 2
    v = state["v"] / 2 + g
    w = state["w"] - v / 2
    step = state["step"] + 1
    print(step, (i, i + 1), g, v, w)
    return dict(step=step, cursor=i + 2, v=v, w=w)


if sys.argv[1:] == ["save"]:
    start = dict(step=0, cursor=0, v=0, w=0)
    first = advance(start)
    with file.open("x", encoding="utf8") as out:
        json.dump(first, out)
    second = advance(first)
    advance(second)
elif sys.argv[1:] == ["compare"]:
    saved = json.loads(file.read_text("utf8"))
    for name, changes in [
        ("完整", {}),
        ("清空动量", {"v": 0}),
        ("跳过一批", {"cursor": 4}),
        ("两处都改", {"v": 0, "cursor": 4}),
    ]:
        print(name)
        second = advance({**saved, **changes})
        advance(second)
else:
    raise SystemExit("请指定 save 或 compare")
```

在该目录分两次执行。第一条把第 1 步的四个数写进 `step1.json`，随后在内存里连续算完第 2、3 步作为参照。文件已存在时程序会拒绝覆盖。第二条命令启动新进程，只从这个文件取回保存状态，再从同一份状态分别出发。

```powershell
python -B -S -X utf8 resume_pair.py save
python -B -S -X utf8 resume_pair.py compare
```

把各条路径最后一列抄出来，按行对照。只露出第 2 步权重这一列，猜猜哪两行会认错。

| 恢复方式 | 第 2 步样本编号 | 第 2 步权重 | 第 3 步权重 |
| --- | --- | ---: | ---: |
| 完整 | 2、3 | 3 | 4 |
| 清空动量 | 2、3 | 2 | 3 |
| 跳过一批 | 4、5 | 4 | 3 |
| 两处都改 | 4、5 | 3 | 2 |

只按第 3 步权重分组，又会把中间两行归到一起。去[检查点与训练恢复](/zh-cn/course/04-neural-networks/checkpoints-and-resume#漏一项状态-具体从哪一步分开)对照一个真正带学习率调度器的六步实验，看看那里哪项遗漏会晚一步才显现。

## 7. 分片文件由谁写，什么时候算完成

Distributed Checkpoint，简称DCP，处理的是按目标布局保存和加载状态。这里采用PyTorch 2.8的固定接口。

参加保存的进程组成员共同调用保存，提供对应的逻辑key。各rank制定本地计划，协调者组织全局计划，各rank写数据，最后才完成元数据。选定完整shard group保存的特殊用法，也要求那个组内的必要成员参加；不能把“协调者负责元数据”理解成“只有rank0调用就行”。[保存接口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_saver.py#L76-L182)、[计划、写入与finish](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_saver.py#L308-L379)

可以把保存目录理解为数据片和目录索引：前者有数值，后者告诉加载器它们对应哪些全局张量和区间。只看见几个 `.distcp` 文件，还不能认定整份checkpoint已完成。

在采用的本地FileSystemWriter中，所有数据写入结果成功汇集后，协调者写 `.metadata.tmp`，按配置进行同步，再重命名成 `.metadata`。这是这个实现的完成协议；它不是对任意磁盘断电、网络存储或对象存储行为的通用保证。[FileSystemWriter.finish](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/filesystem.py#L729-L758)

读取时也要先建立目标模型、目标分片布局和存储。加载器才知道当前rank要从保存状态取哪些块。全局形状检查不能替你把旧词表自动扩成新词表，也不会重建模型定义里遗漏的权重共享关系。

### Stateful不是自动发现全部训练状态

Stateful对象提供 `state_dict()` 和 `load_state_dict()`。DCP可以调用它们，但里面包含什么仍由应用写。官方AppState示例包装model与optimizer；scheduler、RNG和数据游标不会因使用了这个类名就自动出现。

默认加载检查“请求的key是否存在”。如果应用根本没请求data_cursor，加载器不会知道你漏掉它。严格加载和完整应用清单是两件事。[Stateful接口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/stateful.py#L7-L39)、[请求key的严格检查](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/default_planner.py#L453-L483)

名称层级也要一致。若保存的是 `{"app": AppState(...)}`，里面才有model，加载时不能随意改成顶层 `{"model": ...}`，期待框架自动去掉app这一层。连贯例子应沿用同一层级，或明确转换格式。

## 8. “异步”到底允许哪一步先继续

参数下一步就会改变，磁盘可能还在写上一份状态。让后台直接读不断变化的参数，会把不同时间点的数据混在一起。

通常先把待保存状态放进独立缓冲区，再让后台写这份缓冲区。前一步称为staging。于是有两个问题：

- 原训练张量什么时候可以继续改？需要确认staging已经安全。
- 保存缓冲区什么时候可以复用，checkpoint什么时候能宣布成功？需要确认最终保存结束并且没有报错。

采用的PyTorch 2.8 `async_save` 返回一个 `concurrent.futures.Future`，表示最终保存的结果或异常。不要给这个版本调用新版本才有的双Future接口。[2.8 async_save](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_saver.py#L186-L294)

默认FileSystemWriter使用BlockingAsyncStager，同步复制受支持状态后再交给后台线程。对这里采用的普通张量状态，调用返回后原张量可以继续更新；后台尚在读取staged缓冲区，缓存不能提前被下一份快照覆盖。

自定义stager可能采用不同同步方法。`should_synchronize_after_execute=False` 也不能单独证明复制完成或未完成：默认BlockingAsyncStager设为False，是因为它已经阻塞复制完了；真的异步stager若设为False，则需要调用方在修改原状态前履行同步责任。[staging合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/staging.py)

下面用 Python 3.11 及以上版本表示**默认 stager 下的控制顺序**。`train_one_update`、`app`与各rank一致的 `checkpoint_ids` 由完整训练程序提供，不是独立可运行的多进程例子：

```python
import torch.distributed.checkpoint as dcp

pending = None
try:
    for checkpoint_id in checkpoint_ids:
        train_one_update()
        # 已提交更新号和数据游标，并清理了梯度。
        if pending is not None:
            previous, pending = pending, None
            previous.result()      # 等到成功，才可复用保存缓冲区。
        pending = dcp.async_save(
            {"app": app}, checkpoint_id=checkpoint_id
        )
except BaseException as update_error:
    if pending is not None:
        try:
            pending.result()
        except BaseException as save_error:
            raise BaseExceptionGroup(
                "训练和后台保存都失败了", [update_error, save_error]
            ) from None
    raise
else:
    if pending is not None:
        pending.result()           # 最后一份没有下一轮替它等。
```

每个checkpoint_id对应一个新的保存位置，所有参与rank采用同一份调用顺序。`app` 必须提供应用需要的状态，游标和随机数状态也得自己放进去。

想象第 1 份保存还在写，第 2 步训练报错了。退出前仍要检查第 1 份保存。如果它也失败，`BaseExceptionGroup` 把两条原因一起交给上层。反过来，如果是在 `previous.result()` 处发现上一份保存失败，`pending` 已经清空，同一份结果只检查一次，程序也不会启动下一份保存。这段代码处理单个进程看见的异常。多进程还要协调各个 rank 的退出，否则有的进程可能仍在等待集体通信。

`pending.done()`只表明调用结束，结束也可能是失败。`result()`会拿到结果或抛出保存异常。只在循环开头等待“上一份”、退出时不等最后一份，会留下一个尚未确认成功的保存任务。销毁通信组或退出之前，也需要完成这一步。

<details>
<summary>深入看：为什么不能把所有对象都叫作独立快照</summary>

普通Tensor的CPU staging路径会建立目标并复制，但不能据此断言任意Python对象都会自动深拷贝。固定实现的递归helper对BytesIO保留原引用，CPU状态创建中的零维DTensor分支也有直接返回原对象的路径。若应用依赖这些对象，必须另行确认其保存期间是否会被修改，以及如何取得安全快照；本章的普通张量示意不替这些组合背书。[CPU状态创建与复制](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/_state_dict_utils.py#L334-L524)、[BytesIO原引用分支](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/_state_dict_utils.py#L117-L121)

同样，调用model.state_dict拿到字典，并不等于所有tensor已经复制并冻结。需要分清“整理引用”“完成快照”和“写完文件”三个动作。

</details>

### CPU缓冲区也要进入资源账

checkpoint的CPU staging、训练时CPUOffloadPolicy、最终写到磁盘，是三个不同阶段。后台保存占用的CPU内存不因GPU开始下一步而消失；pinned缓冲区还可能被缓存保留。

按节点计算时，应累加这个节点上的rank及其缓冲区，不能把整个world size当作每台机器的进程数。本题保存边界已清理梯度，仅模型和Adam状态的逻辑载荷为：

$$
\begin{aligned}
S_A=S_B&=3bN+bK\\
       &=12\text{ MiB}+64\text{ B},\\
S_C&=\frac{3bN}{P}+bK\\
   &=6\text{ MiB}+64\text{ B}.
\end{aligned}
$$

这不是实际文件长度，也不是自动去重后的全局磁盘占用。数据/RNG/应用元数据仍必需，只是题目没有给它们的大小。若GPU训练状态和CPU快照同时存在，它们分别占各自资源，不能用一个“总模型大小”把二者抹平。

## 9. 从两张设备换成四张，什么还能保持

假设保存时两张设备各持一半，恢复时四张设备各需要四分之一。支持的DCP加载流程可以依据目标布局读取所需块，逻辑张量未必非要按原来的文件分片方式重新分配。[加载接口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_loader.py#L53-L245)

但张量能重新分片，只解决了一个问题：新rank拿到需要的模型状态。还应逐项决定：

| 变化 | 必须重新确定 |
|---|---|
| 数据分给更多rank | 全局样本顺序与有效batch是否相同，各rank取哪一段？ |
| 局部样本数变少 | loss分母、梯度平均与累积次数怎样组合？ |
| 随机数调用位置改变 | 采用按rank、样本或其他方式定义的随机策略，承诺哪种复现程度？ |
| 浮点归约顺序改变 | 是否允许舍入差异，比较哪些量与容差？ |
| 张量布局改变 | 所用DTensor/TP/EP布局与当前加载器是否支持，名称和共享关系是否保持？ |

rank专有的RNG或游标也需要独立的命名和归属。不能让各rank用同一个普通key存不同值，再假定去重后的保存一定保留每一份。

“可继续优化相同目标”是有价值的能力，但不是bitwise重放。若确实要求后者，就需要固定更严格的软件、拓扑、输入顺序与随机条件，并做对应的有限轨迹比较。跨PyTorch版本、任意自定义并行布局和模型尺寸变化不能从“支持改变world size”一句话推出。

## 10. 用已有实验作证据，别拼一张虚假的系统排行榜

这一编各实验处理的问题不同：

| 证据 | 可以据此判断 | 不能据此外推 |
|---|---|---|
| 一次更新的对象观察 | optimizer首次创建状态、哪些对象仍可达 | GPU真实峰值与零观察开销 |
| 固定重计算对照 | 给定路径的输出、梯度和状态对应 | 任意dropout重放、所有设备都提速 |
| 两进程Gloo对照 | 固定有效目标下梯度与更新对应 | NCCL扩展率与分布式故障恢复 |
| 分片状态往返 | 固定状态的数值、布局和共享身份 | 继续训练若干步仍一致 |
| TP/SP/CP对照 | 给定小输入的前后向关系 | 训练质量、实际网络或吞吐 |
| 本章三配置表 | 给定假设下的资源和选择结果 | 某张真实GPU一定放得下、一定这么快 |

模型、dtype、shape和计时边界不一致的几个实验，不能按各自一个数字排“最佳系统”。复用它们的机制结论就够了，不需要为了综合章节把旧训练全部重跑。

失败成本也不能消失。前面性能观察实验首跑已经完成30次更新、360个有效目标，之后trace导出检查失败。保留原结果后，只补采缺少的4次更新、48个目标；累计工作为34次更新、408个目标，而不是只算最后一次成功。正常计时与带诊断的补采也分别保存，不能混成同一组速度样本。

### 两次调用等于连续两步吗？ {#resume-records}

用本章开头的实验包做一次核对。在解压后含有 `labs` 的目录里新建 `read_boundary.py`，粘贴下列代码，运行 `python -B -S -X utf8 read_boundary.py`。先找是谁完成了更新，再看这份记录能支持怎样的结论。

```python
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


base = Path("labs/72-data-parallel-training/results")
for version in ("reference-v1", "reference-linux-v1"):
    folder = base / version
    print(version, read(folder / "run.json")["status"])
    for role in ("reference", "rank-0", "rank-1"):
        log = read(folder / (role + "-progress.json"))
        steps = log["actual"]["optimizer_step"]
        print(role, log["current"], steps["completed"])

folder = Path("labs/73-sharded-training-state/results/reference-v1")
ckpt = read(folder / "checkpoint.json")
print("保存时的步号", ckpt["step"])
for rank in ckpt["ranks"]:
    items = list(rank["parameters"].values())
    print(rank["rank"], [sum(len(x[k]) for x in items)
                         for k in ("p", "m", "v")])
```

前两组输出的最后一列是各自完成的优化器调用数。

| Lab72 目录 | 整次运行 | 全批参照 | 进程 0 | 进程 1 |
| --- | --- | ---: | ---: | ---: |
| `reference-v1` | failed | 2 | 0 | 0 |
| `reference-linux-v1` | complete | 2 | 2 | 2 |

第一组两个进程都停在 `init_process_group`，全批参照已经算完。第二组两个进程都完成了 A、B 两例，每例的两边合作完成同一次更新。**A 和 B 各从初值出发**，不能把两个进程的次数加成四步，也不能拿 B 当作接在 A 后面的第二步。[两份数据怎样合成一次更新](/zh-cn/course/12-training-systems/data-parallel-training)列出了这两例的有效目标和梯度比较。

再读最后三行。Lab73 的步号是 3，两个分片中，参数、一阶矩、二阶矩的有效数目分别是 `[8, 8, 8]` 和 `[5, 5, 5]`。每种各有 13 个数。起始步号 2 是实验给定的条件，只做了一次逻辑更新。这个脚本只清点字段和长度。要核对数值、分片归属和共享关系，继续看[分片状态实验](/zh-cn/course/12-training-systems/sharded-training-state)。

### 自己做一次完整设计

TS-H就是本章的三配置题，不另外训练模型。完整交付应包含：固定工作量与全局loss，状态/暂存/通信假设，各项公式和单位，两组限制下的选择，以及一份贴着应用状态写的保存清单。题目的原始输入和公式保存在[配套设计](https://github.com/DocJlm/llm-from-zero/blob/main/research/reading/training-systems-recovery-design.md)。

想把设计升级为真实设备实验时，先选一份配置和一段固定工作，不把三种后端全部重写。保存一次明确更新边界，并分别检查文件完成、逻辑状态完整和恢复后的有限轨迹。提前固定输入、运行次数、容差与失败保存方式，再开始执行。真实设备数据与本章假设表应另列，保留原始重复值；如何量时间回看[性能观察](/zh-cn/course/12-training-systems/training-profiling)。

## 11. 练习

### 练习1：把设备数加进公式以前

有人说C用了两台设备，所以基础状态应为 $(4bN+bK)/2$。与本章的合同相比，哪里错了，差多少？

<details>
<summary>展开详解</summary>

本题每个Parameter都在每台设备上保留一个本地对象和step标量。四份大数组的标量数除以二，16个step仍各占4 byte，所以应为 $4bN/2+bK$。错误公式把step的64 byte也除以二，每设备少算32 byte。这里差值很小，错误却暴露了没有先确定状态归属；大型程序中遗漏另一份参数副本会大得多。

</details>

### 练习2：容量少了，搬运为什么多了

C四组forward后都立即重分片。某人把每rank发送量写为 $3(P-1)D/P\times4$。请解释多乘的四来自什么误会。

<details>
<summary>展开详解</summary>

$D=bN$已经是全模型载荷。每组只有 $D/4$，单组两次AG加一次RS为 $3(P-1)(D/4)/P$，四组相加恰好回到 $3(P-1)D/P$。错误公式把每组当成整个模型发了一遍。在本题P=2时正确是每rank每步6 MiB远端发送，不含接收重复计数或协议开销。

</details>

### 练习3：没有方案符合预算，也算答案吗

容量限制保持24 MiB，设备秒上限从15改为18。仍用本章同一组假设，哪些配置满足？这能说明它们具有相同货币成本吗？

<details>
<summary>展开详解</summary>

A仍然超过容量。B需要16设备秒，在18以内；C需要20设备秒，仍不符合。因此只有B同时满足两项约束。设备秒不是货币：必须再给各设备的计费、占用粒度和其他费用才能比较钱。不同硬件的一秒也不能直接当作相同算力或相同能耗。

</details>

### 练习4：加载成功，却把数据读过头了

保存时optimizer已完成更新100，加载器预取到了下一批末尾。程序把“已经取出”的位置当作已提交游标保存。恢复后可能发生什么，怎样定义更准确的状态？

<details>
<summary>展开详解</summary>

预取批可能尚未用于任何更新。如果恢复从预取末尾开始，这些样本会被跳过。应用应按已完成更新实际消费的数据提交游标，并记录数据顺序与分片规则；尚未消费的预取数据可以丢弃后按同一顺序再取，或者明确保存其队列及对应状态。不能只靠加载器读到了哪一项判断训练完成到哪里。

</details>

### 练习5：最后一份Future

循环每次开始都等待上一份异步保存，循环结束后直接退出。即使 `pending.done()` 返回True，为什么仍不够？

<details>
<summary>展开详解</summary>

最后一次保存没有下一轮替它等待。退出或销毁通信组前要对它调用 `result()`，确认成功或取得异常。done为True还可能表示保存失败，不能代替result。若保存缓冲会复用，同样要在复用前等前一份最终保存完成；原训练张量可修改的边界则取决于staging合同，不能把两个边界混成一个。

</details>

### 练习6：换world size后，该怎样写结论

两rank保存的参数和Adam状态，成功加载到四rank，全局形状和值对应。还没有运行下一步。下面哪句话有证据：①可以按新布局读到这些状态；②恢复后的训练轨迹与原来逐bit相同；③应用全部恢复状态已经齐全？还缺哪些检查？

<details>
<summary>展开详解</summary>

目前支持①在这次采用的布局和读取范围成立，不能推出②或③。还需核应用清单里的scheduler/scaler适用性、RNG、数据游标与分配、更新号、共享身份、参数组及全局loss。要比较后续轨迹，需事先定义参照、有限步数、输入与容差，再实际执行。改变rank数可能改变样本组合、随机数调用和归约顺序，即便继续同一个目标，也未必逐bit一致。

</details>

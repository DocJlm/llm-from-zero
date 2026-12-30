---
id: course-training-profiling
title: 一次更新慢在哪里，怎样把时间量清楚
description: 从10毫秒的更新为什么能加出21毫秒开始，读懂计时边界、嵌套事件、算子聚合和Profiler的采集周期。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1204
prerequisites:
  - id: course-training-step-execution
    title: 一次参数更新，程序到底做了什么
    link: /zh-cn/course/12-training-systems/training-step-execution
  - id: course-compute-and-bandwidth
    title: 算得少，为什么不一定更快
    link: /zh-cn/course/12-training-systems/compute-and-bandwidth
  - id: course-moving-training-to-gpu
    title: 把同一训练任务搬到GPU：设备、精度、分母和计时
    link: /zh-cn/course/07-first-training/moving-training-to-gpu
related:
  - course-training-memory-lifecycle
  - course-architecture-budgets
  - course-rl-resource-costs
goals:
  - 给一次计时划定边界，并说明预热、更新、日志和保存是否在内
  - 从嵌套区间推导self与total，读懂按shape聚合后的调用次数和平均值
  - 分开保存正常速度样本和带Profiler的诊断记录
  - 根据真实证据提出下一项检查，而不是凭算子排名承诺加速
code: labs/67-training-profiling/run_lab.py
sources:
  - title: nanochat 梯度累积时的吞吐计数修订
    url: https://github.com/karpathy/nanochat/commit/dfc88334b61a3acaf3ec3e61d415d160214f07e9
    version: 对照第一父版本 eb11bb0 和合并版本 dfc8833，核对两份训练脚本的批量计算、计时与日志，单独复算速率表达式
  - title: nanochat 训练脚本中的批量和两条计时样例
    url: https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/run1000.sh#L52-L62
    version: 采用脚本注释中保留的显示值，未据此推断训练所用提交或实际费用
  - title: Datawhale，Hello-GPU 两阶段归约的两次启动
    url: https://github.com/datawhalechina/hello-gpu/blob/9abf09618682c9c65ad5dfe288ceb9fa06a8e315/code/part2-kernels/chapter9/reduction_hip.hip#L244-L251
    version: 固定提交 9abf096，核对第九章 HIP 源码的两处同名启动与跟踪汇总。未复测速度。
  - title: Lab67 首次运行报告
    url: https://github.com/DocJlm/llm-from-zero/blob/main/labs/67-training-profiling/results/reference-v1/report.json
    version: reference-v1，实验原件摘要以 260c1020baa5 开头，路径整理副本以 0412ad72cdb7 开头。首次 trace 导出失败，普通计时仍保存在 samples_ns。
  - title: 第十二编读者包独立复跑记录
    url: https://github.com/DocJlm/llm-from-zero/blob/main/research/first-edition-review/part12-archives.json
    version: part12-archives.json，文件 SHA-256 前 12 位为 be61fa942a9e。Lab67 的两组计时保存在 checks → 67 → shapes。
  - title: PyTorch Profiler
    url: https://docs.pytorch.org/docs/2.8/profiler.html
    version: 2.8；采用profile、schedule、record_function、events、key_averages和Chrome trace接口
  - title: PyTorch Benchmark Utils
    url: https://docs.pytorch.org/docs/2.8/benchmark_utils.html
    version: 2.8；Timer.timeit、autorange和Measurement的调用/计量合同
  - title: PyTorch Profiler与Timer固定实现
    url: https://github.com/pytorch/pytorch/tree/ba56102387ef21a3b04b357e5b183d48f0afefc7
    version: v2.8.0；采用范围见研究台账，不代表通读整个框架
---

<script setup>
import TrainingRates from '../../../.vitepress/theme/components/TrainingRates.vue'
import ProfileEvents from '../../../.vitepress/theme/components/ProfileEvents.vue'
</script>

# 一次更新慢在哪里，怎样把时间量清楚

你把学习助手的训练程序跑起来了。屏幕上不断出现新的一步，loss也在变化，可是速度比预想慢。你想看看时间花在哪，于是给整次更新、前向计算、矩阵乘法都加了计时。

最后得到一组看起来矛盾的数字：整次更新10毫秒，表里的时间相加却有21毫秒。

先别急着找计时器的bug。前向本来就在更新里面，矩阵乘法又在前向里面。把它们逐行相加，就像把“从家到公司的时间”“其中坐地铁的时间”“地铁经过某一站的时间”再加一次。

这一章要让这张表读得通。我们先确定“从哪里开始等，到哪里算结束”，再看更新里的区间怎样嵌套，最后把普通计时和一次带仪器的诊断对起来。上一章的[计算与搬运下界](/zh-cn/course/12-training-systems/compute-and-bandwidth)给出了理想限制；这里开始检查实际程序还在哪些地方花了时间。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab67 同时保留了首次导出失败的记录和修复后补采的两份 trace。自己复算时请给新计时和事件另建目录。

只想读计时结果，可以先看[两次运行的对照图](#updates-and-targets)。图下的复算程序只用 Python 标准库。要亲自跑训练，再按第 8.1 节准备环境。

## 1. 先画两条线：从哪里开始，到哪里结束

训练循环里，一次更新前后至少可能有这些事情：

    取数据 → 整理成batch → 搬到设备
           → 清空梯度 → 前向 → loss → 反向 → optimizer.step
           → 读出日志数字 → 写日志 → 保存checkpoint

如果甲从“清空梯度”开始量，乙从“取数据”开始量，两个人即使使用同一份模型，也可以得到不同的速度。先说明边界，数字才有可比性。

本章的小实验选择一个很明确的区间：输入已经在CPU内存里准备好，从调用一次更新函数前开始计时，直到这次更新完成、函数里的输出引用清理并返回之后结束。区间包含清空梯度、前向、loss、反向和参数更新。初始化、准备输入、复制检查点、写结果文件放在外面。

这回答的是“这些已准备好的数据完成一次模型更新要多久”。要回答“从训练数据盘里读出下一批，直到更新结束要多久”，需要另把取数过程纳入边界。

还记得[CPU迁移到GPU](/zh-cn/course/07-first-training/moving-training-to-gpu)时的异步执行吗？CPU可以先把GPU工作排进队列，再继续执行下一行。此时Python函数返回，可能只是工作已经交出去。

所以CPU上的完整函数计时，不能原封不动当成GPU完成计时。测GPU墙钟时，需要先排清旧工作，再让本次工作完成后才停止计时。同步的位置应围住我们要量的区间；在每个小算子后都插一个同步，会改变原来的执行顺序和重叠机会。

### 预热会做真工作

第一次运行可能包含一些后面不用重复做的准备：建立优化器状态、初始化库、准备内存等。有些执行路径还会编译或选择算法。把第一次和后面的运行混在一起，很容易误判日常速度。

常见办法是先运行几次，再正式计时。这些叫预热。但是“没有放进速度统计”不等于“没有发生”。

对一段只读输入的矩阵乘法，预热主要改变运行环境。对一次训练更新，预热还改变权重和优化器；如果其中使用了随机操作，也会推进相应的随机状态。本章预热三次后，模型已经到了完成第三次更新的状态，记作S3。随后的十次计时会接着更新到S13。我们会把这三次也记入实际工作总数。

### 计时里的一行日志，也可能改变边界

一个常见写法是每步都读取loss的Python数字，并且打印。CPU上的数值读取很方便；在GPU路径里，取得这个数字可能需要等待设备完成相关工作。终端输出也可能等待。

如果目标是量“包含每步日志的日常训练”，把它放进去有道理。如果目标是观察模型更新本身，就在边界外按约定频率记录。关键是实验描述和程序真正做的事情一致。

本章更新函数不返回logits或loss，也不在区间里读取loss标量。它显式清理这两个局部引用，再返回。模型、梯度和优化器仍然保留；这不是说一次更新结束后所有张量都释放了。

## 2. 十次时间都留下，再谈快慢

一次运行很慢，可能真是工作更多，也可能恰好遇到系统里的其他工作。只保留最快的一次，读者看不到这种波动。

我们固定运行次数，保存每一次的原始纳秒值，再从这些值计算摘要。纳秒的换算关系是：

$$
1\ \mathrm{ms}=10^6\ \mathrm{ns},\qquad
1\ \mathrm{s}=10^9\ \mathrm{ns}.
$$

时钟返回纳秒单位，不表示这台机器有“每一纳秒都准确”的测量能力。单位和精度是两件事。

先用一组明确假设的数字练习。六次更新耗时分别是：

$$
9,\ 10,\ 10,\ 11,\ 12,\ 30\quad\mathrm{ms}.
$$

中位数是排好序后中间两个值的平均，也就是10.5毫秒。最小9、最大30，说明其中有一次明显较慢。把30删掉再报告，会隐藏这组数据的特征；仅凭它也不能断言模型偶尔会遇到某种固定故障。

四分位距，英文缩写IQR，是第三四分位数减去第一四分位数。为了让计算可以复查，本章用线性插值：对已经排序的 $n$ 个值，分位数 $p$ 的下标是 $p(n-1)$，下标从0开始。

上面六个数中，第一四分位下标为1.25，落在10和10之间，结果仍是10。第三四分位下标为3.75，在11与12之间，结果11.75。于是IQR为1.75毫秒。这是这六个数的描述，不是“快了多少已经达到统计显著”的证明。

### token/s 的分子和分母分别是什么 {#token-s的分母-也需要写清楚}

设第 $i$ 次更新耗时为 $t_i$ 秒，处理 $q_i$ 个有效训练目标，则这次更新的有效目标吞吐是：

$$
v_i=\frac{q_i}{t_i}.
$$

这里的“有效”指确实参与了本次loss目标的那些位置。假如一个batch有两条各8位置的输入，其中总共只有12个位置参与loss，稠密模型仍可能计算了16个位置。于是有两种不同的报告：

$$
\begin{aligned}
\text{执行位置吞吐}&=\frac{16}{t_i},\\
\text{有效目标吞吐}&=\frac{12}{t_i}.
\end{aligned}
$$

它们都可以有用，但要写出名字。padding不计loss，并不自动让设备跳过这些位置的全部计算。

多次更新合并时，总有效目标数除以总时间为：

$$
v_{\mathrm{combined}}
=\frac{\sum_i q_i}{\sum_i t_i}.
$$

这也不是把每次的token/s取算术平均。假设两次都处理8个目标，分别耗时10与30毫秒，每次速度为800与约266.67目标/秒；算术平均约533.33，而两次一起完成16个目标用了0.04秒，合并速度是400目标/秒。算术平均给这两次速度相同权重，合并速度按它们实际消耗的时间算整段工作。

本章真实结果会分别保存每次的时间、每次速度的中位数、合并速度，不把几个名字混成“平均token/s”。

### 显示的吞吐变成四倍，训练真的变快了吗？ {#count-whole-update}

两个人拿到**同一次更新**的记录。小林算出每秒 256 个位置，小周算出每秒 1,024 个位置。用的都是同一只计时器。先看这道练习给出的条件。

两张卡各有一个模型副本。每轮每张卡读 4 条序列，每条 8 个位置，全都参与计算。显存有限，连续做 4 轮前向和反向，把梯度累积起来，才更新一次参数。**从第一轮开始到更新结束，合计 0.25 秒。**

先数一数这 0.25 秒里，两张卡一共处理了多少个位置。

| 数到哪里 | 怎么算 | 位置数 |
| --- | --- | ---: |
| 一张卡的一轮 | 4 条 × 每条 8 个位置 | 32 |
| 两张卡合起来的一轮 | 2 × 32 | 64 |
| 整次更新 | 4 轮 × 64 | 256 |

小林用一轮的 64 除以 0.25。小周用四轮的 256 除以 0.25。计时器包住四轮，所以小周算出的 **1,024 个位置/秒** 才能描述这段工作。把 0.25 秒乘回去，应该能找回两张卡合计处理的 256 个位置。

```python
per_round = 2 * 4 * 8
rounds = 4
seconds = 0.25
print(int(per_round / seconds))
print(int(per_round * rounds / seconds))
```

把 `rounds` 改成 1，再运行一次。两行都会打印 256。只用不累积的例子测试，很容易让计数错误留在程序里。练习里固定了耗时，为的是看清分子变化。真改训练配置时，要重新计时。

**这类问题在真实项目里出现过。** 看 nanochat 的[批量计算](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/scripts/base_train.py#L98-L105)和[训练循环](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/scripts/base_train.py#L263-L303)。先找到 `t0` 和 `t1`。中间有一个按 `grad_accum_steps` 重复的循环，循环结束后还要做优化器更新。再看[修订前后的两行差异](https://github.com/karpathy/nanochat/commit/dfc88334b61a3acaf3ec3e61d415d160214f07e9)。预训练与中间训练的速率都从一轮的数量改成了整次更新的数量。计时范围没有变。

拿[作者留在脚本里的一个例子](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/run1000.sh#L52-L62)反查。每轮 131,072 个位置，每次更新 524,288 个位置。显示速度是每秒 83,385 个，显示时间是 1,571.88 毫秒。换成秒再相乘，得到约 131,071，接近一轮。按整次更新量除以显示时间，约为每秒 33.35 万个位置。这是根据显示值复算的近似数，无法从中还原取整前的精确速率。

<details class="check-question">
<summary>已经有每秒的整数了，直接乘累积轮数行不行？</summary>

试试每轮 5 个位置，累积 3 轮，合计用时 0.75 秒。先用 5 除以 0.75 再取整数，得到 6。把 6 乘 3 只能得到 18。用 15 除以 0.75 才得到 20。日志里的速率和毫秒数都可能已经舍去一部分精度。保存原始计数和计时值，最后一步再取整。

</details>

还有两个前提。两张卡必须在处理各自的数据，不能把两张卡合作计算的同一批输入重复算两遍。要报告有效目标吞吐，还得逐轮数出真正参与损失的目标。最后一轮不满时，按实际数量相加。可以接着查[实验里怎样用十次计时核对有效目标](#updates-and-targets)。

## 3. 10毫秒为什么能加出21毫秒

现在画一条只含一个线程、没有异步工作的时间线。下面是为了手算给出的假设区间，不是实验结果：

    时间/ms    0  1  2           6  7  8  9  10
    update     ├─────────────────────────────┤
      forward     ├─────────────────┤
        matmul       ├───────────┤
      optimizer                         ├──┤

精确起止如下。方括号只是方便标时间，不表示某个数组。

| 区间 | 起点/ms | 终点/ms | 整个区间包含多少时间 |
| --- | ---: | ---: | ---: |
| update | 0 | 10 | 10 ms |
| forward | 1 | 7 | 6 ms |
| matmul | 2 | 6 | 4 ms |
| optimizer | 8 | 9 | 1 ms |

Profiler里常见的CPU total，回答的是这个区间从头到尾多长。update的10毫秒已经包括forward和optimizer，forward的6毫秒又包括matmul的4毫秒。四行total相加为21毫秒，重复计时正是这样来的。

CPU self想回答另一个问题：扣掉直接子区间后，这个事件自己还剩多少时间？

$$
\mathrm{self}(e)
=\mathrm{total}(e)
-\sum_{c\in\mathcal C(e)}
 \mathrm{total}(c).
$$

符号 $e$ 表示当前事件，$\mathcal C(e)$ 是它的直接子事件集合，$c$ 是其中一个**直接子事件**。在这棵树里，update的直接子事件是forward和optimizer；matmul隔了一层，不再从update里多减一次。

因此：

| 区间 | total/ms | self/ms | 减掉了谁 |
| --- | ---: | ---: | --- |
| update | 10 | 3 | forward的6、optimizer的1 |
| forward | 6 | 2 | matmul的4 |
| matmul | 4 | 4 | 没有子事件 |
| optimizer | 1 | 1 | 没有子事件 |

这棵完整的单线程同步树里，self相加刚好是10。这里的“刚好”依赖我们给的条件。实际程序还可能有别的线程、设备活动、没有被记录的工作，以及不完全包含的重叠区间。

例如另一个线程也在0到8毫秒之间忙了8毫秒。两个线程合计做了18毫秒的线程工作，但从最早开始到全部结束仍只有10毫秒。多线程各自的活动相加，可以超过墙钟经过的时间。

PyTorch 2.8在建立CPU父子树时会考虑线程、节点归属与区间包含关系，并排除异步事件。我们后面核对真实事件时，也会把这些字段保存下来。只拿任意两条时间相减，不能证明它们属于这棵树。[父子树构造](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L68-L135)、[total和self定义](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L580-L639)。

### self不是“这一行Python独自计算”的精确成本

对于人为标出的update区间，self还可能包括没有单独标注的Python操作、框架调用和其他间隙。它的定义是扣掉工具识别的直接子事件后剩余的时间。工具看不到的工作，不会自动分配到你心里期望的某一行源码。

这也是为什么时间线和源码要一起看。一个self很大的外层标签，首先告诉我们“已知子区间没有解释掉这部分时间”；下一步要检查区间边界、事件覆盖和实际调用。

## 4. 算子表的一行，可能合并了很多次调用

时间线记录“某个事件什么时候开始、什么时候结束”。长一点的模型可能产生许多相似事件，把它们逐条看完很吃力。聚合表把同一类事件放到一起。

假设同样输入shape的某种矩阵乘法执行了三次，三条CPU total分别是2、3、4毫秒。那么这一组可以报告：

| 字段 | 数值 | 含义 |
| --- | ---: | --- |
| count | 3 | 这一组收到了三个事件 |
| CPU total | 9 ms | 三个total累计 |
| CPU time avg | 3 ms | 9除以3 |

这里的avg是组内单次事件的平均，不是“一次训练更新平均花3毫秒”。如果一个更新调用了这个算子三次，三次都在分母里。函数名key_averages虽然含有averages，也不表示返回的每一列都已经除过count。

模型的不同地方可能调用同名算子，输入大小却差很多。把它们都合起来，有助于看总贡献；要问“这一种大小的调用为什么慢”，就需要保留shape。

本章用group_by_input_shape=True分组。这样同名算子遇到不同输入shape时，会分到不同的行。读表时先看算子名，再看输入shape和count，最后看total与self。按照self排序只是帮助发现线索，不会自动把每一行对应到模型的某一层。

CPU表的百分比也有自己的分母：它依赖采集到的self CPU时间总和，并不是我们在外面另外量的墙钟。CPU total存在嵌套，对应的百分比逐行累加可以超过100%；这不表示self CPU百分比也有同样的重复包含关系。[聚合分组与累加](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L297-L359)、[avg的分母](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L414-L440)、[表格统计](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L999-L1150)。

屏幕只显示前十行时，其余事件依然可能很重要。我们会把完整聚合行保存到JSON，读者可以按名字、shape或阶段继续查；屏幕截出来的排行榜只是一种视图。

### 一个名字能算几次启动 {#count-launches}

把一批数加起来。第一轮让许多工作组分别求和，每组写下一个小计。第二轮把这些小计再加起来，得到总和。两轮都可以调用同一段 GPU 程序，这种在设备上运行的函数叫作核函数。

打开本页资料里的 Hello-GPU 归约源码，看第 245 和 248 行。两处都启动 `local_wave_partial_kernel`。前一处用 `dim3(grid)`，后一处用 `dim3(1)`。在这段写法里，前者按给定的块数分工，后者只用一个块收尾。按名称去重会看见一个名字，沿两阶段分支执行一遍却要启动两次。

<details>
<summary>计时五遍，跟踪里还包含一次预先校验，该数几次？</summary>

假定校验也完整走一遍这两轮，期间没有预热。只数这个核，计时区间里有 5 × 2 = 10 次启动。把校验也算上，整段跟踪里有 6 × 2 = 12 次。若另有复制或填充缓冲区的事件，整张表的事件数还会增加。这里的次数来自题设。要算一次求和花多久，先在时间线上圈出完整的两轮，再看这个区间的起止时间。

</details>

## 5. 给阶段起名字，再决定记录哪一步

模型里的小算子有框架提供的名字。我们的“前向”“计算loss”“参数更新”属于更大的代码区间，需要用record_function起名字。它让时间线知道“这段代码是我们关心的一段”，不会替我们完成前向、求导或设备同步。

例如，一个更新可按下面的关系标注：

    update
    ├─ zero_grad
    ├─ forward
    ├─ loss
    ├─ backward
    └─ optimizer

这里的嵌套是给区间套标签，整个诊断仍只使用一个Profiler实例。不要在forward里再嵌套打开第二个Profiler。

### p.step推进的是采集状态

Profiler的schedule决定哪些循环用于等待、预热、正式采集，以及何时保存。训练更新由我们自己的循环执行，p.step只告诉采集器“这一段结束了，进入下一段”。

本章固定wait=0、warmup=1、active=1、repeat=1。进入上下文时已经处于编号0的采集步：

| 真正执行的动作 | 采集步 | 工具状态 | 模型状态 |
| --- | ---: | --- | --- |
| 从已有S3开始，做一次更新 | 0 | WARMUP | S3变成S4 |
| 调用一次p.step | 进入1 | 开始正式记录 | 仍是S4 |
| 再做一次更新 | 1 | RECORD_AND_SAVE | S4变成S5 |
| 再调用p.step | 进入2 | 停止并调用保存回调 | 仍是S5 |

因此，这份只保存“一次更新”的trace，实际做了两次更新。其中第一次用来预热采集器，模型照常改变。少记这一次，后面的状态比较就会错位。

repeat=1表示这套采集安排只完成一个周期；repeat=0在此接口里表示持续重复。把0理解成“不要重复”会读错配置。[schedule与步进实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/profiler.py#L446-L511)。

保存放在on_trace_ready回调中。这是为了在本周期准备好后立即取得它的事件。若以后采集多个周期，应该逐周期用不同文件名保存；在所有周期结束后只调用一次导出，不能据此声称保存了全部周期。当前实验每种shape只有一个周期。

### 为什么还需要另一条普通计时路线

采集器自己也要工作：记录事件、保存shape、处理分配记录、整理调用树，再把它们导出。记录shape还可能暂时持有张量引用，改变依赖引用计数的优化条件。

所以我们分开做两件事：

1. 关闭Profiler，保存十次完整更新的普通计时，回答“这个区间实际等了多久”。
2. 从相同的S3恢复，单独采集一份trace，回答“里面出现了什么、怎样嵌套”。

普通路线已经在第二个计时更新结束时保存S5。诊断路线也停在S5，随后比较模型、优化器和CPU随机状态。这样能检查采集是否改变这份确定性小工作负载的数值轨迹。即使结果相同，也只说明这次保存的状态相同；诊断的运行时间仍含有采集开销。

## 6. 多开一个采集选项，就多一份含义和成本

本章诊断选择CPU activity，记录输入shape、CPU内存分配归属和支持算子的公式FLOPs估计，关闭调用栈和模块自动记录。每一项都服务一个具体问题。

| 选项 | 本章用它看什么 | 读数时需要保留的条件 |
| --- | --- | --- |
| record_shapes | 同名算子处理了什么大小的输入 | 记录会有开销，并可能临时保留张量引用 |
| profile_memory | 哪些事件发生了张量分配或释放 | 事件内的分配归属不等于进程RSS或设备峰值 |
| with_flops | 受支持算子的形状公式计数 | 文档覆盖矩阵乘、2D卷积等支持路径，不是完整训练指令数 |
| with_stack=False | 本次不追查每条事件的完整调用栈 | 相应依赖stack的功能不能顺手当成可用 |
| with_modules=False | 本次采用手写阶段标签 | eager执行不能仅凭开关就保证得到完整模块树 |

内存列出现负数不一定有错。某个事件释放了先前申请的对象，就可能记入负的净变化。父事件与子事件也可能包含同一段分配活动。拿这些列逐行相加，不会自动得到整次更新的峰值。需要看存活和别名时，回到[第 1202 课的内存生命周期](/zh-cn/course/12-training-systems/training-memory-lifecycle)里的同一时刻、同一口径。

with_flops也不是硬件计数器。一个算子没有被支持，或者FLOPs字段是0，不能据此断言它没有工作或没有耗时。我们不使用这份局部FLOPs表计算整模型的硬件利用率。PyTorch 2.8底层启用with_flops时还会启用shape记录，不能一边打开它，一边保证完全没有shape采集代价。

另一个容易碰到的问题是memory timeline导出：2.8的这个接口要求memory、shape与stack记录同时满足条件。本实验关闭stack，因此保存普通Chrome trace和聚合表，不调用它。开关条件来自[对应版本的实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/profiler.py#L386-L445)，不能只凭“我已经开了profile_memory”判断。

### GPU时间线，还要看重叠与空档

将来换到GPU上，CPU区间可能表示“发出这些工作用了多久”，kernel区间才表示设备执行了哪些操作。两个stream上的kernel还可能重叠。

给一个纸上例子：A在0到6毫秒执行，B在2到7毫秒执行。两者时长相加为11毫秒，但从最早开始到最晚结束的跨度为7毫秒。把CPU发出工作、数据传输和空闲区间也放回同一条时间线，再结合依赖与重叠关系，才有可能解释一次更新的端到端墙钟。

所以看GPU时间线时，除了找长kernel，也要找空档：设备为什么在等？输入未准备好、CPU尚未发出工作、跨设备通信没结束，都可能产生等待。一个包在主进程外面的input标签只量到了这段主进程代码，不会自动深入所有DataLoader worker、磁盘或网络。本章的输入已经驻留CPU内存，因此真实结果只回答模型更新的问题。

## 7. 一个容易漏数的工具：Timer

PyTorch也提供了专门测量一条语句的Timer。比如我们想比较两个处理同一数组的写法，它可以帮忙控制线程、预热和重复。

用它之前先问：被重复的语句有没有副作用？

对一次矩阵乘法，反复算相同输入通常不会改变输入。对optimizer.step，反复执行就是反复更新。即使Timer的globals字典另外复制了一份，里面引用的模型对象也不会因此变成独立模型。

在本章固定的PyTorch 2.8实现中，调用timeit并指定number为 $n$ 时，会先做：

$$
n_{\mathrm{warmup}}=\max(\lfloor n/100\rfloor,2)
$$

次语句执行，再做 $n$ 次计时执行。因此：

| 你调用的方法 | 隐含预热 | 计时执行 | 语句实际执行次数 |
| --- | ---: | ---: | ---: |
| timeit(1) | 2 | 1 | 3 |
| timeit(10) | 2 | 10 | 12 |
| 连续调用十次timeit(1) | 20 | 10 | 30 |

这张表来自[对应版本的实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/timer.py#L265-L284)。若把语句换成“完成一次训练更新”，最后一行会真的改变参数30次，而不是10次。setup是底层一次计时批次的准备，也不会自动在每次语句前恢复你的模型。

blocked_autorange还会试探合适的一批重复次数；adaptive_autorange会根据观测到的离散程度等条件决定继续多久。它们适合的问题很多，但实际执行次数依赖测到的速度。对本章这种需要固定更新次数的实验，直接用显式循环更容易把工作量算清。

### raw_times里的一个数，可能是一整批重复

Timer得到的Measurement会记录number_per_run。假设一批语句重复了100次，整批raw time为0.2秒，每次摊销时间是：

$$
\frac{0.2}{100}=0.002\ \mathrm{s}=2\ \mathrm{ms}.
$$

不能把raw_times里的0.2秒直接当单次速度，也不能把这一个整批值当成100份独立计时样本。后者没有给你每次的实际离散程度。

Timer默认测量期间使用一个PyTorch线程，结束后恢复；默认时钟在可用CUDA路径中还涉及同步。如果自己更换时钟或线程设定，测到的合同也跟着变。比较两份结果时，除了stmt本身，也要比较这些设置。[Measurement的计量](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/common.py#L75-L254)、[默认时钟](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/timer.py#L1-L34)、[线程上下文](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/common.py#L289-L297)。

本章实验不让Timer调用训练更新。这里学它，是为了以后看到benchmark脚本时，能把计时结果和背后实际做过的工作一起读出来。

## 8. 实验：把两种输入长度放到同一套观察方法里

[Lab67完整代码](https://github.com/DocJlm/llm-from-zero/tree/main/labs/67-training-profiling)沿用前面实现过的1936参数小解码器。它有两层、宽度8、两个注意力头，词表只有7个符号。这样可以很快看完一次更新，不用先下载一个大模型。

实验固定CPU float64、单个PyTorch计算线程、无dropout，AdamW的学习率为0.001。模型按原实现先在FP32初始化，再转成float64。float64在这里服务小程序的状态对照，不是给大模型训练推荐默认精度。

我们主要比较两种输入长度，每批都有两条，具体固定序列如下。输入来自原序列去掉最后一个符号，标签来自同一序列去掉第一个符号：

| 条件 | 原始序列 | 输入/标签shape | 每次有效目标 |
| --- | --- | --- | ---: |
| T4 | 0,1,3,4,6；0,2,3,4,6 | [2,4] | 8 |
| T8 | 0,1,3,4,5,1,3,4,6；0,2,3,4,5,2,3,4,6 | [2,8] | 16 |

T指输入长度，S3、S5中的S指更新完成后的状态；两套编号各管一件事。两种输入都从同一模型初值开始，而不是先训练T4再接着训练T8。输入固定重复使用，这些目标呈现不代表新增了同样数量的独立样本，也不用于评价学习助手的问答能力。

### 8.1 先看清这条命令会做多少工作

每种shape先预热3次，再计时10次；随后从S3恢复，做1次Profiler预热和1次正式采集。两个shape总计：

$$
2(3+10+1+1)=30\quad\text{次更新}.
$$

对应目标呈现为：

$$
15\times8+15\times16=360.
$$

其中正式计时20次，处理240个目标；正式trace只包含两次更新，处理24个目标。剩余工作是明确计入的预热。所有比较都使用已经得到的状态，不再额外前向一次来检查。

使用 Python 3.12 和 PyTorch 2.8.0+cpu，在解压后同时包含 `labs` 和 `research` 的目录运行。

~~~bash
python -B -X utf8 labs/67-training-profiling/run_lab.py --output labs/67-training-profiling/results/my-first-run
~~~

输出目录必须不存在；上面的my-first-run是你为这次记录取的名字。程序不接受新的seed、反复次数或GPU参数，以便先完整读懂这一份固定条件。源码中的环境检查会在版本或CPU采集能力不符时给出错误，而不是悄悄换一条路径。

这份CPU程序只演示计时与诊断。换GPU需要另适配原模型的设备限制，明确精度与同步边界，并确认实际采集到了设备kernel；不能仅把命令里的名字换成cuda。

### 8.2 从更新函数走到采集窗口

核心调用分成两段。下面是精简后的流程示意，省略文件保存和错误处理；完整可执行入口以上面的Lab为准。

~~~python
# A：普通计时。model与optimizer已经完成3次预热，处于S3。
samples_ns = []
for index in range(10):
    start = time.perf_counter_ns()
    update(model, optimizer, ids, targets)  # 完成更新、清理局部输出、返回None
    stop = time.perf_counter_ns()
    samples_ns.append(stop - start)
    if index == 1:
        save_independent_S5()              # 在计时区间外保存独立副本

# B：新对象恢复S3；构造/load之后，最后恢复CPU RNG。
with torch.profiler.profile(
    activities=[torch.profiler.ProfilerActivity.CPU],
    schedule=torch.profiler.schedule(wait=0, warmup=1, active=1, repeat=1),
    record_shapes=True,
    profile_memory=True,
    with_flops=True,
    with_stack=False,
    with_modules=False,
    acc_events=False,
    on_trace_ready=save_trace_and_events,
) as profiler:
    for index in range(2):
        update_with_stage_labels()
        record_completed_update()          # 仅记计数；此处不复制checkpoint
        profiler.step()
# 窗口关闭，再保存并比较诊断S5。
~~~

示意里的save_independent_S5、update_with_stage_labels等名字用来说明职责，不是另一个可以复制后直接运行的脚本。实际函数名、输入和全部检查在run_lab.py与workload.py里。两条路线共用同一更新函数；普通路线也包含少量阶段计数和空上下文包装成本，诊断路线才创建record_function标签。

第二个普通样本后保存S5虽在计时外，仍可能影响之后的缓存条件。十个样本是这次连续更新的真实观测，不是十次完全独立、环境绝对相同的试验。

### 8.3 保存后，不用再训练就能继续读

正常完成一次新运行时，每种shape都有一份trace.json，以及S3、普通S5、诊断S5。顶层report.json保留原始纳秒、摘要、所有原始事件和所有按shape聚合的行。run-start.json记录这次使用的来源和运行环境。

随书的 `reference-v1` 保留了首次导出失败时的报告，里面有普通计时和标量事件。原生 trace 在 `trace-recovery-v1` 中。第 8.6 节会说明补采额外做了多少次更新。

在解压后能看见 `labs` 的目录，把下面的代码保存为 `read_times.py`，运行 `python -X utf8 read_times.py`。先看输出的第一行，T4 的第一个样本应为 1.9394 毫秒。报告保存的是纳秒，除以一百万才是毫秒。

~~~python
import json
from pathlib import Path

folder = Path("labs/67-training-profiling/results/reference-v1")
report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
for label, result in report["shapes"].items():
    print(label, "raw ms:", [n / 1_000_000 for n in result["samples_ns"]])
    print("summary:", result["summary"])
    print("states:", result["state_checks"])
    print("one interval:", result["self_interval"])
~~~

想追查某个区间，可以用self_interval里的parent_index进入diagnostic.events，再沿cpu_child_indices找它的直接子事件。输入shape、线程、同步标记、起止和total/self都在原始行中，不用拿显示时四舍五入的表格反推。

### 8.4 这份参考结果，真正观察到了什么

假如两份报告里的十次计时完全相同，为什么文件摘要却不同？报告还保存了执行命令里的目录。去掉目录中的用户名，就改变了文件字节。这里的原件摘要以 `260c1020baa5` 开头，随包副本以 `0412ad72cdb7` 开头。先辨认你手里的版本，再对照 `samples_ns` 里的整数。只看两份表上四舍五入后的毫秒数，无法确认原始计时相同。

先看[首次运行保存的普通计时](https://github.com/DocJlm/llm-from-zero/blob/main/labs/67-training-profiling/results/reference-v1/report.json)。下面保留全部十个样本，单位为毫秒：

~~~text
T4: 1.9394, 1.5624, 1.6599, 1.5011, 2.1398,
    1.4552, 1.4477, 1.2921, 1.2988, 1.2719
T8: 1.5082, 1.3621, 1.7710, 1.5139, 1.4596,
    1.3499, 1.7807, 1.3930, 1.3498, 1.3340
~~~

| 条件 | 中位数/ms | IQR/ms | 合并有效目标/秒 | 逐步吞吐中位数/目标每秒 |
| --- | ---: | ---: | ---: | ---: |
| T4 | 1.47815 | 0.29950 | 5138.65 | 5413.48 |
| T8 | 1.42630 | 0.159525 | 10794.62 | 11223.95 |

这次 T8 的中位用时略低。每种长度只有十个连续样本，输入也不同。把两组时间放在一起看，还不能断定加长上下文就会让一次更新更快。

### 8.5 每秒更新更少，为什么还能多处理目标？ {#updates-and-targets}

先看“首次计时”。第一张图里，条形越长，每秒完成的更新越多。第二张图里，条形越长，每秒参与算 loss 的目标越多。两张图各用一把从零开始的尺，切换记录时刻度不变。

切换到“读者包复跑”。先遮住第二张图，看看第一张图中 T8 的条形比 T4 长还是短。再猜第二张图会不会同样换位。

<TrainingRates />

两份数据来自不同的运行。首次计时取自实验包里的 `reference-v1`。另一份来自[解压读者包后重新运行的记录](https://github.com/DocJlm/llm-from-zero/blob/main/research/first-edition-review/part12-archives.json)，在 `checks` 下找到 `67`，再读 `shapes` 里的两组 `samples_ns`。这次复跑单独完成了 30 次更新。图中两次都只取每种长度的 10 次普通计时，预热、诊断和保存用时都没加进来。

复跑时，T4 做完十次更新花了 28.8226 毫秒，T8 用了 34.0416 毫秒，多花约 18.1%。但每次 T4 有 $2\times4=8$ 个目标，T8 有 $2\times8=16$ 个。把问题拆成两步就能解释两图的差别。

1. **每秒能更新几次？** 用 10 除以各自的总秒数。T4 每秒约 346.95 次，T8 每秒约 293.76 次。
2. **每秒处理几个目标？** 把上一步未经舍入的结果乘以每次更新的目标数。T4 每秒约 2,775.60 个，T8 每秒约 4,700.13 个。

在这份复跑记录里，T8 每秒完成的更新次数约为 T4 的 $0.847$ 倍。每次处理的目标数却是两倍，两个因素合起来，目标吞吐比就是

$$
\frac{160 / 34.0416}{80 / 28.8226}
=2\times\frac{28.8226}{34.0416}\approx1.693.
$$

分子和分母都用毫秒，比值中的单位抵消了。换回首次计时，两个因素变成 $2$ 和 $15.5683/14.8222$，相乘约为 $2.101$。**每秒更新次数的排名变了，每秒有效目标数的排名没变。** 两次运行不能告诉我们排名为什么变，也没有测哪种长度更早达到同一验证成绩。若要比较两种实现，先像[第 1215 节](/zh-cn/course/12-training-systems/training-plan-and-recovery)那样固定任务和工作量。

<details class="check-question">
<summary>为什么用 8 除以 T4 的中位用时，算不出表里的 5,413.48？</summary>

首次计时里，T4 排在中间的两个时间是 1.4552 和 1.5011 毫秒。先把时间平均再求速度，得到 $8000/1.47815\approx5412.17$。表中最后一列先求每一步的速度，再取中间两项的平均，得到 $(8000/1.4552+8000/1.5011)/2\approx5413.48$。两步运算的先后次序不同。

若问十次更新合在一起每秒处理几个目标，用的是全部 80 个目标和全部 15.5683 毫秒。图里画的就是这个值，约 5,138.65 个目标每秒。

</details>

#### 不装训练框架也能复算

在解压后能看见 `labs` 的目录新建 `check_rates.py`。第一份记录直接从包里读。第二份记录的 20 个整数从上面的复跑记录按原顺序抄出，单位都是纳秒。

~~~python
import json
from pathlib import Path

folder = Path("labs/67-training-profiling/results/reference-v1")
report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
first = {key: report["shapes"][key]["samples_ns"] for key in ("T4", "T8")}
again = {
    "T4": [3261200, 3224900, 3057000, 2938200, 3112300,
           2617600, 2717700, 2528000, 2717000, 2648700],
    "T8": [3915100, 3080600, 4507100, 3018700, 2947800,
           3876300, 3380600, 3147400, 3034200, 3133800],
}

for name, times in [("首次计时", first), ("读者包复跑", again)]:
    print(name)
    for key in ("T4", "T8"):
        seconds = sum(times[key]) / 1_000_000_000
        steps = len(times[key])
        targets = steps * report["shapes"][key]["targets_per_update"]
        print(key, f"{steps / seconds:.2f} 次更新/秒",
              f"{targets / seconds:.2f} 个有效目标/秒")
~~~

在同一目录执行 `python -X utf8 check_rates.py`。把最后两行与“读者包复跑”的两张图逐项对照。想检查自己新跑的一份，把 `folder` 末尾的 `reference-v1` 改成新目录名，再把第一组的标题改成“我的计时”。只有完整保存两组普通计时的报告才能这样读。

### 8.6 沿补采记录找到一次更新里的五个阶段 {#profile-recovery}

这份参考包还有一个真实的保存故障：首次导出原生时间线文件失败，但原始事件、状态和普通计时已经保存。修复导出后，我们从已有S3各补了两次诊断更新，原20条普通计时没有重跑。补采记录放在[trace-recovery-v1](https://github.com/DocJlm/llm-from-zero/tree/main/labs/67-training-profiling/results/trace-recovery-v1)，因此制作这份参考包实际共做34次更新、408个目标呈现，另有一次零模型导出探针。原失败报告保持原状；新诊断不会冒充第一次运行的时间线。

下面的诊断数字都来自这份**补采记录**。T4的一次update及其直接子区间如下，单位是微秒，$1000\ \mu\mathrm{s}=1\ \mathrm{ms}$：

| 区间 | CPU total/μs | CPU self/μs |
| --- | ---: | ---: |
| update | 4597.704 | 67.015 |
| zero_grad | 85.919 | 19.805 |
| forward | 1169.355 | 348.072 |
| loss | 185.341 | 61.211 |
| backward | 1960.728 | 480.509 |
| optimizer | 1129.346 | 19.904 |

update的直接子区间是后五行，原始记录确认它们同线程、同步、位于父区间内部且没有互相重叠。把直接子区间合计记作 $A$，把update的self记作 $S$，就可以逐项核算：

$$
\begin{aligned}
A
&=85.919+1169.355+185.341\\
&\quad+1960.728+1129.346\\
&=4530.689\ \mu\mathrm{s},\\
S
&=4597.704-4530.689\\
&=67.015\ \mu\mathrm{s}.
\end{aligned}
$$

下图把同一批原始事件放到共同的时间轴上。update的self来自直接子区间之间及前后空档的合计，并非图中某一块独立的连续区间。

![T4一次CPU诊断的update父区间与五个直接子区间；时长按原始起止生成，包含采集开销。](/images/training-systems/profiler-t4-intervals.svg)

forward的self只有348.072微秒，是因为它内部还有框架算子等直接子事件；它的1169.355微秒total已经包含这些调用。不要再把update和五个子区间的total求和称为训练耗时，也不要把这份带采集器的约4.60毫秒拿去替换普通计时的约1.48毫秒中位数。

再看同名算子按shape分组后的一个细节。aten::bmm是这里出现的批量矩阵乘事件。T4有一组输入都是[4,4,4]，count为12；T8出现了三组：

| 条件 | 左输入shape | 右输入shape | count |
| --- | --- | --- | ---: |
| T4 | [4,4,4] | [4,4,4] | 12 |
| T8 | [4,8,8] | [4,8,4] | 6 |
| T8 | [4,8,4] | [4,4,8] | 4 |
| T8 | [4,4,8] | [4,8,8] | 2 |

T4的序列长度和每头宽度恰好都是4，一些不同用途的乘法因shape相同聚到了一行。T8把它们拆开了，但12与6+4+2相等。这些count覆盖采集窗口内的前向和反向调用，不能读成“模型有12层”。回到事件的父区间，才能继续追查某一次调用属于哪个阶段。

T4这一组bmm累计CPU total约39.008微秒，count为12，所以CPU time avg约3.251微秒。这个平均值既不等于完整前向时间，也不等于一次更新时间。

两种输入的补采S3恢复均与原状态相同，补采S5也逐值匹配首次普通路线已经保存的S5。所有这些比较使用现成结果，没有多做一个检验前向。原始日志中还有一条分配器提示：采集开始前申请的一些内存无法完整追溯其释放事件。因此内存字段在这里继续只作事件归属线索。

如果想自行核对上面五个子区间，读取补采报告中T4的diagnostic.events：update索引为1，直接子索引依次为2、4、417、486、1340。比手工抄表更稳妥的做法是沿父行保存的cpu_child_indices读取，并再次核线程、包含关系和单位。

### 8.7 两次矩阵乘法形状相同，属于同一段计算吗？ {#follow-bmm}

在补采报告里找到 T8，选事件 157。它的左输入是 `[4,8,8]`，右输入是 `[4,8,4]`。再选事件 739。两次的输入形状完全相同，为什么一次算在前向，另一次却算在反向？

<ProfileEvents />

从 157 开始，找到它的 `cpu_parent_index`，读到编号 143 的 `aten::matmul`。再往上是编号 4 的 `forward`，然后才到编号 1 的 `update`。从 739 开始，沿着 736、735 向上追，遇到的是编号 480 的 `backward`。这里的编号是各自事件列表中的索引，换一份跟踪记录要重新查。

两条路径在表中合并，是因为这次聚合按算子名和输入形状等字段分组，没有把所属的训练阶段当作分组条件。在 T8 的这组 6 次调用中，2 次来自前向，4 次来自反向。若想知道“前向里的这类矩阵乘总共花了多久”，只看 6 次的总数还不够。

换到 T4。12 次都落在同一个形状组里，其中前向 4 次、反向 8 次。把两组记录并排看，先分清是调用次数变了，还是表格把同一批调用分得更细了。这里的两个样本都来自带 Profiler 的补采窗口。

## 9. 看完一张表，怎样决定下一步

假如某次诊断中，矩阵乘法位居CPU self榜首，可以先沿输入shape和父区间去查：哪个前向或反向阶段调用了它？调用次数是否合理？输入有没有反复变换布局？

要决定是否优化，还要回到整个更新。例如一个算子在总时间里只占10%，即使把这部分完全消掉、其他部分毫无变化，总时间也只是从1变成0.9，理想加速上限为：

$$
\frac{1}{0.9}\approx1.11.
$$

如果只把这部分加速两倍，总时间为：

$$
0.9+\frac{0.1}{2}=0.95,
$$

理想加速约1.05倍。这里假设这些时间串行、比例准确、修改没有新增代价或改变其他部分；真实并行路径需要沿依赖重新分析。

因此，“某个算子快了两倍”和“训练快了两倍”之间，还隔着它占多少、能否重叠、是否引入新工作这些条件。

### 先提出能被下一份证据回答的问题

下面几种观察，对应的下一步并不一样：

| 观察 | 值得继续检查的内容 | 还不能直接得出的结论 |
| --- | --- | --- |
| 有许多很短的算子，外层self较大 | Python调用、标签覆盖、布局变换与调度开销 | 换GPU后一定也受同一因素限制 |
| 某种shape的算子累计时间高 | 单次时间、调用次数、它来自哪些阶段 | 所有同名算子都慢 |
| GPU时间线上有很长空档 | 数据就绪、CPU提交、跨stream或通信依赖 | 单凭空档就知道是磁盘慢 |
| 内存分配列反复有正有负 | 临时对象在哪些区间创建/释放，是否有复用机会 | 把分配列加起来就是峰值 |
| 普通计时的离散程度很大 | 全部原始值、环境竞争、初始化和保存边界 | 多跑到满意就能消除测量偏差 |

一个改动进入比较前，先写出要保持的东西：输入、目标、模型初值或恢复状态、精度、线程或设备、更新边界。再写出变化的那一项，以及如何确认输出和梯度仍符合预期。

修改完成后，用与原来相同边界的普通计时比较，Profiler用来解释现象。不要把一份带采集器的旧时间和一份关闭采集器的新时间拼成“优化收益”。本章的小实验用于学会测量和读证据，不先指定一个必须被改快的算子。

### 几种常见错误

**看不到自己的标签。** 先检查是否启用了CPU activity，标签是否真的包住工作，所看的窗口是不是active窗口。Profiler预热做过的更新不会自然变成正式trace里的另一个update。

**只有一个周期的trace。** 检查保存是在每个on_trace_ready回调中完成，还是在全部结束后只导出了一次。文件存在并不等于所有周期都在其中。

**按shape拆分后，同名算子出现好多行。** 这是分组条件变细的正常结果。查输入列表和count，不要随手把它们当成重复日志删掉。

**S5比较失败。** 检查保存的S3是否真是独立快照，是否从同一批输入恢复，模型和优化器是否都加载，构造新模型后是否最后恢复了RNG。还要核对Profiler预热是否漏算。把state_dict的外层字典换个变量名，并不能保证其中的张量不会继续跟着训练变化。

**已经生成trace，随后导出聚合表出错。** 保留成功文件、已完成更新数和原始计时，记录失败位置。诊断失败不会撤销已经发生的优化器更新；要先解释这些真实工作，不能把整轮重新命名成“还没运行”。

## 10. 练习：这份速度报告能说明什么

### 练习1：两个人是不是在测同一件事

甲把输入预先放在设备上，只计清梯度到参数更新完成；乙从读取下一批开始，到日志写完结束。乙的速度只有甲的一半。能否据此说乙的模型实现慢了一倍？如果目标是预测一轮训练要多久，应该怎样补充报告？

<details>
<summary>展开详解</summary>

不能直接比较，因为边界不同。乙包含的取数、搬运、日志可能贡献了差值，模型更新实现甚至可能完全相同。

先让两人各自注明输入状态、初始化/预热、同步和日志的边界。再用一致的模型更新区间比较实现本身。估算一轮时间时，应使用包含实际输入与维护开销的端到端记录，或把能明确分开的阶段放到依赖时间线中计算；若阶段有重叠，不能简单把各段累计活动相加。

还要计入验证、保存和数据尾批等确实发生的工作，不能把十次驻留输入的短计时直接乘成整轮“实测时长”。

</details>

### 练习2：一个很慢的样本，该不该删除

六次更新耗时为8、9、10、10、13、40毫秒，每次处理20个有效目标。按本章分位数约定，求中位数、IQR和合并有效目标吞吐。是否应该因为40太大而删除它？

<details>
<summary>展开详解</summary>

中位数是中间10与10的平均，等于10毫秒。第一四分位下标1.25，在9和10之间，结果9.25；第三四分位下标3.75，在10和13之间，结果12.25。IQR为3毫秒。

六次总时间为90毫秒，处理120个目标，因此合并吞吐为：

$$
\frac{120}{0.09}\approx1333.33
\quad\text{有效目标/秒}.
$$

保留40毫秒，并调查是否有可解释的环境或边界变化。事先约定的统计方法可以另报中位数、范围和IQR；不能仅因为它让速度难看就删掉，也不能把这六次当成已经足以证明某个硬件的一般速度。

</details>

### 练习3：要减直接子事件，还是所有后代

一个线程内，U区间为0到12毫秒；U的直接子事件F为1到8、O为9到11；F内有直接子事件A为2到5。求各区间的total与self，并解释为什么不能从U里再减一次A。

<details>
<summary>展开详解</summary>

| 事件 | total/ms | self/ms |
| --- | ---: | ---: |
| U | 12 | $12-7-2=3$ |
| F | 7 | $7-3=4$ |
| O | 2 | 2 |
| A | 3 | 3 |

U减去F的7毫秒时，已经把F里面的A一起扣掉。再减A就重复扣除了。total四行相加为24；在题设这棵完整单线程同步树中，self相加为12。

若引入另一个同时工作的线程、异步事件或不完整记录，最后这个self求和关系就不能直接沿用。必须先核线程、区间包含关系和采集边界。

</details>

### 练习4：只记录一步，为什么做了两次更新

模型恢复到S3，使用wait=0、warmup=1、active=1、repeat=1，真实更新后各调用一次p.step。诊断最后处于哪个模型状态？如果普通路线从S3出发只做了一次更新，可以直接比较吗？

<details>
<summary>展开详解</summary>

第一次是真实的Profiler预热更新，S3变成S4。第一次p.step推进采集，第二次更新才被正式记录，S4变成S5。第二次p.step结束窗口并触发保存，不额外完成第三次更新。

因此最终应与普通路线的S5比较。普通路线只更新一次得到S4，状态差异首先可能来自少做了一步，不能因此归因于Profiler改变了计算。

比较时还要保证S3快照独立、输入一致、优化器和所用随机状态恢复正确；一次状态相同也不意味着两条路线的时间没有采集开销。

</details>

### 练习5：Timer到底更新了几次

在本章固定2.8实现中，你连续调用十次timeit(1)，被测语句恰好完成一次optimizer更新。预期只训练十次的说法错在哪里？假设另一次Measurement的number_per_run为50，一条raw time为0.15秒，它的单次摊销时间是多少？

<details>
<summary>展开详解</summary>

每次timeit(1)先做两次隐含预热，再做一次计时，所以实际完成30次更新。其中20次没进入正式计时，却改变了状态。要固定只执行十次，可以采用明确的显式循环；若确实采用Timer，则必须按它的真实调用合同记账和安排恢复。

后一条的单次摊销时间为0.15/50=0.003秒，即3毫秒。一个raw time是这一批的整体值，不等于50个单次原始样本，不能从它恢复每次的波动。

</details>

### 练习6：最快的一行，值得先改吗

一份可靠的串行时间分解显示，待优化部分占整次更新的20%。有人把这个部分加速4倍，于是写“训练提速4倍”。在其他部分完全不变、没有新增代价的假设下，整个更新最多快多少？如果这个20%来自逐行累加的GPU kernel total，还能直接套同一个计算吗？

<details>
<summary>展开详解</summary>

按题目给定的串行比例，改后时间为：

$$
0.8+\frac{0.2}{4}=0.85,
$$

所以整体加速为 $1/0.85\approx1.18$ 倍。被修改部分的4倍只是局部收益。即便完全消掉这部分，理想上限也只有 $1/0.8=1.25$ 倍。

如果20%来自可能重叠、可能包含嵌套的GPU事件累计，它未必是墙钟中的串行份额。需要回到时间线与依赖关系，弄清修改是否缩短了关键路径，再用相同边界的普通计时验证整体结果。局部活动累计不能自动当成可直接相加的墙钟比例。

</details>

---
id: paper-ultrascale-pipeline
title: 带读 Ultra-Scale Playbook，流水线图里那一格是什么
description: 对读三张排程图和双面板吞吐图，辨认层号、微批号、气泡分母与在途输出，再核 Picotron 两条训练路径中的梯度缩放。
kind: paper
part: 大规模训练与系统测量
order: 376
originalTitle: "The Ultra-Scale Playbook: Training LLMs on GPU Clusters"
originalUrl: https://huggingface.co/spaces/nanotron/ultrascale-playbook
sourceChecked: 2026-12-10
prerequisites:
  - id: course-pipeline-parallel-training
    title: 模型层怎样分段，微批怎样穿过各段
    link: /zh-cn/course/12-training-systems/pipeline-parallel-training
related:
  - lab-microbatch-reduction
  - course-training-profiling
  - course-data-parallel-training
  - resource-memory-ledger
sources:
  - title: The Ultra-Scale Playbook
    url: https://huggingface.co/spaces/nanotron/ultrascale-playbook
    version: Space 固定 c93890dd，朴素排程、AFAB、1F1B 与两幅吞吐面板
  - title: Picotron 阶段排程与反传
    url: https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/pipeline_parallel/pipeline_parallel.py
    version: 59714b1b，两个完整排程函数及 PipelineParallel.backward
  - title: Picotron 单阶段训练步
    url: https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/train.py
    version: 59714b1b，单阶段损失缩放与训练步分派
---

# 带读 Ultra-Scale Playbook，流水线图里那一格是什么

四张卡各管四层模型。一批文字进来，第一张卡算完前四层，把中间结果交给第二张卡。这时第一张卡可以处理下一小批文字了。若要知道什么时候能更新参数，还得顺着相反方向走一遍，看最后一小批的梯度什么时候回来。

手册在同一节接连画了三张图。每一横行代表一台设备，横向是时间，蓝块算前向、粉块算反向，灰色是空等。读第一张时记住数字的单位，换图时再确认一次。[手册流水线段落](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/ultra_blog.md#L1618)

## 蓝块里的 1 表示一层，还是一个微批？ {#layers-or-batches}

第一张图把一个微批送过 16 层。第一台设备上的四个蓝块写 1、2、3、4，到第二台才出现 5。数字跟着**层**走。最后一台前向到第 16 层后，反向从 16 往回走。图里粉块画得更长，采用了反向比前向更耗时的假设。[单个微批的 16 层图](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/assets/images/pp_afab.svg)

换到第二张图，四台设备的横行都出现了蓝色 1。它代表**同一个微批**依次在各阶段做前向，一个格子已包含该阶段负责的多层计算。设备先做完这组微批的所有前向，再逐个回传，作者将它称为 AFAB。看第三张图的最后一个阶段，前向 1 后很快就是反向 1；看第一个阶段，已经先送出多个微批才收到第一份梯度。稳态里交替前向与反向的排法称为 1F1B。[AFAB 图](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/assets/images/pp_afab2.svg) · [1F1B 图](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/assets/images/pp_1f1b.svg)

## 九格空等，分母应该用 24 还是 33？ {#bubble-denominators}

用第十二编实验的四阶段、八微批来数。设各阶段处理一个微批的前向、反向分别花 1 和 2 个抽象时间单位，忽略通信。每个阶段的忙时为 $8(1+2)=24$。填充与排空额外需要 $(4-1)(1+2)=9$，整个排程耗时 33。手册用空等时间除以理想忙时，得到 $9/24=37.5\%$。若问题是“实际经过的时间中，有多大比例在等”，应算 $9/33\approx27.27\%$。知道其中一个比例，可以把额外时间和总时间都还原出来。

第十二编配套 Lab75 的两张均衡排程图都得到 33。按其中规定的保存区间，AFAB 四阶段的峰值各为八个微批，1F1B 则依次为四、三、二、一个。图上的空等总量相同，提前回传却让早些微批的中间结果能提前释放。把第二阶段的前向和反向都改为原先的两倍后，实验分别排到 57 和 53。这些数字是设定时长下的排程结果。[课程与离线时间线入口](../course/12-training-systems/pipeline-parallel-training)

若两台设备各空等一秒，空闲设备时间合计两秒。若恰好同时等，墙上的钟只走了一秒。用[重叠时段的核算](/zh-cn/labs/research-records#room-time)给图上的空格标起止时刻，先说明要算的是资源用量还是任务拖长了多久。

## 两幅吞吐图改变的是同一种条件吗？ {#two-throughput-panels}

手册后面的图改用作者集群的测量。横轴是流水线阶段数，纵轴是每秒、每 GPU 的 token 数。左边的实验令微批数等于阶段数减一，因此横轴从 8 移到 16 时，微批数也从 7 变成 15。右边则固定为 32 个微批。两边从 8 到 16 的粉色标注分别是 −14.9% 和 −32.4%。请先对准相邻蓝柱，再读粉字；这两个数说的是各自面板里每卡吞吐的变化。[原始双面板吞吐图](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/assets/images/pp_1f1b_scaling.png)

即使每卡吞吐下降，总吞吐也可能增加。举例说，若其他并行方式不变，卡数从 8 翻至 16，每卡只剩原来的 85.1%，则合计吞吐为原来的 $2\times0.851=1.702$ 倍。它回答了指定比例下的算术问题。要把它用到训练计划，仍需知道全局批量、有效 token、互连、时长与实际卡数。[怎样记录训练测量](../course/12-training-systems/training-profiling)

<details class="check-question"><summary>两幅吞吐图里，如果卡数都翻倍，哪一幅的总吞吐增幅更小？</summary>

沿用前面只把卡数翻倍的假设。左图用每卡的 85.1%，总量是原来的 1.702 倍。右图用每卡的 67.6%，总量是 1.352 倍，增幅较小。左图微批数也变了，右图固定 32 个微批。比较配置时要把这个条件一并写下。[回看两张原图的横轴](#two-throughput-panels)

</details>

换一份真实配置试读吞吐表。[SmolLM 的三本资源账](/zh-cn/models/smollm#把资源分成三本账)把权重、训练与推理分开。若两次都说用了同样多张卡，还得知道每个设备装的是哪几层、一次更新分成几段、每段实际有多少位置。只有卡数相同，不能说明两幅图是在做同一件工作。

## 同一行日志，梯度为什么能差四倍？ {#logged-and-backward}

打开固定版本的 Picotron。单阶段训练函数先把微批平均交叉熵除以累积步数，再调用反向。对照流水线函数，最后一个阶段也把数值除以累积步数来记日志，而传给反向的仍是当前微批的平均交叉熵。微批等长时，四个微批会给出相同的日志均值；第二种写法把四份微批均值的梯度直接相加。只有同时检查日志表达式和送去反传的张量才能看出区别。[单阶段训练步](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/train.py#L28-L55) · [流水线训练步](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/pipeline_parallel/pipeline_parallel.py#L80-L129)

在两段小网络上运行上述固定函数，采用本地 CPU 管道传输激活和梯度。四个等长微批的日志损失都是 0.680965。第一段首个权重的梯度，单阶段训练步得到 0.037737，流水线训练步得到 0.150946，恰为四倍。这里只比较输出与更新前的梯度。若接上裁剪、Adam 或分布式梯度同步，参数实际走多远还取决于后续步骤。

到[两进程微批实验](../labs/microbatch-reduction#pick-the-denominator)把有效位置数改为 2、1、0、2。试着预测：按所有有效位置平均、按非空微批平均、把微批均值相加，这三种做法中哪两种仍能在日志上看起来一样？

<details class="check-question"><summary>日志里同为 0.519280 的两份答卷，实际反传的量各是多少？</summary>

只看三个非空微批。先在每批内算均值，再把三个均值平均，反传的量约为 0.519280。把三个均值直接相加，反传的量约为 1.557841。后者仍把平均值写进日志。用已舍入的 0.519280 乘三会少最后一位，程序保留未舍入的中间数。

上述空微批和日志规则来自本书实验。固定的 Picotron 对照采用等长、全部有效的微批，没有用它验证空批处理。

</details>

## 梯度乘四，权重也多走四倍吗？ {#two-adam-steps}

顺着源码再走两行。固定版本的 [Picotron 训练入口](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/train.py#L203-L235)创建 AdamW，选择单阶段或流水线训练步，随后对返回的损失做平均，再调用优化器更新。这里要分别追踪函数返回的损失和参数身上已经累积的梯度。

拿本书的两段小网络做一个可以重算的对照。第一段的第一项权重初值是 0.3，所有位置都有效。以 0.01 为步长，普通 SGD 无动量、无衰减，AdamW 的衰减系数为 0.01，两份矩状态都从零开始。每一行都重新从同一组参数出发。

| 送去反传的量 | 第一项梯度 | SGD 后 | AdamW 后 |
| --- | ---: | ---: | ---: |
| 四个微批均值的平均 | 0.037736528 | 0.299622635 | 0.289970003 |
| 四个微批均值的和 | 0.150946113 | 0.298490539 | 0.289970001 |

<details class="check-question"><summary>梯度放大四倍，为什么两次 AdamW 的结果到第九位小数才分开？</summary>

第一步做完偏差修正，两个矩在这一项上变成 $g$ 与 $g^2$。除去两边相同的权重衰减，用于更新的比例是 $g/(|g|+\epsilon)$。这里 $\epsilon=10^{-8}$，两份正梯度都比它大很多。把梯度放大四倍，分母里的绝对值也放大四倍，所得比例仍接近 1。用未舍入的结果相减，权重差约为 $1.99\times10^{-9}$。可以[对照首步推导](../course/04-neural-networks/optimizers-and-learning-rate#first-adam-step)，再把[对照实验的梯度调到 10⁻⁸](../course/04-neural-networks/optimizers-and-learning-rate#adam-epsilon)，检查小量加在修正前后有多大差别。

</details>

### 如果下一步只有三个非空微批 {#change-the-scale}

两条训练路径第一步都把四个微批的均值相加。第二步改成 `11 10 00 11`，其中只剩三个非空微批。第一条路径继续拿三个均值的平均乘四。第二条路径把三个均值相加，相当于改乘三。两路在第二步开始前连矩状态都相同，便于单独观察这一处变化。

<details class="check-question"><summary>为什么第二步不能再把倍数从分子分母同时约掉？</summary>

二阶矩先留着第一步梯度的平方，再加入第二步梯度的平方。一阶矩也要合并前后两步。第一步乘四，第二步乘三，两个时刻没有共同的放大倍数可提出来。查包内 `adamw/all/partial/four` 与 `adamw/all/partial/sum` 的第二条记录，第一项梯度约为 0.391227 和 0.293420，更新后权重约为 0.28058709 和 0.28025920。十二项中差得最大的是第一段第二行第三列，相差约 0.001226。

若把三个微批换成大小不同的有效目标集合，还可以比较按位置平均与按微批平均。它们连每个目标占的份额也不同，见[同一权重的两种走法](../labs/microbatch-reduction#one-weight-two-ways)。

</details>

下载[梯度方向与优化器补充包](/labs/gradient-steps/gradient-steps.zip)。从含 `labs` 的目录执行下面两行，比较 `two_steps` 里的首项读数。实验在单进程用相同的小网络重新前向、反传和更新，未运行 Picotron 的完整训练任务。设置和全部参数记录都在包里。

~~~bash
python -B -I -S labs/193-microbatch-reduction/step_math.py --trace sgd
python -B -I -S labs/193-microbatch-reduction/step_math.py --trace adamw
~~~

## 日志平均了，梯度在哪一行除以二？ {#bucket-or-log}

想象两个进程都记下了 0.68 的日志。把两条日志再平均，仍是 0.68。训练真正要用的十二个梯度分量放在哪里？沿着固定版本的两个函数分开找。

1. [日志汇总函数](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/utils.py#L94-L99)拿到一个损失数，另建一份单精度张量。最后一段的进程在组内求和，再除以组的大小。
2. [梯度桶](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/data_parallel/bucket.py#L16-L57)把多项参数梯度放进一段连续存储。所有成员都准备好后，先把这段数组除以组的大小，再发起异步求和。[反向结束时的回调](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/data_parallel/data_parallel.py#L129-L165)等通信完成，把结果交回参数。

两个进程时，这两处都会除以二。它们处理的是两份不同的数据。我们在同一份小网络上分别试了一只装十二个数的桶、两只各装六个数的桶，还给通信缓冲区换过单精度和双精度。五种目标分布、三种平均规则，两种容量和两种精度，共 60 组。日志汇总前后，逐项读取的参数梯度没有改变。相同精度下，这次换桶大小也没有改变结果。

<details class="check-question"><summary>十二个数分两桶发送，每个数要除两次吗？</summary>

每个参数在这次划分中只属于一只桶。两个进程对同一参数分别贡献 6 和 2，这个数所在的桶先在两端分别得到 3 和 1，再求和得到 4。另一只桶装着其他参数，不会再碰这个 4。把每个数按桶数再除一次会得到 2，已经换了缩放规则。

</details>

<details class="check-question"><summary>把一个桶拆成两个，发出的数据量也变成两倍吗？</summary>

若只数每端交给梯度同步的数组，十二个单精度数合计 48 字节，分成两只桶就是各 24 字节。实际链路流量还与通信算法和协议有关。桶更小可能更早凑齐第一批可发送的数据，也会多启动通信。这里没有测耗时，不能凭两次数组相等推断哪一种更快。

</details>

[第十二编的双副本练习](../course/12-training-systems/data-parallel-training#half-on-one-side)给出另一条用 PyTorch DDP 取数的路径。同一组输入、同一条平均规则，两个实现的结果可以按分量对照。这里单独调用 Picotron 的分桶、反向钩子和日志函数，未运行原项目的完整训练任务。

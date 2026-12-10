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

## 两幅吞吐图改变的是同一种条件吗？ {#two-throughput-panels}

手册后面的图改用作者集群的测量。横轴是流水线阶段数，纵轴是每秒、每 GPU 的 token 数。左边的实验令微批数等于阶段数减一，因此横轴从 8 移到 16 时，微批数也从 7 变成 15。右边则固定为 32 个微批。两边从 8 到 16 的粉色标注分别是 −14.9% 和 −32.4%。请先对准相邻蓝柱，再读粉字；这两个数说的是各自面板里每卡吞吐的变化。[原始双面板吞吐图](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/assets/images/pp_1f1b_scaling.png)

即使每卡吞吐下降，总吞吐也可能增加。举例说，若其他并行方式不变，卡数从 8 翻至 16，每卡只剩原来的 85.1%，则合计吞吐为原来的 $2\times0.851=1.702$ 倍。它回答了指定比例下的算术问题。要把它用到训练计划，仍需知道全局批量、有效 token、互连、时长与实际卡数。[怎样记录训练测量](../course/12-training-systems/training-profiling)

## 同一行日志，梯度为什么能差四倍？ {#logged-and-backward}

打开固定版本的 Picotron。单阶段训练函数先把微批平均交叉熵除以累积步数，再调用反向。对照流水线函数，最后一个阶段也把数值除以累积步数来记日志，而传给反向的仍是当前微批的平均交叉熵。微批等长时，四个微批会给出相同的日志均值；第二种写法把四份微批均值的梯度直接相加。只有同时检查日志表达式和送去反传的张量才能看出区别。[单阶段训练步](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/train.py#L28-L55) · [流水线训练步](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/pipeline_parallel/pipeline_parallel.py#L80-L129)

在两段小网络上运行上述固定函数，采用本地 CPU 管道传输激活和梯度。四个等长微批的日志损失都是 0.680965。第一段首个权重的梯度，单阶段训练步得到 0.037737，流水线训练步得到 0.150946，恰为四倍。这里只比较输出与更新前的梯度。若接上裁剪、Adam 或分布式梯度同步，参数实际走多远还取决于后续步骤。

到[两进程微批实验](../labs/microbatch-reduction#pick-the-denominator)把有效位置数改为 2、1、0、2。试着预测：按所有有效位置平均、按非空微批平均、把微批均值相加，这三种做法中哪两种仍能在日志上看起来一样？

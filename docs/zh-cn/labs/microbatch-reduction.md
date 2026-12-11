---
id: lab-microbatch-reduction
title: 两个进程怎样传回四个微批的梯度
description: 在同一组参数上切换流水线排程、有效位置和损失分母，逐步查看两个 CPU 进程的缓存、反传目标及实际梯度。
kind: lab
part: 流水线并行与梯度归约
order: 377
hardware: 用 Python 标准库核对归档，复跑两进程需要 CPU 版 PyTorch；单卡和多卡对照另有设计。
code: labs/193-microbatch-reduction
sourceChecked: 2026-12-10
prerequisites:
  - id: course-pipeline-parallel-training
    title: 阶段、微批和在途激活
    link: /zh-cn/course/12-training-systems/pipeline-parallel-training
related:
  - paper-ultrascale-pipeline
  - course-data-parallel-training
  - course-training-profiling
sources:
  - title: Picotron 的流水线训练步
    url: https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/pipeline_parallel/pipeline_parallel.py
    version: 59714b1b，用于等长微批的排程、日志和梯度对照。下文输入及两进程程序均为本书原创。
---

<script setup>
import MicrobatchTrace from '../../.vitepress/theme/components/MicrobatchTrace.vue'
import GradientDirections from '../../.vitepress/theme/components/GradientDirections.vue'
</script>

# 两个进程怎样传回四个微批的梯度

把四个小批次交给两个人。第一个人把每个位置的两个输入数变成三个隐藏数，第二个人再把它们变成两类的分数，按正确类别计算损失。训练还得往回走：第二个人把损失对隐藏数的梯度传回，第一个人才能算自己权重的梯度。

本实验中，两个人是两个实际运行的 CPU 进程。一个微批含两个位置，交接的张量形状为 `[1,2,3]`，六个双精度数占 48 字节。每条消息另有方向和编号，收到 B2 时要配上仍在手里的 F2。四个微批走完，两端各发送 192 字节数值、各收到 192 字节数值，消息头另计。

## 改排程和分母，哪一个数跟着变？ {#pick-the-denominator}

先选“先全部前向”，把滑块移到第四个本地动作。两个阶段各留着哪四个微批？再选“交替前向与反向”，滑块留在同一位置。F0 表示第 0 号微批前向完成，B0 表示它已反传并释放相应输出。两行分别按各进程自己的动作计数，同一列没有共同的时钟。最下方三个数来自这组配置跑完整批后的结果，拖动滑块只回看过程。

<MicrobatchTrace />

全有效、四个微批都一样长时，三种设置的日志都约为 0.680965。切到“非空微批均值相加”，首段首个权重的梯度从 0.037737 变为 0.150946。此设置的日志专门保留均值，反传的却是四份均值的和。[训练手册带读中的原代码对照](../papers/ultrascale-pipeline#logged-and-backward)

## 零个有效位置为什么还要回消息？ {#empty-microbatch}

现在四个微批依次有 2、1、0、2 个有效位置，合计 5 个。微批 2 仍有输入、会产生输出，并占用队列位置，只是其中两个目标都不参加损失。程序为它求有效损失之和，得到连着计算图的零；反向照常传回一份零梯度。若一端跳过这条消息，另一端还在等 B2，接下来的配对就无法按约定完成。

| 有效数为 2、1、0、2 | 日志均值 | 实际反传目标 | 首段首个权重梯度 |
| --- | ---: | ---: | ---: |
| 按全部 5 个有效位置平均 | 0.554893 | 0.554893 | 0.104488 |
| 3 个非空微批的均值再平均 | 0.519280 | 0.519280 | 0.102103 |
| 3 个非空微批的均值相加 | 0.519280 | 1.557841 | 0.306310 |

给每个有效位置相同权重时，第二个微批的唯一目标只占 $1/5$。按非空微批等权时，这个目标却占 $1/3$。后两行的梯度恰好相差三倍；第一行和第二行已经改变了不同位置的相对权重。把步长整体改成一个常数，通常补不回这种权重变化。

## 同一个权重，为什么一边往上走，一边往下走？ {#one-weight-two-ways}

先把目光从第一行移到**第一段的第二行第一列**。这个数起初是 0.4。假如两种算法都让它减小，只是减得一多一少，或许可以调一调步长。要是一边让它减小，另一边让它增大呢？

下面每个微批有左右两个位置。勾选表示这个位置的目标参加损失。每个格子里的上行写它占全部有效位置的份额，下行写先在批内平均、再让每个非空微批等权时的份额。试着只关掉微批 1 的左边，看看别的微批里哪些分数也跟着变了。

<GradientDirections />

选“原例”，从左往右把勾选写成 1、空位写成 0，得到 `11 10 00 11`。五个有效位置里，微批 1 只有一项。按位置分它占 $1/5$，按微批分却独占一整批的 $1/3$。微批 0 里每项则从 $1/5$ 变成 $1/6$。这些位置对同一权重的梯度可以有正有负，换过份额之后，总和甚至会换号。

<details class="check-question"><summary>从 0.4 出发，两次都用 0.01 的步长，结果在 0.4 的哪边？</summary>

按位置算，这一项的梯度约为 0.022953。用 0.4 减去 0.01 乘这个数，得到约 0.399770。按微批算，梯度约为 −0.007175，减去一个负数，结果变成约 0.400072。把步长换成任何正数，两种更新仍会落在 0.4 的两边。

现在改看第一段第一行第一列。两种梯度都大于零。只记这一项，会漏掉另一行上的变化。

</details>

<details class="check-question"><summary>关掉原例中唯一的单独目标，为什么两套分数重新相等了？</summary>

剩下 `11 00 00 11`。两个非空微批都留两个目标。每个目标分到一批的一半，每批又占全体的一半，合起来就是 $1/4$。若点“清空”，两边都没有分母，不能报告一个平均损失为零的训练结果。仍有其他有效微批时，空微批怎样传回零梯度，可对照[前面的 B2](#empty-microbatch)。

</details>

### 走完一步，再用两把尺各量一次 {#two-losses}

选“例甲”，得到 `01 01 11 01`。小网络有十二个权重，表里的每一步会同时改动十二个数。下拉框只决定看哪一项。先看“按位置算损失”这一列。它在起点为 0.67070049，按位置走一步降为 0.67059350，按微批走一步却升到 0.67071430。两次都从起点出发。

<details class="check-question"><summary>换到按微批算损失的那一列，还是同一条路占优吗？</summary>

起点为 0.60939240。按位置走后变成 0.60940620，按微批走后变成 0.60932484。每条路都降低了自己要减小的那个平均数，同时抬高了另一个。

把按位置和按微批算出的整组梯度分别记为 $g$ 和 $h$。沿 $-h$ 走一小步，按位置计算的损失一阶近似改变 $-\eta\,g^\top h$。例甲的内积约为 −0.001366，步长 $\eta$ 为正，一阶项也就为正。上方的损失是把新权重放回网络后重新算的，能直接检查这一步的实际变化。

</details>

<details class="check-question"><summary>原例已经有两个分量变号，为什么两组梯度的夹角余弦仍是正的？</summary>

把位置相同的分量两两相乘，再把十二个乘积加起来。换号的两项给负数，但其余项足以让总和约为 0.03648。再除以两组梯度各自的长度，余弦约为 0.94923。某个权重的更新方向不同，整组梯度仍可以很接近。

</details>

八个位置有 $2^8$ 种开关组合。去掉全空的一个，余下 255 种。这里的例甲和例乙是**看过全部结果后挑出的两例**。在这组固定数据、初始权重和步长下，只有它们同时出现“两种走法都让另一种损失升高”。例乙的开关是 `11 00 01 00`。真实训练碰到这种情况的频率，还得在自己的数据上测。

下载[梯度方向与优化器补充包](/labs/gradient-steps/gradient-steps.zip)，解压后进入含 `labs` 的目录。第一行用标准库复算例甲和其余组合。第二行还会核对[两步优化器实验](../papers/ultrascale-pipeline#two-adam-steps)的记录。

~~~bash
python -B -I -S labs/193-microbatch-reduction/step_math.py 01011101 --sweep
python -B -I -S labs/193-microbatch-reduction/step_math.py --trace adamw --check research/reading/microbatch-steps-20261211/updates.json
~~~

输出中的 `flip` 从 0 编号，前六项属于第一段。`summary` 里有 95 种选择让两组梯度相同，90 种至少有一个分量换号。这两项没列完所有情况，还有些选择改变了梯度大小和方向，却没有分量变号。包里的 `START.txt` 另给出两进程复跑方法。网页用同一份输入即时计算，两个进程实际跑过全选、原例和例甲三种选择。

## 在空目录复算两个阶段 {#replay-stages}

下载[完整两进程实验包](/labs/microbatch-reduction/microbatch-reduction.zip)，进入 `microbatch-reduction/labs/193-microbatch-reduction`。第一条只用 Python 标准库，从输入、标签与两个初始矩阵重新计算损失和梯度。第二条在装有 PyTorch 的 CPU 环境中重新启动两个进程，用一个新文件名保存实跑结果。第三条再独立核对新文件。

~~~bash
python -B -I -S inspect_run.py
python -B run_pipeline.py --save my-results.json
python -B -I -S inspect_run.py my-results.json
~~~

两种排程、两种掩码、三种归约共有 12 组。每一组都保存两个阶段的本地动作、输出峰值和共 12 个参数梯度。可用标准库逐项核这 144 个读数，再以中心差分独立核六种不同目标的 72 个导数。若想另看四阶段有等待时间的时间线，请打开[第十二编 Lab75](../course/12-training-systems/pipeline-parallel-training)；它使用指定的抽象耗时。

移到多卡之前，先用单卡全批损失核对同样的 12 个梯度。双卡各放一段，保存边界张量的实际类型与有效数，再分别测每端峰值显存和同步后的耗时。增加数据并行副本时，还应先确认全局有效数，再核梯度集合通信采用求和还是平均。[分母与资源估算](../resources/memory-ledger)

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

## 在空目录复算两个阶段 {#replay-stages}

下载[完整两进程实验包](/labs/microbatch-reduction/microbatch-reduction.zip)，进入 `microbatch-reduction/labs/193-microbatch-reduction`。第一条只用 Python 标准库，从输入、标签与两个初始矩阵重新计算损失和梯度。第二条在装有 PyTorch 的 CPU 环境中重新启动两个进程，用一个新文件名保存实跑结果。第三条再独立核对新文件。

~~~bash
python -B -I -S inspect_run.py
python -B run_pipeline.py --save my-results.json
python -B -I -S inspect_run.py my-results.json
~~~

两种排程、两种掩码、三种归约共有 12 组。每一组都保存两个阶段的本地动作、输出峰值和共 12 个参数梯度。可用标准库逐项核这 144 个读数，再以中心差分独立核六种不同目标的 72 个导数。若想另看四阶段有等待时间的时间线，请打开[第十二编 Lab75](../course/12-training-systems/pipeline-parallel-training)；它使用指定的抽象耗时。

移到多卡之前，先用单卡全批损失核对同样的 12 个梯度。双卡各放一段，保存边界张量的实际类型与有效数，再分别测每端峰值显存和同步后的耗时。增加数据并行副本时，还应先确认全局有效数，再核梯度集合通信采用求和还是平均。[分母与资源估算](../resources/memory-ledger)

---
id: lab-label-channel-pruning
title: 标签通道实验，剪掉两列会改变哪张标签
description: 更换两批原创校准标签，追踪六种通道配对、真实矩阵切片和学生的一步恢复。
kind: lab
part: 结构剪枝与蒸馏
hardware: Python 标准库与 CPU，下载包内附单卡和多卡扩展设计。
order: 330
sourceChecked: 2026-11-14
code: labs/178-label-channel-pruning
prerequisites:
  - id: course-learning-from-a-teacher
    title: 跟着教师学：示范、概率分布与学生自己的前缀
    link: /zh-cn/course/10-finetuning/learning-from-a-teacher
related: [model-minitron, paper-minitron, course-shared-key-values]
sources:
  - title: Compact Language Models via Pruning and Knowledge Distillation
    version: arXiv v2
    url: https://arxiv.org/pdf/2407.14679v2
  - title: NVIDIA Minitron 4B 模型卡与配置
    version: 3478fb8
    url: https://huggingface.co/nvidia/Minitron-4B-Base/blob/3478fb8d5e0a4347e4ab08727f9f95f33f97df3b/README.md
  - title: NVIDIA Minitron 8B 配置
    version: e2c30f2
    url: https://huggingface.co/nvidia/Minitron-8B-Base/blob/e2c30f2d4c8751f21b33be2b403d10d5f373ffc1/config.json
---

<script setup>
import LabelPruningLab from '../../.vitepress/theme/components/LabelPruningLab.vue'
</script>

# 标签通道实验，剪掉两列会改变哪张标签

把纸标签送进分拣机，它会给出扫描、描摹、人工核对三个去向的概率。机器先读取横坐标、纵坐标和明暗，再用四个中间通道组合这三个数。现在想把四个通道减到两个。先选“按校准结果选”，在横向和纵向两批校准标签之间切换，观察留下的通道和同一张验证标签的概率。

<LabelPruningLab />

## 把通道 0 和 2 留下来

手动选择 0、2，展开权重。上投影的第一行读取三个特征，把它们分别乘以 1、0、0.25 后相加；第二行来自旧的通道 2。对每个和，负数变为零，正数取平方。现在下投影的每个去向只接收两个数，原来消费通道 0、2 的两列也要按这个顺序取出。这样得到上投影 $2\times3$ 和下投影 $3\times2$，六个权重加六个权重。原版是 $4\times3$ 加 $3\times4$。这个例子不含偏置。[真实模型里的前馈宽度](/zh-cn/models/minitron)

保持手动选择不变，只换校准批次。校准建议会变，当前学生的两个通道仍由你指定。如果概率发生变化，说明你还在使用自动选择。再换一张验证标签，自己的三个输入变了，整组五张标签的平均损失仍是同一个数。这个操作可以帮你分清校准、单样本展示和整组评测各自读取了哪些数据。

保留通道 0 和 2，相当于直接取出原向量的两个坐标。再看[专家前后的投影](/zh-cn/models/nemotron-latent-width#five-releases)，如果每个新坐标都混合了好几个旧坐标，即使最后宽度同样为二，也不能把它解释成挑出了两个旧通道。

## 给学生一次修正的机会

勾选“用六张训练标签更新一步”。同一批六张标签先交给固定教师产生软目标，用正向 KL 衡量学生和教师的差距。学生的下投影沿梯度反方向更新一步，步长 0.5，上投影照旧。当教师给某个去向的概率比学生高时，该去向连接到正激活通道的权重，在这个样本的梯度贡献下会上调。整步更新还要把其余五个样本的贡献平均进去。页面另取五张固定验证标签计算损失，它们没有参与更新。[论文怎样安排恢复训练](/zh-cn/papers/minitron)

## 训练标签和验证标签各选了谁 {#two-losses}

保持勾选更新一步，先手动保留 0、3，再试 1、2。看两次页面下方的平均 KL，数值越小，学生给出的分布越接近教师。

| 留下的通道 | 六张训练标签 | 五张验证标签 |
| --- | ---: | ---: |
| 0、3 | 0.009427 | 0.031065 |
| 1、2 | 0.024524 | 0.029483 |

同样只更新一步，按训练标签挑会选 0、3，按验证标签挑会选 1、2。取消勾选再比一遍，两列的先后次序各自保持不变。这里变的是拿来评分的标签，与[论文表 1](/zh-cn/papers/minitron)里恢复前后名次颠倒的条件不同。若用这五张验证标签替你挑出了通道，想知道选完以后效果怎样，还得另找一批没参与挑选的标签。

## 下载并逐项对照

[下载标签通道 CPU 实验包](/labs/label-channel-pruning/label-channel-pruning.zip)。解压进入 label-channel-pruning 目录，使用 Python 3.10 或更新版本运行：

~~~sh
python -B run.py --calibration horizontal
python -B run.py --calibration vertical
python -B run.py
python -B check.py
~~~

第三条列出所有六种通道配对。第四条把原版的未选通道置零，与真正切小后的两个矩阵逐项比较，还用微小的正负扰动估算梯度。若只记模型最终选对了几个标签，就观察不到三项概率如何移动。实验包还给出单卡和多卡设计，包括如何先汇总全局激活再决定各卡共同使用的通道。

<details class="check-question"><summary>保持 0、2 手动选中，换校准集后输出会变吗？</summary>

校准均值与建议会随之变化，实际保留的矩阵和同一输入的预测不变。

</details>

<details class="check-question"><summary>换验证标签后，为什么平均 KL 保持原值？</summary>

单张标签选择只控制展示，验证平均仍覆盖相同的全部五张。

</details>

<details class="check-question"><summary>下投影的两列若取反了顺序，会发生什么？</summary>

通道 0 的激活会乘上原属通道 2 的权重，反之亦然，结果一般会偏离将其余通道置零的参照。

</details>

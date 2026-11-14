---
id: model-minitron
title: Minitron 缩小了模型的哪些尺寸
description: 从 Nemotron-4 15B 的层数、投影形状和训练账，核对两份 Minitron 的剪枝与蒸馏来历。
kind: model
part: 结构剪枝与蒸馏
family: NVIDIA Nemotron
versions: ["Nemotron-4 15B", "Minitron 8B", "Minitron 4B"]
order: 328
sourceChecked: 2026-11-14
code: labs/178-label-channel-pruning
prerequisites:
  - id: course-shared-key-values
    title: 查询头不必各存一份历史：MHA、MQA与GQA
    link: /zh-cn/course/09-modern-architectures/shared-key-values
related: [paper-minitron, lab-label-channel-pruning, course-learning-from-a-teacher]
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

# Minitron 缩小了模型的哪些尺寸

两份小模型都有 32 层，其中一份有 48 个查询头，另一份只有 24 个。它们怎样从同一个较大的模型得到？先想象一家分拣站有 32 道工序。保留全部工序，同时减少每道工序处理的信息，也能缩小整套系统。研究者把沿层数删减称为深度剪枝，把削减每层内部维度称为宽度剪枝。

## 从 15B 看向 8B、4B

NVIDIA 研究者从预训练好的 Nemotron-4 15B 出发，评估各个通道和注意力头在一批校准文本上的作用，再选择要保留的子结构。模型被切小后，让学生读取训练文本，追随教师给下一个词元的概率。校准时决定留下什么，恢复训练时调整留下的权重。论文还专门比较了删除整层的候选。下面是论文表 5 列入最终家族的三种尺寸。[原论文，第 3–6、9 页](https://arxiv.org/pdf/2407.14679v2)

| 模型 | 层数 | 残差宽度 | 查询头／键值头 | 前馈层中间宽度 |
| --- | ---: | ---: | ---: | ---: |
| Nemotron-4 15B | 32 | 6144 | 48／8 | 24576 |
| Minitron 8B | 32 | 4096 | 48／8 | 16384 |
| Minitron 4B | 32 | 3072 | 24／8 | 9216 |

沿第一行到第二行看，查询头数量相同，通道宽度已经变化。沿第二行到第三行看，每组共享一份键和值的查询头从六个减少到三个。同叫 8B 的旧模型 Nemotron-3 8B 在表 5 另占一行，研究者用它作比较对象。[回到 GQA 的分组计算](/zh-cn/course/09-modern-architectures/shared-key-values)

追溯 4B 的来历，还有两个“从谁来”的问题。论文表 11 比较直接从 15B 剪到 4B，以及先从 15B 得到 8B、再从 8B 剪到 4B。两行都列 100B 词元，MMLU 分别为 37.81 和 42.45。作者还比较了最后恢复时由谁提供概率，报告原 15B 教师的效果更好。因而 8B 可以提供保留下来的初始权重，15B 仍可提供每个位置的软目标。表 11 是路线消融，最终发布模型的训练量另见模型卡。[表 11 和第 10 页正文](https://arxiv.org/pdf/2407.14679v2)

## 模型卡写 32，配置写 24，怎么判读

4B 模型卡正文称有 32 个注意力头，固定版本的配置同时给出 32 层、24 个查询头、8 个键值头、每头 128 维。可以拿真实的权重形状核对。一个词元进来，带着 3072 个数。查询投影有 3072 行，每行产生一个数，每头使用 128 个数，总共有 $3072/128=24$ 个查询头。键投影与值投影各有 1024 行，分别组成 8 个头。32 层的这一组形状都相同，和论文表 5 一致。[4B 模型卡](https://huggingface.co/nvidia/Minitron-4B-Base/blob/3478fb8d5e0a4347e4ab08727f9f95f33f97df3b/README.md) · [4B 配置](https://huggingface.co/nvidia/Minitron-4B-Base/blob/3478fb8d5e0a4347e4ab08727f9f95f33f97df3b/config.json) · [表 5](https://arxiv.org/pdf/2407.14679v2)

8B 的查询投影有 6144 行、4096 列，同一个输入词元会先从 4096 个数变成 6144 个查询分量。把头的结果拼回 6144 个分量后，输出投影再送回 4096 维，才能与原来的残差相加。单头宽度应沿查询投影的输出轴计算。[8B 配置](https://huggingface.co/nvidia/Minitron-8B-Base/blob/e2c30f2d4c8751f21b33be2b403d10d5f373ffc1/config.json) · [亲手剪一行和一列](/zh-cn/labs/label-channel-pruning)

## 训练量的两个分母

两份发布模型的模型卡都报告使用 940 亿词元做剪枝后的继续训练和蒸馏。论文讨论每个派生模型相对从头训练最多节省约 40 倍的训练词元。若要算整套模型，15B 教师的预训练仍在账内。论文以相同步数和批量为比较条件，给三种尺寸的每步计算量分别取 4.4、2.5、1.2 个共同单位。独立训练合计 8.1，派生方案约为 $4.4+(2.5+1.2)/40=4.4925$，前者除以后者约为 1.80。这是论文设定下的整套训练计算量比。比较部署时延还要另测输入长度、设备和推理实现。[第 8 页成本段](https://arxiv.org/pdf/2407.14679v2) · [带读剪枝后的比较](/zh-cn/papers/minitron)

<details class="check-question"><summary>4B 的 32 和 24 分别数什么？</summary>

32 是堆叠层数。每层查询输出宽 3072，每头 128 维，对应 24 个查询头。

</details>

<details class="check-question"><summary>8B 的查询输出比残差宽，怎样相加？</summary>

48 个头拼成 6144 维，输出投影把它映射回 4096 维，再加入残差。

</details>

<details class="check-question"><summary>给整个家族记训练账时，教师该记几次？</summary>

按论文的共享教师方案，15B 的从头训练记一次，各派生模型另记恢复预算。

</details>

[Nemotron-H](/zh-cn/models/nemotron-h)把部署预算引入混合模型的删层选择，注意力、前馈与状态层各有自己的参数和历史占用。

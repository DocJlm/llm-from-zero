---
id: model-nemotron-latent-width
title: Nemotron 3 到 3.5，谁看完整的向量
description: 沿 Nano、Super、Ultra、Lightning 与 Super VL 的发布权重读出专家的输入宽度，再从注意力层数算长上下文缓存。
kind: model
part: 混合架构与稀疏专家
family: NVIDIA Nemotron
versions: ["Nemotron 3 Nano 30B-A3B", "Nemotron 3 Super 120B-A12B", "Nemotron 3 Ultra 550B-A55B", "Nemotron 3.5 Lightning 30B-A3B", "Nemotron 3.5 Super VL 120B-A12B"]
order: 390
sourceChecked: 2026-12-11
code: labs/179-strip-block-search/latent_routes.py
prerequisites:
  - id: course-mixture-of-experts
    title: 一个 token 找几位专家
    link: /zh-cn/course/09-modern-architectures/mixture-of-experts
related: [model-nemotron-h, paper-nemotron-h, course-selective-state-spaces, lab-strip-block-search, resource-memory-ledger]
sources:
  - title: NVIDIA Nemotron 3 家族发布说明
    version: Nano 首发与 Super、Ultra 后续入口
    url: https://research.nvidia.com/labs/nemotron/Nemotron-3/
  - title: Nemotron 3 Super 技术报告
    version: 第 3 页表 1 与第 5 页图 3
    url: https://research.nvidia.com/labs/nemotron/files/NVIDIA-Nemotron-3-Super-Technical-Report.pdf
  - title: Super BF16 版专家前向实现
    version: 固定版本 2dc98e2，第 947–963 行附近
    url: https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16/blob/2dc98e2afe4face0e4ce40972a915c45368bd34a/modeling_nemotron_h.py
  - title: Nemotron 3.5 Super 与 Lightning 发布说明
    version: 2026-10-14，区分两条训练路线
    url: https://research.nvidia.com/labs/nemotron/Nemotron-3.5-Super-and-Lightning/
---

# Nemotron 3 到 3.5，谁看完整的向量

假设两个词元经过压缩，交到专家手里的数字都变成了 `(2, 1)`。它们一定会被送到同一位专家吗？要回答这个问题，得看负责**选专家**和负责**算结果**的两处各自收到什么。Nemotron 3 Super 正好把这两处的宽度分开了。

## 选专家时看哪四个数？ {#who-routes}

先在纸上只用四个数。路由器比较第一个数和第三个数，第三个更大就选专家 1，其余选专家 0。发往专家的包裹只装前两个数。还有一条每次都走的共享支路，单独把第四个数送到输出。用这套小规则算三次：

| 输入 | 专家收到 | 选中的专家 | 最终输出 |
| --- | --- | ---: | --- |
| (2, 1, 0, 0) | (2, 1) | 0 | (4, 1, 3, 0) |
| (2, 1, 3, 4) | (2, 1) | 1 | (1, 1, 0, 4) |
| (2, 1, 3, 5) | (2, 1) | 1 | (1, 1, 0, 5) |

具体算法可以手算。专家 0 把收到的两个数各取正部再平方，得到 `(4, 1)`。专家 1 先取第二个数和两数之差，再取正部、平方，得到 `(1, 1)`。把专家答案记作 `(p, q)`，回到四维后输出 `(p, q, p − q, 第四个数)`。前两行只看包裹会漏掉路由器已经做出的选择。后两行连专家也相同，输出的第四项仍会变。[下载四维路由实验](/labs/latent-width/latent-width.zip)

回到真实 Super，每个词元进入专家层时有 4,096 个坐标。门矩阵有 512 行、4,096 列，从完整向量算出各专家的分数。另一个矩阵把向量从 4,096 维投到 1,024 维；选中的 22 个专家处理这份窄向量。把各专家输出按门权相加后，再投回 4,096 维。共享专家从原来的 4,096 维直接计算，结果在最后相加。实际投影的每一行都是学习得到的一组系数，纸上例子为方便计算才直接取前两项。[Super 图 3](https://research.nvidia.com/labs/nemotron/files/NVIDIA-Nemotron-3-Super-Technical-Report.pdf#page=5) · [发布实现中的前向次序](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16/blob/2dc98e2afe4face0e4ce40972a915c45368bd34a/modeling_nemotron_h.py#L951-L965)

## 从 H 的混合层走到五个发布版本 {#five-releases}

[Nemotron-H](./nemotron-h) 把擅长压缩历史的 Mamba 状态层与能逐位置回看的注意力层交替使用，普通前馈层处理各位置的表示。3 Nano 保留这两种读历史的办法，把前馈计算交给稀疏专家。3 Super 和 Ultra 进一步压窄路由专家的输入，这个设计称为 **LatentMoE**。读下表时，把“从多少个专家选几个”和“每个专家收到多少个数”当成两个独立的问题。

| BF16 发布版本 | 状态层 / 注意力层 / 专家层 | 每词元选用的路由专家 | 主干宽度 → 路由专家输入宽度 |
| --- | --- | --- | --- |
| 3 Nano | 23 / 6 / 23 | 128 选 6 | 2,688 → 2,688 |
| 3 Super | 40 / 8 / 40 | 512 选 22 | 4,096 → 1,024 |
| 3 Ultra | 48 / 12 / 48 | 512 选 22 | 8,192 → 2,048 |
| 3.5 Lightning | 23 / 6 / 23 | 128 选 6 | 2,688 → 2,688 |
| 3.5 Super VL 的语言主干 | 40 / 8 / 40 | 512 选 22 | 4,096 → 1,024 |

例如 Ultra 的三个层数相加为 108。表中只数语言主干，后续用来预测更多词元的模块另计。共享专家也另走一路。Super 的一位路由专家把 1,024 维映到 2,688 维，再映回 1,024 维；共享专家的两端是 4,096 维，中间为 5,376 维。这三种宽度分别出现在权重文件头里。把它们都称作“专家大小”，很难算清一次前向读哪些权重。[Nano 表 1](https://research.nvidia.com/labs/nemotron/files/NVIDIA-Nemotron-3-Nano-Technical-Report.pdf#page=4) · [Super 表 1](https://research.nvidia.com/labs/nemotron/files/NVIDIA-Nemotron-3-Super-Technical-Report.pdf#page=3) · [Ultra 表 1](https://research.nvidia.com/labs/nemotron/files/NVIDIA-Nemotron-3-Ultra-Technical-Report.pdf#page=4)

## 一百万个位置要留多少键和值？ {#attention-bytes}

先为一个序列的一个位置算账。这五个语言主干的每个注意力层都保存两组键值头，每头 128 个数。如果键和值都按 BF16 的每数 2 字节保存，单层要用 $2\times 2\times128\times2=1{,}024$ 字节。第一个 2 数键和值，第二个 2 数键值头。一百万个位置若具体取 $2^{20}$ 个，单层恰好 1 GiB。于是 Nano 的六个注意力层需要 6 GiB，Super 的八层需要 8 GiB，Ultra 的十二层需要 12 GiB。换成长短不同的多个请求，要按各请求真实保留的位置分别累加。

这一栏只算主干注意力的键值。Mamba 的递推与卷积另存状态，模型还有常驻权重、临时缓冲和分配器开销。即使 Super 把路由专家输入压到四分之一，这条键值算式中的头数、头宽和注意力层数仍要从注意力配置读取。同样，标题里的 A12B 描述每词元激活的参数规模，估算加载文件所需空间还要包括这次没有入选的专家。[Super 发布配置](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16/blob/2dc98e2afe4face0e4ce40972a915c45368bd34a/config.json) · [进一步估算设备内存](../resources/memory-ledger)

## 两个 3.5 模型各跟谁学？ {#two-successors}

Lightning 的语言主干沿用 3 Nano 的宽度与层序，训练时用更大的 3 Super Base 作蒸馏教师。3.5 Super 从 3 Super 系列继续，蒸馏教师是 3 Ultra Base。初始化提供学生开始训练的参数，教师提供要模仿的预测，这两个来源可以不同。发布的 3.5 Super VL 权重索引还列出了视觉模型和连接视觉、语言的投影；Lightning 的这份发布是文本模型。[两条训练路线](https://research.nvidia.com/labs/nemotron/Nemotron-3.5-Super-and-Lightning/) · [Super VL 权重索引](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16/blob/fb0ee0bc6b3f70342afd8d84cb80dbadbaa8a1fe/model.safetensors.index.json)

同一架构的不同训练阶段也值得分开看。作者把 3.5 Super 的上下文扩到一百万词元，再用 256K 长度做中期训练。报告中 RULER-1M 从 79.9 降到 33.5；又用 90 亿词元做长上下文恢复后得到 81.0。配置能接收多长，与模型在该长度下找回信息的成绩，需要两份不同的证据。这里三个分数都来自作者对这些阶段的评测。[3.5 报告第 9 页 §2.4](https://research.nvidia.com/labs/nemotron/files/NVIDIA-Nemotron-3.5-Super-and-Lightning-Technical-Report.pdf#page=9)

<details class="check-question"><summary>若把纸面路由器也改成只看前两项，哪两行最先暴露问题？</summary>

第一、二行的前两项完全相同，确定性的路由器会给出同一个专家，而原规则分别选 0 和 1。第三、二行的输出差异来自共享支路。

</details>

<details class="check-question"><summary>若只将键和值的存储精度从每数两字节改为一字节，上面的 Super 预算怎样变化？</summary>

同样保留八个注意力层和同样多的位置，键值数据从 8 GiB 变成 4 GiB。实际量化还可能需要尺度、分块信息和对齐空间。

</details>

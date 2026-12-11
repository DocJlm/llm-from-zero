---
id: lab-hybrid-history
title: 混合缓存实验，两条字节曲线在哪里相交
description: 给四种 Granite 4.0 配置改变长度、并行对话数和元素宽度，逐项核算键值、卷积、循环状态及合计。
kind: lab
part: 推理缓存与资源估算
hardware: CPU，Python 标准库。单卡与多卡的对照设计见实验包。
order: 321
sourceChecked: 2026-11-14
code: labs/175-hybrid-history
prerequisites:
  - id: course-inference-kv-cache
    title: 留下K/V以后，哪些计算可以省下来
    link: /zh-cn/course/13-inference-deployment/kv-cache
related: [model-granite-4, paper-granite-4, course-selective-state-spaces]
sources:
  - title: IBM Granite 4.0 发布文
    url: https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models
    version: 2025-10-02
  - title: H-Micro 原始配置
    url: https://huggingface.co/ibm-granite/granite-4.0-h-micro/blob/d5f01a3ea75f088947be3aae039f4ad52837dfde/config.json
    version: 固定 d5f01a3
  - title: 混合模型与动态缓存实现
    url: https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/granitemoehybrid/modeling_granitemoehybrid.py
    version: Transformers 4.57.3
---

<script setup>
import HybridHistoryLab from '../../.vitepress/theme/components/HybridHistoryLab.vue'
</script>

# 混合缓存实验，两条字节曲线在哪里相交

同一条对话交给两个 3B 模型。Micro 为每层保留键和值，H-Micro 只为四个注意力层保留这两项，但另外要保存循环状态。先把位置数设为零，看看哪几项已经占用了空间，再切到 512 和 530。这一页按四份公开配置计算历史张量的逻辑载荷。

<HybridHistoryLab />

## 用一个位置找到交点

固定单条对话、每元素两字节。Micro 的历史载荷是 $81920T$ 字节，H-Micro 是 $39002112+8192T$ 字节。前者每个位置多增加 73728 字节，后者先占一笔固定空间，所以 $39002112/73728=529$。选 529 时两种合计相同，530 时 H-Micro 少用 73728 字节。条形图随本组的最大值调整比例，比较两次操作时请以标出的精确字节为准。[键值和两项固定状态怎样算](/zh-cn/models/granite-4)

把并行对话数从 1 改成 2。每条对话的各层都要有自己的历史，三个分项会同时翻倍。两条曲线的交点仍是每条对话 529 个位置。再把位置数换到 131072，这里只用整数做乘法，浏览器无需分配这些模型张量。若想知道运行服务的峰值，还需要权重、临时计算、内存分配策略和真实负载。[读发布图的测量条件](/zh-cn/papers/granite-4)

## 仅换请求顺序，为什么输出会变

假设程序先算甲、乙，再按乙、甲的顺序续写。若只移动注意力缓存，乙会带着甲的循环状态走下一步。验证时可以分别给两项状态和键、值写入可辨认的标记，换序后逐项检查。进一步还可用小模型对照末位置的整条输出向量：同一前缀一次算完，与保存历史再续算应该在数值容差内一致。这样既检验大小，也检验历史归属于哪条请求。

给两份请求各填一个不同的初始数，交换顺序后沿[半句续算的例子](/zh-cn/models/qwen-hybrid-state#carry-one-number)算下一步。若只交换输入，状态仍留在旧行，结果会像突然接上另一个人的半句话。把请求编号也写在状态旁，就能看出是哪一步串了行。

## 下载后换成任意合法长度

[下载混合历史缓存 CPU 实验包](/labs/hybrid-history/hybrid-history.zip)。解压后进入 hybrid-history 目录，执行下列命令。把第一行的型号改为 h-micro，与原先的合计比较。每条对话的长度可以取 0 到 131072 的整数。

~~~sh
python -B run.py --model micro --tokens 529
python -B run.py --model h-micro --tokens 530 --batch 1 --element-bytes 2
python -B check.py
~~~

单卡扩展可以在每个长度分开记录逻辑缓存字节和显存峰值。多卡若移动请求，要用请求编号把键、值、卷积状态和循环状态放回同一行，再与单卡下一步输出比较。下载包的 README 给出了记录方法。

<details class="check-question"><summary>对话为零个位置时，为什么 H-Micro 的合计仍然大于零？</summary>

该参考实现创建缓存时就为卷积和循环状态分配了张量，此时还没有任何历史键值。

</details>

<details class="check-question"><summary>并行对话数加倍以后，为什么交点的位置数不变？</summary>

两种配置的固定项和逐位置项一起乘二。令两边相等时，同一个倍数会约掉。

</details>

<details class="check-question"><summary>网页给 128K 长度算出一笔字节数，能否据此确认某块 GPU 一定能运行？</summary>

还需考虑模型权重、临时张量、精度、内存管理与运行后端，并用相同负载验证整机表现。

</details>

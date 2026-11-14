---
id: lab-strip-block-search
title: 纸带工序实验，预算里能留下哪四道
description: 用六道原创标量工序检验长度和预算，比较单删误差之和与同时删去两道后的实际结果。
kind: lab
part: 混合架构与受限搜索
hardware: CPU 与 Python 标准库，下载包附真实模型的单卡和多卡扩展设计。
order: 333
sourceChecked: 2026-11-14
code: labs/179-strip-block-search
prerequisites:
  - id: course-architecture-budgets
    title: 模型变大之前，先把预算和对照算清
    link: /zh-cn/course/09-modern-architectures/architecture-budgets
related: [model-nemotron-h, paper-nemotron-h, model-minitron]
sources:
  - title: Nemotron-H 技术报告
    version: arXiv v4
    url: https://arxiv.org/pdf/2504.03624v4
  - title: NVIDIA ADLR 家族发布文
    version: 2025-03-21
    url: https://research.nvidia.com/labs/adlr/nemotronh/
  - title: Nemotron-H-47B-Base-8K 配置
    version: 81a3fb4
    url: https://huggingface.co/nvidia/Nemotron-H-47B-Base-8K/blob/81a3fb4fd39b749212e32cdafb02a865b0705d12/config.json
---

<script setup>
import StripBlockSearch from '../../.vitepress/theme/components/StripBlockSearch.vue'
</script>

# 纸带工序实验，预算里能留下哪四道

纸带上每个墨点都有一个深浅读数。原来的机器依次运行六道工序，在每个位置给出一个输出。现在只能留下四道，并且只能为下一个位置存有限个数。先把长度设成 8、预算设成 18，看看两种选法给出的四个编号。编号从零起，保留的工序按原次序运行。

<StripBlockSearch />

## 自己算算为什么刚好用去 18 个数

编号 0 和 3 各保留一个递推状态，1 和 5 只处理当前读数，2 和 4 各为至今每个位置保留一个键和一个值。选 0、1、2、3，长度为 8 时的占用就是 $1+0+2\times8+1=18$。把长度改成 16，同一个候选需要 34 个数。当前预算仍为 18，检查区可以继续看它，两个选优结果则只从可行方案中产生。把预算改成零，所有方案都会被排除。[真实模型哪些层要保留历史](/zh-cn/models/nemotron-h)

## 单删的两个误差能相加吗

原机在三条校准纸带上逐个位置留下输出。去掉一道工序后，同一位置的新输出减去原输出，平方后对所有有效位置求平均。去掉第 4 道的误差约 0.005639，去掉第 5 道约 0.039474，相加约 0.045113。检查保留 0、1、2、3 的候选，真的同时去掉 4、5，联合校准误差却约为 0.054465。

换成保留 0、1、3、5，联合校准误差约 0.018699，用去两个数。长度 8、预算 18 时，按联合误差选它，按单删之和却会选先前那个。独立验证栏使用另外三条纸带，只在选出候选后观察。部署长度控制的是占用上限；两组用于评分的纸带已固定，因此改变长度时，同一个候选的误差仍可逐项对照。[回到 MiniPuzzle 的筛选与复评](/zh-cn/papers/nemotron-h)

## 下载机器，逐位置重放

[下载纸带工序 CPU 实验包](/labs/strip-block-search/strip-block-search.zip)。解压进入 strip-block-search 目录，使用 Python 3.10 或更新版本执行：

~~~sh
python -B run.py --length 8 --capacity 18
python -B run.py --length 16 --capacity 18
python -B check.py
~~~

第一条列出 15 个候选的占用、可行性与三种误差。第三条把原来逐层处理整卷纸带的程序，换成每来一个位置就推过全部工序的写法，按实际保留的列表核占用。实验包还说明了真实模型单卡测量和多卡分配候选时怎样保留同一评测口径。

<details class="check-question"><summary>把长度从 8 翻倍后，一个历史工序多占几个数？</summary>

每个新位置存键和值，新增八个位置共增加 16 个数。

</details>

<details class="check-question"><summary>当前候选超过预算后还能看到它的损失吗？</summary>

可以。检查区保留它的测量，选优时只比较符合预算的候选。

</details>

<details class="check-question"><summary>如果用独立验证栏来选最低误差，以后应去哪评估？</summary>

这些验证材料已经参与选择。还需要另一批预留材料估计所选方案的表现。

</details>

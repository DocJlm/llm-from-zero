---
id: lab-repeat-trials
title: 700 次作答里，有多少道不同的题
description: 把 555 次正确结果分给 70 道题，移动一次再算一遍。用同一张成绩单比较按题与按次估计的标准误，并用 Python 核对两端的分配。
kind: lab
part: 推理模型与系统评测
order: 409
hardware: 浏览器可操作。普通 CPU 与 Python 3.10 或更新版本的标准库可离线复算。单卡、多卡扩展按预算选做。
code: labs/203-repeat-trials
sourceChecked: 2026-12-26
prerequisites:
  - id: course-comparing-uncertain-scores
    title: 小幅领先值得相信吗
    link: /zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores
related: [paper-claude56-score-units, model-claude-repairs, model-gpt6-factuality, lab-factuality-units]
sources:
  - title: Claude Opus 5.6 and Sonnet 5.6 System Card
    url: https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=225
    version: 2026-12-21，第 8.5 与 8.6 节。采用每题重复十次的情境。下面的分配均为教学构造。
  - title: Accounting for Variance in Machine Learning Benchmarks
    url: https://proceedings.mlsys.org/paper_files/paper/2021/file/0184b0cd3cfb185989f858a1d9f5c1eb-Paper.pdf
    version: MLSys 2021，区分数据和模型等随机性来源。下文不复现论文的基准实验。
---

<script setup>
import RepeatTrials from '../../.vitepress/theme/components/RepeatTrials.vue'
</script>

# 700 次作答里，有多少道不同的题

把两道题各问十次。第一张成绩单上，两题各答对五次。第二张成绩单上，第一题全错，第二题全对。两张都对了十次。现在闭眼从各自的题袋里抽一道，读出这道题的正确率。

第一袋抽到哪道都是 50%。第二袋抽到的可能是 0%，也可能是 100%。两袋平均分相同，换题的影响却很不同。

## 保持答对总数不变 {#move-one}

再来一次，换成 70 道题。总共有 555 个正确结果。下面的成绩单是人为构造的。横轴从 0 到 10，标着每道题答对了几次。对应的柱子越高，拿到这个分数的题越多。

<RepeatTrials />

先点“从头开始”。在 7 和 8 上方能读到 5 和 65。把它们乘回去，$5\times 7+65\times 8=555$。将滑块向右移动一格，原本对 7 次的一题少对一次，原本对 8 次的一题多对一次。你应该看到两根新柱子，分别落在 6 和 9。

<details class="check-question"><summary>点“移动 55 次”后，为什么最左边有 7 道题？</summary>

每步从左边第一道还答对过的题拿走一次，交给右边最后一道还没全对的题。先从五道题拿走 $5\times7=35$ 次，再从两道题拿走 $2\times8=16$ 次。合计 51 次，七道题刚好清零。剩下四次只够让下一道从 8 降到 4。

右边每道原本对 8 次，27 道题先得到 54 次，下一道再得一次。整张表应为 7 道全错、1 道对 4 次、34 道对 8 次、1 道对 9 次、27 道全对。

</details>

再点“最集中”。55 道全对，14 道全错，只有一道对了五次。正确率始终是 $555/700\approx79.3\%$。图下方的两个标准误为什么只有一个在动？

## 两种算法各自在问什么

**按次看。** 暂时把 700 次回答当成概率相同、互相独立的二值试验。把总正确率 $p$ 和总次数 $N$ 代进 $\sqrt{p(1-p)/N}$，得到约 0.015317，换成百分点是 1.5317。滑块从不改变这两个输入。每题反复问十次时，这个独立假设可能并不适用。

**按题看。** 先把第 $i$ 题得到的正确次数除以 10，记为 $r_i$。对 $n=70$ 个题分求平均，得 $\bar r$。若各题可以当作独立抽样单位，就用题分的样本标准差再除以 $\sqrt n$，估计均分的标准误。

$$
\widehat{\mathrm{SE}}_{\text{题}}
=\sqrt{\frac{\sum_{i=1}^{n}(r_i-\bar r)^2}{n(n-1)}}.
$$

开始时题分都挤在 0.7 和 0.8，结果为 **0.3100 个百分点**。移到最后，许多题分离开了均值，结果变成 **4.8254 个百分点**。这里同时包含题目差别和每题只答十次带来的波动。如果十道题来自同一篇文章，还要看共同来源是否也应当成组保留。

<details class="check-question"><summary>把正确结果往两头挪，按题估计的标准误为什么一定增大？</summary>

设拿走一次的题原来对 $a$ 次，接收的题对 $b$ 次，且 $1\leq a\leq b<10$。总和不变，平方和却增加了

$$
(a-1)^2+(b+1)^2-a^2-b^2=2(b-a)+2>0.
$$

题分是把计数除以 10，所以题分平方和相应增加上述数值的百分之一。均值没变，离均差平方和也随之增大。

反向想，如果两道题的正确次数至少相差 2，从多的一边给少的一边一次就能减小平方和。最均匀时各题只差 1 或相同。最集中时最多剩一道题既没有全对也没有全错。图中的两端分别达到这两个界限。中间的 109 步只是一条移动路线，没有列出所有可能的成绩单。

</details>

## 自己改两个数字 {#run-locally}

[下载 Lab203 离线包](/labs/repeat-trials/repeat-trials.zip)。可以去[资源页](/zh-cn/resources/)查文件摘要。解压后，在同时看见 `LICENSE.md` 和 `labs` 的目录打开终端。先用两道题对照。

```sh
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --counts 5,5
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --counts 0,10
```

第一行按题估计为 0，第二行为 50 个百分点。只有两道题，这个 0 说明手上的两个题分相同，对未来题目的把握仍然有限。换成 `4,6`，自己猜猜会落在两者之间的什么地方。

再用同一份程序复核滑块。第一条命令重建中间状态，第二条从头到尾计算 111 个位置。最后一条运行单元测试，包括对四道题的 $11^4=14641$ 种计数分配做穷举。

```sh
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --moves 55
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --check
python -B -X utf8 -m unittest discover -s labs/203-repeat-trials
```

<details class="check-question"><summary>输入 4,6 应该看到什么？如果一道题只拿到九次结果呢？</summary>

均值为 0.5，两个偏差是 $-0.1$ 和 $+0.1$。按题标准误为 $\sqrt{(0.01+0.01)/2}=0.1$，即 10 个百分点。按次独立估计仍为 11.1803 个百分点。

程序只接收每题十次均有结果的计数。少了一次，先保留缺失原因，不要填成 0。按实际回答数还是按原定次数计分，要在评测协议里提前确定。回到[主课的缺失例子](/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores)再决定怎样报告。

</details>

## 如果把算例换成真实模型

先按[每题单独记录的办法](/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores#repeat-unit)定下题目来源和评分规则。事先保留题号、材料号、运行号、生成位置与失败状态。选 70 道可授权使用且能明确判对错的题。固定权重、分词器、提示模板、采样温度、停止条件和最长输出。若要比较两个模型，两边都要保留同一份题单。

- **单卡试跑。** 先取 2 道题各问 2 次，检查四个位置都能回读，记录每次输入和输出长度、生成速度及峰值显存。确认评分器可区分答错和没拿到输出，再按题号逐批完成。每个模型每题十次、每次最多生成 256 个 token，共最多生成 179200 个 token，另算提示处理和重试开销。用[显存账本](/zh-cn/resources/memory-ledger)按实际权重精度、批量与上下文长度核对容量。
- **多卡扩展。** 每张卡都能放下模型时，按题号分给各卡。四张卡可以分配 18、18、17、17 道题，各自保留该题全部十次结果。已完成的运行键不能重复记入。汇总时先查重、查漏，再合并每题结果，不能把四个大小不同的分片直接等权平均。放不下时回到[一层太宽时怎样拆开计算](/zh-cn/course/12-training-systems/tensor-sequence-context-parallel)核模型切分与通信。
- **核验。** 对同一批已保存的判分，单进程和分片合并必须还原相同的每题计数。若真的重跑生成，先区分采样差异和汇总错误。同题配对比较要用每道题的分差，不能只看两个模型各自的标准误。

读[Claude 5.6 系统卡的两个分母](../papers/claude56-score-units)，找出作者在哪一行换了计算单位。那里给出的是报告数值，滑块只用构造数据。

---
id: lab-factuality-units
title: 四张行程卡，改对一条以后还有几个人要重领
description: 在四份回答上逐条改判，重算回答与断言两种错误占比。用标准库检验缺失、长短不同的回答和两名评分者的重合范围。
kind: lab
part: 推理模型与系统评测
order: 398
hardware: 普通 CPU，Python 3.9 或更新版本的标准库。单卡和多卡只列扩展设计。
code: labs/197-factuality-units
sourceChecked: 2026-12-11
prerequisites:
  - id: course-checking-answer-evidence
    title: 一段流畅答案里，哪些句子有证据
    link: /zh-cn/course/14-evaluation-reliability/checking-answer-evidence
related:
  - course-checking-model-judges
  - model-gpt6-factuality
  - paper-gpt62-system-cards
  - lab-answer-routing
sources:
  - title: GPT-6.2 in ChatGPT System Card
    url: https://deploymentsafety.openai.com/gpt-6-2-chatgpt
    version: 2026-11-23，图 3 事实密集组的四个目标值。回答分配和缺失处理由本书设计。
  - title: GPT-6.2 System Card
    url: https://deploymentsafety.openai.com/gpt-6-2-astra-sol
    version: 2026-11-17，第 3.3 节与图 25 的两个评分者。八份回答为本书虚构。
---

<script setup>
import FactualityUnits from '../../.vitepress/theme/components/FactualityUnits.vue'
</script>

# 四张行程卡，改对一条以后还有几个人要重领

每人领一张卡。每张有四条能核实的消息。只要有一条错，这张就得重发。先只看 A 卡，连续改对三条，数数要重发几张。再把最后一条也改对。这两步哪一步省下了重发的工夫？

## 把四条错消息挪到四张卡上 {#move-the-errors}

每一行是一份回答，每格是一条断言。点“集中四错”，再点“分散四错”。改动了哪些分子，哪些分母没动？最后选“分散三错”，和最初的“集中四错”比较。

<FactualityUnits mode="spread" />

四条错在同一张卡上，只要重发 $1/4$。摊开后四张都要重发，断言里的错仍是 $4/16$。再改对一个错，错误断言只占 $3/16$，但还要重发 $3/4$ 的卡。若不写清是数卡还是数格，单说“错了四分之一”会让人猜不出你要准备几张新卡。

## 让程序也数一次

[下载 Lab197 离线练习包](/labs/factuality-units/factuality-units.zip)和[校验值](/labs/factuality-units/SHA256SUMS.txt)。解压后进入能同时看见 `START.txt` 和 `labs` 的目录，打开终端。用仓库的读者从仓库根目录开始。程序只读取命令里给的数字，在屏幕上打印结果。

~~~bash
python -B -X utf8 labs/197-factuality-units/count.py
python -B -X utf8 labs/197-factuality-units/count.py --rows "1/4,1/4,1/4,0/4"
~~~

第一行采用默认的 `4/4,0/4,0/4,0/4`。逗号隔开回答，斜线两侧依次是错误条数和总条数。第二行明确指定前三张各错一条。找输出中 `counts` 后的两个数字，先是分子，再是分母。

| 哪一项 | 程序怎么数 | 第一次运行 | 第二次运行 |
| --- | --- | ---: | ---: |
| `affected` | 一张只要有错就记一次 | 1 / 4 | 3 / 4 |
| `pooled` | 把所有条目摊在一起数 | 4 / 16 | 3 / 16 |
| `coverage` | 应有的回答中有几份能纳入这次计数 | 4 / 4 | 4 / 4 |

打开 `count.py`，在 `tally` 里找 `h += int(wrong > 0)`。先比较错误数是否大于零，再把“是”变成 1、“否”变成 0。隔两行的 `e += wrong` 则把错误数整个加进去。每一行只处理一张卡，先想清楚自己要累加哪一个数，再写循环。

## 一份只写一条，另一份写了九条

~~~bash
python -B -X utf8 labs/197-factuality-units/count.py --rows "1/1,0/9,-,?"
~~~

第一份唯一的一条错了，第二份九条全对。第三份没有可以核实的断言，用短横标出。第四份还没判完，用问号标出。两份都不纳入这次的错误率计算，原因分列在 `no_claims` 和 `ungraded`。这条约定由本练习给出，不推定原评测也这样筛选。

现在 `coverage` 是 $2/4$。对纳入的两份，可以问三个不同的问题。

1. 随机等概率抽一份，有多大比例的回答至少错了一条？有一份出错，`affected` 是 $1/2$。
2. 把十条写到同样大小的纸片上，混在一起摸一张，摸到错误的比例是多少？`pooled` 是 $1/10$。
3. 先等概率抽一份回答，再在那一份里面等概率抽一条呢？`mean_of_rates` 给出 $(1/1+0/9)/2=1/2$。第一份里那一条被抽到的机会从十分之一变成了一半。

第一种和第三种问法正好得出同一个数。把第一份改成 `1/2` 再试一次，第一问仍是 $1/2$，第三问变成 $1/4$。遇到分母为零，程序写 `null` 表示无从计算。

## 用反例检验自己读图时的猜想

~~~bash
python -B -X utf8 labs/197-factuality-units/count.py --widths 6 6
python -B -X utf8 labs/197-factuality-units/count.py --widths 6 5
python -B -X utf8 labs/197-factuality-units/count.py --judges
~~~

第二条命令预期报错，请一行一行运行。前两条采用[对话系统卡图 3](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=17)事实密集组的四个显示值作为精确目标。每组各造 1000 份，`--widths` 后面的两个数规定 A、B 各自每份写几条。看第一条输出里的 `errors_per_answer`。B 组的 `"2": 9` 表示九份回答各错两条。第二次把 B 限到五条，程序无法给 63 份回答各分一条错，原因是 $5000\times1.2\%=60$。

在[家族专题](../models/gpt6-factuality)试过滑块后，回到代码找 `feasible`。设有 $h$ 份出错，每份有 $k$ 个位置，错误数 $e$ 能放进去的条件是 $h\le e\le hk$。先给每份放一个，剩下 $h(k-1)$ 个空位随便填，范围内的每个整数都能达到。程序还会用整除和余数把错处尽量平均地分给这些回答。这个分配只是众多可能中的一种。

最后一行换到[带读里两名评分者的例子](../papers/gpt62-system-cards)。八份里先挑三份，再从全部八份中另挑两份。`by_overlap` 按重合的份数归类，两人恰好重合一份的选法有 840 对。可以用乘法交叉检查，甲有 56 种选法，乙从甲圈过的三份中选一份，再从其余五份中选一份，合起来是 $56\times3\times5$。

## 如果下一次真的要让模型作答

本页只复算给定判定，既没有生成模型回答，也没有调用线上评分者。下面可以用自有小模型另做实验。先在 CPU 上把统计跑通，再决定是否需要更多设备。

- **CPU 准备。** 自编一批有答案的行程题，固定题号、标准记录、允许访问的资料和拆分规则。先让两人独立拆几份，核对同义重复、漏答、查不到、冲突怎样处理。每题保留应答清单，另记遗漏要求，防止靠少写来降低错误占比。
- **一张 GPU。** 固定权重版本、提示模板、解码设置、种子和工具条件。对同一题分别请求短答和详答，轮换先后，原样保留输出、超时与重试。隐藏版本标签，打乱顺序后交给评分者。各记输入输出长度、峰值显存、耗时和失败数。从一个请求起测，再按余量增大批量。先把权重、缓存和中间结果分开估算，按[缓存分配](../course/13-inference-deployment/cache-allocation)核实际占用。
- **多张 GPU。** 在每张卡放得下一份模型时，按题号分工，把同题的两个版本留在一起。按题号、版本、采样序号查重补缺，保留失败标记。先汇总完整回答的四个计数，再做除法。若把同一回答的断言拆到两台机器，要先按回答编号合并，有一条错就标一次。否则两台各发现一条错，会把同一份回答数成两份。
- **核结果。** 用同一份已存输出分别跑单进程和分片计数，核每个编号及全局结果。比较短答与详答时按题号成对抽样，保留每题的全部回答和断言，每次重算分子分母。另报完成率、漏答、判卷分歧和资源记录。这样才有材料判断一次差异能不能推广。没有实测前不填吞吐量、费用或模型优劣。

## 交一份能复查的计数

<details class="check-question"><summary>只给程序两份都不能评分的输入，应该看到什么？</summary>

运行时加 `--rows="-,?"`。应有两份，纳入零份，覆盖率为零。回答错误占比、合并断言错误占比和逐份平均都是 `null`。这里能确定的是没有一份满足本练习的纳入条件。

</details>

<details class="check-question"><summary>两台机器各算出 100% 和 0%，直接平均行吗？</summary>

如果第一台只收一条且错，第二台收九条全对，合并结果是 1/10。只有两台纳入条数相同，或两台比例本来相等时，直接平均才和按条合并一样。计算受影响回答的比例还要检查每份回答是否完整归到一处。

</details>

<details class="check-question"><summary>每组每份限写 1 至 20 条，哪几种长短关系能实现图上的目标？</summary>

A 至少写三条，B 至少写六条，分别有 18 和 15 种长度。共 270 对，其中 B 较短 105 对，一样长 15 对，较长 150 对。核 `width_pairs` 后，再交两组长短关系相反的命令和输出。不能把这些构造的数量当作原测量里出现各种长度的概率。

</details>

---
id: model-gpt6-factuality
title: 从 GPT-6 到 GPT-6.3，错得少了还是错得散了
description: 沿五份系统卡辨认 Astra、Sol、Luna 和对话版本。用两个能手算的分配，解释出错回答占比和错误断言占比为什么能朝相反方向走。
kind: model
part: 推理模型与系统评测
order: 396
family: OpenAI GPT
versions:
  - GPT-6 Astra、Sol 与 Luna，2026 年 9 月及 10 月更新
  - GPT-6.2 Astra 与 Sol，11 月 17 日
  - GPT-6.2 对话版本，11 月 23 日
  - GPT-6.3 Astra，12 月 11 日
sourceChecked: 2026-12-26
code: labs/197-factuality-units/count.py
prerequisites:
  - id: course-checking-answer-evidence
    title: 一段流畅答案里，哪些句子有证据
    link: /zh-cn/course/14-evaluation-reliability/checking-answer-evidence
related:
  - model-gpt5-routing
  - course-comparing-uncertain-scores
  - course-checking-model-judges
  - paper-gpt62-system-cards
  - lab-factuality-units
  - paper-claude56-score-units
  - lab-repeat-trials
sources:
  - title: GPT-6.3 Astra System Card
    url: https://deploymentsafety.openai.com/gpt-6-3-astra/gpt-6-3-astra.pdf#page=71
    version: 2026 年 12 月，第 70–72 页与图 19。12 月 26 日增核，前四份沿用 12 月 11 日的核对范围。
  - title: GPT-6 Astra System Card
    url: https://deploymentsafety.openai.com/gpt-6-astra
    version: 2026-09-03，7.1 与附录 A.5.1，图 6、60
  - title: GPT-6 Sol and GPT-6 Luna，October 2026 update
    url: https://deploymentsafety.openai.com/gpt-6-october
    version: 2026-10-07，第 2 节与 6.1，图 3
  - title: GPT-6.2 System Card
    url: https://deploymentsafety.openai.com/gpt-6-2-astra-sol
    version: 2026-11-17，1.1 与 3.3，图 25
  - title: GPT-6.2 in ChatGPT System Card
    url: https://deploymentsafety.openai.com/gpt-6-2-chatgpt
    version: 2026-11-23，第 1、2 节与 4.3，图 3
---

<script setup>
import FactualityUnits from '../../.vitepress/theme/components/FactualityUnits.vue'
</script>

# 从 GPT-6 到 GPT-6.3，错得少了还是错得散了

四位同学各收到一张行程卡。每张写了集合地点、时间、车次和座位。昨天四条错消息都写在小周的卡上，今天一共只错三条，却分到了三个人手里。

负责改字的同学少改一处。负责通知大家重新领卡的同学得多找两个人。两个人都数对了。

打开 [GPT-6.2 对话版本的图 3](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=17)。在最左边那组题中，从 10 月 7 日的 GPT-6 Sol 换到 11 月 23 日的 GPT-6.2，出错的回答占比从 **5.4% 升到 6.3%**，错误断言占比从 **1.9% 降到 1.2%**。这和行程卡的变化方向相同。真的也是错误分散了吗？

## 同名旧模型在哪一批题上重考 {#which-retest}

系统卡是发布方对一版模型、使用条件和测试结果的说明。一张图里可以有好几个旧版本。先在图例上找名字和日期，再看出题人有没有换题。

| 打开哪一份 | 找什么 | 容易混淆的地方 |
| --- | --- | --- |
| [9 月 3 日 Astra 卡，图 6](https://deploymentsafety.openai.com/gpt-6-astra/gpt-6-astra.pdf#page=24) | 在早先用户报错的会话上，分别看有无事实错误、所报问题是否再现 | 同代 Sol 和 Luna 的这项比较要翻到[附录图 60](https://deploymentsafety.openai.com/gpt-6-astra/gpt-6-astra.pdf#page=128) |
| [10 月 7 日 Sol 和 Luna 更新，图 3](https://deploymentsafety.openai.com/gpt-6-october/gpt-6-october.pdf#page=16) | 在三组难题中，各数一次回答和断言 | 这里的两列换了计数单位。9 月图 6 两边都在数回答 |
| [11 月 17 日 Astra 和 Sol 卡，图 25](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf#page=73) | 早先报错的会话换过一批，比较模型也在这版上重跑 | 应在图内找 GPT-6 Astra 的点。拿 9 月的点来减，会连样本变化一起算进去 |
| [11 月 23 日对话卡，第 1 节](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=4) | 作者把专门为对话页优化的版本简称为 GPT-6.2 | 这张卡的简称没有指定它是前一份卡里的 Astra 或 Sol |
| [12 月 11 日 Astra 卡，图 19](https://deploymentsafety.openai.com/gpt-6-3-astra/gpt-6-3-astra.pdf#page=72) | 两位评分者分别数有问题的回答 | 两边都数回答，要看各自找的是哪种错 |

前面学过 [GPT-5 首发时的路由](./gpt5-routing)。一套产品里，选择模型的步骤也能影响最后交付的答案。现在遇到熟悉的产品名，还能照搬那一张路由图吗？

看 [11 月 17 日的训练概述](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf#page=6)和 [11 月 23 日的版本说明](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=4)。能找到对训练数据处理和用强化学习训练推理的概括。凭这些段落，画不出每次请求会走的分支，也填不出每层的参数量、专家数或数据配比。下文把比较范围留在图上写明的模型和题组内。

## 同一张图要沿着两条线读

下面把 11 月 23 日图 3 的两个版本挑出来横着写。每一行都先读出题范围，再问要数哪一样。断言是回答中可以单独核实的一件事，一句话可以含好几条。这里比较的是评判模型标出的事实错误。

| 选出的难题 | 每次数什么 | GPT-6 Sol，10 月 7 日 | GPT-6.2，11 月 23 日 |
| --- | --- | ---: | ---: |
| 事实密集 | 至少错一处的回答占比 | 5.4% | 6.3% |
| 事实密集 | 全部断言中错的占比 | 1.9% | 1.2% |
| 用户曾报错 | 至少错一处的回答占比 | 13.5% | 10.1% |
| 用户曾报错 | 全部断言中错的占比 | 3.5% | 1.5% |
| 高风险任务 | 至少错一处的回答占比 | 4.1% | 4.9% |
| 高风险任务 | 全部断言中错的占比 | 0.9% | 0.9% |

用户曾报错的那组，两项分别下降了 3.4 和 2.0 个百分点。事实密集组却一升一降。高风险任务组的最后两个 0.9% 只在图上的精度相同。若直接把三组平均，等于自己给三种题各分配了三分之一的权重。图里没有说这就是日常提问的比例。

[原卡第 4.3 节](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=16)说这些题刻意选得难，评判模型能查网页。作者把事实密集和高风险两组概括为大体相当，着重报告用户曾报错那组的改善。图里几个小数点的差距，单独拿出来还不足以判断换一批题后方向是否稳定。具体要补什么，可以对照[小幅领先值得相信吗](../course/14-evaluation-reliability/comparing-uncertain-scores)。

## 保持每份六条，能不能摆出那四个数

暂时把显示值当作精确目标，给甲乙各造 1000 份回答，每份六条断言。这是为手算选的整数。两组原评测的回答数和断言数都没有用到。

- 甲组要有 54 份出错。6000 条断言的 1.9% 是 114 条。每份出错回答先放两条错，放完 108 条，余下六条各加给一份。于是 48 份各错两条，6 份各错三条。
- 乙组要有 63 份出错。6000 条的 1.2% 是 72 条。每份出错回答先放一条，剩下九条各加给一份。于是 54 份各错一条，9 份各错两条。

在下面把 B 组从六条拨到五条。总共只剩 60 条错，怎样分也凑不出 63 份受影响的回答。再把 B 拨回六条，试着只改 A，让 A 分别比 B 短、比 B 长。这里的长短只数断言。

<FactualityUnits mode="widths" />

把同一份回答沿句号切成两行，并保留原回答编号。按断言汇总时，改变行界不会改变总数。按回答汇总时，先合并同一编号再查有没有错。用[拆行练习](/zh-cn/labs/practice-audit#split-one-record)试一次，找出直接把行数当成回答数会多算的那一票。

## 哪个量还藏在百分数背后

用 $N$ 表示纳入的回答份数，$H$ 表示有错的份数，$C$ 表示断言总数，$E$ 表示错误断言数。假定每份都含断言，且两项成绩取自同一套逐条判定。若有出错的回答，就可以写成

$$
\frac{E}{C}=\frac{H}{N}\times\frac{E/H}{C/N}.
$$

左边是断言错误占比。右边把它拆成三件能直接数的事。有多少比例的回答出错，一份出错的回答平均错几条，一份普通回答平均写几条。这里“普通”指从全部纳入的回答取平均，包括出错的和没出错的。

在刚才的分配里，最后一项固定为六。每份出错回答平均错的条数从 $114/54$ 降到 $72/63$，降幅足以抵消受影响份数的上升。要是 $H=0$，同一套标签下 $E$ 也为零，直接算两个比例即可，别再除以 $H$。

还可以反过来问。如果原图只给两个百分数，能知道出错回答平均错几条吗？两数相除只能得到 $(E/H)/(C/N)$。刚才把 $C/N$ 固定成六，是我们给出的额外条件。再去看[两份系统卡的带读](../papers/gpt62-system-cards)，会遇到连“同一套标签”这一条都不能照用的图。

## GPT-6.3 的两位评分者在找同一个错吗 {#astra63-judges}

回到开头的行程卡。小周报告车次写错了。换个版本重新回答，车次改对了，集合地点却换错了。负责查“车次还错吗”的人可以打勾放行，负责找“有没有严重事实错误”的人仍要拦下这张卡。

在 [GPT-6.3 Astra 系统卡第 70–71 页](https://deploymentsafety.openai.com/gpt-6-3-astra/gpt-6-3-astra.pdf#page=70)，作者从用户报告过问题的会话中整理出 1000 条去标识的样本，保留上次的 229 条，另外 771 条为新增。比较模型也在这批样本上重新运行。两位自动评分者都逐份看回答。一位检查用户指出的问题是否再现，另一位检查有没有至少一个重大事实错误。两套判定各自运行，不能预设一种标记必定包含在另一种里。

翻到[第 72 页图 19](https://deploymentsafety.openai.com/gpt-6-3-astra/gpt-6-3-astra.pdf#page=72)。先固定最高的常规推理档位。按原问题再现率，GPT-6.3 Astra 为 3.4%，GPT-6.2 Astra 为 3.5%，GPT-6.2 Sol 为 4.3%。换看重大事实错误，GPT-6.3 Astra 的比例反而略高于另两款。读者如果关心的是整份行程卡能不能放心用，就得继续看第二项。

还有一个计算时间上限为 24 小时的设置。此时 GPT-6.3 Astra 两项分别为 2.1% 和 2.5%。上限不能充当平均用时。这批样本取自报过问题的会话，也不能直接代表日常所有提问。

<details class="check-question"><summary>假设手上有 1000 张卡，两个评分者各圈了 21 张和 25 张。至少一人圈过的有多少张？</summary>

若前 21 张都在后面的 25 张里，只需找回 25 张。若两人圈的完全不同，要找回 46 张。重叠数每多一张，就少找回一张。要得到确切答案，得让两位评分者在同一张卡的编号旁打勾。

这里特意规定每张卡只判一次，两个计数也恰好是整数。系统卡给的是汇总比例，缺少逐次结果和两种判法的交叉表，不能据此断言实测中恰好圈了 21 和 25 份。

</details>

对照[两份终端评测表里的同一格数字](../papers/claude56-score-units#two-tables)，再试试[固定总分、改变每题成绩](../labs/repeat-trials#move-one)。如果要把两张图里的百分数相减，先写清每一个数用的题单和计分标准。

## 换一个条件再判断

<details class="check-question"><summary>A 每份三条，B 每份六条，还能摆出来吗？</summary>

能。A 要分 57 条错给 54 份，51 份各一条、3 份各两条。B 仍用上面的分配。把 A 改到二十条也行，380 条错可分为 52 份各七条、2 份各八条。因此光看那四个百分数，连哪边每份断言更多都定不下来。

</details>

<details class="check-question"><summary>告知读者是否需要换卡，为什么不直接用断言错误占比？</summary>

通知工作按卡片进行。一张卡错三条，仍只需要找一人。要估算通知人数，还要知道一人领几张卡、同一人有没有重复出现。要估算改字的工作量，则应继续查每个错处要花多少时间。

</details>

<details class="check-question"><summary>拿图 25 的 1000 个会话去算图 3 的出错份数，缺了什么？</summary>

先要核实题目清单、每题采样次数、评分失败和筛选规则，再看两图是不是同一次测量。两份卡的对象和判法已有差别。这里用 1000 造例子，不能据此报告实际错了 54 份或 63 份。

</details>

到 [Lab197](../labs/factuality-units) 把四张卡逐格改一遍，也可以直接[下载离线练习包](/labs/factuality-units/factuality-units.zip)枚举不同分配。

---
id: paper-gpt62-system-cards
title: 带读 GPT-6.2 系统卡，两个评分者圈出了哪些回答
description: 对照图 3 与图 25 的图例、分母和评判条件。用八份回答检验名单能否相减，再拿表 12 的一个末位差练习复核舍入。
kind: paper
part: 推理模型与系统评测
order: 397
originalTitle: GPT-6.2 in ChatGPT System Card
originalUrl: https://deploymentsafety.openai.com/gpt-6-2-chatgpt
sourceChecked: 2026-12-11
code: labs/197-factuality-units/count.py
prerequisites:
  - id: course-checking-model-judges
    title: 让另一个模型判卷，怎样检查它
    link: /zh-cn/course/14-evaluation-reliability/checking-model-judges
related:
  - course-checking-answer-evidence
  - model-gpt6-factuality
  - course-comparing-uncertain-scores
  - lab-factuality-units
sources:
  - title: GPT-6.2 in ChatGPT System Card
    url: https://deploymentsafety.openai.com/gpt-6-2-chatgpt
    version: 2026-11-23，版本说明、4.3、图 3、4.4.1 与表 12
  - title: GPT-6.2 System Card
    url: https://deploymentsafety.openai.com/gpt-6-2-astra-sol
    version: 2026-11-17，第 3.3 节与图 25
  - title: GPT-6 Sol and GPT-6 Luna，October 2026 update
    url: https://deploymentsafety.openai.com/gpt-6-october
    version: 2026-10-07，6.1 与图 3 中的两组旧值
---

<script setup>
import FactualityUnits from '../../.vitepress/theme/components/FactualityUnits.vue'
</script>

# 带读 GPT-6.2 系统卡，两个评分者圈出了哪些回答

有人指出行程卡把“南门”写成了“北门”。重新生成一张，地点写对了，车次却弄错了。你愿意在“原问题已解决”和“整张卡无误”两栏都打勾吗？

先在纸上留两栏。一栏记每份回答被查出了什么，另一栏记检查的人拿到了什么材料。对照 [OpenAI 的 GPT-6.2 in ChatGPT System Card](https://deploymentsafety.openai.com/gpt-6-2-chatgpt) 和六天前的 [GPT-6.2 System Card](https://deploymentsafety.openai.com/gpt-6-2-astra-sol)，你会发现两张图都写到了用户曾经报错的会话，读法却差得很远。

## 紫色柱子换了位置怎么办 {#read-the-legend}

先翻 [11 月 23 日的图 3](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=17)。PDF 阅读器显示第 17 页，纸面页脚是 16。先盖住数字，试着给每根柱写一个完整名称。

1. 读最下面的大组名。选中间一组，题目来自先前被用户指出有事实错误的会话。
2. 再抬高一行。左边一簇数回答，右边一簇数断言。一个回答错了三条，左边算一份，右边算三条。分母也分别是回答总份数、断言总条数。
3. 最后回到图例。找 10 月 7 日的 GPT-6 Sol，读出 13.5% 和 3.5%。再找 11 月 23 日的 GPT-6.2，读出 10.1% 和 1.5%。两次都按同一顺序，先回答、后断言。

现在打开 [10 月 7 日卡的图 3](https://deploymentsafety.openai.com/gpt-6-october/gpt-6-october.pdf#page=16)。试着从最右边倒数第二根紫柱认出 10 月 7 日的 Luna。这里每簇六根，它排第五。再回到 11 月 23 日的图，每簇八根，它排第六。倒数第二根有斜纹，已经换到 **10 月 29 日** 的 Luna 了。

对一遍高风险组的回答列。10 月 7 日的 Luna 是 4.5%，后来图中同一日期仍为 4.5%，错跟斜纹就会读成 7.8%。同样按日期和名称配对，两个 10 月 7 日版本各有三组题、每组两项，十二个显示值都能对上。**显示到一位小数相同**，不足以说明两次用的是同一份逐题输出。要确认复用，需要看到原始记录或作者说明。

还要翻回[前一页的方法段](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=16)。它说评判模型可以查网页。这个信息填在“谁判卷”那一栏，不能接着写成“答题时一定联网”。更多例子见[让另一个模型判卷，怎样检查它](../course/14-evaluation-reliability/checking-model-judges)。

拿一张有两处错误的答卷和一张全对的答卷试试。把前一张拆成两行，各留一处错误。按答卷数是两张里一张出错，按行数成了三行里两行出错。到[拆分记录的对照](/zh-cn/labs/practice-audit#split-one-record)里，看看要保留哪一列才能还原原来的分母。

## 在另一份卡上，先用手遮住图

翻到 [11 月 17 日第 3.3 节](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf#page=72)。先想象你只拿到一份新回答，再想象有人把先前的具体投诉也交给你。第二次你知道要找“南门写成北门”这件事了。

| 谁看这份新回答 | 圈起来的条件 | 行程卡上的例子 |
| --- | --- | --- |
| 通用事实评分者 | 查出至少一项被它判为重大的错误 | 地点已改对，车次错了且被判为重大 |
| 针对原问题的评分者 | 先取得原来指出的具体问题，再查有没有重犯 | 车次正确与否都不改变它要核的地点 |

上面一行可能圈了，下面一行没有圈。反过来也可能发生。原文专门提醒，后一个评分者可能认出同一个问题，前一个评分者却没标重大错误。因此“重犯”那份名单未必包含在“查出重大错误”的名单里。

给八份虚构回答编号 A 到 H。甲圈了三份，乙圈了两份。先猜一个数，只有甲圈了几份？再换几次重合数，看你的答案要满足什么条件。

<FactualityUnits mode="judges" />

如果把甲的名单记为 $A$，乙的记为 $B$，只有甲圈的份数为 $|A|-|A\cap B|$。单看两根柱的高度，只能知道两份名单各多长。即使两人都评完同一批八份回答，交集也可能有零份、一份、两份。直接算 $3-2$ 已经假定乙的两份全被甲选中。

## 哪些点可以放在同一条横轴上

现在打开[图 25](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf#page=73)。用手指在一条线上从左往右移动，经过的是不同受测推理设置。横轴给模拟的平均响应时间。先在相近的横坐标比较高度，再单独读作者对各条曲线最右端的描述。不要拿最右端的秒数估自己要等多久。

作者报告，在可比的模拟时间下，两种 6.2 的错误率较低。到图上最长响应时间处，通用判法下三种模型的结果已相近，而在具体问题是否重现上，两种 6.2 仍比 GPT-6 Astra 少重犯。若只抄“相近”两个字，读者会漏掉另一个问题。

这次可以确认重测。图前一段交代了旧集合沿用 229 例，又补进 771 例较新的会话，比较模型在这版集合上重新跑过。合起来的 1000 例属于这张图。它没有告诉我们另一份卡图 3 的三组分别有多少条，也不能当作线上流量的抽样比例。

## 重算出来为什么差了 0.1 分

回到 [11 月 23 日图 3 下方的表 12](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=17)。到了第 4.4.1 节，作者改用另一项任务的评分表。这里只查篇幅调整的算术。以 2000 个字符为中心，每多 500 个字符扣 1.47 分，少写则按相同比例加分。设原始分是 $s$，字符数是 $L$。

$$
s_{\mathrm{adj}}=s-1.47\,\frac{L-2000}{500}.
$$

先用表中 67.3 和 5035，得到 58.3771，保留一位是 58.4，能对上。再用 62.2 和 4360，得到 55.2616，保留一位是 55.3。表里写的是 55.2。差了 0.1 分，能断言原表算错了吗？

<details class="check-question"><summary>保持字符数不动，找一个两格都能对上的原始分</summary>

试 62.18。显示一位仍是 62.2，减去 6.9384 后是 55.2416，显示一位正好是 55.2。这只是一个可能值。复核记录应该写“用显示值重算差 0.1 分，未舍入的输入可能解释它”，还不能替作者补录原始分。

</details>

<details class="check-question"><summary>如果只知道两份名单各有 7 份和 6 份，同样一共 8 份，能完全错开吗？</summary>

不能。加起来 13 次圈选，最多只占 8 份不同的回答，交集至少 5 份，最多 6 份。一般地，交集下界是零和两份名单长度之和减总数中的较大者，上界是较短名单的长度。前提是对象确实来自同一批。

</details>

<details class="check-question"><summary>图 3 用户曾报错那一组，能读出这次又把南门写成北门的比例吗？</summary>

不能。“曾报错”描述会话怎样入选。图 3 数的是新回答里的事实错误。需要知道旧问题是否重现，就要另存旧问题的具体描述，再与新回答逐题配对。图 25 的右图给出了这类判法的例子，评测对象和样本范围仍须按那张图填写。

</details>

到[家族专题](../models/gpt6-factuality)检查同一张图里两项成绩的方向，或在 [Lab197](../labs/factuality-units) 用 `--judges` 枚举两份名单。[离线练习包](/labs/factuality-units/factuality-units.zip)里只有本书的例子和代码。

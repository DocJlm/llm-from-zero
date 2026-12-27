---
id: model-gpt5-routing
title: GPT-5 首发系统，谁来决定这道题走哪条路
description: 从首发系统卡的模型名称和路由器入手，区分一次对话的整体成绩、被选分支的成绩、推理预算和可见回答的篇幅。
kind: model
part: 推理模型与系统评测
order: 369
family: OpenAI GPT
versions:
  - GPT-5 首发系统，2025 年 8 月
  - GPT-5 System Card，arXiv v1 与 v2 的表 1
sourceChecked: 2026-12-27
prerequisites:
  - id: model-openai-reasoning
    title: o1 与 o3 的作答预算和工具条件
    link: ./openai-reasoning
related:
  - lab-answer-routing
  - course-training-controlled-experiments
  - course-test-time-compute
  - model-gpt4-to-omni
sources:
  - title: Introducing GPT-5
    url: https://openai.com/index/introducing-gpt-5/
    version: 2025-08-07，统一系统、选择信号、使用限额后的处理
  - title: GPT-5 System Card
    url: https://openai.com/index/gpt-5-system-card/
    version: 2025-08-07 网页，系统角色、API 与产品范围、模型对应表
  - title: OpenAI GPT-5 System Card
    url: https://arxiv.org/abs/2601.03267v1
    version: v1，封面与 PDF 物理第 5 页，正文页码 4，表 1
  - title: OpenAI GPT-5 System Card 修订版
    url: https://arxiv.org/abs/2601.03267v2
    version: v2，2026-05-01，PDF 第 5 页，正文第 4 页，表 1 与选择说明
  - title: Introducing GPT-5 for developers
    url: https://openai.com/index/introducing-gpt-5-for-developers/
    version: 2025-08-07，推理预算、CharXiv 的工具条件与可见回答篇幅
---

<script setup>
import RouteSwap from '../../.vitepress/theme/components/RouteSwap.vue'
</script>

# GPT-5 首发系统，谁来决定这道题走哪条路

同学向学习助手发来两条请求。第一条是“把这三个标题按日期排序”，第二条是“给这两份互相矛盾的记录找出能被原文支持的一句”。前者也许很快就能完成；后者可能需要翻材料、核对时间和重新判断。假设系统能把请求送给不同的回答者，最后的成绩就取决于两件事：各个回答者会做哪些题，以及系统把哪道题交给了谁。

## 系统卡表 1 为什么列了六个名字？ {#model-roles}

2025 年 8 月的 GPT-5 发布材料描述了一个统一系统。较快的模型承担许多日常请求，深度推理模型负责更难的问题。实时路由器根据对话类型、复杂度、工具需求和用户明确表达的意图选择模型。作者还列出用于改进路由器的信号，包括用户主动换模型、对回答的偏好和测得的正确性。限额达到后，剩余请求由较小版本处理。页面没有给出生产路由器的权重，也没有逐请求的分配日志。[首发说明](https://openai.com/index/introducing-gpt-5/)

翻到系统卡表 1，先读两列的含义。作者把 GPT-4o 与 `gpt-5-main` 对应，把 o3 与 `gpt-5-thinking` 对应，把 o4-mini 与 `gpt-5-thinking-mini` 对应。另有 main-mini、thinking-nano 和 thinking-pro 的条目。这张表用来说明产品或能力定位的承接关系。要判断两代模型是否共享层、沿用哪个训练检查点，还需要另有权重或训练材料。

同一页说明，当时的 API 可直接访问推理模型及其较小版本；ChatGPT 的 thinking-pro 使用并行测试时计算。把一次自动选择后的 ChatGPT 回答，与直接指定一个 API 模型得到的回答作比较时，应记录两边入口和可控条件。[首发系统卡网页](https://openai.com/index/gpt-5-system-card/) · [PDF 表 1，物理第 5 页](https://arxiv.org/pdf/2601.03267v1#page=5)

如果 PDF 的页码和阅读器上的数字对不上，可以用“表 1”定位。[修订版](https://arxiv.org/pdf/2601.03267v2#page=5)共 63 页，初版共 61 页。这里两份文件都要打开第 5 张，页脚印的是 4。逐行对照表 1，六组新旧名称的配对都没变。

## 要求写长一点，和给更多推理预算

开发者发布文分别介绍了推理预算和 `verbosity`。后者影响默认回答的详细程度；明确的输出要求也会影响结果。例如，可以要求只交三个标题，也可以让助手解释排序依据。读到一篇长解释，只能直接量出可见答案更长；单凭字数还不知道用了哪条路线、内部花了多少计算。

发布文比较了不同任务受推理预算影响的情况。简单的长上下文检索在低档以上获益较小，CharXiv 图表推理的变化更明显。文中还特别标明，CharXiv 这次评测允许使用 Python。复现实验要记录输入、工具条件、档位和判分方法。把“回答更详细”当作“计算更多”的直接观测，会漏掉其中几项。[开发者发布文的预算与篇幅段落](https://openai.com/index/introducing-gpt-5-for-developers/)

## 为什么分支各自的平均分不能直接拼起来？ {#conditional-route}

设 $R_i$ 是给第 $i$ 个请求所选的路线，取短路或长路；$s_{i,R_i}$ 是这次选择得到的得分。系统的题均成绩是

$$
\bar s=\frac1n\sum_{i=1}^{n}s_{i,R_i}.
$$

如果有四道题，只有一道走长路，那么长路上测到的分数只占系统平均的四分之一。另外三题要用它们实际走的短路成绩。若长路专接难题，即使它改善了这些题的结果，长路这组题的平均分也可能比短路低。比较两组日志只能回答“各自接到的请求表现怎样”；要量出切换路线带来的差异，可以对同一批请求保存两路输出，再在离线表上替换选择规则。

[双检查点路由实验](../labs/answer-routing#matched-budget)用了第七编两个实际训练过的小模型。先按输入长度配对，再决定每对中的哪一个请求看长上下文。两种分配让长路接到同样多的请求，连输入位置数之和也一样，仍能分别算出逐目标损失和命中数。这个小实验检验的是分配规则，模型和数据都来自本书。[原先的上下文对照](../course/07-first-training/designing-controlled-experiments)

后来的系统卡换了产品版本，先重新找一遍它给版本下的定义。读[从 GPT-6 到 GPT-6.2](./gpt6-factuality)时，试着区分两件事。同一批问题交给哪种模型，会影响系统成绩。把同一批答案按整份或按其中的断言计数，也会改变你看到的次序。可以在[两份系统卡的图例中找证据](../papers/gpt62-system-cards)，再[逐格重算四张卡](../labs/factuality-units)。

试写一句可以复核的比较。把“系统更好”改成“在相同题单和相同长回答名额下，分流比固定顺序多答对几题”。再用[报告模板](/zh-cn/labs/research-reporting#_5-写出自己的完整报告)补上超时怎么算、哪些题换过分支，以及还没有比较的条件。

## 只交换两题，分支成绩会变吗？ {#swap-two}

现在有 A 到 J 十道题，只够把三题交给长路。为了看清分配的影响，先假定短路和长路都能答对 A 到 G，都答错 H 到 J。先把 A、B、C 交给长路，观察两边各答对几题。再把 C 和 J 交换。

<RouteSwap />

**一、两次总分都是 7/10，长路都接了 30% 的题。凭这两个数能知道两路各自有多准吗？** 先读两行“已见结果”。然后收起“两路做同一道题时一定同对同错”的假设，只保留每道题实际走过的那一路。没交给它的题就当作空白。

<details class="check-question"><summary>交换 C 和 J 后，还缺哪十个结果？</summary>

第一次，长路答对 3/3，短路答对 4/7。交换后，长路拿到 A、B、J，答对 2/3。短路拿到 C 到 I，答对 5/7。两个总分都能按各自答对的题数相加得到。总分和分配比例相同，却对应两份不同的分支成绩单。

第二次的短路还没答过 A、B、J。即使把这三题都交给它，最多只能在 5 题的基础上再答对 3 题，全卷成绩就在 5/10 到 8/10 之间。长路还没答过另 7 题，可能答对 2 到 9 题。这里的范围只由已知题数决定，没有给各种结果分配概率。

要补齐成绩，给每道题保留两个格子，分别放短路答案和长路答案，按相同的规则评分。若只看实际选择的那一格，每道题都还缺一个结果。试用[两份真实预测补回另外 196 格](../labs/answer-routing#covered-outcomes)。

</details>

想枚举所有换法，可以从[三项练习的复算包](/labs/study-controls/study-controls.zip)解压后的 `study-controls` 目录运行以下命令。用三个不同的大写字母指定长路接哪些题。

~~~bash
python -B -S -X utf8 labs/191-answer-routing/missing_scores.py --long ABJ
~~~

`histogram` 依次给出长路恰好答对 0、1、2、3 题的选法数。为什么答对两题有 63 种选法？从七道会做的题中挑两道，有 $7\times6/2=21$ 种。再从三道不会做的题中挑一道，一共 $21\times3=63$ 种。这张表使用开头的固定对错假设。`all_short` 和 `all_long` 两行则把未观察的格子视为未知，分别给出全卷答对题数的范围。

**二、系统卡表 1 的哪一部分能告诉你并行了多少份？** 把表内的名称、同页的解释和自己的猜测分开。

<details class="check-question"><summary>把每一项判断对回原文</summary>

[系统卡第 4 页](https://arxiv.org/pdf/2601.03267v1#page=5)表内有 `gpt-5-thinking-pro` 这个名称，对应的旧名称是 OpenAI o3 Pro。并行测试时计算的说明在表前一段，描述的是 ChatGPT 当时提供的一种设置。这一段和表 1 没有给出每题的并行份数、怎样选出提交答案的评分器或所需 GPU 数。对这三项都应该记“此处未给出”。即使知道候选份数，也还缺每份候选的长度、批处理和设备分配方式。

</details>

**三、把“请详细写出五段解释”改成“只交最终数字”，怎样区分少写了、少等了和答对了？**

<details class="check-question"><summary>给同一道题留两行记录</summary>

两行用相同题号，分别保存提示、模型版本、推理档位、工具条件和原答。第一列量篇幅，用同一种计数方法数可见字符或输出 token。第二列量等待，在同一计时端记下发出请求、收到首个可见字符和接收完毕的时间，这样能区分“开始得早”和“结束得早”。第三列按事先固定的数值答案和容差判对错。另列是否满足篇幅要求，避免把“多写了一句”直接算作数值错误。

做一批题时轮换两种提示的先后顺序，保留失败、超时与重试。一次少等几秒可能受排队影响。仅凭可见字符减少，也推不出内部用了多少计算。

</details>

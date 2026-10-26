---
{
  "id":"model-seed-formal-math", "title":"Seed形式数学路线：让每一条证明回到原来的问题",
  "description":"从平方和与三张事实卡出发，理解逐步搜索、整段修复、引理分解和工具训练，分清形式证明、题意与计算预算。",
  "kind":"model", "part":"Seed与推理训练", "order":172, "sourceChecked":"2026-10-26", "family":"Seed",
  "versions":["BFS-Prover", "Delta-Prover", "BFS-Prover-V2", "Seed-Prover", "Seed-Prover 1.5"],
  "code":"labs/63-answer-verifiers/proof-search-v1",
  "prerequisites":[{"id":"course-answer-verifiers","title":"答案检查器究竟检查了什么","link":"/zh-cn/course/11-reinforcement/answer-verifiers"}],
  "related":["paper-seed-prover","paper-seed-prover-15","course-test-time-compute","model-seed-thinking"],
  "sources":[
    {"title":"Seed-Prover","url":"https://arxiv.org/abs/2507.23726v2","version":"v2；Lean路线、几何路线与竞赛时间窗口分开"},
    {"title":"Seed-Prover 1.5","url":"https://arxiv.org/abs/2512.17260v1","version":"v1；agent与完整workflow分开"},
    {"title":"BFS-Prover","url":"https://arxiv.org/abs/2502.03438v3","version":"v3；best-first搜索与SFT/DPO"},
    {"title":"Delta-Prover","url":"https://arxiv.org/abs/2507.15225v1","version":"v1；修复、DSL与反思分解"},
    {"title":"BFS-Prover-V2","url":"https://arxiv.org/abs/2509.06493v2","version":"v2；训练筛选与规划搜索"}
  ]
}
---

# Seed形式数学路线：让每一条证明回到原来的问题

## 1. 答对19，和解释为什么只能是19

已知两个数的和是5，乘积是3，求它们的平方和。直接写19，足够让一个终答检查器给分。但我们还想知道，这个19是否来自已知条件。

把和的平方展开就能看见依据：

$$
a^2+b^2=(a+b)^2-2ab=5^2-2\times3=19.
$$

这段证明没有先求出a、b。它用了恒等式，再把两个已知条件代入。若有人把中间的减号写成加号，却仍在最后写19，终答可以对，推导依然错。

[答案检查器](/zh-cn/course/11-reinforcement/answer-verifiers)区分了这两件事。形式证明再往前走一步：把允许的对象、假设、目标和推导规则写得足够精确，让程序逐项核对。Lean这样的证明助手有自己的类型系统、库和检查内核；模型负责找证明，不负责宣布自己找到了证明。

## 2. 先看懂“当前还剩什么要证”

把问题缩成三张卡：已知A，规则允许从A推出B、从B推出C，目标是C。开始时只有A。应用第一条规则后，多了B；再应用第二条，才得到C。

形式证明中的状态也包含当前假设和待证目标。一个tactic是交给证明助手的操作，例如引入变量、应用已有定理或调用算术策略。操作成功后可能得到新状态，也可能一次结束证明；失败时则返回诊断。

“一个tactic”不等于“一步人类心算”。算术策略可能在内部进行大量推理。数tactic、数文字token、数工具请求与数CPU工作，得到的是不同单位。比较系统时要先写出单位，不能把较短的证明文本自动解释为较低成本。

## 3. 五条路线分别把力气花在哪里

这些名字描述相互关联的研究方向，不是一份可任意替换的统一模型列表。

| 路线 | 主要提案单位 | 失败后怎样继续 |
| --- | --- | --- |
| BFS-Prover | 当前状态的一条tactic | 保留候选状态，优先展开评分较好的路径 |
| Delta-Prover | 较完整证明与子目标草稿 | 利用错误反馈修复，必要时拆解与反思 |
| BFS-Prover-V2 | 专门tactic模型加规划器 | 多个prover竞争同一子目标，再逐项推进或重规划 |
| Seed-Prover | 含引理的整段证明 | 精修、独立搜索引理、扩展猜想与引理池 |
| Seed-Prover1.5 | 带工具调用的证明过程 | 在训练与推理中调用Lean、检索和Python，困难处再分解 |

BFS这里是best-first，意为优先挑选当前评价较好的候选；它不是breadth-first的逐层广度搜索。Delta所谓training-free是没有另做其形式任务训练，仍使用已经训练的通用模型，也仍会花推理资源。

## 4. 队列的分数不是证明的正确性

V1论文用各步log概率之和，再按路径长度归一化。设步骤数为L、指数为α，评分可写成：

$$
S=\frac{\sum_{t=1}^{L}\log p(a_t\mid s_t)}{L^\alpha}.
$$

短路径只有一个−1，长路径有两个−0.6。不归一化时，−1比−1.2高，先看短路径；α=0.5时，长路径约为−0.849，顺序倒过来。这个分数改变“先试哪条路”，不能改变哪条证明合法。

BFS-V2公开实现还先对每条tactic按token数平均log概率，再做路径深度归一化。这是两层不同操作，不能把它直接叫整条文字的联合概率。根节点L=0则由程序单独入队。训练筛选图中的负log概率也要与perplexity区分：通常PPL是平均负log概率的指数。

## 5. 引理为什么能帮助搜索

回到平方和例子。我们可以先证明“和的平方等于平方和加两倍乘积”，把这个引理交给后面的证明。复杂问题中，一个已解决的小目标能让后续搜索不必反复走同样的路。

但缓存不能只写“引理已证”。至少要保存它在哪组假设和库版本下成立、具体证明是什么、依赖哪些已证内容。否则，把关于a的证明拿去支持另一个b，文字看似相同，目标却已经换了。

公开BFS-V2源码在中间阶段会用占位方式检查计划结构，但最后重新回放真实的完整轨迹，统计最终验证通过的结果。看到中途有`sorry`不能直接判断最终无效；只看到最终状态写“PROVED”，也不能省略完整回放的结果。

## 6. 工具能查什么，不能替人决定什么

Lean核形式推导；检索帮助找到库中已有事实；Python可以帮助算例、探索与找反例。Python试过一万个整数都成立，仍不能凭这件事证明对所有整数成立。若算到一个真正反例，它可以推翻一个全称猜想，但反例本身也要按题目条件核对。

形式检查还存在题意边界。把“所有正整数”误写成“所有大于100的整数”，后一个命题的证明不会自动解决原题。完整交付要同时关心自然语言到形式陈述的对应、目标类型、允许公理、证明与环境身份。

Seed-Prover1.5公开Putnam包把允许公理和发布目标类型分开检查。类型与发布陈述相符，是重要证据；发布陈述是否忠实表达原题，仍需要数学审阅。详细例子见[1.5带读](/zh-cn/papers/seed-prover-15)。

## 7. 成绩要连同配置与时间窗口阅读

Seed-Prover的IMO2025正式窗口为四题完整解决，总分30；P1后来在赛后完成。P2使用Seed-Geometry几何路线，并有人工整理输入。不能把赛后进展、正式计分和自然语言端到端能力写成同一句话。

1.5在Putnam的agent-only为359/660，完整workflow为580/660；后者包含更广的搜索与分解。BFS-V2带Planner的95.1%与无Planner那行的ProofNet41.4%也不是同一配置。比较“模型好不好”，至少要连同行粒度、输入形式、题库版本、工具与预算一起读。

完整报告和发布文之间有措辞、表格或版本差异时，应保留差异；未知信息不能靠最有利的解释补齐。[Seed-Prover带读](/zh-cn/papers/seed-prover)具体演示怎样核分母与共同题目。

## 8. 用有限实验亲自拆开这几件事

[Lab63证明伴随包](https://github.com/DocJlm/llm-from-zero/tree/main/labs/63-answer-verifiers/proof-search-v1)只用8个原子命题和原创规则。逐步检查器核证据，另一套程序枚举全部256种真假赋值核结论。它能说明验证与搜索的关系，不是Lean替代品或模型榜单。

种子17的1024个不同构世界按640/128/256分组。默认四种手写策略在512个测试目标上都找到证据，但候选数分别为：前向512、best-first512、修复2049、引理631。把候选上限降到1，修复变为512个unknown，引理法有95个unknown；这说明预算会卡在不同过程，并不说明真实模型一定有相同排名。

改变目标后再重算摘要、伪造缓存依赖、让子目标偷偷重置预算，都是可运行的坏例。先看懂这些小例子，再读[推理时计算](/zh-cn/course/11-reinforcement/test-time-compute)中的采样与成本，会更容易辨认论文图中的单位。

可先操作[证明依赖检查](/zh-cn/papers/seed-prover-15#proof-dependencies)，再查看[跨子目标的预算账本](/zh-cn/papers/seed-prover#proof-budget)。一项核证据，另一项核已经发生的成本。

## 9. 从CPU到多GPU，哪些部分可以保持不变

可学习提案器可以换成小Transformer，也可以加入多GPU并行搜索；独立证据检查、数据分组和根预算仍应保持。训练时只对输出token计算损失，测试时不能把正确标签交给提案器。异步取消后，已经花掉的调用也不能从账里消失。

伴随包给出小模型SFT、可选DPO、Lean适配与2/4/8GPU的完整设计。资源数据要由实际运行得到，不能把最大单题墙钟时间换算成总GPU天。当前有限实验的正确率也不能替代未来神经模型的测试成绩。

## 10. 六个自检问题

<details class="check-question"><summary>1. 最后答19，为什么仍可能没有证明平方和为19？</summary>
终答检查只核最后的值。形式证明还要核每步是否由允许的恒等式与当前假设推出；错误中间式不能靠正确终答补救。
</details>

<details class="check-question"><summary>2. 搜索分数更高，意味着证明更可靠吗？</summary>
不意味着。分数只决定尝试顺序；合法性由独立规则检查。归一化甚至会改变深浅路径的顺序，却不会增加任何数学依据。
</details>

<details class="check-question"><summary>3. 证明里出现sorry，应该立刻作什么判断？</summary>
先确认这是陈述占位、计划草图还是最终交付。草图的洞必须最终补成真实证明；最终交付还需检查完整依赖与允许公理。不能只靠全仓库字符串搜索判定全部结果。
</details>

<details class="check-question"><summary>4. 缓存命中为什么也需要版本和目标身份？</summary>
同名引理在不同库、上下文或计划下可能指不同内容。缓存需要真实证据和完整身份，最终在原环境重放，不能只凭名字复用。
</details>

<details class="check-question"><summary>5. 用了相同候选数，是否就用了相同计算量？</summary>
没有。候选长度、规划、工具返回、核验工作、重试和设备调度都可能不同。候选数是成本维度之一，不能替代全部成本。
</details>

<details class="check-question"><summary>6. 找不到证明，为什么返回unknown？</summary>
预算或搜索方法可能不足。只有交出并核对反模型，才能在本实验中说条件不蕴含目标；仅仅失败没有这份证据。
</details>

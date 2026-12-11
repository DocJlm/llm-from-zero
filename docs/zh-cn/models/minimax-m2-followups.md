---
{
  "id": "model-minimax-m2-followups",
  "title": "M2.1到M2.7：分数提高时，到底改了什么",
  "description": "从模板、评测条件到工作流程，拆开模型版本变化与分数来源。",
  "kind": "model",
  "part": "开放权重模型的现代演进",
  "order": 131,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
    {
      "id": "model-minimax-m2",
      "title": "MiniMax‑M2：把一次回答接成完整任务",
      "link": "/zh-cn/models/minimax-m2"
    }
  ],
  "related": [
    "lab-workflow-selection",
    "paper-minimax-m2-forge"
  ],
  "sources": [
    {
      "title": "M2.1独立发布文",
      "url": "https://www.minimax.io/news/minimax-m21",
      "version": "2025-12-23正文；固定HF cd97f591与Git5acd9f34差异另核，发布图/模型卡分数差异保留"
    },
    {
      "title": "M2.5独立发布文",
      "url": "https://www.minimax.io/news/minimax-m25",
      "version": "2026-02-12正文与评测附录；固定HF f710177d、Git0fe00c84；深浅图冲突未擅自消解"
    },
    {
      "title": "M2.7独立发布文",
      "url": "https://www.minimax.io/news/minimax-m27-en",
      "version": "2026-03-18正文；固定HF d494266a、Git1e267c3e；技能/框架/权重与评测统计分开"
    },
    {
      "title": "M2系列原报告v2",
      "url": "https://arxiv.org/abs/2605.26494v2",
      "version": "另见Forge带读；系列报告不替代各版本独立发布物审阅"
    }
  ],
  "family": "MiniMax",
  "versions": [
    "MiniMax-M2.1",
    "MiniMax-M2.5",
    "MiniMax-M2.7"
  ],
  "navTitle": "MiniMax M2后续版本"
}
---

# M2.1到M2.7：分数提高时，到底改了什么

先读[MiniMax‑M2专题](/zh-cn/models/minimax-m2)与[Forge带读](/zh-cn/papers/minimax-m2-forge)，再用[Lab139](/zh-cn/labs/workflow-selection)检查工作流程与选择规则。这里比较固定的历史发布物，不把后来模型卡当成首发时的同一次评测。

## 1. 同一个修复任务，可能有四种变化

让助手修复一个跨 Python 和 JavaScript 的项目。第一次失败后，你可以换模型，也可以补一份项目说明、修复测试容器，或把超时从十分钟改为两小时。四种做法都可能让下一次成功，原因却不同。

这里把一套会工作的助手拆成四部分：模型权重负责产生下一步文本；消息模板把历史转成模型输入；代理框架决定调用工具、删掉什么历史、什么时候重试；评测环境决定题目、依赖、时间和成功标准。代理框架也常叫 scaffold 或 harness，可以先理解成助手工作的程序和规则。

M2.1、M2.5、M2.7 的连续发布很适合练习这种拆解。日期为 2025-12-23、2026-02-12、2026-03-18 的发布页分别强调多语言复杂任务、效率与生产任务、参与研发的代理循环。这是三份发布物的侧重点，不代表其间只有这些能力发生变化，也不把网页日期当作每份权重首次开放时间。[M2.1](https://www.minimax.io/news/minimax-m21)、[M2.5](https://www.minimax.io/news/minimax-m25)、[M2.7](https://www.minimax.io/news/minimax-m27-en)。

## 2. M2.1：把“能写代码”拆成几种工作

修复已有项目、创建 Android 应用、遵守多项输出要求，遇到的困难不同。M2.1 把多语言编程和移动应用放到更显眼的位置，也强调复合指令约束。读者应该追问：是代码能编译、测试能过、交互符合要求，还是评审偏好更高？这些结果不能只用一个“编程能力”包住。

固定模型卡分别列出 SWE-bench、Multi-SWE-bench、Multilingual、VIBE 和代码审阅等结果。M2.1 的 LCB 为81，旧 M2 为83；IFBench 为70和72；Telecom 为87和87。保留下降和持平项，才能知道提高的边界。模型卡的 OctoCodingbench 26.1 也不应直接替换另一篇后训练博客中的 OctoBench ISR18.2/CSR83.9：名称、计分粒度和版本需要分别核实。[固定模型卡](https://huggingface.co/MiniMaxAI/MiniMax-M2.1/blob/cd97f59135f37b2a6bf09356e485d5e4aeb7dc9c/README.md)。

还有一个容易误解的演示：发布文描述助手收到的是文本形式的网页内容，再发出文字化鼠标键盘命令。即使最终能操作网页，也不能据此证明语言模型原生看见了截图。观察通道和动作通道需要分别说明；视频演示本身也不能代替逐题评测。

## 3. M2.5：效率数字要先写出分母 {#time-denominators}

发布说明给出的平均用时从31.3分钟变为22.8分钟。假定工作量可比，单位时间完成任务的速率增长是：

$$
\frac{31.3}{22.8}-1\approx37.28\%.
$$

而用时减少的比例是：

$$
\frac{31.3-22.8}{31.3}\approx27.16\%.
$$

<DenominatorLab />

两个式子分母不同。“快37%”不能改写成“耗时少37%”。同文的任务词元量从3.72M到3.52M，算术降幅约5.38%；该总量没有在这句话中拆成输入、输出和缓存，不能拿3.52M除以100输出词元/秒，就宣称得到了端到端时间。模型思考、工具等待、测试执行和重试都可能占时间。

历史价格也需要同样处理。按该发布物的 Lightning 输出价格2.4美元/百万词元与100词元/秒，只算持续输出一小时是0.864美元；标准版按一半单价、50词元/秒则为0.216美元。输入、缓存、工具和空闲时间尚未计入。这是对发布物的算术拆解，不是今天的报价，也不是整套系统的成本承诺。可复算脚本是 [check-arithmetic.py](/labs/139-workflow-selection/probability.py.txt)。

## 4. 图片、正文和评测文件也会不同步

同一模型卡换成深色模式，不应改变测试成绩，但固定 M2.5 快照里确实存在以下差异。不要猜哪张图更新较晚；没有修改说明时，保留冲突即可。

| 固定来源位置 | BrowseComp w/ctx | BFCL multi-turn | M2.5 Telecom |
| --- | ---: | ---: | ---: |
| 发布页检索图 | 76.3 | 76.8 | 97.8 |
| HF 浅色 `bench_5.png` | 75.1 | 76.8 | 97.8 |
| HF 深色 `bench_6.png` | 72 | 78.1 | 97.2 |
| HF 总览 `bench_11/12.png` | 76.3 | 76.8 | 未展示 |

对应 [浅色图](https://huggingface.co/MiniMaxAI/MiniMax-M2.5/resolve/f710177d938eff80b684d42c5aa84b382612f21f/figures/bench_5.png)、[深色图](https://huggingface.co/MiniMaxAI/MiniMax-M2.5/resolve/f710177d938eff80b684d42c5aa84b382612f21f/figures/bench_6.png)与[总览图](https://huggingface.co/MiniMaxAI/MiniMax-M2.5/resolve/f710177d938eff80b684d42c5aa84b382612f21f/figures/bench_12.png)。此外，HF 的 SWE-bench 评测文件写75.80，正文写80.2；前者标明官方榜单来源与推理设置，后者是内部 Claude Code 条件下四次运行，不能取平均后当统一成绩。

M2.1 发布图与固定模型卡也有 AIME81/83、GPQA81/83、LCB78/81 等差别。M2.5 图里作为对照的 M2.1 Multi-SWE47.2、Multilingual71.9，又不同于 M2.1 发布材料的49.4、72.5。这些是出处不同的记录，尚无证据把变化归到权重更新。

更明显的不可直接比较来自实验条件：VIBE 已改成 VIBE-Pro；M2.1 的 Terminal 说明移除了超时，M2.5 指定7200秒且对空最终回复重试；BrowseComp 达到30%上下文时，M2.1 保留指定消息，而 M2.5 写清空历史。分数应连同这些条件阅读。[M2.5 固定卡与附录](https://huggingface.co/MiniMaxAI/MiniMax-M2.5/blob/f710177d938eff80b684d42c5aa84b382612f21f/README.md)。

## 5. M2.7：先问“自我改进”改的是哪个文件

助手读失败日志后改进提示词、工具程序、技能说明或长期记忆，下一轮可能更好。这些操作改变的是工作方法或上下文。只有实施了训练更新，才改变模型参数。两者可以一起发生，但不能靠“自我进化”这个名称把它们合并。

M2.7 发布物描述了研究人员引导、模型搭建技能与记忆、参与研发，以及超过100轮代理框架优化。文中的内部评测增长30%属于作者报告；没有公开完整逐轮选择数据、独立留出结果和权重更新清单，就不能从中单独识别权重学习的效果。流程图也明确保留人工设目标、审阅与决策的步骤。[发布说明](https://www.minimax.io/news/minimax-m27-en)、[固定流程图](https://huggingface.co/MiniMaxAI/MiniMax-M2.7/resolve/d494266a4affc0d2995ba1fa35c8481cbd84294b/figures/agent_harness.png)。

MLE-Bench Lite 的最好一次9金5银1铜，共15/22约68.18%；三次运行平均66.6%是另一种统计量。获任意奖的蓝线和按交叉验证选择的红线也不是一回事。图轴延伸到24小时以后，与正文每次24小时预算的关系需要进一步说明。GDPval-AA 的 Elo1495、总览图中标为50的柱子，以及 M2.5 GDPval-MM 的59%都不能互换成一个“正确率”。97%技能遵守率与 MM-ClawBench62.7%同样测量不同对象。

## 6. 一个不需要模型的“越试越好”算例 {#selection-bias}

假设100个候选工作流程都没有真实优势，每道题成功概率都为二分之一。每个流程在20题开发集上试一次，然后只公布其中最高分。为了可以精确计算，这个例子还假设不同候选的答题结果相互独立；现实候选往往高度相关。

令每个流程答对数为 $X$，则 $P(X=j)=\binom{20}{j}/2^{20}$。100个都不超过14题的概率是 $P(X\le14)^{100}$，所以：

$$
P(\max X\ge15)=1-\left(\sum_{j=0}^{14}\frac{\binom{20}{j}}{2^{20}}\right)^{100}.
$$

即使真实能力没有变化，选中的开发集分数也会提高。若另取独立测试集，且测试信息从未参与选择，选中流程的期望成功率仍为二分之一。我们的标准库程序精确计算1、2、10、100个候选的分布，并用3题、2候选的64个开发世界与1024个含测试世界的穷举核对公式。它是教学概率模型，不能当作对 M2.7 的泄漏指控，也不估计其真实增益。

| 独立候选数 | 选中者开发集期望正确率 | 至少有一个候选答对15/20的概率 |
| ---: | ---: | ---: |
| 1 | 50.00% | 2.07% |
| 2 | 56.27% | 4.10% |
| 10 | 67.03% | 18.87% |
| 100 | 77.32% | 87.65% |

<SelectionBiasLab />

这些是[精确概率结果](/labs/139-workflow-selection/probability-v1--results.json)的四舍五入显示，不是任何模型的答题日志。

实践中应冻结测试题及其答案，预先规定候选预算，记下所有尝试，再把最终选中的流程只送一次独立评测。换测试集、修改评分器或看测试结果继续改程序，都需要新版本与新的结论边界。[完整实验设计](/zh-cn/labs/workflow-selection#full-design)把这件事扩展到可训练的小模型和多GPU方案。

多试一次后，最后留下的方案会变，挑选它的过程也要计入成本。对照[反复试验以后再挑第一名](/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores#_7-试了很多次以后-赢家需要怎样的说明)，先在开发题上选出方案，然后拿一份没有参加过挑选的题单再跑。两份结果分开报，才知道挑选时的优势还能保留多少。

## 7. 源码不变，也可能有输入与分发边界变化

三个固定 HF 仓库的模型代码彼此字节相同，相对旧 M2 只改了两行 `Unpack` 导入；配置类也保持相同。这只能说明公开实现的对应文件相同，不能证明权重、训练数据或后训练方法相同。`typing.Unpack` 自 Python3.11 才进入标准库，而部署指南仍列3.9–3.12；这是静态兼容性疑点，不能写成已在那些解释器上逐个运行。[Python3.11 文档](https://docs.python.org/3.11/library/typing.html#typing.Unpack)。

删除配置字段也可能改变含义：旧配置显式给 BOS/EOS `null`，三个新配置省略后，配置类会填入1和2；生成配置仍是200019/200020。M2.7 的最大位置数改为204800，并出现 `dtype=bfloat16`，但 FP8 量化配置仍在。这些字段不等于所有模块都采用同一精度，也不直接证明长上下文质量。

模板方面，M2.5 删除了把空内容转成空串的分支。本书的固定 Jinja 检查中，`content:null` 会渲染出字面 `None`，空字符串则不会。常见嵌套工具调用仍能渲染；带有额外顶层 `name:null` 的歧义结构会在后续工具消息处拒绝。四个模板都不能区分交换了工具结果ID的两段输入，因而渲染成功不能代替消息合同验证。[48例记录](/labs/139-workflow-selection/upstream-template-contract-v1.json)。

分发许可也要指向具体文件：M2.1 的固定 LICENSE 在 MIT 文本后添加商业界面署名条件；M2.5 分开 LICENSE-CODE 与 LICENSE-MODEL，模型卡旧 LICENSE 链接不够准确；M2.7 固定许可对商业使用另设书面授权条件。教学引用不把这些发布物笼统标成标准 MIT；使用或再分发时须按选定版本和具体材料核查。[M2.1许可](https://github.com/MiniMax-AI/MiniMax-M2.1/blob/5acd9f34710fdacc213d932b437c62eac2d5682f/LICENSE)、[M2.5模型许可](https://github.com/MiniMax-AI/MiniMax-M2.5/blob/0fe00c843c16e7081a9631daeafc11288f5f871c/LICENSE-MODEL)、[M2.7许可](https://github.com/MiniMax-AI/MiniMax-M2.7/blob/1e267c3e155b30bd4156beaaf7042dd0b585d8e3/LICENSE)。

继续读[M3到M3.1](/zh-cn/models/minimax-m3)，观察稀疏注意力、多模态、量化和草稿解码怎样改变长任务成本。

## 8. 用六道题检查自己

1. 31.3分钟降至22.8分钟，能写“耗时减少37%”吗？

<details><summary>看答案</summary>

不能。减少量除以原耗时，约27.16%；原耗时除以新耗时再减一，才是固定工作量下速率增加约37.28%。

</details>

2. 模型卡的浅色图和深色图分数冲突时，取较大者是否合理？

<details><summary>看答案</summary>

不合理。记录固定版本、文件、指标与数值，说明冲突和未知原因；选择较大值会悄悄改变证据。

</details>

3. 助手自动修改技能文件后更容易完成任务，是否证明模型参数学会了新技能？

<details><summary>看答案</summary>

没有。技能文件改变了上下文或执行流程。需要参数更新记录和控制其他变化的实验，才可归因到权重学习。

</details>

4. 100个同等水平流程中挑出最高开发分，为什么还要测试集？

<details><summary>看答案</summary>

选择同时利用了真实差异和偶然波动。独立测试集未参与选择，能检查被选流程在新题上的表现；教学例中真实水平始终为二分之一。

</details>

5. 模板顺利渲染两次工具返回，是否证明返回匹配正确？

<details><summary>看答案</summary>

不证明。固定模板对交换结果ID得到相同文本；应在渲染前校验调用ID、结果ID、函数名、参数类型和缺失字段。

</details>

6. M2.7 的最好一次15/22和三次平均66.6%是否矛盾？

<details><summary>看答案</summary>

不能仅凭这两个数判断矛盾。前者是最好一次的奖牌数量比例，后者是多次平均；仍须核对任务、选择规则、预算以及图中的红蓝线定义。

</details>

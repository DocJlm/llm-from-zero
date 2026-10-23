# Lab144：证明被接收，究竟通过了什么检查

先读[MaxProof带读](/zh-cn/papers/maxproof)。本实验把规则候选、神经模型输出与精确检查分开：一份证明在哪里产生，谁给了分，最后交出哪一份，都能追到记录。命令在解压后的目录执行，输出目录须尚不存在。

## 1. 末行正确，中间仍可能有错

展开`(n+2)(n+3)`，正确结果是：

$$
(n+2)(n+3)=n^2+5n+6.
$$

如果某一步写“2×3=7”，末行却填回6，只看最后一行就会漏掉错误。本实验的内核检查每一步的规则、输入引用、表达式和整数系数，再检查它证明的是否为原题。`expand`是明确允许的精确展开规则，不能因为模型写了“已验证”就接受。

下载[Lab144 CPU练习包](/labs/144-proof-population/proof-population-v1.zip)，按[SHA256清单](/labs/144-proof-population/SHA256SUMS.txt)核对。包内含规则核心、神经训练与在线搜索，不含预训练权重或收费服务。也可直接看[核心说明](/labs/144-proof-population/README.md.txt)、[神经训练](/labs/144-proof-population/neural/README.md.txt)、[在线搜索](/labs/144-proof-population/neural/ONLINE.md.txt)及[来源与许可](/labs/144-proof-population/SOURCES.md.txt)。

## 2. 同一题的候选，必须留在同一组

数据是640道原创的一元整数系数问题，每题10份候选配方，共6400份。正确证书、改写形式、损坏候选和后续修补共享题目划分，不能把同一题的两种表述分别放进训练与测试。

| 划分 | 题数 | 可以用来做什么 |
|---|---:|---|
| train | 384 | 八类模板各48题，参与参数更新。 |
| dev | 64 | 同八类各8题，检查预先约定的开发指标。 |
| test | 64 | 同八类各8题，冻结配置后评分。 |
| unseen | 128 | 两类未见组合单独报告，不与test混成一个分数。 |

未见组合中还包含四次式，因此它同时改变结构与次数，不能宣称只测一种因素。去重保留左右多项式和定义域；把所有恒等式都约成“0=0”，会失去题目的身份。

```bash
python -B build-data.py --out my-data
python -B check-data.py --data my-data --out my-data-check
python -B check-core.py --data my-data --out my-core-check --scratch my-core-scratch
```

包内固定目录名为`data-v2`，数据协议仍为dataset-v1。校验器既核文件SHA，也核生成与划分合同；改split后重算SHA不会变成合法的新划分。内核支持次数至8、系数绝对值至10¹²的限定语言，不是通用自然语言证明器。

## 3. 裁判没有发现错误，不等于证明有效 {#selection}

先在下面选择候选和裁判聚合，最后打开独立检查。三个裁判分别只看末行、检查步骤与原命题、偏好长文；分数均为教学设定。

<ProofSelectionLab />

A和D可以证明原题，B把错误藏在中间，C只检查了n=0。修正B的一处乘法可以改变有效性，但不能让B变成与A独立的新证据；把原题改成“只需n=0”会被拒绝。

从这个小例子再读运行结果：规则模式的四题运行有18候选，7有效、11无效；裁判接收11份，其中4份错误。最终四题都选对，也不能抹掉中途的错误放行。这四题来自同一模板，范围不能扩大到所有题目或模型能力。可核对[原始独立评估](/labs/144-proof-population/evaluation-v1/results.json)。

## 4. 真正跑一次候选搜索 {#search-and-replay}

```bash
python -B search.py --data my-data --split test --limit 4 --config configs/search-small.json --out my-search
python -B evaluate.py --data my-data --run my-search --out my-evaluation
```

规则核心记录候选、父代、全部判断、最低分对应批评、轮首摘要、锦标赛票和随机状态。配置同时保留论文与博客描述的两种最终选择方式，不能静默混用。它的预算单位是JSON词法单位，不是模型token。

实际神经入口另用固定320项词表。先按[完整设计](#full-design)训练G、V、F，再准备单字段PATCH和左右比较RANK；所有模型均从本书数据或前一阶段开始，没有加载MiniMax权重。

```bash
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --g runs/g-144/checkpoint.pt --v runs/v-144/checkpoint.pt --f runs/f-144/checkpoint.pt --patch runs/patch-144/checkpoint.pt --rank runs/rank-144/checkpoint.pt --out searches/online-small
python -B neural/evaluate-online.py --data data-v2 --run searches/online-small --out scores/online-small
```

PATCH一次只能改批评授权的一个字段。非法修改保留原输出与拒绝原因，不把原父代冒充成功修补。排序对左右/平局三个等长标签计算概率，左右展示交替；平局仍按记录的种子处理。

如果只想核对已有轨迹，可以直接回放包内记录，无需安装PyTorch或生成权重：

```bash
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --replay neural/online-full-v2/checkpoint.json --out my-replay
```

回放检查既有输出与后续处理是否一致，不证明那些字节来自哪一次模型执行。真实模型运行、重新生成检查点和回放证据分别保存。要接着实际搜索，先用`--stop-after-round 1`保存，再用同一配置、新输出目录和`--resume <目录>/checkpoint.json`恢复；当前支持完整轮次边界。

## 5. 多问几次，需要怎样的假设 {#judge-agreement}

一个错误证明被单次误放行的概率为p，独立判断才允许把全部误放行写成p的k次方。同一模型的多次回答可能共享一个错误规则，不能只数调用次数。

<JudgeAgreementLab />

这张交互把“完全共用一次结果”和“各自独立判断”混合起来，α是人为设定的占比，不是测出的相关系数。正确证明也可能被拒绝：q=0.9时，四次独立全部同意的概率只有0.6561。减少假接收与增加假拒绝，需要一起看。

另跑两个可自己核对的有限证书：

```bash
python -B check-reference.py --out my-reference
```

其中`[1,4,1,8,1]`的原和为15。两条都遵守指定平局规则的路径，分别到64和32；前者不满足小于60，后者满足。因此，一条合法失败路径能否定“任意平局选择都获胜”，却没有否定“存在获胜策略”。

4×4棋盘的五矩形见证也逐格检查。任意重排行列可能破坏矩形的连续性；小棋盘通过或失败，都不能被扩大成2025规模的完整结论。见[独立见证记录](/labs/144-proof-population/appendix-witnesses-v2.json)。

## 6. 从CPU核心到多GPU的完整设计 {#full-design}

把“当前程序提供哪些入口”和“怎样扩展完整实验”分开。完整训练不是阅读本章的前提；先用标准库核心和少量模型更新检查链路，再按下面固定的划分、预算与统计方法扩展。GPU执行记录只在实际运行后填写。

<!-- FULL_DESIGN -->

## 7. 实际结果能支持多大的结论 {#actual-evidence}

本书实际做过G/V/F/PATCH/RANK各3次CPU更新。G连续3次与1+2恢复的权重、优化器、随机状态和轨迹一致。两轮神经搜索的连续运行、轮次恢复和无模型回放也一致；封锁精确内核、参考证书与规则提案模块后，真实搜索输出保持相同。

在线小配置只允许每次自由输出最多16token，两题共16候选、66次角色请求。独立内核没有接收到有效证明。这是接口诊断；上限不足以完成长证书，不能据此作解题能力评测，更不能把失败输出补成参考答案。原始[模型轨迹](/labs/144-proof-population/neural/online-full-v2/checkpoint.json)与[独立评估](/labs/144-proof-population/neural/online-evaluation-v2/results.json)均可下载。

预算账本有33580个逻辑提示词token、759个自由采样输出token、108个排序评分token，合34447。提示词计数在滚动上下文截断前，实际进入模型各次前向的上下文位置另计196058；两者不是同一成本单位。

错误率也要保留分母：

$$
\mathrm{FPR}=\frac{\text{错误且被接收}}{\text{所有错误候选}},\qquad
\mathrm{FDR}=\frac{\text{错误且被接收}}{\text{所有被接收候选}}.
$$

这里没有被接收候选，FDR应为null，不能写成“0%的接收错误率”。也没有有效父代，不能凭0个新增错误宣称修补安全。每模板一题的额外诊断将8个已见模板与2个未见模板分开，仍不代表完整测试集。

RL的一题四样本短诊断奖励全为0，因而实际0次参数更新；尝试数与更新数分别保存。人工奖励的梯度合同另有标记，不混入真实训练成绩。

练习包在仓库外重新生成五份小模型检查点并执行搜索、恢复、评估和回放，共10条命令通过；五份检查点SHA一致，9份JSON逐字节一致。见[公开执行摘要](/labs/144-proof-population/execution-summary-v1.json)。交互另有[独立有理数参考](/labs/144-proof-population/interactive-reference-v1.json)和[计算代码](/labs/144-proof-population/interactive-calculation.mjs.txt)，与模型成绩分开。

## 8. 六个自查问题

<details><summary>末行系数正确，为什么内核仍会拒绝？</summary>

每一步都必须成立。中间的错系数、无依据引用或循环证明，不能靠最后填对答案补救。
</details>

<details><summary>同一题改写几次，可以分进不同数据集吗？</summary>

不可以。题目、变体与修补后代共享split，否则测试可能只是在复认训练题。
</details>

<details><summary>PATCH只改一个字段，就保证修好了吗？</summary>

没有。修改范围合法与数学正确是不同检查，新值仍需独立核验。
</details>

<details><summary>为什么不能把所有null都填成0？</summary>

null可能表示分母为0。没有被接收候选时，接收集合中的错误比例没有定义；0会伪装成一项已测得的表现。
</details>

<details><summary>一条合法合并路径失败，能否推翻原题？</summary>

要看原命题的量词。它能推翻“任意平局路径都成功”，但不能推翻“存在一条成功路径”；这里另有到32的成功见证。
</details>

<details><summary>包外复跑一致，是否说明算法达到论文成绩？</summary>

不是。它支持这些原创数据与有限程序的可复核性；报告比赛分数、教学算例和短模型诊断属于不同证据。
</details>

---
{
  "id": "lab-proof-population",
  "title": "Lab144：证明被接收，究竟通过了什么检查",
  "description": "从候选证书、批评和局部修改，追踪选择、预算、恢复与独立验证。",
  "kind": "lab",
  "part": "开放模型与研究实验",
  "order": 158,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
    {
      "id": "paper-maxproof",
      "title": "MaxProof候选池与最终选择",
      "link": "/zh-cn/papers/maxproof"
    }
  ],
  "related": [
    "paper-maxproof",
    "course-answer-verifiers",
    "paper-minimax-m1-cispo"
  ],
  "sources": [
    {
      "title": "MaxProof技术报告v1",
      "url": "https://arxiv.org/abs/2606.13473v1",
      "version": "2026-06-11；累计71页文本读完，37页原图已看；只对列明算例作独立核查，不等同比赛重新评分"
    },
    {
      "title": "官方MaxProof博客",
      "url": "https://www.minimax.io/blog/minimax-maxproof-math-proof-evolution",
      "version": "2026-06-09；正文155行及6图已核；与论文协议差异保留"
    }
  ],
  "code": "labs/144-proof-population/README.md",
  "hardware": "标准库CPU；可选PyTorch；完整CPU至8GPU设计及实现边界",
  "goals": [
    "区分步骤正确、裁判接收和最终选择",
    "验证局部PATCH与数据划分",
    "核对预算、断点恢复和无模型回放"
  ]
}
---

# Lab144：证明被接收，究竟通过了什么检查

先读[MaxProof带读](/zh-cn/papers/maxproof)。本实验把规则候选、神经模型输出与精确检查分开：一份证明在哪里产生，谁给了分，最后交出哪一份，都能追到记录。命令在解压后的目录执行，输出目录须尚不存在。

## 1. 末行正确，中间仍可能有错

展开`(n+2)(n+3)`，正确结果是：

$$
(n+2)(n+3)=n^2+5n+6.
$$

如果某一步写“2×3=7”，末行却填回6，只看最后一行就会漏掉错误。本实验的内核检查每一步的规则、输入引用、表达式和整数系数，再检查它证明的是否为原题。`expand`是明确允许的精确展开规则，不能因为模型写了“已验证”就接受。

下载[Lab144 CPU练习包](/labs/144-proof-population/proof-population-v1.zip)，按[SHA256清单](/labs/144-proof-population/SHA256SUMS.txt)核对。解压后，进入能看到 `build-data.py` 和 `neural` 的目录。下面的命令都在这里执行，每个输出目录都要用新名字。规则搜索和回放已有记录只需 Python 标准库。包里没有训练好的模型权重。也可直接看[核心说明](/labs/144-proof-population/README.md.txt)、[神经训练](/labs/144-proof-population/neural/README.md.txt)、[在线搜索](/labs/144-proof-population/neural/ONLINE.md.txt)及[来源与许可](/labs/144-proof-population/SOURCES.md.txt)。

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
python -B evaluate.py --data my-data --run my-search --out my-rule-evaluation
```

规则核心记录候选、父代、全部判断、最低分对应批评、轮首摘要、锦标赛票和随机状态。配置同时保留论文与博客描述的两种最终选择方式，不能静默混用。它的预算单位是JSON词法单位，不是模型token。

### 先回放，再决定要不要训练 {#replay-existing}

收到一份有 66 次请求的搜索记录，能不能检查每个候选如何进入下一轮？用包内已存的请求和回答重走一遍。即使没有安装 PyTorch，也能完成这一步。

```bash
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --replay neural/online-full-v2/checkpoint.json --out my-saved-replay
```

在 `my-saved-replay/replay.json` 里同时找 `requests` 和 `model_calls_executed`。前者是 66，后者是 0。回放逐次使用保存的回答，检查后续处理能否重现。它无法单凭记录证明当时是谁生成了这些回答。

### 自己训练五个角色，各走三步 {#five-small-runs}

想亲手生成另一份轨迹，就从这里开始。下面用 CPU，需安装 PyTorch 和 NumPy，版本见包内 `neural/requirements-cpu.txt`。用 `data-v2` 和包内的小份训练材料，沿用 320 项词表。各阶段只更新三次，目的是跑通一次从训练到选择的过程。更长的训练和对照条件见[完整设计](#full-design)。

先训练写证明的 G。V 读候选并提出批评。F 结合生成器和裁判的信息，学习重写整份证明。第二条命令要等第一条生成 `my-g3/checkpoint.pt`，第三条还要用到 V 的检查点。

```bash
python -B neural/train.py --data data-v2 --stage G --updates 3 --global-batch 2 --dev-problems 2 --out my-g3
python -B neural/train.py --data data-v2 --stage V --source my-g3/checkpoint.pt --corpus neural/corpus-v1 --updates 3 --global-batch 2 --dev-problems 1 --out my-v3
python -B neural/train.py --data data-v2 --stage F --source my-g3/checkpoint.pt --verifier my-v3/checkpoint.pt --corpus neural/corpus-f1 --updates 3 --global-batch 2 --dev-problems 1 --out my-f3
```

接下来走两个分支。PATCH 从 F 接着学，一次只能修改批评允许的一个字段。RANK 从 V 接着学，比较左右两个候选。两个分支可以分别训练。

```bash
python -B neural/train-online-roles.py --data data-v2 --stage PATCH --source my-f3/checkpoint.pt --corpus neural/online-role-data-v2 --updates 3 --global-batch 2 --out my-patch3
python -B neural/train-online-roles.py --data data-v2 --stage RANK --source my-v3/checkpoint.pt --corpus neural/online-role-data-v2 --updates 3 --global-batch 2 --out my-rank3
```

### 把搜索停在第一轮 {#pause-after-one-round}

第一条命令直接跑完两轮。第二条停在第一轮末尾。第三条从那个位置恢复。输入、五个检查点和配置保持相同，每次写到新目录。

```bash
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --g my-g3/checkpoint.pt --v my-v3/checkpoint.pt --f my-f3/checkpoint.pt --patch my-patch3/checkpoint.pt --rank my-rank3/checkpoint.pt --out my-full
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --g my-g3/checkpoint.pt --v my-v3/checkpoint.pt --f my-f3/checkpoint.pt --patch my-patch3/checkpoint.pt --rank my-rank3/checkpoint.pt --stop-after-round 1 --out my-paused
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --g my-g3/checkpoint.pt --v my-v3/checkpoint.pt --f my-f3/checkpoint.pt --patch my-patch3/checkpoint.pt --rank my-rank3/checkpoint.pt --resume my-paused/checkpoint.json --out my-resumed
```

分别打开 `my-full`、`my-paused`、`my-resumed` 里的 `results.json`。先比 `phase` 和 `requests`，再比 `selected`。最后用精确内核评分，并回放你自己生成的轨迹。

```bash
python -B neural/evaluate-online.py --data data-v2 --run my-full --out my-evaluation
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --replay my-full/checkpoint.json --out my-replay
```

<details class="check-question"><summary>暂停时有 36 次请求，恢复后有 66 次。恢复这一段新增了多少次？</summary>

在这份短运行中，第一轮结束时已经保存 12 个候选和 36 次请求，尚未选定最终答案。恢复后的 66 是累计值，包含先前 36 次，所以只新增 30 次。直接跑完和恢复跑完都得到 16 个候选。把两份最终记录的选择、预算和逐条请求一起比较。即使选择相同，两个过程也可能花掉不同的预算。

接着读 `my-evaluation/results.json` 的 `selected_valid`。选出两个答案与得到两份有效证明是两件事。这里两个选中项都没有通过独立检查。也可去 [Lab145 对照步数和本次新增更新](./expert-cache#training-recovery)，看相同的计数问题怎样出现在训练日志里。

</details>

PATCH 的非法修改会保留原输出与拒绝原因。排序对左胜、右胜、平局三个等长标签分别计算概率，左右展示顺序交替。平局按保存的种子处理。

试着把“找到了证明”拆成两行记录。第一行按[搜索队列的打分](/zh-cn/models/seed-formal-math#_4-队列的分数不是证明的正确性)记候选为什么先被取出，第二行按[带洞草图的检查](/zh-cn/papers/seed-prover-15#_6-草图先检查拼装-洞仍然是洞)记还有哪些命题没有证明。再看[把预算留给困难引理的做法](/zh-cn/papers/seed-prover#_5-medium-给困难引理自己的搜索空间)，想想优先级提高会改变哪一行。它能改变尝试顺序，却不能自动填上证明中的空缺。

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

### 1. 研究问题和三个不同的正确性对象

将“候选里有没有正确证明”“裁判有没有识别它”“系统最终有没有选它”分开。主要自变量为生成预算、修补方式、验证聚合和选择方式。先以精确内核提供可复核标签，再用有意不完善的教学裁判与学习到的裁判进行对照。

这是一套有限语言中的证明实验，不是MiniMax权重复现，也不宣称解决任意自然语言数学题。对多项式恒等式，系数完全一致支持该代数恒等式；对有限状态集合，穷举只支持该集合，不推广到无界自然数。目标命题、输入条件与证明证书各自保存哈希，修补不许改题。

主要终点为精确内核检查的最终正确率；同时报告候选池正确率、已生成但未选中的正确候选比例、假接收率、假拒绝率、修补引入新错误率、每题实际角色调用及token数。对同一题的多个候选不能当作独立题目计算置信区间。

### 2. 数据、证明语言和隔离划分

先实现一元整数系数多项式：规范表示为从次数到整数系数的有序映射，零系数删除。支持加法、乘法、精确展开和引用先前步骤；不支持未经条件证明的除法。证书每一步含输入表达式、输出表达式、规则名及前置步骤ID，由内核重新计算，不能只读最终答案。

数据基线为8类原创建构模板，每类64组参数，共512题。模板包括两项乘积展开、平方展开、平方差、连续项差、带常数平移的展开、嵌套展开、求和归纳的基例/增量恒等式、对两条已证恒等式的合法组合。每个模板必须写出独立生成公式，并经不同实现的直接整数代入作辅查；代入不替代系数证明。

每类参数索引0–47训练、48–55开发、56–63测试，合384/64/64题。完整题目及它的所有候选、裁判结果、修补后代和表述变体共享同一split。规范化后相同题目不能跨split。另设128题未见组合测试集，由两种额外组合方式各64题组成；它与512题的已见模板测试分别报告，不合并成一个成绩。

每题生成正确证书与受控损坏：错误系数、错引用、循环引用、缺少步骤、改题、错误规则、重复堆字、仅改表面格式。错误应由实际内核重新检测，不用“做过某种变异”替代错误标签。允许某次变异偶然保持正确，按内核标签记录。原始输入、规范形式、模板/参数、split、来源规则版本和SHA均写入manifest。

八类模板的具体恒等式固定为：两二项式乘积；`(n+a)²`展开；`(n+a)(n−a)`平方差；`(n+a+1)²−(n+a)²`；`(an+b)²`；`(n+a)((n+b)+c)`；`F(n)=2an+dn(n−1)`的基例F(0)=0与增量F(n+1)−F(n)=2a+2dn；两条平移平方恒等式相减。第七类需显式归纳规则，不能把有限代入称归纳。去重时保存左右目标表达式与定义域，不能把所有恒等式都化成“0=0”后误认为同题；语义等价变体分组后再划分，数量不足时按固定种子继续取参数。

### 3. CPU算术和教学裁判

拿一个已知答案的候选，分别检查证明、评分和统计。

- 合法恒等变形通过；错误系数、跨题引用、前置条件缺失与循环证明拒绝；无界命题不能用有限采样通过替代证明。
- 评分必须为有限数并处于显式量纲内，拒绝bool、NaN、无穷、缺少批评ID、空判断列表；保留最低分对应的原批评，平分按固定裁判序确定。
- 构造长度偏好、关键词偏好、共同盲点和较可靠局部检查四类教学裁判。它们是确定规则，不伪装成真实大模型回复。独立误判与共同误判的概率实验另列为模拟。
- 重复候选依规范证明哈希识别；同文不同ID不累计为独立证据。拒绝改题后得到的“正确修补”。
- 统计四种数量：原始样本总数、精确错误数、裁判接收数、错误且被接收数，据此分别算联合比例、FPR和FDR。

加入两类可直接核验的附加证书：相邻合并的每步位置与平局规则、网格矩形的逐格覆盖与行列连续性。固定负例包括`[1,4,1,8,1]`按指定合法平局路径变64（原总和15，要求<60），以及把两连续行任意置换后得到不连续格集。有限反例足以否定相应全称保证；数千样本通过不能据此证明无界策略。原始条件、所用变换与选择轨迹须一起入包。

已实现CLI：`python -B build-data.py --out my-data`、`python -B check-data.py --data my-data --out my-data-check`、`python -B check-reference.py --out my-reference`。包内固定产物为data-v2。所有输出目录必须新建，默认拒绝覆盖。CPU仅用标准库即可完成数据、内核和算术；这一级不含训练。

### 4. 小模型学习与完整训练计划

模型基线已实现2层因果Transformer、宽96、4头、前馈宽384、上下文256。固定320项JSON/UTF-8词表，数字按符号及每位编码；输入含题目和任务标记，生成证书或批评结构。输出嵌入共享，实际279168参数。长序列以128目标token分段、256上下文训练，保留全部目标但不保留全部历史条件；生成滚动最后256位置。PATCH/RANK用同架构做独立任务适配；排序均衡截取左右证书头尾，并非通读完整长证明。

阶段G：正确证书SFT，2000优化更新，global batch16，AdamW，学习率3e-4，weight decay0.01，梯度裁剪1.0，100步warmup后余弦降至3e-5。只在训练题生成SFT候选；开发集用于固定早停/选择，测试集不得进入训练或阈值选择。三个seed144/145/146分别保存。

阶段V：固定G生成训练候选，精确内核产生错误位置和原因。对四档结论显式定义：完全有效、只缺一个可补步骤、存在错误变形、改题/循环等根本错误；这四档是本实验约定，不宣称对应论文私有分类器。训练定位/原因/类别预测2000步，0.7错误项与0.3类别项分别记录。标准监督损失与报告的生成式裁判RL是两种设置，不能混称论文复现。

阶段F：从G训练题候选与批评生成修补数据，用精确内核验收后训练1000步。严格模式只接收全通过；对照模式允许明确标记的可补小缺口，必须单独命名。拒绝样本及拒绝原因保留。阶段G-RL为可选扩展：每题采4候选，CISPO完整设计1000更新，组内总体std过滤，阈值按0到1量纲设置0.02，epsilon1e-6，clip权重[0.8,1.2]，权重停梯度，按全局有效生成token归一化。保存过滤前后题数和生成成本。

上面列的是完整计划。先用[五个角色的短运行](#five-small-runs)检查每个阶段的输入输出，再按训练预算决定是否扩大训练。

实际入口为`python -B neural/train.py --data data-v2 --stage G --updates 2000 --seed 144 --device cpu --out runs/g-144`。V/F先用neural/prepare.py生成有来源标记的离线语料，训练需同时传`--corpus`及`--source <G目录>/checkpoint.pt`；F另需`--verifier <V目录>/checkpoint.pt`。完整命令见包内neural/README.md第4节。prepare混合实际G样本与受控候选，F教师为经内核检查的参考证书，不宣称模型已生成成功修补。F只训练整份REWRITE，局部PATCH另在train-online-roles.py以单字段目标适配，RANK以左右/平局标签适配，各1000更新为完整预算。当前离线F/PATCH未训练非空兄弟摘要，须把在线该输入变化作为独立对照。可选RL显式分开更新和尝试预算；seed144/145/146分别运行，不覆盖旧目录。

### 5. 搜索协议与公平对照

固定四角色接口与版本：generate(problem)、verify(problem,candidate)、refine(problem,parent,critique,sibling_summaries,mode)、rank(problem,left,right)。搜索端不可读取精确真值；离线评估内核在独立通道评分。若验证器用参考证书，另列“参考可见”条件，不能混入无参考设置。

提供小配置N4/M1/R2/Kverify2/Kranker3与报告形状配置N32/M4/R10/Kverify4/Kranker3。每轮开始冻结兄弟摘要快照，避免线程完成顺序改变某子代的上下文；父代不足时记录实际数量。候选档案只增不删，满分者不作父代。至少两个不同规范证明过检才触发教学版早停；依赖性仍需报告。最终选择保留`paper_top4_always`与`blog_perfect_else_top4`两种配置，不能静默混用。

对照为单次生成、纯采样、仅PATCH、仅REWRITE、双模式；聚合有单裁判/均值/最低分；最终选择有最高分/固定种子括号/左右交换复核。以实际总token上限为主预算，角色调用数作辅记录；完整生成后计费的超预算最后调用必须单独计入，不能删除。对同题同seed配对比较，冻结模型与数据版本。

规则入口为search.py/evaluate.py，沿用JSON词法计数。在线模型入口为neural/search-online.py及neural/evaluate-online.py，完整命令见neural/ONLINE.md；保存实际G/V/F/PATCH/RANK输出，拒绝用参考答案补齐失败。模型预算按固定分词器的逻辑提示词、采样/评分输出计量，实际处理上下文另记；结构摘要是CPU操作，不冒充模型调用。回放可不加载torch和权重，只检查给定输出与处理轨迹一致，不证明原输出的模型来源。

### 6. CPU、单GPU与资源计算

CPU先做精确内核、规则搜索、模型短诊断；完整训练为可选设计。单GPU以同一数据/模型配置执行，bf16支持时优先保留fp32统计；fp16需GradScaler并记录被跳过更新，不能把非有限损失当成有效步数。

模型环境基线沿用已固定的Lab143：Python3.13.7、numpy2.3.5、torch2.9.1；CPU核心只需标准库，神经requirements在neural目录。旧environment.py只读包元数据；神经训练才实际导入torch并按device检查CUDA/bf16可用性。GPU需同版本带CUDA的PyTorch构建与匹配驱动，不把CPU包存在当成CUDA可用。单GPU命令加`--device cuda --precision bf16`并换输出目录，G-RL当前要求fp32。默认不安装或运行GPU环境。

内存估算以实际参数P为输入：fp32参数/梯度/Adam两状态约16P字节，再单列激活、临时张量、词表输出与检查点副本；混合精度若保留fp32主权重须另算。自注意力激活依batch、头数和L²增长，不能只用参数量估显存。读取输出日志的峰值显存、walltime和tokens/s，只有实际运行后才填写。

搜索预算由实际生成候选数C、每候选验证次数、摘要次数、排序场数及失败重试累加。含每候选一次模型摘要的假设下，C=112时总681角色调用。在线实验采用CPU结构摘要，同条件下569次模型请求；这些数都不包含隐藏重试，不是费用。闭源API若日后使用，需用户另行明确费用授权，默认实验不请求。

### 7. 2／4／8 GPU与恢复

训练使用DDP保持global batch16，理想每rank为8/4/2。不等长token与末批需先汇总全局有效token分母，再调整DDP默认平均带来的world_size因子。组内std必须使用同一道题的完整候选组；若组跨rank，收集分数后再计算，禁止每卡各算一组冒充全组。

搜索可先用数据并行分配不同题目，不必把同一小模型切成张量并行。固定题/候选ID与采样seed的映射，异步完成不得影响父代选择顺序和摘要快照。角色请求ID应幂等，恢复时已成功的输出不重复计数。

检查点保存模型、优化器、scheduler、RNG、数据游标、完整配置及SHA。搜索快照另含候选原文与规范hash、父代关系、验证全样本和被选批评、各轮摘要、待处理队列、实际预算、早停原因、锦标赛括号和每张票。以原子方式写新文件后确认完整性；坏SHA、版本差异、缺失模型状态、重复请求ID均拒绝恢复。

DDP入口为`torchrun --standalone --nproc_per_node=2 neural/train.py --data data-v2 --stage G --updates 2000 --seed 144 --device cuda --distributed ddp --global-batch 16 --out runs/g-144-ddp2`；4/8卡只替换进程数和目录。监督使用DDP平均与全局token修正；G-RL按整题分片、局部目标先除全局分母，再手动梯度SUM，不能当作同一DDP封装。当前只作代数分片检查，尚无实际多进程/GPU执行证据。短恢复入口为`--stop-after 1`，再在新目录用`--resume <checkpoint>`接续同一总计划；总目标更新数与本次新增步数分别保存。

必要检查为CPU连续3更新对照1+2恢复；搜索完整2轮对照第1轮结束恢复，逐项比较轨迹、选择、预算和RNG。GPU因数值非确定性可按事先声明的容差比较张量，并分别核离散ID/计数精确一致；不能把两种标准混写。

### 8. 选择失败时，先查哪张表

假如最终选出的答案没有通过检查，先查 `results` 里这道题的 `pool_has_valid`。如果它为假，即使把排序器换成每次都能认出正确证明的裁判，这一池也选不出正确答案。如果它为真，再沿 `selected` 回到该题的 `candidate_truth`，找出被选走的候选和被漏掉的有效候选。池里没有有效证明时先查生成和修补。有有效证明却选错时，还要查裁判与选择规则。

只算整场实验共出了几份有效证明会漏掉这个区别。例如两题各有四个候选，四份有效证明全挤在第一题，第二题就无从选对。把同样的四份分成每题两份，才可能两题都答对。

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

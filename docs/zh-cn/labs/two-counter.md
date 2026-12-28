---
{
  "id": "lab-two-counter",
  "title": "双计数器实验：预算到了，答案还没写完",
  "description": "原创有限状态任务，独立评分、真实短训练、预算控制、恢复成本与CPU至多GPU设计。",
  "kind": "lab",
  "part": "Seed与推理训练",
  "order": 172,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "model-seed-oss",
      "title": "Seed-OSS模型专题",
      "link": "/zh-cn/models/seed-oss"
    }
  ],
  "related": [
    "model-seed-oss",
    "paper-seed-oss",
    "model-seed-thinking",
    "course-inference-kv-cache",
    "course-inference-prefill-decode"
  ],
  "sources": [
    {
      "title": "Seed-OSS官方README与模型卡",
      "url": "https://github.com/ByteDance-Seed/seed-oss/tree/98e12be7c784c46ea98a4f816babb09965899ae0",
      "version": "固定2025-09-15提交；README/模型卡/许可与采用推理示例已读"
    },
    {
      "title": "Seed-OSS-36B-Instruct配置与模板",
      "url": "https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/tree/497f1dca95ebdec98e41d517b9f060ee753c902f",
      "version": "固定HF版本；配置、模板、词表标记与索引核查，未下载上游权重"
    },
    {
      "title": "Transformers v4.57.3 SeedOss实现",
      "url": "https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/seed_oss/modeling_seed_oss.py",
      "version": "采用因果语言模型路径；分类尾部与modular实现不计通读"
    }
  ],
  "code": "labs/158-two-counter/README.md",
  "hardware": "CPU小规模数据/训练/恢复/推理已检查；完整CPU三seed、单GPU与DDP为设计"
}
---

# 双计数器实验：预算到了，答案还没写完

## 1. 先手算一次，再决定怎样给分

两格计数器从A=2、B=4开始。先给A加3，得到(5,4)；交换两格，得到(4,5)；再把A改成两格之和，得到(9,5)。每次只保留个位数，因此9加3会变成2。最后还要交一个校验值：$C=(A+3B)\bmod10$，这里是4。完整答案是`ANSWER 9 5 4 EOS`；EOS表示这份回答已经结束。

这道题很小，却能把三件事分开：模型是否算对、是否写完、外部程序是否按约定控制了生成。六种操作只包含A/B各加1或3、交换、A取A+B，没有隐藏工具或外部知识。它是原创有限状态任务，不是Seed-OSS评测题，也不使用其权重。

为什么还要单独写评分器？如果生成答案和批改答案共用同一段错误函数，两边会一致地出错。本实验生成器直接更新二元整数；评分器另建100个状态的转移表，按题目执行，不能导入生成器、控制器或模型。600个单步和21600个三操作组合先交叉核对，再核全部2816道参考题。

## 2. 同一份输出，要记三本账

每枚事件记录来源：预填、模型新生成、外部强制。S-0把`THINK ENDTHINK`预先放进提示，这两枚不算模型生成；F-0由控制器插入`ANSWER`，它也不算模型生成。其余数字必须由模型自己预测，控制器不能借答案替它补齐。

U不提示思考预算；S只提示；F在真实思考计数达到预算时强制转入答案；H只限制总生成量。U/S/F均有128枚新生成的总上限，S/F另取思考预算0/16/32/64；H的总上限取0/16/32/64。H若在答案之前截断，失败仍留在分母。思考包含生成的开始/结束标记和反思声明，反思是思考的子集，不能再加一次。

例如模型写`REFLECT 2 ENDREFLECT`声称已用2枚，但在REFLECT之前真实已生成5枚，绝对误差就是3；这段自报本身又花3枚token。没有自报时误差是空值，不是0。以下脚本会正确算题，只用来暴露这些计数规则；它与下方真实模型记录明确分开。

<SeedOssBudgetLab />

F在半条`STATE`中间到点也会切换，因此必须记录未完成片段。答案完整与轨迹完整是两项判断：直接写对终态可以是有效答案，却没有一条可被认证的完整思考轨迹。相关上游问题见[Seed-OSS专题](/zh-cn/models/seed-oss)与[模板、生成入口带读](/zh-cn/papers/seed-oss)。

## 3. 数据怎样避免偷看，训练怎样计算损失

完整数据有训练2048、验证256、测试256、长度外推128、组合外推128，共2816题。常规操作长4–12，长度外推长16–24；组合外推保留`SWAP/SUM0/SWAP`三连操作，其余划分排除它。组合外推自然偏向长题，因此还要按长度分层，不能把差异全归因于新组合。

划分依据初值与有序操作的内容hash，不含题号、变量名；它防止同一内容族跨划分，不声称去重所有语义等价程序。模型输入只含公开题目与条件，编码器不读题号、hash和参考终态。40题诊断取完整数据的16/8/8/4/4子集，另有不在完整数据中的16对干预。

原创decoder有25,312参数：2层、隐藏32、查询8头、键值2头、每头8维、MLP64、词表38，联合上下文512。查询32→64，输出64→32；这与[投影形状交互](/zh-cn/models/seed-oss#_3-80个头为什么没有把5120整齐分完)相连，但不是缩小后仍继承上游知识的模型。

每道训练题配四种目标：U轨迹、S64轨迹、U直接回答、S0直接回答。长短样本各半，却不代表token权重各半：诊断训练两种轨迹各648个目标token，两种直接回答各80。损失只计算新目标，包含EOS，排除提示、预填与padding。一个全局batch的微批共享有效目标token总分母，不能先各自平均再无权平均。

预算16/32没有出现在训练提示里，后续属于提示外推；反思数字也没有监督，不能假定模型学会准确自报。U允许两种答案形式，因此其监督目标本来就不是唯一的。

### 一半的样本，能占多少损失权重 {#drawn-tokens}

先检查一条轨迹。若题目有 $n$ 个操作，每一步写 `STATE`、两个数和 `SEP`，占 4 个位置。再加开头和结尾的两个思考标记、最终答案的 5 个位置，共 $4n+7$ 个目标。直接回答固定为 5 个。打开 `neural_data.py` 的 `targets` 就能对照每一项。

16 道诊断训练题各有四种写法，共 64 条样本。如果把这批材料完整数一遍，32 条轨迹占了 1296 / 1456 ≈ **89.01%** 的目标位置。可是这次只训练 12 步，每步取四条，并没有把它们用完。

| 查的是哪一本记录 | 轨迹样本 | 属于轨迹样本的目标位置 |
|---|---:|---:|
| 诊断训练材料 | 32 / 64 | 1296 / 1456 |
| 这 12 步实际取到的样本 | 25 / 48 | 1019 / 1134 |

还有第三个问题。先从 12 步里等概率抽一步，再从这一步等概率抽一个受监督的位置，它属于轨迹样本的概率是多少？第一步是 110/120，第十一步只有 31/46。把十二个分数等权平均，约为 **86.85%**。如果把所有位置混起来抽，得到的是 1019/1134 ≈ **89.86%**。后者让目标多的步骤有更多抽中机会。

训练程序每步用本步的有效位置数作分母。这些比例说明一个位置在损失里分到的系数。要判断它实际改变了多少参数，还得看损失导数和优化器状态。[Lab146 的按样本平均](/zh-cn/labs/mode-boundaries#training-recovery)可以用来做另一种对照。

## 4. 12次更新实际说明了什么

诊断seed17、global batch4、microbatch1，用AdamW、学习率0.0003、权重衰减0.01、warmup2和梯度裁剪1，共12次更新。验证在0/4/8/12步进行：先按完整答案成功数选点，再以有效目标token平均loss破平局，仍相同则取更早步，不看测试或外推结果挑模型。

验证始终0/8，loss由3.6765降到3.5403，选中第12步。13个真实推理条件各测试16题，**完整正确全部0/16，格式通过也全部0/16**。一些输出反复写STATE和5；外部强制ANSWER之后仍没有合法三数字答案。loss下降说明这次优化改变了预测分布，不能解释成任务已经学会。

208份主响应共生成19,559枚token，所有生成logprob用完整因果前缀另行复算，最大绝对差约$2.38\times10^{-7}$。这项复算有额外前向成本，不是新增生成。加入32条干预后报告注册240请求；16对虽都有原始字符串变化，但没有成对完整答案，`observed_answer_change`全部为空，不能把字符串变化说成正确响应了事实变化。

连续12步与新进程5+7的训练状态逐项相同：137个张量叶、961个普通值叶，包含优化器动量、RNG、样本游标、调度与验证最优状态。两条轨迹合计24次更新，但任何一个模型仍只训练12步。这个检查支持更新边界恢复，不代表所有中断位置都已验证。

## 5. 输出写到文件，为什么还不算提交成功

把恢复想成填两张单：先保存回答，再把“完成到第几步”写入状态。如果两张单之间被终止，回答文件已经存在，状态却还在旧步。恢复时直接信文件，会多认一次完成；直接覆盖文件，又会隐藏真实发生过的计算。

本实验把未提交响应另存为副本，按旧检查点继续。队列固定权重、题目、调用方条件、源码和运行时；调用方给出的条件不能由模型自报替换。单次进程复用KV，跨进程重算前缀，因此最终token相同也不意味着实际成本相同。

<SeedOssRecoveryLab />

实际迁移在第272事务进行，前两题已完成，第三题F-16生成16枚但尚未强制切换。项目外原ID及改ID恢复都完成；只改身份可以显式迁移，内容、条件或顺序变了必须拒绝。18项来源、状态、迁移与跨进程锁检查通过。原始概率保留容差比较，不为了“完全一样”而改写输出。

### 两个 529 分别数了什么 {#transaction-cost}

用包里的六个请求做一次对照。在第 7 次事务提交后正常退出，重新运行队列直到完成。再给同六个请求开一个新目录，一次做完。两边的输出 token 都一样。

| 运行方式 | 完成事务 | 模型前向 | 处理的输入位置 | 其中重算的前缀位置 |
|---|---:|---:|---:|---:|
| 一次做完 | 529 | 528 | 643 | 0 |
| 第 7 次提交后退出再续跑 | 529 | 528 | 669 | 26 |

有一条请求的总预算为零，仍要登记完成。它贡献一次事务，无需模型前向。正常续跑的额外代价出现在输入位置一栏，669 − 643 = 26。模型要重新读前缀，才能接着写下一个 token。

交互里的故障发生在另一个时刻。响应写出后，进度还没提交，重启后要再算一遍。那里的 529 次**实际前向**来自 528 次已提交前向加 1 次未提交前向。不能从事务数推算实际前向次数。

## 6. 下载后先跑哪一条路径

先取[源码与数据包](/labs/158-two-counter/two-counter-source-v2.zip)，解压后阅读`START_HERE.md`。它保留项目根目录布局、数据、配置、独立评分、训练/队列源码和原创诊断权重。数据与评分只需Python标准库；神经部分的采用环境是Python3.13.7、PyTorch2.9.1+cpu、NumPy2.3.5。依赖需自行准备，包内没有依赖环境或上游权重。

在解压根目录运行标准库检查，再开一个新的诊断运行目录：

```powershell
python -B labs/158-two-counter/test_counter.py
python -B labs/158-two-counter/neural_train_cli.py --config labs/158-two-counter/configs/diagnostic-sft.json --data labs/158-two-counter/data-v1 --out labs/158-two-counter/neural-runs/new-diagnostic --until 12
```

只想独立核答案，可取[评分包](/labs/158-two-counter/two-counter-score-v3.zip)；要读输入并运行小模型，可取[神经推理包](/labs/158-two-counter/two-counter-neural-v2.zip)；要保留进度与搬移，可取[恢复队列包](/labs/158-two-counter/two-counter-queue-v2.zip)。后三包分别有7、13、15 个成员；神经/队列包不含训练数据、真值、训练器或脚本oracle。

源码包中的`research/two-counter-run-v1/queue-requests.jsonl`是六请求示例，按包内`RUN_GUIDE.md`复制后可检查7事务分段恢复。续跑要求身份一致；新实验使用新输出目录，不能靠覆盖旧产物“重试”。逐条件与分层结果可读[诊断报告](/labs/158-two-counter/diagnostic-report.json)，小型页面数据可读[观察记录](/labs/158-two-counter/observations.json)。

### 用独立评分包核一次 F-0 {#policy-on-score}

把源码、神经推理和评分三个包分别解到同一目录下的 `source`、`neural`、`score`。在这个共同目录打开 PowerShell。先确认能看到 `source/START_HERE.md`、`neural/inference.pt` 和 `score/score_cli.py`。下面只读诊断测试集的八题。

~~~powershell
$inputs = "source/labs/158-two-counter/data-v1/diagnostic/test/inputs.jsonl"
python -B neural/neural_infer_cli.py --model neural/inference.pt --inputs $inputs --out f0-run --mode F --thinking-budget 0 --max-new-tokens 128
python -B score/score_cli.py --inputs $inputs --responses f0-run/responses.jsonl --out f0-score.json --mode F --thinking-budget 0 --max-new-tokens 128
~~~

同一份诊断权重在这八题上共生成 830 个 token，八题都能核算，完整正确 0 题。试着去掉第二条命令末尾的模式和预算选项，另用一个新文件名接收结果。评分器默认按 U 条件核对，八行都报 `requested policy mismatch`。此时 `known_generated_tokens` 是 0，旁边的 `unmeasured_rows` 却是 8。模型没有少写一个字，变化的是评分器能够认可的记录数。

## 7. 从CPU到多GPU，保持比较问题不变

完整CPU计划已锁seed17/29/43，每seed2000更新、global32/micro2、warmup100、每100步验证。每个选定模型需处理7072请求，即13条件×544输入（512主测试/外推、32干预）。[计划文件](/labs/158-two-counter/full-plan.json)有11条准备、训练、队列、报告、汇总命令；目前完整三seed未运行，完整均值为空。诊断12步不能通过完整报告的2000步与来源门槛。

单GPU扩展先保持数据、模型、全局batch、学习率与解码合同相同，比较FP32与BF16的数值误差、有限梯度和完整答案。记录加载、预填、解码、评分分别花的时间，实际测峰值内存，不把token数换算成秒数或价格。当前CLI固定CPU，单GPU需要实现相应设备路径并重新核查，不能把计划当现成功能。

多GPU训练用DDP时，令各rank的目标损失和为$L_r$，有效目标数为$N_r$，目标是$\sum_rL_r/\sum_rN_r$。若DDP默认平均梯度，world size为$W$，各rank反向应对应$W L_r/\sum_rN_r$，不能独立按$N_r$平均后再平均。数据分片不重复，恢复保存每个rank的RNG、采样游标与同一全局步，比较微批/多卡梯度和恢复前后的结果。

若进一步研究真实Seed-OSS，应另锁权重、分词器、模板、精度、解码与逐题评测。参数与KV容量公式只做资源估算，不能给出能力、吞吐或购卡保证。张量并行切模型，数据并行放副本，目的与通信成本不同；本实验不需要为了完成这些设计而下载36B或付费租GPU。

## 8. 阅读检查

<details class="check-question"><summary>1. F插入ANSWER后数字对了，能说模型自行遵守了预算吗？</summary>不能。阶段切换由外部控制器完成，要单列强制事件；数字仍由模型生成，但预算遵守不能全归功于模型。</details>

<details class="check-question"><summary>2. 长短目标各占一半，损失权重就各半吗？</summary>不一定。此处按有效目标token归约，轨迹更长，贡献更多token。必须说明按样本还是按token计权。</details>

<details class="check-question"><summary>3. 字符串随干预变了，为什么答案变化仍为空？</summary>本次没有两份完整答案可比较。原始字符串变化不等于终态变化，更不等于符合干预后的真值。</details>

<details class="check-question"><summary>4. 响应已写出、状态尚未提交时中断，为什么最后生成 528 枚却做了 529 次前向？</summary>终止前有 1 次前向已完成却未提交，恢复时要重做。正常提交后才暂停的对照中，前向总数仍是 528。</details>

<details class="check-question"><summary>5. 没有REFLECT，误差可以记0吗？</summary>不可以。没有可比较的声明应记空值；0表示实际比较后完全准确，含义不同。</details>

<details class="check-question"><summary>6. 三份完整配置已存在，可以报告三seed平均成绩吗？</summary>不可以。配置与命令是设计，需三次完整执行、固定评测、来源核查后才有成绩；当前完整均值为空。</details>

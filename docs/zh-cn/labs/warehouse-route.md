---
{
  "id": "lab-warehouse-route",
  "title": "仓库路线实验：奖励给了1分，货却没有拿齐",
  "description": "原创有限规划任务：独立评分、SFT/PPO、真实采样与恢复、版本队列、过滤成本和CPU至多GPU设计。",
  "kind": "lab",
  "part": "Seed与推理训练",
  "order": 171,
  "sourceChecked": "2026-10-26",
  "code": "labs/157-warehouse-route/README.md",
  "hardware": "CPU数据/诊断训练/恢复与队列已检查；完整CPU三seed和单/多GPU为实验设计",
  "prerequisites": [
    {
      "id": "model-seed-thinking",
      "title": "Seed1.5-Thinking模型专题",
      "link": "/zh-cn/models/seed-thinking"
    },
    {
      "id": "course-small-reward-training",
      "title": "小模型按奖励更新",
      "link": "/zh-cn/course/11-reinforcement/small-reward-training"
    }
  ],
  "related": [
    "model-seed-thinking",
    "paper-seed-thinking",
    "course-baselines-values-advantages",
    "course-controlling-policy-changes",
    "course-small-reward-training",
    "course-rl-resource-costs",
    "course-mixture-of-experts"
  ],
  "sources": [
    {
      "title": "Seed1.5-Thinking technical report",
      "url": "https://arxiv.org/abs/2504.13914v3",
      "version": "固定v3；主模型、150B消融、评测口径分开"
    },
    {
      "title": "Seed-Thinking-v1.5官方仓库",
      "url": "https://github.com/ByteDance-Seed/Seed-Thinking-v1.5/tree/7faa16ca6a169b8a1e221e7fb5b0f5e1705415f0",
      "version": "固定提交；旧命名与报告版本映射"
    },
    {
      "title": "VAPO",
      "url": "https://arxiv.org/abs/2504.05118v3",
      "version": "固定v3；价值预训练、解耦GAE、长度参数与消融边界"
    },
    {
      "title": "DAPO官方项目",
      "url": "https://github.com/BytedTsinghua-SIA/DAPO/tree/33fe3176f0bb212588e84fc8ccf50dd554975144",
      "version": "固定项目与既有NeurIPS2025论文/历史verl采用记录"
    }
  ]
}
---

# 仓库路线实验：奖励给了1分，货却没有拿齐

## 1. 先走一条完整的路线

从A出发，先在C拿第一件货，再在D拿第二件，最后到B结束。`C D B STOP`是四个动作，STOP也占一步。若程序只看到最后地点B就给1分，`B STOP`便能骗过它；这份建议根本没拿货。

<WarehouseRouteLab />

实验的规则是：必须沿单向边走；拿第一件之前进入第二取件点立即不合法；取完以后可以重访节点；到终点不自动结束，必须写STOP。我们评价整份路线建议，因此模型即使已经写错一条边，也可能继续输出，最后由完整规则判错。

这与[Seed专题](/zh-cn/models/seed-thinking)讨论的反馈可靠性是同一个问题，但任务、数据和小模型都是原创教学实现，不是Seed或VAPO的大模型性能复现。开始前可先读[按奖励更新小模型](/zh-cn/course/11-reinforcement/small-reward-training)。

## 2. 换一个节点名，不能算一道新测试题

完整数据有2816题：训练2048、验证256、测试256、长度外推128、节点规模外推128。前三组为6–8节点、最短4–8动作；长度外推仍用6–8节点，但选更长的可行路线；规模外推使用9–10节点。每题预算比最短路线多0–3步。40题诊断集是各自划分的原行子集，分配16/8/8/4/4，并不是另一套独立考卷。

如果把所有节点名字换一遍，图和任务其实没有变。生成器固定起点、终点和两处取货点的角色，对其余节点的排列寻找统一表示。重命名、边排序或改预算都归入同一内容族，不能让同族跨训练和测试划分。

公开输入只有图和约束；答案、最短长度及内容族hash另存。独立评分器另写完整检查逻辑，只共享输入格式，不导入训练器、环境或最短路求解器。所有参考路线都通过评分，最短长度又用另一种三段最短路分解核对；精确规划器的2816/2816说明题可解，不是语言模型的成绩。

评分按所有注册输入计分母。漏答、异常、缺STOP和超预算都不能被跳过；重复响应或未知身份会让提交总率失效。合法绕行仍可成功，成功率与行动成本分别报告。

[把同一份答卷交给两张试卷](#two-test-sets)，可以直接看到缺答、重复和题号不匹配各怎样记分。

## 3. 小Transformer究竟看见了什么

模型输入用预先声明的82个符号表示节点、边、起终点、取货顺序和预算。它不看题号或隐藏答案，也不调用搜索器。两层编码器、两层解码器、宽度64、4个注意力头、前馈宽度256，actor共有261003参数；独立critic有260353参数。

SFT时，输入BOS预测第一个地点，再用给定前缀预测下一动作。因果mask阻止看到未来答案，padding不进入损失，STOP进入损失。两条路线若分别有5和8个目标动作，合批token均值的分母就是13，而不是各句均值再平均。

PPO从同一份SFT验证选点权重开始。critic复制actor的骨干，再换上独立零值头；先固定actor采样，用最终回报做价值预热。这与VAPO的奖励模型初始化不同，不能直接套用作者的消融成绩。

每一步只遮掉本题不存在的节点，不用边或取货顺序替模型挑正确动作。路线在STOP或题目预算处结束，全部输入仍需独立评分。有限预算结束被定义为本任务的终止；未写STOP的路线失败，不从未来状态补一个奖励。

## 4. 奖励、优势、分母各改一件事

两种训练奖励使用相同的生成接口。完整奖励检查全部规则；漏检奖励保留格式、预算和末尾STOP，却只问最后地点是不是终点。独立验收始终检查完整规则，不能跟着训练器一起漏检。

对终点回报$R$、价值估计$V_t$，本实验以$\gamma=1$计算时序差分，再用GAE形成策略优势；critic使用$\lambda=1$的Monte Carlo目标，即每个前缀的目标回报为$R$。策略默认$\lambda=0.95$，长度公式$1-1/L$作为单独消融。它是短序列教学选择，不等于VAPO报告中$\alpha=0.05$的配置。

<SeedAdvantageLab />

PPO最小化负的裁剪目标，默认概率比范围为0.8–1.2；value损失权重0.5、熵项权重0.01，正例NLL默认关闭。完整配置把长度GAE、响应均值、更高裁剪上界、漏检奖励、正例NLL分别作为单因素条件。正例由错误奖励挑选时，NLL也可能强化错路线，所以先把批改标准核清。

同一批4条真实采样用两次更新，第二遍仍使用采样时保存的旧logprob、旧value和轨迹，不能把当前概率重新贴成“旧概率”。第5步停点正好是第三批的第一遍，恢复后第6步应继续第二遍；保存权重而漏掉待用轨迹，会换掉训练过程。

## 5. 先检查恢复，再看它有没有学会

三组诊断都只进行12次策略更新。两组PPO各另有2次critic预热；每组实际采样32条（含预热8条）、181个动作。12步与5+7新进程恢复，模型、优化器、RNG、采样游标、待用轨迹、验证选点及其它状态逐项一致；SFT比较353个张量叶，两组PPO各633个。

| 条件 | 验证集 | 测试8＋长度外推4＋规模外推4 |
| --- | --- | --- |
| SFT | 0/8 | 0/16 |
| 完整奖励PPO | 0/8 | 0/16 |
| 漏检奖励PPO | 0/8 | 0/16 |

恢复成功说明程序接得上，不说明模型已经会规划。漏检组32条真实采样里有2条得到正奖励，却都没通过独立规则；这证明奖励确有漏洞，不证明短训练已经学会主动利用它。

最佳点只看验证完整成功率，再以验证NLL破平局。三组完成检查点复开不增加推理或更新，12类错误检查点被拒绝。两次Windows检查点替换失败的已提交状态、完整临时状态与额外计算都有保留，不能把重跑次数当成新的独立seed。

## 6. 半条路线怎样跨版本继续

<SeedQueueLab />

真实版本0、2、4来自同一PPO轨迹，分别在队列事件0、4、12处使用。队列保存前缀、每个动作的行为版本与logprob、采样RNG、游标和成本；版本差超过2，旧前缀移入丢弃记录再重采。这里顺序回放已经训练好的快照，没有同时运行另一个训练器，也没有证明任意混合策略估计无偏。

8题队列实际生成56个token，48个留在最终建议里，8个旧前缀被重采，严格成功0/8。连续、7事件分段、以及第7事件计算后尚未提交时强制终止再恢复，最终状态和响应一致。测试等待的是实际工作进程的句柄，确认终态后才恢复；不能仅看到Windows启动器退出便继续写同一目录。

另外按每题4条做有限分组采样：最多4批、每批4题，希望保留2个严格奖励非恒定组。实际64条/296个token后仍未达到目标，明确以采样预算耗尽结束，0该条件优化更新。严格成功0/64；漏检奖励给9条错误输出正奖励，并会在同一候选池保留7组。筛选使奖励有变化，不代表筛到了真正成功的题。

## 7. 运行入口与资源账

### 八题都对，为什么没有总分？ {#two-test-sets}

先下载[源码、配置与数据包](/labs/157-warehouse-route/warehouse-source-v2.zip)，解压后找到 `labs/157-warehouse-route`。下文称这里为主目录。只想用 Python 标准库打分，可以把[独立评分包](/labs/157-warehouse-route/warehouse-score-v2.zip)解压到另一个空目录。它只提供评分程序，需要自己给它试卷和答卷。

从主目录复制三个文件到评分包里，与 `score_cli.py` 放在一起。前两个文件同名，复制第一份时就给它改名，防止被第二份盖掉。

| 从主目录取哪个文件 | 在评分包里的名字 |
| --- | --- |
| `data-v1/full/test/inputs.jsonl` | `full-test.jsonl` |
| `data-v1/diagnostic/test/inputs.jsonl` | `inputs.jsonl` |
| `baselines-v1/test/planner-responses.jsonl` | `planner-responses.jsonl` |

第一份试卷有 256 道题，第二份从中取了 8 道。答卷由精确规划器生成，覆盖整份大试卷。在评分包里先换试卷，保持答卷不动。

~~~powershell
python -B score_cli.py --inputs full-test.jsonl --responses planner-responses.jsonl --out full.json
python -B score_cli.py --inputs inputs.jsonl --responses planner-responses.jsonl --out plan.json
~~~

打开 `plan.json`。逐题都能找到正确路线，`successes` 是 8。接着看 `unknown_ids`。从 `test-0008` 开始，有 248 个题号没有出现在这张小试卷上。评分器保留逐题结果，同时把 `submission_valid` 记为假，把 `success_rate` 留为 `null`。这能帮你发现选错数据文件的情况。

把下面的程序保存为评分包里的 `pick_routes.py`。它按题号挑选答案，然后分别少交一条、重复交一条。先猜哪一份会有总分。

~~~python
import json
from pathlib import Path

def read_rows(name):
    lines = Path(name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]

def save(name, rows):
    with Path(name).open("x", encoding="utf-8") as out:
        for row in rows:
            print(json.dumps(row), file=out)

wanted = {row["id"] for row in read_rows("inputs.jsonl")}
answers = read_rows("planner-responses.jsonl")
chosen = [row for row in answers if row["id"] in wanted]
save("chosen.jsonl", chosen)
save("short.jsonl", chosen[:-1])
save("twice.jsonl", chosen + chosen[:1])
~~~

~~~powershell
python -B pick_routes.py
python -B score_cli.py --inputs inputs.jsonl --responses chosen.jsonl --out chosen.json
python -B score_cli.py --inputs inputs.jsonl --responses short.jsonl --out short.json
python -B score_cli.py --inputs inputs.jsonl --responses twice.jsonl --out twice.json
~~~

<details class="check-question"><summary>漏交和重复交，为什么一个有分、一个没分？</summary>

先看 `chosen.json`。8 道题各有一条正确路线，成功率为 1。再看 `short.json`。漏交的题记作 `missing_response`，它仍在分母里，所以是 7/8。最后看 `twice.json`。同一题有两份回答，评分器不替提交者挑一份。即使它们完全相同，整份提交也失效。这里仍能查到另外 7 道题成功，却不能拿 7/8 当总分。

另一个例子是[预约通知里的第七条回答](./reservation-translation#score-controls)。那里的题号对上了，还要检查通知中的数字和供程序读取的数量是否一致。

</details>

### 不训练，比较两份现成的模型输出 {#inference-packages}

把[诊断模型推理包](/labs/157-warehouse-route/warehouse-neural-v2.zip)与[版本队列包](/labs/157-warehouse-route/warehouse-prefix-queue-v2.zip)分别解压到两个空目录。把刚才 8 道题的 `inputs.jsonl` 各复制一份到这两个目录，无需复制规划器的回答。推理需要 PyTorch 和 NumPy。

先进入能看到 `sft.pt` 的目录，计算一个固定模型给出的路线，再评分。

~~~powershell
python -B neural_infer.py --model sft.pt --inputs inputs.jsonl --out predictions
python -B score_cli.py --inputs inputs.jsonl --responses predictions/responses.jsonl --out score.json
~~~

再切换到能看到 `policies` 的队列包目录。先只走一个事件。打开 `queue/summary.json`，此时已生成一个词元，完成的路线仍是 0 条。再去掉事件限制，继续运行。

~~~powershell
python -B prefix_queue_cli.py --policies policies/manifest.json --inputs inputs.jsonl --out queue --max-events 1
python -B prefix_queue_cli.py --policies policies/manifest.json --inputs inputs.jsonl --out queue
python -B score_cli.py --inputs inputs.jsonl --responses queue/responses.jsonl --out score.json
~~~

两个目录各有自己的 `score.json`。固定模型和版本队列的成功率都是 0/8，却没有出现刚才的 `null`。提交本身符合约定，路线全没走对。展开 `reasons`，固定模型有 5 道题没满足停止规则，队列有 4 道。单看总分会丢掉这一处差别。

### 重新训练并从第 5 步接着跑 {#resume-sft}

回到主目录，确认这里能看到 `test_routes.py` 和 `configs`。前两条命令检查规则和训练计划。后四条运行一次很短的 CPU 训练、推理和评分。首次执行时，`runs/my-sft`、`results/my-sft` 和 `results/my-score.json` 都应当还不存在。

~~~powershell
python -B test_routes.py
python -B run_plan.py --verify plans/full-cpu-v1.json
python -B neural_train_cli.py --config configs/diagnostic-sft.json --out runs/my-sft --until 5
python -B neural_train_cli.py --config configs/diagnostic-sft.json --out runs/my-sft --until 12 --resume
python -B neural_infer.py --model runs/my-sft/model.pt --inputs data-v1/diagnostic/test/inputs.jsonl --out results/my-sft
python -B score_cli.py --inputs data-v1/diagnostic/test/inputs.jsonl --responses results/my-sft/responses.jsonl --out results/my-score.json
~~~

`--until 5`只提前暂停，总预算仍是配置里的12。源码、数据、配置或初始化变化会拒绝恢复。完整CPU计划是21配置、147条命令：三seed各SFT1000、六个PPO条件各500次策略更新，global32/micro2，每50步验证。目前完整seed一个也没完成，因此完整三seed均值为空；seed17的12步诊断不能抵扣完整seed17。

| 层级 | 执行边界 | 需要记录 |
| --- | --- | --- |
| 标准库 | 数据、独立评分、精确搜索和有限策略概率 | 全分母、同构族、所有采样成本 |
| CPU诊断 | 三组12步、恢复、快照队列与项目外推理 | 参数、真实输出、RNG/版本和错误状态 |
| 完整CPU | 21配置/147命令计划，尚未执行 | 三seed、同初始化、验证选点和全部预算 |
| 单GPU设计 | 先FP32短段，再单独核BF16；代码需增加设备支持 | 同设备张量/RNG、数值误差、实际峰值与同步计时 |
| 2/4GPU设计 | global32、每rank micro2，分别累积8/4次 | 全局token分母、身份互斥、各rank状态与world-size变化 |

若DDP平均梯度，每rank把本rank损失和乘world size，再除以所有rank和累积微批的有效token总数。不能先按本地token数平均后再平均。FP32参数、梯度、Adam两矩按16B/参数粗算，actor＋critic约8341696字节；激活、轨迹、通信和冻结生成副本另计。它不是已测峰值，也不是硬件费用估计。

可以单独核对[数据清单](/labs/157-warehouse-route/dataset-manifest.json)、[恢复对比](/labs/157-warehouse-route/diagnostic-comparison.json)、[分项报告](/labs/157-warehouse-route/run-report.json)、[完整命令计划](/labs/157-warehouse-route/full-cpu-plan.json)、[虚拟调度](/labs/157-warehouse-route/virtual-schedule.json)、[队列账本](/labs/157-warehouse-route/queue-summary.json)、[分组采样](/labs/157-warehouse-route/group-summary.json)和[行为概率复核](/labs/157-warehouse-route/probability-replay.json)。[下载摘要](/labs/157-warehouse-route/download-manifest-v3.json)用于核文件，不能代替阅读正文与检查结果。

## 8. 自己核一次边界

<details class="check-question"><summary>1. 为什么B STOP会得到训练奖励1，却严格失败？</summary>漏检奖励只看终点，不检查两件货和通道。独立规则仍要求先C后D并沿边行走；两种分数来自不同检查，不是算术矛盾。</details>

<details class="check-question"><summary>2. 把所有节点改名，能作为新测试题吗？</summary>不能。角色和图结构没变，属于同一内容族；需要同构分组，不能让表面变化跨训练和测试。</details>

<details class="check-question"><summary>3. PPO第5步后恢复，为什么还要存待用轨迹？</summary>这时第三批采样只更新了一遍，第6步应继续同批第二遍。重采样会改变行为概率、样本和RNG消耗，过程已不同。</details>

<details class="check-question"><summary>4. 保存了旧logprob，就证明混合版本更新无偏了吗？</summary>没有。它提供核查行为来源的必要证据，完整轨迹分布、版本混合和筛选仍需另论证；本队列不作无偏性声明。</details>

<details class="check-question"><summary>5. 过滤后没有一组可训练，为什么仍记64条成本？</summary>64条都已经真实生成，耗费296个token。预算耗尽应明确停止，不能隐去失败抽样或无限重采到出现好看的结果。</details>

<details class="check-question"><summary>6. 12与5+7完全一致，可以报告三seed均值吗？</summary>不能。这是同seed的恢复一致性检查；完整预算和其它seed尚未运行。重复同一轨迹既不增加独立seed，也不证明规划能力。</details>

继续阅读：[Seed模型专题](/zh-cn/models/seed-thinking)、[固定原文带读](/zh-cn/papers/seed-thinking)、[优势与价值](/zh-cn/course/11-reinforcement/baselines-values-advantages)和[强化学习资源账](/zh-cn/course/11-reinforcement/rl-resource-costs)。

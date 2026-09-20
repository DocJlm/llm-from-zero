# Lab65：小语言模型按奖励更新，并从半轮继续

这里实际训练一个 27,392 参数的两层 Transformer。它先学会用 `Y/N + EOS` 检查短算式、用一个数字回答复制题，然后对自己采出的回答评分并更新。输入是 22 类符号，不能把结果当作中文助手或通用数学能力。

数据、种子、超参和预算在首次运行前固定。模型从头初始化；只复用 Lab28 的模型源码、Lab30 的提示流保存办法和 Lab54 的部分训练/保存结构，不使用这些旧实验的权重或测试数据。

## 环境与入口

从仓库根目录运行，使用 Python **3.12**、PyTorch **2.8.0+cpu**。程序固定 CPU、float64、单线程及确定性算法。不要加 `-O`、`-OO` 或设置 `PYTHONOPTIMIZE`。已有环境无需再次安装；新环境可安装本目录的 `requirements.txt`。

```powershell
python -B -X utf8 labs/65-small-reward-training/train.py --output labs/65-small-reward-training/results/my-run/main
python -B -X utf8 labs/65-small-reward-training/check_saved.py --run-dir labs/65-small-reward-training/results/my-run/main --resume-dir labs/65-small-reward-training/results/my-run/resumed --output labs/65-small-reward-training/results/my-run/checks
```

第一条执行 90 次 SFT 和 24 次奖励更新。第二条会启动**新进程**，从第 9 次奖励更新后的 `step-9.pt` 接着执行剩余 15 次更新。它先核对第 10 次更新、下一批回答和最终完整状态，再保存选择身份，最后只评一次测试集。两条合计 **129 次 backward / optimizer.step**；恢复多做的 15 次也是真实训练成本。

输出目录必须不存在。不要把已有目录删除后重跑来挑好看的结果。检查失败时先读 `failure.json`、`events.jsonl` 与保存的源码；已完成更新和采样的成本仍要计入。

以后只检查保存结果，无需重训或重测：

```powershell
python -B -X utf8 labs/65-small-reward-training/check_saved.py --run-dir labs/65-small-reward-training/results/my-run/main --resume-dir labs/65-small-reward-training/results/my-run/resumed --output labs/65-small-reward-training/results/my-run/checks --verify-only
```

这个命令核来源/产物身份及连续、恢复两份逻辑状态相等；不会重新前向、生成测试回答或调用 backward。检查点只加载自己生成的可信文件，并使用 `weights_only=True`。

## 先看懂三个文件

| 文件 | 看什么 |
|---|---|
| `task.py` | 原创数据、一次 shift、回答 mask、评分、按内容/EOS拆开的 NLL |
| `train.py` | 小 Transformer、90步暖身、真实采样、固定 old/A 的两次更新、Adam/RNG/半轮保存恢复 |
| `check_saved.py` | 12组针对性检查、新进程恢复、测前选择与唯一测试；保存结果复核 |

`config.json` 和 `data.json` 是获批设计输入的原字节副本。文件中的“设计/草稿”状态是其形成时的历史状态，不是运行是否完成的标记；实际完成与成本以运行目录的 `execution.json`、`report.json` 和 `checks/final-report.json` 为准。

## 数据和分数的分母

训练/验证/测试分别为 54/18/18 条、18/6/6 个知识组。同一无序加数对的真/假与交换顺序四题留在同一划分。暖身用 48 条算式和 6 条复制；奖励阶段只采 48 条训练算式，每题四份。复制数字 0–5 是这次暖身练过的旧任务；验证 6–7、测试 8–9 是未练数字的迁移探针。

只要恰好输出 `[正确字符, EOS]`，奖励才为 1。`[错Y/N, EOS]` 格式合法但内容错；`[EOS]` 已结束但格式不合法；三项没有 EOS 是截断。实际采到 PAD 仍是一次动作，不能用 `token != PAD` 推断 mask。补齐位置由真实长度排除。

各任务分别记录尝试数 N、EOS 结束数 T、格式合法数 F、正确数 C。四个互斥结果为截断 N−T、已结束但格式非法 T−F、内容错 F−C、正确 C，各除 N；额外的结束率 T/N 与它们有重叠。验证算式的 N=16，验证复制 N=2，训练复制 N=6，不混成一个总分。

## 一批回答只采一次，更新两次

每批 4 题×4 份回答，每份最多 3 个 token。原始 22 类概率、温度 1，无语法过滤、top-k/top-p 或同分重抽。每题奖励减该题四份奖励的均值，不除标准差；同一条优势广播给其真实回答 token，包括 EOS。

两次更新都使用采样时保存的 old logprob、回答与优势。目标采用裁剪比率、固定分母 **48**，再加系数 0.02 的完整 22 类 `KL(current || reference)`。reference 始终是 SFT 第90步，old 则每次采新批时换。这里是明确选择的教学组合，不能直接称为任何论文完整 GRPO/Dr.GRPO/DAPO 配方。KL 在已采回答的前缀上求和，也不是当前策略整个序列分布的精确 KL。

奖励组全同则优势为零，但 KL 或已有 Adam 动量仍可能让参数变化。报告同时给混合奖励组数和参数变化，不能把后者单独当成奖励起效证据。没有提高验证分数也保留原结果。

## 半轮保存了什么

`step-9.pt` 对应：前4批做完，第5批已经更新一次；提示游标20，pending四题对应 `order[16:20]`。它保留这批16份回答、真实长度/mask、old logprob、固定奖励/均值/优势、参考身份、actor、Adam矩、全部实际使用的 RNG、数据游标、历史及验证选择。

恢复先核 pending 的内容关系，再加载原值；不会重新抽第5批或用新策略改写 old。第10次更新、第6批新回答及最终第24次状态要求同环境逐 tensor 精确一致。`.pt` 容器的 SHA 可以不同，逻辑张量必须相等。强杀、磁盘写入失败或尚未保存的半次 backward 不在恢复保证中。

## 验证、测试与成本

只在完成第0/4/8/12批评验证集。先按验证算式严格正确数最高，再按该部分回答 NLL 最低，最后取较早时点。复制分项不临时混进选择分数。连续与恢复核对后，选择文件先落盘，再评测试18条；若选回暖身起点，两份相同权重去重。

正常主运行192份随机回答；恢复额外112份，共304份。贪心验证/测试回答单独计数，不冒称随机 rollout。保存报告区分每个进程的完成步数、回答 token、耗时和环境。不以这几个相关知识组推断普遍能力，不把本实验与同成本 SFT 作未经运行的优劣比较。

五份 float64 参数数组（actor、梯度、Adam两矩、reference）合计1,095,680字节，只是数组下限；激活、运行库、best和恢复副本另算，未测峰值内存。GPU只在课程中提供条件明确的迁移设计，本程序没有 GPU 分支、模型下载或 API 调用。

## 作者固定运行

固定运行保存在 `results/reference-v1/{main,resumed,checks}`。首次 main 和新进程恢复均完成，无运行失败、重试或追加训练。实际 129 次 backward/step；随机回答304份、608个token。12组检查通过，随后只做一次 `--verify-only` 保存核验，没有新增前向、采样、测试或 backward。

| 完成RL批数 | 验证算式正确数 | 验证算式回答NLL | 暖身练过的复制正确数 | 验证新数字复制 |
|---|---:|---:|---:|---:|
|0|6/16|0.668708|2/6|0/2|
|4|6/16|0.670659|2/6|0/2|
|8|6/16|0.692831|2/6|0/2|
|12|6/16|0.715190|2/6|0/2|

48个四回答组中29个奖励有差别，116份回答的优势非零；24次更新都改变了actor。首步参考KL为0，RL的Adam刚初始化，梯度范数0.020503697，说明本次确实观察到奖励推动更新。首步loss约为零不代表没有梯度：同长度回答的组内优势和为零，但不同回答的log probability导数不相同。

验证正确数没有提高，NLL逐次变差，原规则选回第0批的暖身模型。起点的复制能力本来就只有2/6，不能把另外四题称为RL造成的新遗忘。测试只对去重后的一份模型评一次：算式6/16、未练数字复制0/2。这里观察到了参数更新和精确恢复，没有观察到验证改善。所有正式采样回答都长2项、以EOS结束；构造的非法/截断例只属于结构检查，不是假装发生过的训练日志。

主要证据为 `main/report.json` 的逐轮记录、`checks/selection-before-test.json` 的测前选择，以及 `checks/final-report.json` 的12组检查/成本/原样测试回答。训练输出与源码身份的完整清单另交维护目录；本目录三段入口不会重读旧实验测试集。

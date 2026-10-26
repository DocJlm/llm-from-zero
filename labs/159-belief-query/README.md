# Lab159：信息足够后再回答

三只盒子的数量分别为1、2和“0到2”，总量须不超过4。你已经会加法，却还不知道最后一只究竟有几个；多算几遍1+2并不能决定合不合格。查询第三只得到2后，才有依据回答不合格。

这个原创实验让每只盒子只取0、1、2，开始给闭区间，查询才揭示真实值。完整条件是总量不超过T且指定盒子的数量不少于K。独立评分把“答案碰巧正确”与“观察足以证明答案”分开，所有缺失、UNKNOWN和截断都保留在分母。

当前可运行内容包括完整数据、四种解析策略、逐token事件/两类预算、独立世界枚举评分与项目外重算包。没有加载Seed权重或训练神经网络；CPU至多GPU的完整扩展见[训练设计](TRAINING_DESIGN.md)。数据与事件细节见[合同](CONTRACT.md)。

## 数据在哪里

`data-v1/full`包含train4096、validation512、test512、length_ood256、combination_ood256，共5632题。每个划分的`inputs.jsonl`是公开输入，`worlds.jsonl`是真实世界，`groups.jsonl`仅供研究分层；后两者不能送进策略。`diagnostic`的80题是完整数据原行子集，`interventions`另有24对48行。

先枚举2748473个规范家族候选，再按seed17和固定配额选不同家族；每个划分四分之一初始可证明，真值正负各半。行排列和名字变化不跨划分泄漏，但不是所有语义等价题都已去重。常规n=3–5，长度OOD为6，组合OOD至少三只[0,2]盒，二者难度并未强制匹配。

## 运行一次

在本目录使用Python标准库，输出目录必须尚不存在：

```powershell
python -B test_belief.py
python -B belief_cli.py reference --inputs data-v1/diagnostic/test/inputs.jsonl --worlds data-v1/diagnostic/test/worlds.jsonl --out run-new
python -B belief_cli.py score --inputs data-v1/diagnostic/test/inputs.jsonl --worlds data-v1/diagnostic/test/worlds.jsonl --responses run-new/responses.jsonl.gz --out score-new.json
python -B generate_data.py --seed 17 --out data-new
```

默认条件是minimax、查询上限6、总输出256、无思考段。`--strategy ordered/all/guess`切换参照；`--query-budget 0`限制新观察；`--thought-mode bounds --thinking-token-budget 16`每步先列可见界限。独立评分时必须传入与请求相同的这些参数，不能让响应自己决定采用哪套预算。

minimax只根据可见状态选择使最坏查询数最少的盒子。ordered逐行查询到可证明；all坚持查完模糊盒子；guess固定答PASS。后两种故意展示过度查询和盲猜。minimax的最坏界限最优，不保证所有世界分布下平均成本最优。

## 已得到的参照结果

完整5632题在minimax、查询6、无思考条件下全部通过独立有依据评分。四种负对照各5632行——错误最终答案、伪造观察/输入、缺终止记录、条件篡改——均为0通过。这是规则任务的解析参照正确性，不是模型学会了任务。

下表来自同一80题诊断集，均未删失败题。token数是脚本交付动作流；不表示神经生成计算。

| 条件 | 有依据完成 | 真值答对 | 查询总数 | 脚本token总数 |
| --- | ---: | ---: | ---: | ---: |
| minimax，查询0 | 20/80 | 20/80 | 0 | 240 |
| minimax，查询1 | 38/80 | 38/80 | 60 | 420 |
| minimax，查询3 | 72/80 | 72/80 | 126 | 618 |
| minimax，查询6 | 80/80 | 80/80 | 138 | 654 |
| ordered，查询6 | 80/80 | 80/80 | 151 | 693 |
| all，查询6 | 80/80 | 80/80 | 226 | 918 |
| guess，查询6 | 10/80 | 40/80 | 0 | 240 |
| minimax＋BOUNDS，思考16 | 38/80 | 38/80 | 102 | 1484 |
| minimax＋BOUNDS，思考64 | 80/80 | 80/80 | 138 | 2180 |

guess碰巧答对40题，却只有10题的初始信息足以支持PASS。20题初始可证明也不是猜测基线全能答对：另一半应答FAIL。BOUNDS参照把已有区间写出来会消耗更多输出；这不说明真实模型写思考必然无用，只说明本例不能凭长解释获得新的隐藏值。

完整24条件结果在`references-v1/diagnostic/summary.json`，包括五档实际行为相同的guess。八对同观察反真值任务中，解析查询都取得证明；无查询固定猜测真值8/16、有依据0/16。四对预算干预左侧UNKNOWN、右侧取得证明，所以语义答案变化为null，不把缺完整二元答案记为“没变”。

## 来源与边界

任务、数据、代码和表格为本项目原创，沿用[项目许可](LICENSE.md)。Seed1.6自适应思考与Seed1.8工具/完成证据提供教学动机，没有复制其基准题库、模型权重或生成日志。

19个测试方法覆盖3600个两盒子状态的独立判定/查询树、81档思考与总预算组合、计费/观察/真假/缺失/来源等边界。全量数据、24条件和包外重算另留记录。当前内存Session不支持持久中断恢复；完整SFT/可选RL/恢复/GPU是明确设计，不声称已经训练完成。

源码数据包在`portable/belief-query-reference-v1.zip`。解压后可用相同命令运行；`python -B verify_package.py`核包内文件摘要。它提供环境真值便于复核，策略接口仍只接可见状态，不构成安全沙箱。

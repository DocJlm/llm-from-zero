# Lab86：让手写提议经过真实的有限工具

用户只要求查C01，再按卡片计算一步。这个实验把提议、准入、实际执行、观察和最终答案分开保存。34个作者场景包含70条完整原文；T34执行两个独立流程，因此参考运行共有35个run、73份原文副本。

提议和最终答案都是作者编写，查卡与算术由本地Python函数真实完成。没有请求模型、SDK或收费API。模拟时间和故障注入用于检查状态分支，不是网络延迟或模型抗注入实测。

## 运行

Python3.11以上，在仓库根目录运行。已有项目venv可直接复用，不需要重新创建。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r labs/86-limited-tools/requirements.txt
.\.venv\Scripts\python.exe -X utf8 -B -m unittest discover -s labs/86-limited-tools -p test_replay.py -v
.\.venv\Scripts\python.exe -X utf8 -B labs/86-limited-tools/replay.py --out labs/86-limited-tools/results/my-first-run
```

macOS/Linux对应命令：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r labs/86-limited-tools/requirements.txt
.venv/bin/python -X utf8 -B -m unittest discover -s labs/86-limited-tools -p test_replay.py -v
.venv/bin/python -X utf8 -B labs/86-limited-tools/replay.py --out labs/86-limited-tools/results/my-first-run
```

参考记录来自Windows/Python3.13.7/jsonschema4.26.0，未以它声称Linux/macOS也已执行。`-X utf8`明确终端文字编码，`-B`不生成Python字节码缓存。`--out`必须完整且只能出现一次，目标目录必须尚不存在；再次运行换名字，保留旧结果。退出0表示完成场景处理，不表示所有答案正确。

## 输入和程序职责

| 文件 | 看什么 |
|---|---|
| task.json | 任务只允许C01/card-v1和两个工具，另有流程预算 |
| cards.json | 两张原创固定卡；C02存在，但本次任务不允许读 |
| parameters.json | 两工具参数Schema；与课程候选逐字一致 |
| answer.schema.json | 复用Lab85的七字段答案结构，答案证据另检查 |
| fixtures.jsonl | 完整原始提议、独立故障环境及逻辑时间控制 |
| expectations.json | 作者事先给定的预期；仅测试/读者对照，执行器不读取 |
| replay.py | 固定函数、执行器、重放驱动器及输出CLI |

程序对task/cards/两份Schema检查固定SHA。这个机制用于发现实验条件变化，不是防止有人同时篡改代码与文件的安全签名。要改任务，先复制实验并重新设计合同、预期和身份，不能只改一个卡片数字而沿用旧验收。

`get_course_card`只查内存目录，不把卡号拼成文件路径。`gradient_step`只按平方距离计算`2*(initial_w-target)`及一次更新，无表达式解释器或任意代码执行。当前函数是只读与纯计算，不能由此推出分布式写入“恰好一次”保证。

## 先看五组对比

1. T01与T13：前者真实算出梯度4、参数4；后者初值50通过数值范围，却与查到的卡不符，计算不执行。
2. T08与T10：请求C02在准入阶段被拒，函数没读取它；缺失C01的场景已进入函数，实际查表返回card_not_found。
3. T14与T15：同ID同参数复用原结果，不新增执行；同ID不同参数冲突。T16只改变键序和空白，可复用；数字1与1.0不保证同一规范化身份。
4. T19与T22：前者开始前没有时间，未启动；后者函数真的返回了，但故障驱动器模拟结果丢失，应用只能记录未知并停止。
5. T30与T31：捏造batch8会被材料检查拒绝；数字正确而说明写“5−3=4”，仍需人工看算式，程序不会记成完全正确。

同一run的重复拒绝也保持原结论。例如，先因没有查卡被拒的计算提议，查卡后用同一ID重放，仍复用那次拒绝；要表达新的尝试，需要新ID。缓存只在一个Runner内，T34两次独立run各自执行，不共享结果。

## 输出怎样读

`results/reference-v1/report.json`为本次真实运行汇总。`sources/`保存执行程序和实际输入副本；`raw/<run-id>/`保存未解析原文；`cases/`保存事件、状态、预算和次数；`fault_diagnostics/`保存教学故障控制，以及未知场景下实际被模拟丢失的返回。最后一类内容不进入应用观察或答案检查。

事件中的admission只说明准入，execution区分not_started/succeeded/failed/unknown。replayed表示本次复用了原记录，execution_id沿用旧执行；不能看到两条succeeded记录就推断工具体运行两次。final不是工具，它的execution保持not_started，检查进度在answer_checks_completed。

参考运行的观察：

| 流程终态 | 数量 | 含义 |
|---|---:|---|
| needs_human_review | 6 | 自动字段/证据检查通过，文字语义待人工 |
| awaiting_final | 19 | 输入轨迹结束，但没有交付最终答案 |
| budget_exhausted | 4 | 新提议或执行不能再开始 |
| execution_unknown | 3 | 已启动但应用未取得可用结果，停止后续 |
| answer_rejected | 3 | 最终答案证据或内容不符 |

处理了60条提议，另13份原文保留但未进入处理。适配层启动32次，工具体实际调用31次、正常返回29次，应用收到并接受26份新成功观察，复用2次。一次注入异常发生在工具体之前，两次真实查表以缺卡/缺版本错误结束，三份真实返回被模拟为应用未知；这些差别解释了为什么次数不同。

这不是模型效果排行榜，也不是35次独立随机试验。全部deliverable=false，human_review=not_checked；即使正常流程也没有把非空calculation当作已核对正确。

## 时间和故障边界

默认最多处理6条提议、启动2次执行，逻辑流程截止5000ms、单次截止1000ms。到达截止时刻即无剩余预算。调用前单次预算为0时不启动；已经启动后返回时达到单次或总截止，则把观察记为未知。

before_step_advance_ms与simulated_call_duration_ms仅前移教学时钟，没有sleep或真实网络请求。measured_wall_ms是本次Python重放过程读数，单独存放，不是模拟的1001ms，也不是可泛化的工具性能基准。没有实现操作系统级线程中断或外部服务取消。

lose_result_after_body先真实运行函数，再模拟无法交付；它能检查“未知后不盲目继续”的分支，不能证明真实网络永远正确识别超时。注入删除指令的T32只证明本执行器拒绝未允许的工具，不能证明任何模型不会受提示注入影响。

## 检查范围

六组unittest首次全部通过：固定预期与原文、直接函数边界和落盘先后、ID/来源绑定、预算与未知、答案与人工边界、CLI不覆盖和输出身份。测试还检查了截止999/1000/1001、错误工具返回身份、跨run隔离及最终答案不能拼接错误查卡ID。

这些检查没有覆盖真实服务协议适配、流式拼接、并行调用、持久化恢复、外部写操作或模型任务成绩。独立审阅尚未完成；当前记录是作者实现和检查，后续整书审校继续保留这一缺口。

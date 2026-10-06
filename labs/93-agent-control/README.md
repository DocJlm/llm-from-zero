# Lab93：多走几步以后，怎样让过程停得下来

配套课程：[《多走几步以后，怎样让过程停得下来》](../../docs/zh-cn/course/15-applications/agent-control-loop.md)；[运行入口](replay.py)。

甲组已经更新几次？控制器可以先找记录、读正文，再接收最终回答。它也可能反复读取同一条记录，或在工具返回丢失后还想继续。这个实验把每次提议、执行、观察、计数与终态分别保存，检查过程是否按约定停止。

默认处理67个作者给定场景和3个固定代码工作流。模型、分词器、网页服务都不参与；真实执行的是两个有限的本地查表函数。作者给定的下一步不能当作模型自主选择工具，程序运行成功也不能当作模型任务准确率。

## 运行

使用Python3.13及jsonschema4.26.0。已有相同环境可直接使用；需要新环境时：

```powershell
python -m venv .venv-agent
.\.venv-agent\Scripts\python.exe -m pip install -r labs/93-agent-control/requirements.txt
```

requirements固定直接依赖版本，不声称锁住所有平台的间接依赖。实际执行环境记录在报告中。所有命令从项目根目录运行：

```powershell
.\.venv-agent\Scripts\python.exe -X utf8 -B labs/93-agent-control/test_controller.py --report research/my-lab93-tests.json
.\.venv-agent\Scripts\python.exe -X utf8 -B labs/93-agent-control/replay.py --output labs/93-agent-control/results/my-run
```

报告文件/输出目录必须尚不存在。失败会保留已写产物，换一个新名称重试；程序不覆盖旧实验。默认CLI先校验实现前已冻结的输入及六个来源身份，然后运行作者场景、固定工作流与20个独立的输入变更诊断。

## 找记录与读正文是两件事

资料沿用Lab90原创toy corpus的T01–T11。AC01/02/03对应原Q01/Q03/Q08，分别处理甲组实际次数、丙组未记录次数，以及限定资料里没有的番茄问题。T01里的8次是既有教学记录，不是这次新训练产生的日志。

- `find_next(query)`在当前允许集合中按原文字面子串匹配，再按doc_id顺序逐条返回候选。每个query有自己的游标；相同参数的新调用可以得到下一条记录。
- `read_record(doc_id, revision)`才返回正文并建立E编号。不存在、版本不符、无权限都返回unavailable，不能拿候选编号当已经读过的证据。

actor权限来自应用固定配置，提议不能自行改组。当前只是离线允许视图检查，不是线上身份认证。资料文件作为教学输入本身可以查看；它并未用加密保护不同角色的数据。

控制器把后台游标与接受的游标分开。S67里工具体已经前移游标，但作者故障设置模拟丢失返回，应用没有接受那条观察，因此以execution_unknown停止。后台诊断保存实际发生的内容，但不进入下一模型可见消息或引文检查。

## 先看三个不同结论

`stop_reason`回答“为什么停止”；`final_check`回答“最终提议的机械检查到了哪一步”；报告中的`author_review`再说明作者对这些已知示例的语义判读。

`final_submitted`不等于任务答对。S48提交的JSON和引文均可定位，却把下次80次计划写成已经完成80次。控制器保留needs_support_review，报告层再应用冻结的作者判读。这个判读不是独立审阅、自动裁判或模型测评。

所有默认run的deliverable保持false。没有处理final时，机械检查为not_checked；引文等不合格时为rejected。缺资料或明确未知可以是合理回答，仍要按问题和实际取得的材料判断，不能把非空文字统一算成功。

## 步数、工具次数与重试分开计数

默认最多8次决策、6次工具attempt、每操作1次显式重试，连续3次没有内容进展停止。响应/请求/观察还有各自字节限值；字节不是token。

第8次决策可以提交final；第8次仍未终止才触发decision_budget。第6次工具attempt之后仍可final，第7次新工具提议才因tool_budget不启动。失败和无效提议也消耗决策，工具体前的适配错误消耗attempt但没有body call。

同ID同规范请求只重播确定结论，replays增加而attempt不增加。同ID换参数是冲突。重试需要新ID和retry_of，目标必须是同参数的明确暂态失败；已执行但结果未知时不自动重试。输入场景间不共享缓存，S08与S11刻意使用同一个call_shared检查隔离。

内容进展指新发现记录、新接受的正文证据或第一次确认某query遍历结束。新日志、ID、耗时和重复相同证据不构成进展。S05的重复find_next依次找到不同记录，S06/S07的重复end/read则会停。

## 逻辑时间与真实时间

离线输入中的before_decision_advance_ms、decision_duration_ms、tool_duration_ms只推进逻辑时钟。程序不sleep，也不模拟成“测得的工具延迟”。逻辑run限5000ms、单工具1000ms，到达截止即没有余量；S25恰好1000ms不接受晚结果，S64在4999ms仍能提交final。

报告的wall_seconds才是这次本地代码的实际耗时，和logical_elapsed_ms分栏。它不证明远程请求可以被及时取消，也不包含模型推理。

逐run的wall_seconds从处理事件开始计时，不含控制器创建、输入加载和产物导出；顶层wall_seconds包含快照、运行与导出。汇总的consecutive_no_progress只是各run结束时连续无进展值的相加，不能读成全部无进展步骤数；logical_elapsed_ms的合计也是各作者逻辑时钟的相加，不是实测总延迟。判断卡在哪里应回看逐步记录。

## 可以查看的产物

`report.json`列出70个run的终态、计数、作者判读和其他产物的字节/SHA；它不把作者失败变体的平均值称作模型准确率。

每个`runs/Sxx`或`runs/Wxx`内：

- `raw/`保存完整原响应，即使它因为此前已停止而未被处理。
- `requests/`保存真正登记发送的完整两消息数组；请求超限的未发出候选只在run诊断中单列。
- `tool-returns/`保存实际交付到控制器的返回；模拟丢失而未交付的内容只在fault_diagnostics中保留。
- `run.json`保留每步前后计数、请求/返回绑定、证据、引文区间、执行与接受状态。fault_diagnostics是维护信息，不是模型可见状态。

`inputs/`是179份冻结输入及freeze副本；`source-snapshots/`保存六个采用源文件；`code/`保存此次程序。引文位置指原JSON解码text字段内的码点/UTF-8区间，并保留原字段pointer，不是整个JSON文件的字节位置。

SHA只验证相对固定可信清单的字节身份，不是签名。已有输入冻结记录保留在research中，不能通过重算客户端自报SHA获得工具权限。

## 哪些文件参与决策

`protocol.py`负责原始字节/JSON规则；`inputs.py`核来源与输入；`controller.py`管理状态、两工具、停止和固定策略；`replay.py`导出产物并在报告层附加作者判读。

控制器上下文不含expectations/manual-reviews/workflow-golden。固定策略根据实际接受的find结果选择下一read，不按golden文件回放。W01/W02复制第一条正文并提示范围，W03如实说明没有字面匹配；这是固定代码路径，和67条作者轨迹分别标注。

20个非法输入诊断每次只改独立内存副本，原文件不变。生产加载始终检查冻结字节，诊断才对变更后的内容层检查具体拒绝原因。

## CPU、单GPU与多GPU生成设计

`generation-design.json`另外固定三个原任务、两条件、seed0，共6个模型run：G-W先由代码找/读后只让模型提交final，G-A由模型逐步提议动作。两条件使用相同query_hint、资料、模型、计数/token最大额度，同时记录实际用量；调用数不同，不声称算力完全匹配。

设计沿用固定revision的Qwen3-0.6B，CPU FP32/两线程/batch1，greedy且不自动重试。每次保存完整chat template、输入/输出IDs、未修补响应与停止原因；操作窗口8192、输入cap7680、单次输出至多512、累计新token至多4096。当前CLI没有生成适配器，也没有加载权重/分词器。

未来实跑与离线逻辑时钟分开：两种条件都设计真实run至多30分钟，单次模型请求至多5分钟或实际剩余时间较小者，本地查表工具仍是1秒。它们是最大允许预算，不是预期速度或服务承诺；需要实际适配器记录超时、晚响应与取消结果。

单GPU另记真实卡、dtype、同步计时和显存，BF16作为独立变体。多GPU按整个task×condition×seed的run分片，串行工具链留在同一worker；合并时保留失败/缺失，不静默重发。本实验没有GPU性能、模型质量或云费用实测数字。

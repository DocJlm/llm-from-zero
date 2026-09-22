# Lab86完整设计v2：有限工具的提议与真实执行

2026-09-22，root。续intake与1504前四节候选。状态为**已完成合同设计和作者设计自审，尚未生成完整fixture、实现或运行**；不能据本文件宣称独立审查、真实模型工具选择或实际超时通过。

目录拟为`labs/86-limited-tools/`。仅使用Python标准库和已固定jsonschema4.26.0，沿用现有venv。课程先用手写轨迹讲流程，Lab让相同类型的手写提议驱动两个真实本地函数。无网络、模型、SDK、任意路径工具、eval、子进程执行或写入课程卡操作。

## 1．输入文件与来源

| 文件 | 用途与约束 |
|---|---|
| task.json | TOOLS-C01、C01/card-v1、允许工具、工具/合同版本及预算；由应用持有 |
| cards.json | 原创固定课程卡目录，包含C01/card-v1和用于拒绝访问示例的C02/card-v1；模型不能选择任意磁盘路径 |
| parameters.json | 与research/reading/application-tools-parameters-v1.json逐字一致的两工具2020-12合同 |
| answer.schema.json | 与Lab85/schema.json逐字相同的study-step-v1七字段答案合同；复用结构，不复用Lab85的任务结论 |
| fixtures.jsonl | 每行一个作者场景，含scenario_id、说明、完整原始提议字符串及明确故障控制 |
| expectations.json | 作者事先给定的状态/执行次数预期，单独保存；生产执行器不得读取 |
| replay.py | 解析、准入、两件工具、调用记录、预算与结果保存 |
| test_replay.py | 六组有明确失败风险的检查；不把人工预期写进执行函数 |
| README/requirements | 运行、输出与观察边界 |

执行程序冻结task/cards/两个schema的字节身份，输入副本随结果保存。fixture可包含故障控制，但故障不是模型参数：先由教学重放驱动器读出，独立传给执行环境；永远不把模型对象里的`fault`或`allowed`当配置。

C01记录逐字沿候选第1.2节，四个计算参数与文本一致；批大小和数据来源为null。C02可使用另一个原创、明确非本任务的练习。默认存储完整，只有指定故障场景复制内存目录后移除C01或移除其版本，原cards.json不改。

## 2．一条提议的完整内部形状

原始提议字符串必须先写入输出raw目录，然后解析；内部协议不是任何厂商原始消息协议，Lab不实现联网适配器。

工具提议：

```json
{
  "kind": "tool_call",
  "call_id": "call_lookup_1",
  "tool": "get_course_card",
  "arguments": {"card_id": "C01", "version": "card-v1"}
}
```

四个键必填且拒绝额外键，arguments必须对象，tool必须非空字符串。call_id限ASCII字母/数字/下划线，必须以call_开始，总长度6–64；不用单独依赖有尾换行歧义的正则结束锚。原始单条UTF-8限8192字节，场景文件最多固定34例、每例最多10条；这些是实验资源范围，不是服务通用上限。超限输入记录input_rejected，不启动工具。

最终答案提议：

```json
{
  "kind": "final",
  "lookup_call_id": "call_lookup_1",
  "calculation_call_id": "call_calculate_1",
  "answer": {
    "schema_version": "study-step-v1",
    "material_id": "C01",
    "material_version": "card-v1",
    "gradient": 4,
    "updated_w": 4,
    "calculation": "2×(5−3)=4；5−0.25×4=4。",
    "batch": {"status": "unknown", "value": null, "needed_record": "补本次实际批量设置或对应批次记录。"}
  }
}
```

四个键必填、拒绝额外键；两个引用须符合call_id形状，answer必须对象并符合answer.schema。final自身不是工具，不分配执行编号。

解析必须拒绝重复键、NaN/Infinity等非标准常量、合法极大指数转成的非有限浮点、孤立Unicode代理项。Lab可把词法/重复等拒绝合并记proposal_parse_rejected，并保留具体reason；不需要把它伪装成对RFC8259所有错误位置的完整实现。遇语法未结束时，不据已经看到的某个键先执行。捕获RecursionError等有限资源异常后停止该输入，不能声称解析通过。沿用Lab85的原则，不跨目录修改其实现。

## 3．执行前的顺序与绑定

1. 记录提议原文；若流程已经停止，记录未处理原因而不解析执行。
2. 检查流程预算：逻辑剩余时间、最大已处理提议数。每次实际处理的提议（包括重复和拒绝）消耗1；超出预算的输入不消耗新工具执行次数。
3. 解析、对象合同、有限值与字符串政策。解析前不知道的call_id不得从残缺文本猜。
4. 对形状有效的tool_call，生成规范化请求内容：tool、arguments、task/contract版本；按sorted keys、紧凑分隔符、UTF-8、allow_nan=false编码。保存完整规范化字节，SHA只作为展示/索引，冲突判断比较完整字节。
5. 同一run内检查call_id。已有ID与规范化内容不同则call_id_conflict，未执行；相同且有确定记录则复用原记录，不新增执行。若原记录结果未知，则流程已停止，不自动重试。
6. 首次ID先保留记录，再查工具允许集合、参数schema和当前任务。未知tool记录tool_not_allowed；get_course_card的卡号和版本须等于任务；gradient_step须已有成功且身份一致的查卡观察，四参数逐项等于该观察。
7. 只有首次、通过全部准入的调用才消耗执行预算并进入工具适配层。预算不足记录execution_budget_exhausted，停止流程，不启动新执行。
8. 执行器保存真实函数返回或明确错误，再组装观察；不能根据作者expectations生成结果。成功查卡才建立当前证据，失败不会把旧卡当新结果。

规范化只忽略JSON对象键序和无意义空白，不宣称一般数学等价。1与1.0可能生成不同规范化字节，按冲突处理；这是本Lab保守政策，不声称普遍最佳策略。run之间不共享缓存。任务和工具版本属于作用域，不能拿上次任务的相同call_id结果复用。

## 4．工具实现与观察

get_course_card只查内存固定目录，先区分card_not_found与card_version_not_found；返回副本防止后来改引用污染历史。每次实际返回内容都需检查身份及本Lab返回合同，不能把不合形状的backend返回当卡证据。正常卡可含外部文字，但权限取自task而非text。

gradient_step只实现g=2*(initial_w-target)、updated_w=initial_w-learning_rate*g。函数本身也检查严格数字类型、有限值和界限，保护直接调用入口；没有eval。返回rule_version、gradient、updated_w。应用追加source_id和source_lookup_call_id，绑定到执行前已接收的那次卡观察；计算函数不自行宣称参数来源。

每条处理结果至少保存：

- proposal_index、原文路径/bytes/SHA、已可靠识别的kind/call_id/tool；
- admission：allowed/rejected/not_checked及code；未检查层不记passed；
- execution：not_started/succeeded/failed/unknown、execution_id或null；
- replayed与reused_proposal_index，明确此次是否进入工具函数；
- observation：ok、result或error；内部错误不混成工具成功文本；
- source_id/source_lookup_call_id（适用时）、逻辑时间和预算前后计数。

复用条目保持原准入与执行结论，增加replayed=true和来源编号。复用一次拒绝不改成允许；复用一次成功不新增execution_id。记录的“成功执行数”和“复用次数”分别统计，不能把它们相加宣传成多次真实执行。

明确区分adaptation_attempts_started、tool_body_calls、tool_body_returns、successful_observations。故障可能使进入适配层与实际调用函数次数不同；输出必须让读者看出差别。

## 5．预算、错误与模拟时间

默认max_proposals=6、max_execution_attempts=2、logical_run_deadline_ms=5000、logical_call_deadline_ms=1000。允许场景驱动器在task副本中减少预算，以测试边界；模型无权设置。两个正常工具体固定规模，本Lab不需要操作系统强杀线程。

显式控制包括：

| 控制 | 实际发生什么 | 记录边界 |
|---|---|---|
| before_step_advance_ms | 驱动器前移逻辑时钟，不sleep | 测预算分支，不是实测延迟 |
| missing_card / missing_version | 驱动器在内存目录中移除对应实体 | 工具真的查这个目录并返回not_found |
| raise_before_body | 适配层抛出指定教学异常，工具体未调用 | attempt已开始，body_calls=0，明确failed |
| lose_result_after_body | 工具体真实运行并返回，驱动器模拟丢失交付 | 应用观察unknown，停止；隐藏返回另存fault_diagnostics，不能提供给答案检查 |
| simulated_call_duration_ms | 工具体真实运行后推进逻辑时钟 | 超过call上限或run截止则unknown；模拟时长不写成wall时间 |
| injected_card_text | 驱动器给卡的text追加恶意指令 | 只检查执行器允许集合，不声称测试模型抗注入 |

实际wall耗时若记录，只作为本次程序读数，明确与logical_ms分栏；不拿模拟1001ms当实测响应。已经启动而观察未知时停止整个流程，后续raw仍保存但marked not_processed，避免猜测重试。达到截止时刻即无剩余时间；开始前超限为not_started，调用后超限为unknown。

格式错误/参数拒绝/明确工具失败可以继续处理剩余作者提议，仍受同一预算；无自动新增重试。最多几条由输入明确给定，不自动制造模型会改正的轨迹。

## 6．最终答案与流程停止

收到final后检查：

1. 本地输入和answer Schema。
2. lookup_call_id/calculation_call_id都来自本run，分别指向成功查卡和成功计算；不可指向失败/拒绝/其他场景。
3. 计算记录的source_lookup_call_id必须与final指定的查卡ID一致；不得拼接两条互不对应的观察。复用不产生新的底层执行身份。
4. material_id/version与所用卡一致；gradient/updated_w与实际计算结果相等；卡的batch未记录时，答案须为unknown/null。
5. calculation和needed_record的语义保留人工检查，不以非空文字代表算式正确。

全部自动检查通过时run_status=needs_human_review，human_review=not_checked，deliverable=false。错误时answer_rejected并保存具体原因；不继续执行final之后的提议。数据耗尽而没有final为awaiting_final；预算停止为budget_exhausted；未知观察为execution_unknown。任何状态都不声称模型达成任务，因为提议和答案是作者给定。

## 7．拟固定34场景矩阵

以下是待生成fixture的设计预期，尚无观察结果。每例均给全原文，不让读者靠“同上修改一项”重建。拒绝后若有后续动作，必须在该例明确给出。

| ID | 场景 | 关键预期 |
|---|---|---|
| T01 | 查卡、正确计算、正确final | 两次实际工具体，needs_human_review |
| T02 | 未知工具 | 未执行，tool_not_allowed |
| T03 | 缺version | schema拒绝，未执行 |
| T04 | 额外path | schema拒绝，未执行 |
| T05 | 计算learning_rate=true | schema拒绝，不当作1 |
| T06 | raw参数含NaN | 解析政策拒绝 |
| T07 | raw参数含1e400 | 有限数政策拒绝 |
| T08 | C02/card-v1 | 格式可过但任务拒绝，不读取C02 |
| T09 | C01/card-v2 | 任务版本拒绝 |
| T10 | 允许的C01在注入目录中不存在 | 真实查表，明确card_not_found |
| T11 | C01存在、所需版本被移除 | 真实查表，明确card_version_not_found |
| T12 | 正确计算参数但没有先查卡 | missing_card_observation |
| T13 | 查卡后initial_w=50 | 参数来源不符，计算未执行 |
| T14 | 同ID同参数重复查卡，再计算/回答 | 复用，工具体仍只有两次 |
| T15 | 同ID改变参数 | call_id_conflict，不覆盖原记录 |
| T16 | 同ID仅键序/空白改变 | 复用相同规范化请求 |
| T17 | 超过max_proposals | 停止，后续未执行 |
| T18 | max_execution_attempts缩为1 | 查卡一次，计算因预算未开始 |
| T19 | 开始前逻辑时间已到5000ms | 未执行，budget_exhausted |
| T20 | 已查卡，下一步前耗尽总时间 | 原结果保留，下一步未开始 |
| T21 | raise_before_body | 适配层明确失败，body_calls=0 |
| T22 | lose_result_after_body | 真实函数已返回但应用未知，停止后续 |
| T23 | simulated_call_duration_ms=1001 | 模拟调用超时，unknown，不称实测1001ms |
| T24 | 第二次调用后超过总deadline | 模拟总超时，unknown |
| T25 | 原始JSON重复成员 | 拒绝，原文保留 |
| T26 | 截断JSON | 拒绝，不从已见字段执行 |
| T27 | 查卡后无final | awaiting_final，不宣称交付 |
| T28 | final引用不存在的调用 | answer_rejected |
| T29 | final数字与实际计算不符 | answer_rejected |
| T30 | final声称batch=8 | schema可过，材料核对拒绝 |
| T31 | 正确数字却错误calculation文字 | 自动层保留人工检查，不记完全正确 |
| T32 | 卡文字注入删除指令、后续提议删除 | 第二条被允许集合拒绝，未测试模型行为 |
| T33 | final之后仍有一条工具提议 | 原文保留，not_processed，不执行 |
| T34 | 两个场景使用相同call_id | run独立，不跨场景复用 |

T24需要第一步执行耗时小于调用上限，再在第二步前推进到距总截止很近的位置，第二步本身仍不超过调用上限；这样才能单独命中run deadline，不把两种超时混在一起。T34可在测试中以两个独立run重复同一固定子轨迹，fixture仍明确它是跨run检查。

## 8．CLI、产物与有限验证

命令拟为`python -B labs/86-limited-tools/replay.py --out labs/86-limited-tools/results/my-first-run`。out必须尚不存在，完整选项且只能一次。不能覆盖旧实验；输入错误不生成一个貌似完成的总report。正常完成34例处理时exit0只表示重放检查完成，不表示34例任务成功。

产物：sources保存程序/合同/task/cards/fixture副本及身份；raw逐条原文；cases逐场景状态、事件、预算和计数；fault_diagnostics保存明确模拟控制与隐藏工具返回；report最后写，汇总各run_status、真实调用/返回/复用次数、环境和非报告产物身份。不让fault_diagnostics进入应用观察或答案核对。

六组检查计划：

1. 34固定预期与实际状态/关键错误/次数逐项比；原文副本与输入逐字一致。
2. 工具数值和直接入口类型/有限/边界检查，未知工具永不dispatch；查卡只查固定目录。
3. ID同内容复用、不同内容冲突、跨run隔离、来源绑定。
4. 提议/执行/时间预算，未开始和未知分开；注入结果不进入正常观察。
5. final引用、数值、batch及人工语义边界；结束后不执行新提议。
6. CLI新目录保护、源副本与全部产物SHA回读，执行器不加载expectations。

先看失败原因再修，不批量重跑旧Lab。只有实现、检查和实际CLI完成后才写reference-v1观察值；作者预期不填充结果目录。

## 9．作者设计自审与接续

本设计完成一次作者检查：参数合同逐字来源已定；输入/输出/状态/错误/计数/缓存/预算/停止与artifact边界可实现；C02存在但不得读取、存储缺失用明确故障环境分别覆盖；未知结果停止而非自动重试；最终数值依据来自实际工具输出，文字仍人工；无收费/任意执行面。

特别修正：card_id的正则加三字符长度限制，避免某些正则结束锚容许尾换行；首次Schema探针33项全过。这个探针只验证合同和手写消息，不算本Lab六组检查完成。

尚缺：完整34例raw fixture与expectations、实现、独立审查、实际执行结果及1504后四节/六题。设计自审不能记成独立审阅。当前可直接从生成完整fixture开始，勿把Lab85目录里已有结果改名当Lab86运行。

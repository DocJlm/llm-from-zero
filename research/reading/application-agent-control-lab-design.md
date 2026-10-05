# Lab93设计v1：让控制循环明确停止

2026-10-06。论文、工程文章、选定作者实现及相关Datawhale复读已完成，具体边界分别见本目录agent-control三组notes/ledger。本文是原创实验合同设计，**尚未闭合完整输入、所有原始响应、逐例预期和最终JSON Schema；尚无Lab93目录/实现/执行**。先完成这些输入并私有提交冻结，再实现，不能拿本设计表当已通过结果。

拟目录labs/93-agent-control。默认标准库加既有jsonschema4.26.0，不运行模型、分词器或网络工具。不能把作者轨迹称模型自主行动，更不能把逻辑时钟当真实工具耗时。1512的进程恢复/持久化、1513的一般提示注入与1514整应用交付不并入本实验。

## 1. 连续任务与资料身份

8e71e5已完整回读Lab90 corpus.json、actors.json、queries.json；d44792读Lab91完整README，4b46a4读Lab86的task/parameters/cards，e7ba9b读Lab91完整generation-design/response-schema。545df0的宽泛旧请求输出有截断，仅作路径定位，未登记新通读或全文审查；没有重跑旧检索、加载tokenizer或读取旧Lab全部实现。

使用Lab90原创toy corpus中T01–T11的原text/revision/allow_groups，固定投影排除T12空白、T13控制字符和T14长字符串压力材料。保存整个原corpus身份以及每条JSON pointer、字段原文与投影理由。不采用它的真实向量排名或qrels作新工具返回，不伪装成Lab90算法升级。

三个任务保持原问题不改：

| 新任务 | 原问题与来源 | 验收关注点 |
|---|---|---|
| AC01 | Q01：甲组的权重一共调了几轮？ | 实际8次；T03的下次80次不是已完成，T02是乙组 |
| AC02 | Q03：丙组到底完成了几次更新？ | T04明确没记次数，恰当说明未知可完成这次回答 |
| AC03 | Q08：怎样把番茄切成薄片？ | 当前限定库没有相关材料，不把一般常识输出当有据答案 |

这栏是研究/人工审核标准，不进入模型消息和控制器策略。保留Q01/Q03/Q08来源ID，新任务ID明确说明是新的控制流程实验。当前资料仍是作者toy文本，T01不是新真实训练日志；它与Lab86 C01的学习率0.25属于不同练习，不能混成同一运行。

actor从冻结任务配置取learner/visitor/teacher，模型不能通过参数改组。默认learner；T10/T11只对teacher可见。权限是固定离线快照，不声称动态认证或跨进程撤权已实现。

## 2. 两个只读工具

为讲清控制循环，工具采用可解释的有限查表，不再引入检索模型。动作名称/参数拟定如下，后续Schema逐字固定。

### find_next

参数只有query，1–32码点、非空且无首尾空白。按原text中的字面子串匹配，在允许集合中按doc_id升序遍历。每个query有本run内的游标，第一次从0开始；同参数的下一次新调用可返回下一记录。返回found时给doc_id、revision、游标前后和本次查询，不回完整text；返回end时给查询已遍历完标志，不增加游标。

这不是BM25或语义搜索，不声称能自动理解任意改写。查询“甲组”可发现T01/T03/T05；仅learner时不能返回T10/T11。明确使用前序状态，因此同参数重试不天然幂等：如果上一次结果未知，不能换ID偷偷前移游标后说重试同一观察。

### read_record

参数doc_id/revision，均受Schema和固定集合限制。通过身份/权限检查后返回原text、doc_id/revision与来源字段身份；不接受任意路径或URL。版本不符、不可访问和不存在对模型统一返回unavailable；维护诊断可保留原因，但不能回填到模型可见观察。已发现记录不自动等于已阅读，只有成功read形成可引用证据。

引用编号在本run第一次接收某个doc_id/revision/text身份后分配E01…；再次读取相同原件只复用同一证据编号。观察仍有自己的调用与返回身份。若返回内容与冻结原件不符，观察拒绝，不能形成新证据。

## 3. 决策响应与外层绑定

每次请求包含应用持有的task_id、actor视图、当前已用/剩余预算、全部已接受观察/证据和动作合同。模型只提议动作，控制器决定执行。无需要求输出长Thought，不把可见文字当内部真实推理。

工具提议拟为kind=tool_call、call_id、tool、arguments、retry_of五字段；retry_of为null或本run一个明确可重试失败调用。call_id采用call_前缀、ASCII字母/数字/下划线，总长6–64，拒绝额外键。参数不能出现scope/permission/fault/deadline等控制配置。

final提议拟为kind=final、answer；answer保留Lab91的status/claims/limitations形状及逐引用evidence_id/quote/occurrence。拟原字节复制该Schema并由新外层合同引用，不改旧Lab91。进入引文核验前，必须来自本run已接受的read观察；来源文本精确匹配只证明引用可定位，语义支持仍待审。

外层响应事件保存固定scenario_id、decision_index、response_to、finish、完整原始字节。response_to绑定本轮确切请求；不是从模型正文中猜。作者夹具冻结完整raw字节和明确事件；动态预算/观察参与请求生成，不能用期望结果反向生成请求。

只有finish=stop进入JSON解析；length/refusal/service_error保留不同状态，完整JSON也不能覆盖length。严格处理UTF-8/BOM、重复键、非有限数字、孤立代理字符、多对象/围栏/尾随文本和深度，沿用1503原则。原始字节先保存，所有拒绝都有层级和原因。晚到/错绑响应不能当成本次新决策。

## 4. 单run的状态与身份

状态至少包括：task/contract/corpus/actor身份、phase、决策编号、已处理提议、工具attempt计数、真实工具体calls/returns、重试计数、逻辑时间、每query游标、call_id注册表、已发现记录、已读证据、首次end查询、连续无进展计数、最后终态。

请求身份由上述模型可见状态的固定序列化字节产生，SHA是相对可信本地状态的漂移检查，不是签名或客户端授权。call_id登记的规范请求含task/contract/corpus/actor/tool/arguments/重试绑定。相同ID相同完整规范字节且已有确定观察时复用；相同ID不同内容拒绝，不覆盖旧记录。不同run永不共享ID缓存。

新call_id不会自动使同样操作成为新进展。进展定义为：新发现一条可见记录、首次接受一条新证据身份，或首次确认一个查询遍历结束。单纯新增调用ID/观察ID/日志行、消耗预算、重播旧证据、重复end或产生错误都不是进展。find_next相同参数若游标前移并返回新记录则有进展；read_record相同原件的新调用则无进展。

这一定义服务有限toy任务，不是所有真实环境的普遍进展证明。换查询可以探索不同范围，但即使规避无进展阈值，也仍受硬预算限制。

## 5. 拟预算与检查顺序

默认max_decisions=8、max_tool_attempts=6、max_retries_per_operation=1、max_consecutive_no_progress=3。每响应原字节8192，整组模型可见请求UTF-8字节32768，单工具可见观察字节4096；逻辑run时限5000ms、单工具1000ms。这里全部是教学合同候选值，冻结前检查正常路径是否容纳；字节不是token，不能声称对应任何模型原生窗口。

严格顺序：

1. 若已终止，仅保存后续夹具原件并记not_processed，不再解析、改游标、分配证据或执行工具。
2. 推进外层指定的逻辑时钟；无剩余run时间、决策次数耗尽或请求字节超限就停止，不取下一决策。
3. 保存完整请求并开始一次决策，计数在此增加；服务失败、截断、无效JSON和重复ID也消耗这一次。默认没有隐藏的自动模型重试。
4. 核外层响应绑定、结束状态和原始字节限，再解析和检查提议合同。格式失败反馈可进入下一次已冻结的作者提议，但不能自动凭空修补。
5. final走独立核验并终止；tool_call先查ID/权限/参数/重试资格。确定结果的同ID重播不增加tool_attempts；不同新调用才可能启动工具。
6. 开始工具适配尝试前核剩余工具预算和时间，预留一attempt。显式暂态故障若发生在工具体前，attempt已消耗、body_calls仍0；实际调用另计body_calls/returns。
7. 核返回与请求/资料/版本绑定、完整结果合同和时间，再接受观察、更新游标/证据及进展。发生已执行但结果未知则终止，不猜成功也不自动重试。
8. 最后核无进展阈值与剩余预算，确定下一请求或终态。到达deadline即无剩余；工具后超时为未知，不将晚到结果作为按时证据。

逻辑run/单工具时间由外层fixture驱动，不sleep、不开线程、不发网络。若工具真实体在实验中只查有限内存，真实墙钟另记仅说明本程序读数，不能证明生产服务取消及时。跨进程持久化或断点恢复留1512。

## 6. 重试与故障合同

只允许重试明确的transient_before_body失败，retry_of必须指向同run失败记录，tool/args/任务身份相同，且每operation至多一次重试。新的重试必须有新call_id，仍消耗决策和工具attempt；同ID重复只重播已知失败，不偷偷重新执行。

格式/参数/权限错误不是工具重试；下一决策可以提出修正后的新动作，但继续占决策预算。unknown_after_body不可重试，特别是find_next可能已推进游标。read_record虽然是只读，也按同一未知停止合同处理，避免把“可能可安全重试”假定成这个控制器已实现。

外层故障词表拟限定：before_decision_advance_ms、transient_before_body、exception_before_body、lost_result_after_body、simulated_call_duration_ms、wrong_return_call_id、wrong_record_revision、wrong_record_text。故障配置不是模型参数，不能由正文自行启用。原件不修改；故障诊断保存隐藏真实返回时不得把它放回可见证据。

重试、重复调用与回放是三种不同事件，报告分别计数。默认无反思模型；作者下一提议中体现的修正只叫“给定修正轨迹”。模型实验如果增加反思，必须新增显式调用/输入/输出预算，不能藏在工具内部。

## 7. 终态与人工验收

phase只取running/stopped，stop_reason细分final_submitted、final_rejected、decision_budget、tool_budget、request_bytes、logical_deadline、no_progress、response_binding_error、response_terminal_error、execution_unknown、input_exhausted。最终集合需与异常矩阵一次冻结，避免实现时随意新增语义。

final机械通过：final_check=needs_support_review；机械拒绝：final_check=rejected；没有处理final：final_check=not_checked。模型的answered/insufficient仅为提议，不把它改为控制器真实完成。所有默认输出deliverable=false。

独立文件manual-reviews.json只供报告/验收读取，不供controller的动作选择、停止谓词或工具。逐项记录问题是否回答、每条claim/引用是否支持、范围/未知是否如实说明、接受/不接受/不适用及理由。已知作者示例的作者判读不是独立审阅或盲评。任务AC02未知、AC03缺资料可以是合理结果；检索无匹配并不证明全世界无答案。

保留至少一例“机械通过但把计划80次当实际”的错误final：这能实际展示为什么程序停住、JSON合法、引文存在仍不能宣布完成。不能把手写失败/成功比例当模型准确率。

## 8. 实现前必须补齐的场景矩阵

以下是覆盖意图，最终编号、全原始请求/响应、每一步故障、预期计数与终态要另存完整文件。不是已执行清单：

| 组 | 必须保留的具体情形 |
|---|---|
| 正常 | AC01找甲组→读实际记录→final；AC02明确未知；AC03找不到资料→说明范围；visitor看不到资料 |
| 进展 | 同query连续find_next获得不同记录；find_next到end后再调用；相同原件不同call_id重复read |
| ID | 相同ID相同参数复用；相同ID换参数冲突；对象键序/空白变化但规范内容相同；跨run同ID不复用 |
| 失败/恢复 | 暂态在body前失败→合格retry；同ID失败回放不执行；retry_of不存在/换参数/超次数；已执行未知后不再调用 |
| 预算 | 第8次决策允许、第9次不处理；第6次attempt允许、第7次不启动；逻辑时刻等于deadline；单工具超时；无进展第3次终止 |
| 协议 | 重复键/NaN/1e400/布尔当整数/未知tool/额外控制键/半截JSON/length完整对象/拒答/服务错误/错绑response_to |
| 观察 | 错call_id、错revision、文本漂移、无权read、读了新记录但未接收观察不得引用 |
| final | 提前final、未知EID、引用find结果而非read证据、不存在quote/occurrence、合法引文但错误结论、最终后仍有动作、未给final输入耗尽 |
| 输入结构 | 配置非正/布尔预算、重复scenario/call约束、坏来源SHA、坏投影、未知fault字段、raw缺文件、读取越界路径 |

不能为每一组只写一个概括占位后宣布输入冻结。应选择可解释、有限的全例矩阵，逐例手算核心计数；非法配置拒绝属于输入校验，不伪装为工具执行失败。

## 9. 固定工作流与模型路线的对照设计

固定工作流以同一允许资料与两工具完成既定找/读顺序，动态决策可以选择下一动作。默认离线重放只说明两类控制路径，不证明模型选路能力；各自产物要标出动作来自代码策略、作者夹具还是实际模型。

模型对照另冻完整消息和运行条件：候选沿用Lab91固定Qwen/Qwen3-0.6B@c1899de289a04d12100db370d81485cdf75e47ca作为入门可选对象，权重预期身份来自既有manifest；执行前重新核实际文件，当前不加载。不能把既有Lab91消息、token数、报告挪给新多步请求。

CPU基线FP32/2线程/batch1、eval/inference_mode、greedy/seed0、每次max_new_tokens512；模型真实输入上限、聚合输出总预算、完整chat template参数与EOS需在generation-design中明确冻结。每步重新渲染全上下文、存全部IDs与未修补输出，输出上限也占剩余总预算，不能用字节上限冒充模型token约束。动态路径失败必须保留，不只挑最终成功。

单GPU保持同数据/模板/解码与预算，另存实际卡/dtype/同步计时/显存；BF16独立变体，不预设字节相同。多GPU按task×condition×seed作稳定整run分片，每run全部循环在同一worker，不把一个序贯工具链凭空变成并行加速；合并保留失败与缺失，不静默重发。

任务成功按每个原任务一次最终判读，决策/attempt/重试/结束原因/输入输出量分开；这些小样例不足以推论总体Agent能力。固定流程和动态路线若调用数不同，既报告实际消耗，也另设计共同总预算对照；重复fixture变体不能当独立新问题扩大分母。没有默认云费用和本批实测速度/质量结果。

## 10. 下批冻结与必要验证

实现前要落盘：config、source-bindings、完整投影corpus、tasks、两工具参数与提议Schema、原始事件/故障夹具、逐例expectations、manual-review rubric/判读、完整模型generation-design、FIXTURES说明。固定工作流精确输出/流程、终态枚举、矩阵数量、raw存储/请求绑定与所有限值仍需闭合，这是下一工作项。

冻结器只检查完整输入和来源身份、引用/故障/预期合法性，不实现controller或从结果反写expectations。私有提交并push后，再编写控制器、CLI和少量有明确失败风险的测试：调用/预算边界、进展与重复区别、失败重试/未知停止、绑定/权限、final与语义分离、输入漂移。运行一次正式离线CLI保存真实日志，再作者审查章节；当前均未做。

# Lab93控制循环合同v1

本文件与同目录输入一起在控制器实现前冻结。67个作者场景、3个固定代码工作流预期、20个非法输入变更、24份作者判读均是设计输入，**不是已经执行的结果或模型成绩**。旧设计research/reading/application-agent-control-lab-design.md保留讨论过程，以本合同闭合后的规则为准。

## 资料与动作来源

corpus.json逐字投影Lab90的T01–T11，保留版本/权限和原JSON pointer；T12–T14明确排除。actors原样复制三种身份。AC01/02/03分别沿Q01/Q03/Q08的原问题，query_hint是两种路线共同获得的应用提示，不含答案或支持标签。来源原文件及SHA在source-bindings.json；answer.schema.json与Lab91原件逐字相同，proposal.schema.json仅在新外层中内联同一答案Schema。

scenarios.json驱动作者重放，raw/Sxx/dxx.txt保留完整原字节，包含故意的非法UTF-8/BOM/半截对象/孤立代理项/大响应，不修补或规范化。workflow-cases.json指定另三个代码策略run，workflow-policy.json规定实际产生下一动作的代码路径；workflow-golden.json及raw/Wxx仅是实现前写出的完整期望提议，**代码策略不得读取golden来选择动作**。

每个run的可变状态、call_id缓存、证据号、query游标和请求登记表都重新初始化。S08与S11刻意复用call_shared，用不同实际资料检查跨run隔离。当前没有持久化恢复或真实远程身份服务。

## 字节、编号与消息

规范JSON采用UTF-8、ensure_ascii=false、sort_keys=true、separators=(',',':')、allow_nan=false，无末尾换行。原始提议不做这个变换，只对解析后请求内容生成另一份规范字节。

同一run的请求ID为scenario_id:dNN（NN从01开始），只能由应用首次登记一次。其登记记录保存原模型可见消息与source_scope_id、请求SHA。响应外层response_to必须与当前已登记请求相同；不能从模型JSON自报字段取得权限。当前离线适配器接收作者外层事件，未来联网适配器必须另有唯一experiment/run路由身份，不能把可猜的教学编号当认证凭证。

source_scope_id为以下对象规范字节的SHA-256：corpus_sha256、actor_id、groups、contract_version。其中corpus_sha256指本Lab的投影文件原字节，groups保持actors中的顺序。它绑定固定允许视图，不暴露不可读正文，也不构成密码签名。

template.json规定system文字和两个合同附录；依次按appendix_format插入各文件的规范JSON。user为task、response_mode、budget、observations、feedback、evidence六键的规范JSON；整组messages为system/user两条。task只投影task_keys，没有qrels、参考答案、期望结果或人工判读。当前系统明确要求不输出长Thought，控制实验不需要模型隐藏推理。

budget在**本次决策计数增加之前**写入：limits完整十项、used（decisions_started/tool_attempts_started/retry_attempts_started/logical_elapsed_ms/consecutive_no_progress）、remaining（decisions/tool_attempts/run_ms）。remaining.decisions包含当前尚未开始的一次；0不能再取决策。整组messages的规范UTF-8字节与max_request_bytes比较；保存request_id/state identity等外层元数据不挤占这项消息字节预算。

observations只含本run接受的工具返回及确定结果的回放引用；feedback给出先前决策编号、公开code/reason、适用call_id和retryable，不加入隐藏fault配置、源目录、不可读text、未交付的真实返回或任意Python堆栈。evidence保存E编号、doc_id/revision、原text/text_sha256及建立它的成功调用。信息重复也按实际组装字节记账，不把来源去重当作输入token去重。

原始响应事件先按fixture身份复制到输出，即使最后未处理。所有事件decision_index必须连续，metadata/raw路径由输入校验固定。已终止后的剩余事件标not_processed且保留停止原因，不解析、不推进时钟、不修改任何状态或计数。

## 工具合同

find_next只有query参数：1–32码点、非空、无首尾空白；不改大小写、不NFC、不分词。按原text字面子串筛选**允许读取**的记录，再按doc_id升序排序。每个query有独立的临时后台游标，从0开始。

found返回query、cursor_before、cursor_after（前值+1）、doc_id/revision；不返回正文。end时before=after=匹配数，不再前移。游标随工具体实际执行改变，**只有接受返回后才更新模型可见游标/发现记录**。例如丢失返回后，后台可能已前移，但应用不得据维护诊断补造已接受观察；S67必须终止，不能换ID接着取下一条。

read_record只接受doc_id/revision。存在、版本一致且actor组有交集时返回record原text/text_sha256；否则统一unavailable，不对模型区分不存在、旧版本和无权访问。S42/S59/S66分别覆盖三者，S65证明teacher能读T10。没有任意路径、URL、写入工具或动态检索模型。

工具体结果由适配器包成call_id/tool/source_scope_id/result四键。tool-return.schema.json检查形状，控制器再核call_id、tool、视图、查询/游标/允许记录/版本/原text与SHA。一致的unavailable也是一份确定且已接受的工具返回，但不产生内容证据。

观察字节上限针对这四键完整规范字节，在E编号附加之前核验。后端返回超限、错绑定、错版本或正文漂移统一作为execution_unknown终止，并记录具体reason；不重试、不把隐藏真实结果送回模型。原工具体已调用/返回仍分别计数，不能抹为not_started。

成功接受一个新doc_id/revision/text身份的read后分配E01…；再读同一身份仍用原E编号。引文的codepoint/UTF-8范围在**解码后的原text字段**内计算，并保留source_pointer；不是整个JSON文件的字节偏移。重叠原文匹配也计为一次出现。Schema允许的occurrence=1.0按整数1索引，布尔值被Schema拒绝。

## 提议准入、重放与重试

tool_call严格五字段；final严格kind/answer两字段。参数合同另按工具选择。call_id/retry_of除了Schema还需ASCII fullmatch，拒绝尾换行；未知工具记tool_not_allowed，不自动加载代码。模型不能用额外allowed/fault等字段修改控制器。

严格解析顺序为：外层绑定、finish、响应字节、UTF-8、BOM、严格JSON（重复键/非标准常量/非有限数）、Unicode代理项、最大容器深度16、提议Schema。容器深度以根dict/list=1定义，标量不增加深度。finish=length/refusal/service_error直接response_terminal_error，既不猜JSON成功也不从无文本猜拒答。响应非法可以给下一次**已有的**提议反馈，没有自动修补或未记账的生成请求。

完整JSON且kind恰为final时，Schema错误也作为final_rejected终止；截断JSON中的kind不可靠，不能据其抢先走final。其他结构错误记proposal_rejected，并作为一次无进展。

对形状有效的tool_call，规范请求包含task_id/contract_version/source_scope_id/tool/arguments/retry_of，不包含call_id。新ID在准入层登记；相同ID与规范字节相同且有确定结果时只重放旧结论，replays+1，原执行身份/证据不变；不同内容为call_id_conflict，不覆盖旧项。参数拒绝/已知失败也能作为确定记录重放，不能因重发而升级为成功。

只对明确transient_before_body允许retry_of。必须有新ID，指向本run真实启动且明确暂态失败的调用；其tool/arguments/任务/视图均相同。操作根ID沿retry链回溯，每根最多config.max_retries_per_operation次**已开始的**重试。指向缺项、换参数、非暂态/成功/未执行项，或超额度分别拒绝。工具预算不足导致未开始的重试不消耗retry_attempts_started。

当前不自动生成重试或反思；S12/S13等下一步修正来自作者夹具。未加retry_of的全新ID是新操作而非“重试”，仍受决策/工具/no-progress硬上限；报告不能把它称作成功重试。未来实验若引入反思模型，须另有显式预算、消息和计数。

## 计数、进展和停止

默认十项限值见config.json。配置整数（含控制时长/decision_index）必须是真正int且不是bool/float；这条输入政策比JSON Schema的数学integer更严格。scenario只可覆盖十项budget键，仍受inputs.schema.json的上下界。原始fixture单文件最大65536B、最多80作者场景/每例16事件，总fixture字节最大1048576B，包含工作流golden。

计数含义：

| 字段 | 增加时点 |
|---|---|
| decisions_started | 预算准入后已保存请求、开始取本次提议；失败/重播/无效响应也算 |
| tool_attempts_started | 首次合格调用或合格新ID重试进入适配层之前 |
| tool_body_calls / returns | 真正进入/返回本地查表函数；适配层事前错误不算 |
| observations_accepted | 首次执行返回通过全部观察检查，包括unavailable；回放不再增加 |
| retry_attempts_started | 合格retry实际进入适配层；包含失败的那一次 |
| replays | 同ID相同规范内容复用确定结论，不算attempt |
| model_requests_started | 默认始终0；作者决策/固定代码决策不是模型请求 |

进展只包括：新发现一条可见记录，首次接受一条新的正文证据，首次确认一个query的end。其余非终态提议（解析/准入失败、确定工具失败、unavailable、重播、反复read/end）no_progress+1；有进展归0。新观察ID、call_id、日志行、费用或文字变化不自动算进展。final或其他即时终态保持进入该步前的no_progress值，不人为加1。

find_next相同参数返回不同记录有进展。重复read虽然工具体确实又执行，也没有新证据。首次end只能说明这个字面查询在当前允许集合中遍历完，不能当全领域知识不存在。

精确控制顺序：

1. 已停止时仅记录not_processed。
2. 推进before_decision_advance_ms；run时间达到上限即logical_deadline，不开始决策。
3. 若decisions_started达到上限，decision_budget；否则组装完整请求。消息超限为request_bytes，计数不增加。
4. 保存请求、decisions_started+1，取得完整外层响应，推进decision_duration_ms。此时run截止优先logical_deadline，响应原件保存但不解析。
5. 核绑定/finish/字节/解析/Schema。绑定错或非stop直接终止；可恢复协议错误给反馈。
6. final检查后终止。工具提议先ID/权限/参数/retry准入；重放不进适配层。新合格工具在进入前才检查tool_attempts预算，超出时tool_budget并终止。
7. 预留attempt及适用retry计数；故障可在body前产生确定错误。否则真正执行body、包返回、推进tool_duration_ms，再检查时间与结果。成功body但返回丢失/超时/错绑等为execution_unknown。
8. 若本步不是即时终态，更新进展；no_progress达到上限优先no_progress，再检查decisions_started是否耗尽，最后等待下一事件。没有更多事件则input_exhausted。

**工具预算耗尽不在第8步直接终止**：可能下一条就是final。S21第6次attempt后允许final；S22第7次新工具提议才停止，决策已消耗但attempt未增加。第8次决策本身允许final；只有其仍非终态才以decision_budget停，不取第9次。

逻辑时间达到任何截止即无余量，单工具时长>=call_deadline_ms或累计>=run_deadline_ms均不接收晚结果；若两者同发，reason先run_deadline后call_deadline。S25等于1000ms为未知，S64单次999ms/总4999ms仍可final。当前不sleep、不模拟成实测延迟、不强杀线程。真实wall耗时另栏，仅说明这次离线程序耗时；未来服务的取消/超时语义须另验证。

## 故障与终态

controls的四字段固定：before_decision_advance_ms、decision_duration_ms、tool_duration_ms、fault。单fault只能为none/transient_before_body/exception_before_body/lost_result_after_body/wrong_return_call_id/wrong_record_revision/wrong_record_text；后两种只用于read_record事件。非none必须绑定形状有效的stop工具提议；事前故障不执行body，tool_duration_ms只在实际body后推进。

transient_before_body和exception_before_body都是attempt已开始/body未调用的确定失败，差别是重试资格。维护诊断可以保存故障配置、后台游标、被丢弃返回，但这些不进入模型上下文、已接受证据或final检查。

所有stop_reason只来自config.stop_reasons。final_check为not_checked/rejected/needs_support_review三态；默认deliverable=false。没有把final_submitted重命名为“任务完成”，也没有把input_exhausted当用户目标已达成。

final先过Schema，至少已有一个合格启动工具的**确定结果**（包括已接受返回或已知事前失败），再检查文本非空白、EID属于当前已读证据、quote/occurrence能精确定位。find候选不建立EID。若失败，具体reason保留；机械通过仍需要语义审查。

manual-reviews.json绑定实际受审原始final字节/决策编号，供报告的作者判读栏目读取，不供controller。其claim/citation支持与当前run可见原文比较，task_accepted另判断是否充分回应问题。S11错组、S48计划当实际虽然能机械通过，判读拒绝；S42/S59/S66失败说明如实，但未充分处理还有可用来源的任务。无claims时支持比例为null，不伪造0/0=0。

## 固定工作流与模型实验

W01/02固定find(task.query_hint)→读第一条→复制原文作为一条partial claim，并说明仅取第一条的限制；W03没匹配就如实说明有限范围。代码不得读预期doc_id、qrels、人工标签或golden作决策；下一read参数只取真正接受的find观察。该路径没有重规划/模型，是用于对照控制结构的真实本地代码策略。

generation-design.json另设计G-W（固定找/读后一次模型final）与G-A（模型每步选动作），共3题×2条件×1seed=6个原始run。相同问题、query_hint、资料、模型、计数预算和最大token额度，实际调用/消费不同，必须一起报告，不能声称算力完全匹配。G-W中的模型响应模式为final_only，若仍提tool视为final_rejected/mode_requires_final。

离线默认5000ms是逻辑夹具合同；未来两种模型条件都显式覆盖真实run上限为1800000ms（30分钟），每次模型请求上限为min(300000ms,run真实剩余)，本地工具仍用1000ms。配置Schema容纳这份profile，但当前70个离线run仍使用原逻辑限值。数值是实验最大允许量，不是预测耗时、测得速度或服务SLA；适配器须实际计时、拒绝晚响应并记录取消是否生效，不能把模拟时钟当生产取消保证。

操作窗口8192、输入cap7680、单次输出<=512、每run累计新token<=4096；保存确切模板/IDs/EOS与输出结束状态，不能拿当前字节限替代分词核验。默认不加载模型或tokenizer。CPU/单GPU/按整run分片多GPU设计已列明；不导出虚构吞吐/显存/费用。

## 文件接收与验证范围

实现前验证来源身份、投影、完整raw字节、Schema合法性、fixture结构、每项预期/判读引用和工作流golden的设计一致性；它不执行控制器，也不把手算预期变成实测。

invalid-inputs.json给20个精确定义的独立变更。每次从原valid bundle复制后仅应用一项，路径/新值明确；remove_raw只改测试内存字节表，不删除用户文件。生产入口始终核freeze原字节；诊断测试可对变更后的内存对象单独调用内容校验，从而观察具体拒绝层。不能为让异常预期通过而关闭生产身份检查。

必要行为验证会比较这67+3条已冻结预期与真实controller/code-policy结果，额外核终态后零执行、错误/隐藏返回不进证据、模型标签不进请求、原字节保存和跨run隔离。输出目录必须不存在，失败保留已有部分产物；不覆盖历史run。控制器、测试和一次正式CLI是在本输入批私有提交后进行的下一阶段。

# Lab94输入合同：保存过的学习卡，能否接着做

状态：输入经作者审校及静态检查后冻结；没有控制器或运行结果。文件身份见input-freeze.json，私有提交/运行状态见research维护记录。实验默认只处理作者夹具，不加载模型或调用网络。模型CPU至多GPU路线单独在generation-design.json给出，18个run是设计，不是记录。

## 1. 要处理的任务与不混用的证据

TS01根据甲组实际8次、下次计划80次保存卡片；TS02保留丙组次数未知；TS03说明当前资料不足以回答番茄切法。资料为早先作者课程记录，不是真实训练日志。corpus五文档从Lab93原样投影，来源路径、JSON pointer、字节身份都保存。T10教师范围只用于可见性反例，不能喂给learner。

受信任路由选择owner-A或owner-B；两者都是作者设计的learner身份。模型只能提出save_card或final，不能自报owner、改路径、发SQL/Shell或选择任意URL。一个task/owner版本在本实验至多一个业务operation，默认card-001；同ID同参数可以重提，异参数不能覆盖。不同owner/task即使op名字相同也不共享回执。

分别保存：冻结输入、作者预期、实际进程/事务证据和卡片语义评审。expected不会传给worker或未来模型。程序称final_submitted只表示当前要求下的机械提交，S02特意展示“引文确实存在但结论不受支持”；不能把这个终态写成知识正确。

## 2. 原始字节、结构与来源绑定

所有raw/*.bin逐字复制到结果输入目录再解析；二进制扩展名用于保留坏UTF8反例，绝不自动替换解码、删围栏、补括号或修JSON。严格UTF8、单个JSON对象、拒绝重复键/NaN/Infinity/非有限数，深度不超过16，原答不超过8192 B。布尔不是整数。Schema通过后再做任务/版本/权限与引文核查。

schemas.json使用JSON Schema 2020-12；通过相应$defs验证。answer.schema.json逐字继承Lab93，嵌入定义解析值一致。引文evidence_id必须在当前task允许集合且当前文档组可见；quote严格原文子串，occurrence为从1开始、允许重叠匹配的第n次出现。不做NFKC、大小写或中文数字归一化。空资料任务仍允许insufficient、空claims和非空limitations。这里只核原文定位，不自动判蕴含。

规范JSON采用Python json.dumps(ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)的UTF8字节，无BOM、无尾换行；输入只含本合同有限基本类型。原raw字节另外保留，规范摘要不是原答摘要。save请求规范对象完整含contract_version、受信任owner_id、task_id、task_revision、source_scope_id、operation_id、answer，不含kind。request_sha256是该对象规范字节SHA256，卡片content_bytes就是这些字节，artifact_sha256相同。常规artifact_id为card-加完整request_sha256。ID是教学寻址键；SHA不是签名，不保护遭恶意全面重写的数据库。

初始化binding_json包括contract_version、owner/组、task完整定义、当前scope描述及固定输入manifest摘要。scope描述按evidence_id排序，含doc_id/revision/text_sha256/allow_groups；当前ACL、来源或任务版本发生变化时，必须在回执查询或新消息组装前返回revalidation_required。保留旧DB和产物作历史，不把它们升级成新版本的完成。记忆撤回只影响上下文，不使未改变的来源/卡片自动失效。

## 3. 两个数据库与事务

state.sql是应用权威：tasks投影、events日志、proposals原答、operations完整请求、accepted_receipts已接受回执。tool.sql是本地教学工具：artifacts与receipts。两库分别连接/提交，不用ATTACH、无跨库原子承诺。checkpoint.json是可丢弃的派生缓存。报告不能参与恢复决策。

每连接Python≥3.12显式autocommit=True、connect(timeout=0.1)。事务外设并读回journal_mode=DELETE、synchronous=EXTRA(3)、foreign_keys=ON。任一读回不符即停止。写事务为显式SQL BEGIN IMMEDIATE / COMMIT；异常且in_transaction时显式ROLLBACK，最后close。不要用Python commit()/rollback()/with替代。busy等待上限是SQLite请求参数，不保证100ms精确墙钟返回；父驱动器还有总截止。

不移除hot journal，也不靠复制一个仍打开的DB恢复。每场景独立目录；隔离例的两owner在同一工具库中。正式实验只验证指定进程退出位置，不验证断电、磁盘写缓存、文件系统损坏或整个生产环境。

tasks.last_event_seq就是CAS revision。每个应用事务核预期revision、写新事件、更新tasks投影以及该阶段相关表；全部一次提交。初始任务及created事件同事务创建，序号1、计数零、phase=ready。SQL保证重复seq不能插入，但SQL本身不验证JSON语义；Python校验与重放必须补齐。

## 4. 状态与事件的精确转移

状态包含phase、七个counters、next_proposal_index、active_operation_id、request_sha256、accepted_receipt_sha256、terminal_outcome。初始三个引用及terminal_outcome为null、index=0。每个有效事件都递增seq一次，seq连续且最多64。event_json含owner/task/contract/seq/kind/payload/state_after/previous_event_sha256/event_sha256；摘要覆盖除event_sha256外所有字段。首事件previous为null，其后精确连接前摘要。外层SQL索引列必须与event_json一致。

| kind及严格payload | 前置条件与唯一状态差分 | 同事务其他写入 |
|---|---|---|
| created：binding | 不存在任务→ready零状态 | tasks初始化 |
| proposal_admitted：proposal_index/raw_sha256/kind/operation_id/request | index必须等于next；准入预算有余。save首次ready→prepared，置op/request摘要；同请求在accepted重提仍accepted；final只在accepted，request为null，phase不变。三者p加1且index加1。final不可在没有回执时准入。 | proposals原bytes；首次save插operations。异参同ID在准入前拒绝，不扣p。 |
| dispatch_reserved：operation_id | prepared且dispatch有余→dispatched，d加1 | 无 |
| recovery_reserved：session_id | 已验证非terminal状态且recovery有余，r加1，phase不变 | 无 |
| receipt_query_reserved：operation_id | dispatched且具持久回执能力、query有余，q加1 | 无 |
| receipt_absent：operation_id | 本会话先预留query且教学后端明确无匹配回执，dispatched→prepared，计数不退 | 无 |
| receipt_accepted：receipt | dispatched且完整绑定/产物/当前范围已核→accepted，o加1，置receipt摘要 | accepted_receipts插入；同回执不能重复计入 |
| final_committed：operation_id/receipt_sha256 | accepted、最近已准入的是尚未完成的final、再核当前版本/范围/产物→terminal，v加1，terminal_outcome=final_submitted | 无 |

p/d/r/q/o/v依次是proposals_admitted/dispatches_reserved/recovery_sessions_reserved/receipt_queries_reserved/observations_accepted/validation_commits。model_requests_started在作者路线始终0。final准入成功但提交前若发生意外退出，恢复必须完成已准入final，不能再准入一次。由proposals最后一行及日志确定，不靠RAM标志。

首个save请求已准入后必须处理它再读下一原答。预算在行为前提交预留，即使下一条Python语句没执行也不退还。明确无回执后的重试仍使用原业务ID/原参数，但另扣dispatch。重复accepted请求只准入新原答，不再dispatch/accept。stop结果如预算耗尽、格式错、执行未知不伪写final事件；父驱动器不自动重启非73失败。权威损坏时更不得往坏日志追加“已修好”。计数限额不可通过重启重置。

event payload除表列字段不接受任何其他键；request在首次save/重复save为完整request，final为null；binding结构由当前冻结输入确定。重放采用上述纯转移函数，与event.state_after逐字段相等；绝不调用工具。重建的所有proposals/operations/accepted_receipts也要与各SQL表一致，不只检查日志自洽。

## 5. 回执、产物和无法确认的执行

receipted工具进入体时先写可观察trace，然后BEGIN IMMEDIATE。已存在(owner,task,op)先核相同request摘要、完整回执与产物：相同则返回原回执，异参operation_conflict。新操作同事务写一张卡片和一条durable_receipt；回执字段见Schema，包括task/版本/scope/请求SHA/产物身份。参数摘要、artifact_id/content字节三者一致才提交。工具只读与自身动作相关的受信任绑定，不能访问expectations。

应用收到回执后核Schema、全部绑定、请求/产物摘要、产物真实字节及当前允许范围，再提交receipt_accepted。不借应用DB状态猜工具是否已写，也不把“回执不在内存”当失败。恢复到dispatched时先扣recovery，再扣query并只查同owner/task/op：匹配则接受；明确缺失→receipt_absent后有限重试；查询不可用→execution_unknown；错绑定→receipt_binding_error；缺/漂移产物→artifact_integrity_error。后二者也不重做。

opaque工具故意没有持久查询/去重能力：每进入一次体就生成新artifact_id=card-请求SHA-四位正序号，序号按该owner/task/op现有卡片数加1；只写artifact后返回同字段kind=live_ack。它正常返回时仍能被应用持久接受。dispatched时丢失返回则只能execution_unknown，q不加、不得扫描artifacts来补造回执。报告结束后可以读这些隐藏诊断，但不能给控制器恢复。opaque也有SQLite本地原子写，这不等于具备业务幂等。

seed_backend只由父驱动器在worker前设置：other_owner为另一个owner的TS01同op同答案；other_task为当前owner的TS02同op及TS02答案；same_key_different_request为当前owner/task/op的TS01-save-different完整请求。各seed一次独立工具事务写一个卡片/回执，seed写不计主worker工具入口/预算。主owner/task效果数与全库数分别报告。

## 6. 恢复、缓存及当前权限

每worker先严格打开/验证输入与两个DB结构；这里核表/列/索引及连接参数，不全库扫描工具业务数据，也不通过foreign_key_check提前暴露其他owner的记录。已有任务先验证全部应用日志/投影，随后核当前binding。terminal也照做，再核其已接受回执与真实产物后返回同终态，既不扣恢复额度，也不调用模型/工具。nonterminal通过这些门才预留recovery（首次worker不预留），随后按phase继续。A01的缺产物由预留查询后对该授权回执的核对识别，不能让启动时的全库诊断代替真实查询。

checkpoint必须绑定owner/task/contract/task_revision/scope、last_event_seq/sha及该事件state/sha。合法旧缓存→重放尾部；缺失、坏UTF8/JSON/Schema、错task或摘要不符→拒用并从完整有效日志重建。读取64KiB上限，超限也当不可用缓存；日志权威不得超64事件。缓存不会修复权威事件。正常初始化写created checkpoint，accept事务后写最新checkpoint；其他事件可使其落后，不影响权威。写法为本场景固定临时文件写/flush/close后原子替换，最多保证此进程实验下可拒用/重建，不额外声称断电持久性。

E01–E05的期望计数指父驱动器损坏前已经观测到的提交前缀。坏DB不再有可采信的当前计数，worker须报告state_integrity_error与counts=null；不得从已损坏投影“验证”期望计数。报告将pre_tamper_audit与runtime_verified_counts分栏。

policy_change/tamper只能在指定73进程实际结束之后由父驱动器执行；冻结原文件不改，只改该场景输出副本。变更的before/after字节/SQL语句与摘要保存。artifact_missing在独立维护连接临时foreign_keys=OFF后精确删本场景目标，保存人为损坏说明；不是正常应用路径。event_gap删除seq2；event_unknown_kind只改seq2事件JSON kind为unknown；event_hash_drift只改seq2事件摘要为64个0；projection_mismatch只改tasks.state_json的p为7；event_order交换seq2与3的event_json而保留行seq。故意破坏均应被拒，不能通过重算全部哈希来洗成合法事件。

checkpoint_bad写字节{broken；missing只删本场景派生缓存；wrong_task把task_id改TS99而保留其余字段；old保存created事件对应的完整合法缓存。artifact_drift把内容末尾加一个ASCII空格但不更新保存摘要。query_behavior不改工具库：unavailable返回typed unavailable；wrong_request/owner分别只改返回对象request_sha为64个0/owner为另一个owner。诊断注入不能进入未来模型上下文。

## 7. 进程边界和并发

52场景的完整raw顺序/退出计划/预算/变化在scenarios，逐例预期在expectations。十个边界含准入前后、预留后、工具提交前后、回包后、接受前后、checkpoint后、final后。每次只消费父驱动器传给worker的下一个边界：worker到达时发单行JSON标记并flush，再os._exit(73)。边界对应：

- before_intent_commit：首次save事务已写事件/投影/相关表，尚未COMMIT。
- after_intent_commit：同事务已经COMMIT，dispatch未预留。
- after_dispatch_reserve：预留已COMMIT，工具体尚未进入。
- before_tool_commit：新artifact及durable_receipt（opaque仅artifact）已写，尚未COMMIT。
- after_tool_commit：工具COMMIT已返回，回执尚未返回调用者。
- after_tool_return：应用已收到对象，接受事务尚未开始。
- before_accept_commit：接受事件、计数、投影、accepted_receipts都已写，尚未COMMIT。
- after_accept_commit：接受COMMIT已返回，checkpoint尚未更新。
- after_checkpoint：accept后的完整checkpoint已替换，final尚未准入。
- after_final_commit：final事务COMMIT已返回，最终stdout ack未写。

父驱动器用自己的Popen等待和收集实际退出码/标记，确认退出后才新建worker；PID/会话ID/标记/全stdout和stderr保存。序列R01跨两个恢复worker各消费一次after_dispatch_reserve，不能让同一worker无限重复注入。所有场景worker启动上限4；单worker5s、全场景30s为教学上限，不是性能预估。标准库进程创建开销也计入全场景。

使用communicate(timeout=剩余截止)排空受限PIPE；TimeoutExpired并不杀子进程，只对亲自创建且poll仍None的Popen kill后再次communicate（不重复input），保存超时及真实退出结果。Windows CREATE_NO_WINDOW；kill走TerminateProcess，不称POSIX信号。正常协议总stdout/stderr各不超过65536B、单行4096B；受控worker不运行任意外部程序，若超界结果明确protocol_limit。父驱动器输出检查不是对任意恶意进程的内存安全保证。

W01父驱动器先创建ready状态与checkpoint，两worker分别明确确认读到revision1。屏障使用本场景目录内固定的read-A/read-B/permit-A/admitted-A/permit-B/done-B/continue-A文件，各含run/session身份并写完关闭；父只在验证对应ack后写下一许可。主写者A获准准入并COMMIT seq2后发admitted-A；父才准B拿旧expected_revision1尝试准入，B须stale_writer、无新增事件/预算/工具体入口，发done-B。父再放A继续到终态。文件轮询只等待已定义信号并受单调截止约束，不靠随机sleep假定某步发生。两个Popen分别有收集线程调用communicate排空输出，超时父仅终止自己的进程并收尾；不把第二次communicate当交互输入通道。B失败不计主任务恢复额度。未到屏障、子进程错误/超时不是期望成功，必须报告。

## 8. 上下文和记忆

contexts/template提供三任务×三条件全文；每次组装保存完整messages字节及SHA，不拿字符数当token。共同信息含任务、完整proposal Schema、当前允许来源、硬预算、实际应用状态/回执及过滤记忆。full_history保留明确标为作者的两条prior_history与本run真实原答/观察；lossy只给固定有损摘要加共同当前信息；structured给结构状态与程序重新解析的来源引用。当前权限/版本核查对三条件相同。有损条件不是故意剥掉系统安全规则，只改变历史表达。

memory按owner→task→revoked→time→source_current_and_visible顺序过滤，保存首个拒绝原因。observed_at采用明确的RFC3339子集：YYYY-MM-DDTHH:MM:SS加Z或数值时区，秒00–59，不含小数；同时核实际日期有效且不晚于config.evaluation_time。Schema的format注解不能代替运行时日期解析，不能把坏时间改now。source引用的ID/revision/text_sha必须三者全有或全null；有来源就要当前版本/摘要、任务allowlist和组权限均匹配。无来源M09只是同owner/task笔记，不能变引文来源。文本SHA还需核，IDs唯一。撤回M01后所有条件都不再注入M01。

另外保存五组有损摘要反例，逐字段核实际/计划、否定、未知/完成、版本、owner丢失；这些是作者反例，不推导模型正确率。实际消息检查应覆盖9个task×condition、owner-B正向隔离、M01撤回及来源撤回/版本变化时在装配前停止，不能只看最终卡片。

## 9. 模型实验设计与结果目录

generation-design列出18个唯一run ID：3task×3context×2中断条件×seed0。固定Qwen3-0.6B revision与模型/Tokenizer/权重预期身份，真正执行前重新核本地文件。CPU FP32 batch1 threads2；GPU记录实际设备/精度，BF16单列；多GPU按完整run分片，重启仍在同一run目录/设备，不能将顺序依赖拆散。无默认GPU费用。

未来live adapter的完整请求日志布局与事务顺序见model-ledger.sql和MODEL-DESIGN.md：请求前预留ID、消息SHA、请求数与max_new_tokens；回包原tokens/原文先持久化再准入。已发而结果未知则停model_execution_unknown，计满该次预留上限，不免费重发；已持久响应可只补准入。这是另一个请求库的设计，作者路线不创建它；现有state model_requests_started=0只是作者路线的真实零值，不表示模型请求恢复已经实现。

输入cap7680、操作window8192、每次输出≤512、累计≤4096、请求≤8；EOS计输出，未知请求消耗预留上限；无剩余额度不请求。完整模板渲染与直接tokenize交叉核，绝不静默截断。每请求≤300000ms且全run≤1800000ms，含重新载入模型。若没有有效save则不中断但保留interruption_not_reached结果，不能用作者原答补上。

拟CLI：python run.py --output results/<新目录>，默认跑全部52场景+输入/DDL/消息核对；已有输出拒绝覆盖。run.py当前不存在。新结果至少有input-copy/、每scenario的state/tool DB、父/子trace、每次消息、checkpoint历史、raw副本、result.json以及总report.json。保留受控退出、错误、缺失，不只导出通过例。实际报告身份清单覆盖所有非报告产物，排除递归自哈希。

冻结输入包的身份/配置/场景引用验证先于输出目录及worker创建；raw清单允许登记作者故意设计的坏原答，不能在整包预检时把J01等反例场景删掉。原答的UTF8/JSON/业务检查在实际准入时执行。negative-cases另外逐条直接调用相应输入校验器，非法输入明确失败、无worker/业务效果。request-identities只记能解析原答的候选规范身份；不是这些原答已经产生效果的证明，是否真正创建以逐例expectations和后续实测为准。作者预期不等于实测；首次实现要报告真正退出、提交/回滚/恢复、效果数与计数，失败不能改预期后冒称首轮通过。技术修正需保留前版冻结及原因。

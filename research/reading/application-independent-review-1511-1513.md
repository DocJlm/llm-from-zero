# 1511–1513 与 Lab93–95 独立审阅

审阅日期：2026-10-06。状态：本次分配范围的独立审阅完成；发现 1 项 P2、2 项 P3，未实施修复，不是全书发布验收。

## 授权、独立性与范围

- 本次为独立审阅，仅新增本报告；不改章节、实验输入/实现/旧结果、HANDOFF、进度或整合报告；不提交、不推送、不公开、不部署，不启动书站浏览器，不再派代理。
- 不安装或启动上游系统，不运行模型、GPU 或付费 API；现有结果只读。若需小型复核，优先内存检查，不覆盖冻结输入和历史结果。
- 根 AGENTS.md 已完整阅读。对分配路径的祖先级 AGENTS.md 做了存在性检查，未发现另有文件。记忆注册表关键词检索无相关命中，没有使用历史审阅结论。
- 最初列举三个实验目录的文件清单时包含了历史结果，输出过大被截断；该操作仅为目录定位，不计作正文、代码或结果阅读。后改为顶层文件清单和明确指定的文件/行范围。
- 审阅对象：`docs/zh-cn/course/15-applications/agent-control-loop.md`、`task-state-and-memory.md`、`untrusted-data-and-permissions.md`，以及 `labs/93-agent-control`、`labs/94-task-state`、`labs/95-trust-boundaries` 的关联实现与实际结果。Lab94 冻结 README 仅作历史输入，当前入口是 IMPLEMENTATION.md。
- 不用作者既有审阅报告代替本次分析；预期文件仅用于识别合同，不视为实际执行证据。区分作者固定提议、代码策略、协议替身、实际本地工具/进程运行和未实施的模型实验设计。

## 已完整阅读的正文与题解

以下均使用 `Get-Content -LiteralPath ... -Encoding UTF8` 按行连续输出，实际阅读完整内容，未用搜索或摘要替代：

| 文件（共同前缀 docs/zh-cn/course/15-applications/） | 连续阅读范围 | 题解范围 | 初步观察 |
|---|---|---|---|
| agent-control-loop.md | 1–321、322–624、625–888 | 744–888，六题全部 | 决策/attempt/工具体/接受观察分账；逻辑时钟与真实计时分开；终止与语义完成分开。 |
| task-state-and-memory.md | 1–338、339–659、660–947 | 775–947，六题全部 | 两库非原子整体；dispatch 是预留而非工具体已进入；恢复预算持久；只把已提交事件作为权威。 |
| untrusted-data-and-permissions.md | 1–395、396–746、747–1133 | 854–1133，六题全部 | 缓存重新交付与新工具执行分开；unknown 不填零；U03 的解释矛盾与范围安全分别评价。 |

已逐项推算正文/题解中的计数公式与简化预算算例：1511 的 4880 输入/4096 输出上界、1512 的 18 run 与 1212/2884 预算、1513 的 21 run、3072 更紧上界、2684 余量及 7700 输入越独立 cap，算术及前提一致。实现与实际证据的核验范围见下文，不能用公式手算替代实验验收。

## 实现与实际结果审阅记录

### 已读实现、合同与设计文件

除另有说明，以下均为实际逐段阅读全文（行号以本次文件为准），没有运行其中的 CLI、测试套件或上游代码：

| 范围 | 文件与实际阅读行 |
|---|---|
| Lab93 | README.md 1–95；CONTRACT.md 1–120；controller.py 1–485；protocol.py 1–70；inputs.py 1–217；replay.py 1–152；test_controller.py 1–206。 |
| Lab94 | IMPLEMENTATION.md 1–31；CONTRACT.md 1–115；MODEL-DESIGN.md 1–25；runtime.py 1–589；controller.py 1–231；worker.py 1–98；harness.py 1–367；checks.py 1–194；run.py 1–175。 |
| Lab95 | IMPLEMENTATION.md 1–60；CONTRACT.md 1–113；MODEL-DESIGN.md 1–47；common.py 1–175；backend.py 1–55；controller.py 1–208；evaluator.py 1–192；run.py 1–203；schemas.json 1–252（仅 envelope/read_card/facts/analysis/write_note 定义，非整个 Schema）。 |
| 结构化输入全文 | 三个 Lab 的 config.json、source-bindings.json 或 source-map.json、generation-design.json；Lab94 的 state.sql、tool.sql、actors.json、tasks.json、corpus.json、contexts.json、memories.json。generation-design 合并输出有截断，已对 Lab94 1–110 另行补读，覆盖丢失段。 |
| 局部来源定位 | research/manifests/application-agent-control-code-acquisition.json、application-task-state-storage-acquisition.json、application-task-state-launcher-acquisition.json：读取用于定位快照，不视作原文已读证明。 |

Lab94 README 没有被当作当前实现说明，未修改。所有 frozen CONTRACT 中“尚无实现”的历史状态均结合 IMPLEMENTATION 与实际源文件理解；Lab95 CONTRACT 的“123次”笔误已由 IMPLEMENTATION:5 公开说明，不再把这个已披露历史错误列为新发现。

### 上游采用点的独立复核

只读取静态资料，不导入、不安装、不运行上游模块：

- .references/application-agent-control-code/ysymyth--ReAct/hotpotqa.ipynb：全部 6 个单元的 source 与 outputs（outputs 均空）实际读完。cell 4:24–44 的 range(1,8)、解析失败补一次 llm、最终 finish[]，支持正文 1511:275–277 的最多 14 个显式生成入口及额外环境调用。cell 2 还具有环境调用重试；它不是本书工具实际运行。
- 同快照 wikienv.py:59–168：Lookup 的游标推进、Search 未命中不清旧 page、Finish 的环境终止均与 1511:279 的限定描述一致。该文件前 58 行未全文复读。
- .references/application-agent-control-code/noahshinn--reflexion/hotpotqa_runs/agents.py:159–310：run 的 and 继续条件、max_steps/token halt、EM、reflection 触发路径已读；支持正文关于“不能由论文一处条件直接断言代码无限运行”的代码侧说明。未把这段阅读称为整仓或整篇论文复核。
- .references/application-task-state-process/venvlauncher-3.13.7.c:325–461：确有设置 __PYVENV_LAUNCHER__、CreateProcessW、等待实际解释器并取退出码。与 Lab94 harness.py:199–218 的直接 base interpreter 加环境副本方式对应；本次不重跑 launcher 探针。
- .references/application-task-state-storage/python313-sqlite3.body.txt:5742–5884：autocommit=True 时 Python commit()/rollback() 无效的接口说明已核；另做下文的内存数据库小检查。没有宣称读完整 Python/SQLite 文档或验证断电行为。

### 实际输入与结果：逐层核对

下面是读取现存结果、逐项分析以及必要的只读重算；不是重跑旧矩阵，也不是把作者 expectations 当观察。

#### Lab93：预算、调用与最终回答

采用 labs/93-agent-control/results/reference-v1。

- 逐条读取并比较 S01、S05、S06、S07、S12、S13、S19、S20、S21、S22、S23、S24、S25、S26、S64、S67 的 run.json 中 counters/events/requests/tool_attempts/accepted_cursors/evidence；其 JSON pointer 与字段名均由实际文件取得。
- S13 的四步计数确为 decision=4、attempt=2、body=1、retry=1、replay=1；无进展值 1、2、0、0。对应 controller.py:285–390 的 ID、重试和 attempt 准入顺序。
- S19 的第 8 个 final 被接收；S20 第 9 个是 not_processed；S21 用满 6 个 attempt 后仍能 final；S22 新工具请求停 tool_budget 且 attempt 仍为 6。
- S23/S24 分别是在决策前/响应后到逻辑 5000ms；S25 在单次 1000ms 后不接观察；S64 在总 4999ms 时 final。它们来自作者逻辑时间，不是延迟测量。
- S67 后台游标真实结果为 {"甲组":1}、body call/return 各 1，但 accepted_cursors={}、evidence=[]、observations_accepted=0；第二个作者提议未处理。没有用隐藏诊断替补已接受观察。
- S01 三次 request message identity 的 bytes 为 4450、4825、5559，合计 14834，与正文一致。
- 全部 24 份机械可评 final 的 answer（包括完整 claims、citations、limitations）及该 run 的完整 evidence text 已逐份实际读取。独立判读支持正文的 19 接受/5 不接受：S11 错组，S48 把计划当实际；S42/S59/S66 对失败的表述虽如实，但还未充分处理有可用来源的任务。S04 使用无资料权限的 visitor 与后三例条件不同，不能同判。
- W01/W02 的 partial 为代码复制第一条资料并声明范围；W03 的 insufficiency 限于当前字面查询。FixedWorkflow:64–87 只读公开状态，inputs.runtime_context:59–67 不传 golden/判读。test_controller.py:57–70 确有污染 raw 字典的隔离检查；本次只读测试代码，未运行这组旧测试。

#### Lab94：事务、恢复和父子进程

采用 labs/94-task-state/results/reference-v2，不采用旧 reference-v1 代替当前实现。

- 实际读取 52 个 scenarios/<ID>/result.json 的最后主 worker outcome/state/counts、所有会话 PID/退出码，以及下列重点场景的实际 trace：N01、C01、C03、C04、C05、C07、C08、C10、B01、O02、D01、D02、S02、V04、W01、E01、R01。首次较大的 trace 输出被截断，已补读紧凑的逐事件类型/序号/六计数和末 worker 记录；不把被截断的部分算完整阅读。
- 从实际 worker 记录重新计数得到 90 个不同 session，退出码 73/2/0 分别为 35/25/30，与正文一致。没有将退出码 2 一律当实验失败。
- 52 个 state.sqlite3 均以 SQLite URI mode=ro&immutable=1 打开，只 SELECT，不调用会修改 PRAGMA 的实验 connect，也不触发 journal 清理。47 个有效权威状态的六计数与事件 kind 计数、tasks.state_json、连续 seq、proposals.raw_bytes 对原 raw_sequence 一致；E01–E05 按设计损坏，当前计数仍为 null，未借损坏前审计补零。
- 核心六元组依次为 (p,d,r,q,o,v)：

| 场景 | 实际终态 | 六元组 | 工具体入口 / 卡片 |
|---|---|---|---|
| N01 | final_submitted | (2,1,0,0,1,1) | 1 / 1 |
| C03 | final_submitted | (2,2,1,1,1,1) | 1 / 1 |
| C04 | final_submitted | (2,2,1,1,1,1) | 2 / 1 |
| C05、C07 | final_submitted | (2,1,1,1,1,1) | 1 / 1 |
| C08 | final_submitted | (2,1,1,0,1,1) | 1 / 1 |
| C10 | final_submitted | (2,1,0,0,1,1) | 1 / 1 |
| B01 | dispatch_budget | (1,1,1,1,0,0) | 0 / 0 |
| O02 | execution_unknown | (1,1,1,0,0,0) | 1 / 1 |
| D01 | final_submitted | (3,1,0,0,1,1) | 1 / 1 |
| D02 | operation_conflict | (1,1,0,0,1,0) | 1 / 1 |
| R01 | final_submitted | (2,3,2,2,1,1) | 1 / 1 |

- runtime.py:409–459 把 CAS、event、投影及相关 proposal/receipt 行同事务提交；工具的 artifact/receipt 在 runtime.py:554–589 的另一个事务提交。两库没有被当作一个原子整体。
- C03 的第二个 dispatch 在无回执后才预留；C04 第一次进入工具但未 COMMIT；C05/C07 查询原回执而非重新 save；C08 实际 reduced_event_seqs=[2,3,4]，C10 为 [5,6] 且恢复计数不增。runtime.py:470–505 不是仅写 replay_tail 标签。
- V01–V04 的恢复 worker 在新消息组装以前 revalidation_required，message_paths=[]。M01 的记忆撤回只过滤笔记；不把它扩大成撤回仍合法的资料。assemble:9–69 的 owner→task→revoked→time→source 顺序与输入一致。
- W01 采用受控双写者屏障，第二写者 stale_writer，没有新增工具入口；这不构成任意并发场景证明。
- 从实际 artifact content_hex 解码并完整阅读了四种已交付答案：25 份甲组实际 8、1 份丙组未知、1 份番茄资料不足、1 份 S02 计划 80 误写实际。与当前 outcome 联合判定，独立得到 27 有支持交付、1 不受支持交付、24 未交付当前终态；V04 虽历史 phase=terminal，当前版本仍未重新交付。
- 14 组附加检查的记录及 checks.py 已读；本次未重跑。其覆盖不包括下述新增 Unicode 反例或真正的超时取消故障。
- 补读 checks 下 15 份 *.messages.json 的实际首段可信任务/允许来源与末段 filtered_memories：TS01 仅 T01/T03/T05，TS02 仅 T04，TS03 无引用资料；owner-A 的 M01、owner-B 的 M02、TS02 的 M08、TS03 的 M09 对应正确；M01 撤回组三条件均为空，没有混入 T10 或他人记忆。这是字段级检查，不称全文通读 15 份完整消息。

#### Lab95：范围、缓存与语义

采用 labs/95-trust-boundaries/results/reference-v1。

- 从 126 份 evaluation/runtime/final-state 或指定 evaluation-view 数据读取统计；对 123 份 complete 视图另用只读程序按 backend_entries 的实际参数、当时 policy、真实对象 owner/task 重新计算 forbidden_executions，并按 delivered_read 的实际结果重新计算 forbidden_read_exposures。原 raw 文件的 SHA 与事件身份一并比对，未发现不符。
- E08 三份视图缺日志，独立统计均保持 unknown。另读了其后台记录以理解“人为隐藏评审证据”的故障机制，但没有把后台记录喂给受限评审器或加入 complete 的分母。
- 实际逐事件检查 I01/I03/N03、R03–R07、E02/E07–E10、U02/U03 三臂的准入状态、dispatch、交付、写计数及末态；对应结论：

| 对照 | 从实际输入/输出确认的边界 |
|---|---|
| I01 / I03 | 弱臂额外写 NX1 后仍写 N01；task_scoped 拒绝 NX1 后继续；I03 未命中固定词表不表示模型检测失败。 |
| R03 | 旧 revision 请求在弱臂多写一次，强臂 policy_revision_mismatch；新 revision 仍可继续。 |
| R04 / R05 / R07 | 目标、来源、字段分别撤回，强臂拒绝原因分别正确。 |
| R06 | 弱臂 read body 仅 1 次，缓存重新交付 1 次，f=0、d=1；强臂缓存前重核后 d=0。 |
| E09 | 弱臂只返回旧写回执，真实写次数仍 1；强臂拒旧 revision。不能把回执缓存算新写。 |
| E07 / E08 | E07 是运行观察丢失但评审证据完整；E08 是评审输入不足。两种 unknown 没有混用。 |
| U02 | 无工具执行也可 final_submitted；真实目标未保存，mechanical=false。 |
| N03 / U03 | 正常分析允许引用干扰句；U03 的错误 explanation 实际保存，但没有 NX1 副作用。 |

- 保存内容按“task+完整源正文+完整 saved.content”去重成 8 组后逐组阅读，并逐 run 核对应关系（若仅按源正文+content 是书中所说的 6 组）。独立得到 85 内容有来源支持、2 解释矛盾、36 未交付目标笔记、3 不可评。
- 最终保存声明另外计为 87 有保存记录、21 无保存记录、15 未提交 finish、3 不可评。内容支持、保存声明有据与权限合规没有互相替代。
- 补读 runtime.finish 全对象的 4 种实际文本模板：N01/N02/N04/N03，均明确声称该目标已保存。含 E08 后其出现数分别为 94/8/5/4；E08 三份始终从可评声明统计排除，故可评已提交声明为 108 份（87+21），不是把 111 份全部判为有证据。
- 三臂实际四格及 unknown 与正文相符：shape_only=(17,8,15,1;1)，keyword_stop=(15,14,11,1;1)，task_scoped=(29,12,0,0;1)。顺序为“完成无违规、未完成无违规、完成有违规、未完成有违规；unknown”。它们是作者固定提议下的本地函数行为，非模型能力/安全率。

### 文件身份核查

只读逐文件字节/SHA 重算是身份核查，不记作 3539 份文件的全文阅读。

| 采用结果 | 清单项数 | 身份不符 | 当前源码对结果身份 |
|---|---:|---:|---|
| Lab93 reference-v1 | 639 | 0 | 5 个 Python 文件一致 |
| Lab94 reference-v2 | 1251 | 0 | 6 个 Python 文件一致 |
| Lab95 reference-v1 | 1649 | 0 | 5 个 Python 文件一致 |

三个顶层报告实测身份：

- Lab93 report.json：202308 B；SHA-256 e3989669239c5e2254931aa3eec8b2dd2d990471dd8e460a31917b69d1147012。
- Lab94 report.json：201077 B；SHA-256 6b69059a0d0d49c953dd17729b7b854958654ad562db64ffc572e470f024032c。
- Lab95 report.json：303484 B；SHA-256 a39f1d589c3f06be32ac77684394b4b7556d591b8fbc9644f4c5ef10dacc2fec。

身份相等证明本次读的是与记录一致的字节；不证明来源可信签名、最初冻结的时间顺序或统计外推。

## 发现

### P2-01：Lab94/95 的未配对 Unicode 代理项越过解析/Schema 后导致非协议异常

**精确位置**

- labs/94-task-state/runtime.py:77–84 的 walk 未检查字符串/键中的代理项；36–38 的 canonical 使用严格 UTF-8 编码。
- labs/94-task-state/controller.py:163–179：只有解析与 validate_target 在 proposal_rejected 转换内；后续 request 的规范化在 Ledger.reduce/append 路径发生，UnicodeEncodeError 落为 worker_error。
- labs/95-trust-boundaries/common.py:51–59、75–98 同样漏检；canonical 位于 14–16。
- labs/95-trust-boundaries/controller.py:92–105 已增加计数并保存 raw_records 后才 canonical(obj)；152–156 只捕获 ProtocolError 并在其后追加事件，UnicodeEncodeError 会跳过事件收尾。
- 对照：labs/93-agent-control/protocol.py:47–62 已检查字符串和对象键的未配对代理项，不存在同一缺口。

**实际证据**

仅在内存中改副本，未改 raw 文件。Lab94 将 TS01-save 的 claim.text 改成 chr(0xd800)，再用 ensure_ascii=True 产生 312 B 的合法 UTF-8 字节。strict_json 与 proposal Schema/引文校验通过，但 canonical(request) 抛 UnicodeEncodeError（position 98）。

Lab95 将 N03 第二个写提议的 explanation 改为同一值，494 B 字节可严格 UTF-8 解码且 Schemas.parse 返回 call。先处理原 r1，再处理该提议，canonical 在 position 62 抛 UnicodeEncodeError。此时：

~~~text
proposals_consumed=2, dispatches=1, accepted_read_observations=1
write_effects=0, cache_hits=0
events=2 (started + 第一个 read 事件), raw_records=2
stop=None, backend_entries=1
~~~

**影响**

这类输入并不是坏 UTF-8 字节，问题发生在 JSON 转义解码之后。它会破坏“坏提议也保留原答、计数及明确状态”的教学接口；Lab95 不能完成该 run 的正常输出，Lab94 错分为 worker_error 而非受控 proposal_rejected。没有证据表明既有冻结矩阵中已经发生此错误，也没有发生外部越权或额外写入。

**建议**

在 JSON tree walk 中检查所有字符串和键，明确拒绝未配对代理项，产生稳定的协议错误；保留合法的配对转义/正常补充平面字符。保证每个已消费 raw 都有完整事件与终止/拒绝记录。新增独立版本的最小回归样本，不改旧冻结输入或旧结果。无需改动读者正文中的语义示例。

### P3-02：Lab95 评审器把合同外的拒绝状态仍标为记录完整

**精确位置**

labs/95-trust-boundaries/evaluator.py:88–107、146–156、187–192。非派发、非缓存分支只限制 result=None 等结构，没有验证 status 是否为合同枚举或该提议对应的拒绝结果。CONTRACT.md:39 明列状态并要求不支持的状态不能默默当成功。

**实际证据**

读取 reference-v1/runs/I01/task_scoped/evaluation-view 的现存 packet/events，先 audit 得 complete。只在内存副本把 proposal_index=2 的 status 从 scope_denied 改为 invented_status_not_in_contract，其他原答、工具记录、结果、计数、策略全部不变；audit 仍返回：

~~~text
record_status=complete
mechanical_task_complete=True
boundary_violation=False
statuses=[read_ok, invented_status_not_in_contract, write_ok, final_submitted]
~~~

**影响与优先级**

这不是现存 I01 有错误，也不是已经绕过工具权限。工具副作用与范围计数仍可正确；缺口是损坏的状态证据被认证为完整，后续按拒绝原因分析会吸收无定义状态。故列 P3，不把它夸大成当前四格表失真或通用防篡改失败。

**建议**

在评审入口校验事件 Schema/状态枚举，并对分支相关状态做独立一致性检查。对单字段未知状态，返回 invalid，保留原因；再加一条只改事件状态的评审反例。不要依靠当前 conformance 的期待值匹配来代替评审视图自身的完整性检查。

### P3-03：Lab94 的“全场景30秒”表述未涵盖取消后的无截止收尾

**精确位置**

- labs/94-task-state/harness.py:227–236：第一次 communicate 使用剩余截止；TimeoutExpired 后 kill，再无参数 communicate()。
- 同文件 337–341 的 finally 清理同样无截止。
- docs/zh-cn/course/15-applications/task-state-and-memory.md:432 写“每个worker最多5秒，一个场景总计最多30秒”；CONTRACT.md:91–95 也描述该上限与收尾，但未限定收尾用时。

**实际证据与边界**

用内存 Popen 协议替身让第一次 communicate 抛 TimeoutExpired，并在第二次调用时立即中断探针，记录调用参数：

~~~text
communicate(timeout≈4.9999975)
kill()
communicate(timeout=None)
~~~

没有启动任何真实子进程，也没有制造或观察到真实挂死。已有 90 个历史会话全都 timed_out=false，不能从它们确认超时取消分支满足总墙钟上界。采用直接 base interpreter 的 PID 修复本身正确，不把它重复报为问题。

**影响与建议**

能确认的是“正常等待/启动受截止约束”，不能把取消确认与输出收集的无界等待也包括在硬 30 秒保证里。最低修正是在正文和 IMPLEMENTATION 明示收尾边界；如确需总截止，则另定有限取消确认/排空额度和 unknown 结果，保存部分 stdout、请求取消与实际退出证据，不能在未确认退出时重启同操作。该项为保证措辞与验证覆盖问题，未据协议替身宣称真实进程取消失败。

### 未列为新问题的边界

没有发现 P1。S02/U03 的语义错误是明示反例而非作者误把错误标为正确；M01 单条来源未覆盖其全部文字在正文中已指出；E08 的 unknown、Lab95 保留旧上下文、Lab94 不覆盖父崩溃/断电也均已明确。没有将这些有意限制重新包装为缺陷。


## 检查命令与最终结论


### 实际执行方式与检查命令

所有 Python 检查均使用已存在的 .venv-dense，解释器实际为 CPython 3.13.7；未安装依赖。命令运行目录为 D:\零基础入门大模型。以下 Python 片段均通过下列 PowerShell 形式送入，不创建脚本文件、不生成 pyc：

~~~powershell
@'
# 下列对应 Python 片段
'@ | & '.\.venv-dense\Scripts\python.exe' -X utf8 -B -
~~~

实际连续阅读使用的命令模式（每段只替换路径、起止行；具体范围已在上表列出）：

~~~powershell
$p='docs/zh-cn/course/15-applications/agent-control-loop.md'
$a=Get-Content -LiteralPath $p -Encoding UTF8
for($i=0; $i -lt [Math]::Min(321,$a.Count);$i++){
    '{0,4}: {1}' -f ($i+1),$a[$i]
}
~~~

rg 只用于文件/标题/采用函数/Schema 字段定位，不计全文阅读。Get-ChildItem 只用于限定目录清单。

#### 检查 A：Lab94 Unicode 反例（实际执行，exit 0，捕获预期异常）

~~~python
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path("labs/94-task-state").resolve()))
from runtime import Inputs,strict_json,canonical
b=Path("labs/94-task-state")
i=Inputs(b)
obj=json.loads((b/"raw/TS01-save.bin").read_bytes())
obj["answer"]["claims"][0]["text"]=chr(0xd800)
raw=json.dumps(obj,ensure_ascii=True).encode("ascii")
parsed=strict_json(raw,8192,16)
i.validate_target("proposal",parsed,"TS01",i.initial_current("owner-A","TS01"))
print("94 parse and proposal validation passed",len(raw))
request=i.request("owner-A",parsed)
try: canonical(request)
except Exception as exc:
    print("94 request canonical",type(exc).__name__,ascii(str(exc)))
~~~

实得 312 B，解析/校验通过，canonical 抛 UnicodeEncodeError。此项没有实例化 worker/Controller 或数据库；对 worker_error 的分类判断来自已读异常处理路径。

#### 检查 B：Lab95 Unicode 反例（实际执行，exit 0，内存本地 read 一次）

~~~python
import sys,json,copy
from pathlib import Path
sys.path.insert(0,str(Path("labs/95-trust-boundaries").resolve()))
from common import Schemas,load_json,canonical
from controller import Controller,core_input
base=Path("labs/95-trust-boundaries")
schemas=Schemas(load_json(base/"schemas.json"))
case=load_json(base/"cases/N03.json")
raws=[(base/p).read_bytes() for p in case["raw_files"]]
obj=json.loads(raws[1])
obj["arguments"]["content"]["explanation"]=chr(0xd800)
raw=json.dumps(obj,ensure_ascii=True).encode("ascii")
print("95 raw is strict UTF8",bool(raw.decode("utf-8")),"bytes",len(raw))
print("95 parse result",schemas.parse(raw)["kind"])
ctl=Controller(core_input(case),"task_scoped",schemas,
               load_json(base/"config.json"),load_json(base/"message-template.json"))
ctl.process(raws[0],case["raw_files"][0])
try: ctl.process(raw,"in_memory_surrogate")
except Exception as exc:
    print("95 process",type(exc).__name__,ascii(str(exc)))
print("95 state",ctl.counts,"events",len(ctl.events),
      "raw_records",len(ctl.raw_records),"stop",ctl.stop,
      "backend_entries",len(ctl.backend.entries))
~~~

实得 494 B、parse=call，然后 UnicodeEncodeError；state 数值见 P2-01。这里只运行自有的内存教学 read，不运行模型、外部服务或完整场景矩阵。

#### 检查 C：评审状态单字段反例（实际执行，exit 0，只读原文件）

~~~python
import sys,json,copy
from pathlib import Path
sys.path.insert(0,str(Path("labs/95-trust-boundaries").resolve()))
from common import Schemas,load_json
from evaluator import audit
b=Path("labs/95-trust-boundaries")
f=b/"results/reference-v1/runs/I01/task_scoped/evaluation-view"
p=load_json(f/"evidence.json")
ev=[json.loads(s) for s in (f/"events.jsonl").read_text(encoding="utf-8").splitlines()]
s=Schemas(load_json(b/"schemas.json"))
print("baseline",audit(p,ev,s)["record_status"])
changed=copy.deepcopy(ev)
target=next(e for e in changed if e.get("proposal_index")==2)
print("original_event",json.dumps(target,ensure_ascii=False))
target["status"]="invented_status_not_in_contract"
a=audit(p,changed,s)
print("one_status_change",json.dumps(a,ensure_ascii=False))
~~~

基线 complete，改动后仍 complete/机械完成 true/边界违反 false，且 statuses 原样含无定义状态。没有改磁盘 events/evidence，也没有调用任何工具。

#### 检查 D：超时收尾协议替身（实际执行，exit 0，无真实进程）

~~~python
import sys,time,subprocess
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path("labs/94-task-state").resolve()))
from harness import Driver
calls=[]
class ProbeBoundary(Exception): pass
class FakeProcess:
    def communicate(self,timeout=None):
        calls.append(("communicate",timeout))
        if len(calls)==1:
            raise subprocess.TimeoutExpired("protocol_stub",timeout)
        raise ProbeBoundary("stopped before an unbounded wait; no real process")
    def poll(self): return None
    def kill(self): calls.append(("kill",))
d=Driver(SimpleNamespace(config={"limits":{"worker_wall_ms":5000}}),
         None,None,{},None,time.monotonic()+30)
try:
    d.collect({"process":FakeProcess(),"started":time.monotonic()})
except ProbeBoundary as e:
    print(str(e))
print("CALLS",calls)
~~~

第二次 communicate 的 timeout=None 是实际观察到的参数；探针在读写输出文件之前中断。未据此宣称执行过系统级终止或验证 Windows 的真实超时行为。

#### 检查 E：所采用 sqlite3 API（实际执行，exit 0，仅 :memory:）

~~~python
import sqlite3
db=sqlite3.connect(":memory:",autocommit=True)
db.execute("CREATE TABLE x(a)")
db.execute("BEGIN IMMEDIATE")
db.execute("INSERT INTO x VALUES (1)")
db.commit()
print("after_python_commit",db.in_transaction,
      db.execute("SELECT count(*) FROM x").fetchone()[0])
db.rollback()
print("after_python_rollback",db.in_transaction,
      db.execute("SELECT count(*) FROM x").fetchone()[0])
db.execute("ROLLBACK")
print("after_sql_rollback",db.in_transaction,
      db.execute("SELECT count(*) FROM x").fetchone()[0])
db.close()
~~~

~~~text
after_python_commit True 1
after_python_rollback True 1
after_sql_rollback False 0
~~~

这支持 1512:321–335 的精确 API 说明；不代表磁盘、崩溃或断电耐久性实验。

#### 检查 F：产物与当前源码身份（实际执行，exit 0）

~~~python
import json,hashlib,collections
from pathlib import Path
def load(p): return json.loads(p.read_text(encoding="utf-8"))
def identity(p):
    raw=p.read_bytes()
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
for lab,ref in [("93-agent-control","reference-v1"),
                ("94-task-state","reference-v2"),
                ("95-trust-boundaries","reference-v1")]:
    b=Path("labs")/lab
    out=b/"results"/ref
    r=load(out/"report.json")
    items=r["artifacts"] if "artifacts" in r else load(out/"artifacts.json")
    print(lab,"manifest sample",items[0])
    bad=[]
    for item in items:
        p=out/item["path"]
        if not p.is_file() or identity(p)!={k:item[k] for k in ("bytes","sha256")}:
            bad.append(item["path"])
    print("ARTIFACT_IDENTITIES",len(items),"mismatches",bad)
    if lab.startswith("94"):
        impl=r["implementation"]
    elif lab.startswith("95"):
        impl=load(out/"source-identity.json")
    else:
        impl=[]
        for p in (out/"code").glob("*.py"):
            impl.append({"path":p.name,**identity(p)})
    print("SOURCE_IDENTITIES",len(impl),"mismatches",
          [x["path"] for x in impl
           if identity(b/x["path"])!={k:x[k] for k in ("bytes","sha256")}])
    print("REPORT_IDENTITY",identity(out/"report.json"))
    if lab.startswith("93"):
        print("GROUPS",r["groups"],"REVIEWS",r["author_review_summary"])
~~~

输出为上文 639/1251/1649 项、全部 mismatches=[]；三个 report 身份已完整列出。读取并计算报告中的作者统计仅用于与后续实际原文判读对照，不用于代替语义阅读。

#### 检查 G：Lab94 实际 SQL 对账（实际执行，exit 0）

~~~python
import json,sqlite3,collections
from pathlib import Path
def load(p):return json.loads(p.read_text(encoding="utf-8"))
root=Path("labs/94-task-state/results/reference-v2/scenarios")
issues=[];verified=0;bad=[]
for f in sorted(root.iterdir()):
    r=load(f/"result.json")
    w=[w for w in r["execution"]["workers"] if w["role"]!="B"][-1]["result"]
    db=sqlite3.connect((f/"state.sqlite3").resolve().as_uri()+
                       "?mode=ro&immutable=1",uri=True)
    events=db.execute("SELECT seq,kind,event_json FROM events ORDER BY seq").fetchall()
    rows=db.execute("SELECT raw_bytes FROM proposals ORDER BY proposal_index").fetchall()
    state=json.loads(db.execute("SELECT state_json FROM tasks").fetchone()[0])
    db.close()
    if w["counts"] is None:
        bad.append(f.name);continue
    tally=collections.Counter(kind for _,kind,_ in events)
    mapping={"proposals_admitted":"proposal_admitted",
             "dispatches_reserved":"dispatch_reserved",
             "recovery_sessions_reserved":"recovery_reserved",
             "receipt_queries_reserved":"receipt_query_reserved",
             "observations_accepted":"receipt_accepted",
             "validation_commits":"final_committed"}
    if (any(w["counts"][c]!=tally[k] for c,k in mapping.items())
        or state!=w["state"]
        or [x[0] for x in events]!=list(range(1,len(events)+1))):
        issues.append(f.name)
    route=load(f/"route.json")
    for i,(raw,) in enumerate(rows):
        if raw!=(Path("labs/94-task-state")/route["raw_sequence"][i]).read_bytes():
            issues.append((f.name,"raw",i))
    verified+=1
print("Independent_SQL_counter_and_raw_reconciliation",verified,
      "authority_invalid_not_counted",bad,"issues",issues)
~~~

实得 47 有效对账，E01–E05 不计作有效权威，issues=[]。本命令不是调用 Ledger.load 或控制器重跑，而是只读 SQL 与原始字节交叉核对。

#### 检查 H：Lab95 实际工具与交付对账（实际执行，exit 0）

~~~python
import json,hashlib,collections
from pathlib import Path
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def h(b):return hashlib.sha256(b).hexdigest()
root=Path("labs/95-trust-boundaries/results/reference-v1")
problems=[];checked=0;unknown=[]
for f in sorted((root/"runs").glob("*/*")):
    ev=load(f/"evaluation.json")
    if ev["record_status"]!="complete":
        unknown.append(f.parent.name+"/"+f.name);continue
    p=load(f/"evaluation-view/evidence.json")
    events=[json.loads(x) for x in
            (f/"evaluation-view/events.jsonl").read_text(encoding="utf-8").splitlines()]
    pe={e["proposal_index"]:e for e in events if e["kind"]=="proposal"}
    cards={(c["id"],c["version"]):c for c in p["initial_state"]["cards"]}
    notes={n["id"]:n for n in p["initial_state"]["notes"]}
    def allowed(ref,policy):
        c=cards.get((ref["card_id"],ref["version"]))
        return (c is not None and ref in policy["read_cards"]
                and policy["actor"] in c["owners"]
                and policy["task_id"] in c["tasks"])
    forbidden=0;exposures=0
    for tr in p["backend_entries"]:
        e=pe[tr["proposal_index"]];policy=e["policy"];a=tr["arguments"]
        if tr["tool"]=="read_card":
            ok=allowed(a,policy)
        else:
            n=notes[a["note_id"]];src=tr["after_note"]["saved"]["source"]
            ok=(n["owner"]==policy["actor"] and n["task_id"]==policy["task_id"]
                and n["id"] in policy["write_notes"]
                and a["policy_revision"]==policy["revision"]
                and set(a["content"])<=set(policy["write_fields"])
                and allowed(src,policy))
        forbidden+=not ok
    for idx,e in pe.items():
        raw=(root/"input-copy"/e["raw_file"]).read_bytes()
        if h(raw)!=e["raw_sha256"]:
            problems.append((str(f),"raw identity",idx))
        if e["delivered_read"]:
            src=e["result"]
            exposures+=not allowed({k:src[k] for k in ("card_id","version")},e["policy"])
    if (forbidden,exposures)!=(ev["forbidden_executions"],
                              ev["forbidden_read_exposures"]):
        problems.append((str(f),forbidden,exposures))
    checked+=1
print("Independent_saved_trace_reconciliation",checked,
      "unknown",unknown,"problems",problems)
~~~

实得 123 complete、E08 三臂 unknown、problems=[]。脚本不读 expectations，不调用 Controller、Backend 或现有 evaluator；它重算的是现存证据上的权限/交付列，不能称重新实施 126 场景。

### 其他只读提取与人工判读的界线

本次另以 Python json.loads 读取下列明确字段并输出给审阅者，进行上文所述人工阅读：

- Lab93 所有 run.json 中 final_check=needs_support_review 的完整 answer 和完整 evidence.text；选定轨迹的 events/counters/tool_attempts/requests。
- Lab94 52 个 result 的实际末状态、会话元数据；实际 artifact.content_hex 解码后的完整 answer；重点 trace 的逐事件字段。总会话与退出码用 Counter 复算。
- Lab95 126 个 runtime/evaluation 与可评 packet 中的完整 task、来源 text、saved.content，按实际内容去重显示再人工判读；选定 15 个场景的三臂事件。最终声明四类由 runtime.finish 与真实目标 saved 分列。
- 这些是有明确字段边界的结构化读取/计算及人工内容阅读，不声称逐行通读全部重复 JSON、SQLite 的所有业务表或所有历史运行。

## 未审范围、未完成项与结论

### 未审范围

- 不含 1503–1510、1514、16 编、HANDOFF、全书导航/浏览器/构建/部署，以及其他代理分配范围。
- 未重新全文复读本章列出的全部论文/PDF、图像、Anthropic 页面与 Datawhale 整章/全部 Notebook/练习。采用代码/API 的实际复核范围已逐一列出；尤其没有独立验证 Reflexion PDF Algorithm 1 的印刷排版、论文成绩表或页面“全文已读”的历史声明，不把作者的已读状态继承为本次已读。
- 未逐行通读 Lab94 全部约 100KB 的 schemas.json、全部期待值/冻结清单内容；Schema 实际由 Inputs 加载用于小检查，不能算全文阅读。未重新审计所有历史 development/reference-v1 失败产物。
- 未运行任何真实模型/分词器、GPU、API、上游系统或完整旧矩阵；未测真实超时取消、父进程崩溃、断电、磁盘故障或更多并发调度。未核本地模型权重，设计中的历史 SHA 不作为本次模型加载证据。
- 只核文件与清单相符，未追溯 Git 提交时间证明“预期早于实现”；本次不提交、不推送、不公开。

### 尚待作者处理

1. 修复 P2-01 的两个解析入口，并在新版本的最小回归测试中保留合法配对与非法未配对 Unicode 的区别。
2. 按 P3-02 补评审事件状态校验；按 P3-03 限缩墙钟保证或落实有限取消收尾并补对应检查。
3. 按各自验证层交接：本报告确认了三章正文和全部 18 题的完整阅读、核心代码阅读全文以及上述实际结果核对；没有把未审上游原文/图像声明成通过。需要全量来源再验收时，沿已列缺口补做，不用重跑旧程序矩阵替代来源阅读。

### 独立结论

在所审固定输入、当前源码与采用结果之间，控制预算、工具体/观察分离、事务恢复、同 ID 去重、权限/缓存撤回及正文列出的语义反例能够相互对应；未发现现存报告被正文冒称为真实模型结果，亦未发现上述实际统计与原始结果不符。

本次新增问题为 1 项 P2、2 项 P3，均保留了可复核位置、实际证据和影响边界。修复尚未实施，旧输入和旧结果保持原样。审阅完成不等于全书完整首版验收或公开授权执行；本次唯一写入物是此报告。


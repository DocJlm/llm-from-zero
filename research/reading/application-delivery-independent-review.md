# Lab96 与 1514 独立审阅

审阅日期：2026-10-06。状态：本次分配审阅完成，发现待修正项；不等于产品修复完成、整书验收或公开授权门槛已满足。

## 授权、独立性与范围

本审阅只写本文件，不改正文、实验、冻结输入、既有结果或主作者交接文件；不提交、推送、公开、部署，不安装/启动上游系统、模型、GPU或付费API，不启动书站浏览器，不再派代理。上游快照仅作资料。审阅结论自行由当前源码、正文、合同与指定实际证据得出，不以主作者报告替代独立分析。

分组阅读范围：①新正式1514正文八节及六题完整解答；②Lab96全部15个运行模块；③UI采用组件、原合同及v2/v3/v4补充；④构建/doctor、相关关键测试和实际验收记录。1503–1513其他正文不在本审阅者本次具体分配范围内。不会把文件枚举、搜索命中、自动摘要或旧矩阵重跑称为全文阅读。

正文 `docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md` 实际为64323 B，SHA-256 `d237e0519138a1c9ccabf4652e6f06ecc8b81830832b98bcfccbcdd594199a56`，与分配身份一致。

## 已完成的逐段阅读

- 根 `AGENTS.md` 全文。
- 正文840行，依次读取1–175、176–360、361–560、561–840；八节与六题完整解答全部读完。公式BM25、时间区间并集与质量分母均直接阅读，未用摘要代替。
- `src/llm_study_assistant/` 下全部15个 `.py`：`__init__` 1–3、`__main__` 1–3、`checking` 1–105、`cli` 1–257、`jsonio` 1–124、`network` 1–293、`network_worker` 1–100、`resources` 1–147、`retrieval` 1–172、`runtime` 1–823（分1–220、221–470、471–680、681–823）、`scheduler` 1–70、`server` 1–340、`store` 1–217、`transport_protocol` 1–92、`vllm` 1–73。
- UI：`StudyAssistant.vue` 1–296（1–240、241–296）、`AttemptPanel.vue` 1–96、`client.js` 1–39全文。
- 合同：`CONTRACT.md` 1–97、`CONTRACT-ADDENDUM-v3.md` 1–25、`HTTP-ADDENDUM-v4.md` 1–7、`input-amendment-v2.json` 1–46、v3 1–69、v4 1–31；`PERSISTENCE.md` 1–41（输出截断处21–35另补读）、`HTTP.md` 1–42、`NETWORK.md` 1–43、`STATE-AND-LIMITS.md` 1–46、`PRODUCT-CHECKS.md` 1–39。
- 构建：`scripts/build_release.py` 1–116、`pyproject.toml` 1–28、`MANIFEST.in` 1–10全文。
- 验收：`research/application-delivery-installed-product-acceptance-v1.json` 1–84、`application-delivery-distribution-acceptance-v1.json` 1–78、`application-delivery-http-ui-implementation-acceptance-v1.json` 1–118全文。记录的“独立环境”不解释为独立评审；112案例不解释为同一wheel全量验证。

所有未特别注明前缀的Lab96相对路径均以 `labs/96-assistant-delivery/` 为根。后续具体证据、检查与最终结论追加于下。

## 结论与优先级

发现 **3项P2、1项P3；未确认P1**。前三项涉及CLI/UI对对象和当前状态的呈现，第四项影响诊断原件复制。均有当前代码位置与小型内存检查支撑，不是照抄既有审校意见。建议先修P2并针对相应路径复验，再接收本次产品审阅；不要求重复旧112案例来代替定点修复。

正文八节及六题的核心解释、纸面算例、实验设计与验证范围总体相符，没有发现需要单独列级的正文数学错误。发现的实现问题使正文关于“CLI与网页应看到同一件事”“换任务时清理旧输入”的部分承诺尚未完全兑现。模型实验仍为设计，不能据本审阅升级为真实模型验证。

### P2-01：选择另一尝试失败后，显示和保存仍指向旧草稿

- **位置**：`ui/src/StudyAssistant.vue:85–88`；相关 `:19`、`:70–76`、`:157–164`、`:272–278`。
- **触发**：先打开已完成尝试A，再点击历史中的尝试B；B详情读取遇到网络失败、HTTP错误或记录完整性错误。
- **代码证据**：`chooseAttempt`先将`selectedAttempt`改为B，但没有清空`view`。`readAttempt`仅在成功取得全部数据后才`applyView`，异常由`action`捕获并结束busy，旧A的`view`仍存在。`saveable`只核`view`的完成状态/草稿/可见性，不核其ID等于当前选择。历史高亮和重算目标使用B，答案和保存请求使用A。
- **独立检查**：直接抽取当前SFC的script setup，在Node内存环境执行原函数；将B读取模拟为明确失败。输出为`selected="missing-attempt"`、`displayed="attempt-a"`、`saveable=true`、`error="record_missing"`。这里的短ID和失败是审阅者构造的状态输入，不是假称浏览器或真实HTTP运行；正常历史项读取失败具有同一分支。
- **影响**：读者已经选择B且看到错误，但仍可填写标题、把A的草稿保存；“重算”又会作用于B。后端对A的保存在身份上合法，因此后端的绑定检查不能识别这类前端意图错位。未证明跨owner或撤权绕过。
- **建议**：切换选择时立即撤下旧`view`，或在读取失败时把选择整体回滚到A；将`saveable`等操作同时绑定`view.attempt.attempt_id === selectedAttempt`和当前task。对“已有可保存A→选择B读取失败→不得保存A为B的结果”加定点状态/组件检查。

### P2-02：跨任务打开笔记编辑，未切换问题、历史和待确认请求

- **位置**：`ui/src/StudyAssistant.vue:179–186`；相关 `:55–60`、`:79–83`、`:129–138`、`:263–272`。
- **触发**：在任务A中输入问题（也可已有待确认的`pendingAsk`），从笔记列表打开属于任务B的笔记，点击“修改这份笔记”。
- **代码证据**：`editNote`直接赋值`taskId=note.task_id`并读取B的来源，但未经过`chooseTask`的输入清理，也不调用`loadHistory`。旧`query`、`mode/topK`、`history/historyCursor`和`pendingAsk`继续存在。
- **独立检查**：执行原`editNote`，提供两项受控只读返回（B的note source和B的attempt）。输出为`task="task-b"`、显示`attempt-b`，但历史仍为`[{attempt_id:"attempt-a",task_id:"task-a"}]`，游标仍为`cursor-for-a`，问题仍为`UNSENT_A_QUESTION`，待确认请求仍属于`task-a`。实际函数没有发出B的历史查询，调用列表只有note/source和attempt两项。
- **影响**：B任务标题下出现A的问题和历史；点击普通提交会把A遗留问题作为B的新问题，点击“用原请求ID重取结果”又会重取A的请求。保存本笔记时的revision CAS仍有效，但无法纠正任务面板的错位。这也说明`PRODUCT-CHECKS.md:26`中对任务切换清理的观察只覆盖已测切换路径，不能覆盖此路径。
- **建议**：抽出统一的任务上下文切换操作，跨任务编辑先清理普通问题/模式/旧历史游标并加载B历史，再填入所选笔记的编辑字段。未确认请求不能无提示丢失，可留在独立、明确标示所属任务的恢复入口；不要在B的问题框下继续呈现A的重取按钮。定点验证A→B笔记编辑及有待确认请求两种情况。

### P2-03：默认CLI摘要把最新审核和既有保存状态说错

- **位置**：`src/llm_study_assistant/cli.py:219–227`；相关 `runtime.py:600–634`、`cli.py:150–152`、`ui/src/AttemptPanel.vue:13`。
- **触发**：对已经人工审核、或已经保存过笔记的尝试执行默认`show`（不带`--json`）；同request_id重复`ask`返回旧尝试也走同一显示函数。
- **代码证据**：`display`只打印`draft.initial_review_state`，忽略同一AttemptView中的`review.overall`；只要有draft就无条件打印“尚未保存为笔记”。该视图本来没有一个能支持“从未保存”的字段。
- **实际数据与检查**：将`results/installed-browser-v2/UI-cancelled.json`中已有`review.overall="supported"`的真实AttemptView交给从当前`cli.py` AST抽出的原`display`，实际打印`草稿：draft-e5c0ba8720354fd88808206ff9275c8d；审核：unreviewed`。另核`results/distribution-v5/reader-results.json`：回执为`committed`、读回笔记revision=1，且笔记draft_id等于original_view草稿；同一`display(original_view, False)`仍打印“尚未保存为笔记；保存是单独的操作。”没有再次保存、更新或修改这些原结果。
- **影响**：同一尝试在网页与CLI显示不同审核结论；已有保存事实被默认摘要否定，恰好会误导本章要教的“先确认原操作、不要凭界面误判再写”。JSON视图与真实回执没有被破坏。
- **建议**：分别显示初始状态及存在时的最新审核，或以明确标签显示`review.overall`。把无依据的“尚未保存”改为“本次查看没有发起保存；是否已提交请查询对应操作/笔记”，或增加受授权的实际保存关联查询后再显示状态。定点检查已审核/已保存的历史默认CLI输出与JSON输出一致。

### P3-01：诊断原件的文本解码和复制静默去掉UTF-8 BOM

- **位置**：`ui/src/StudyAssistant.vue:198–208`、`:290`。
- **代码证据**：`new TextDecoder('utf-8', { fatal: true }).decode(bytes)`未设置保留BOM的`ignoreBOM:true`；默认处理会移除开头BOM，之后`copyRaw`复制的是转换后的`rawText`，按钮却称“复制原始文本”，面板字节/SHA仍来自原件。
- **实际输入**：使用已有`results/network-http-final/N38-raw.json`中的generation_response，真实保留580 B，以`efbbbf`开头；原SHA与元数据均为`110998386eca41042cc44701b2c36c4045500f1a5cf019e6ea8a76a2b9dfbc33`。
- **独立检查结果**：用同一TextDecoder配置解码并重新UTF-8编码，得到577 B，SHA为`2d4757e38cd79eb0ea1421ac9fd07e86f9e450bebf77ebc806fb1f852d5c57f3`。该N38的实际后端结果是`backend_json`；复制出去时恰好去掉了应保留的失败原因。
- **影响**：排错者复制“原始文本”后可能无法重现BOM拒绝，且复制结果与旁边显示的SHA不符。数据库中的Base64/原件保持正确，因此不列为后端原件损坏。
- **建议**：保留BOM解码并明确其存在，或者提供始终保持原字节的Base64/字节下载入口，把展示文本与字节原件区分。用既有N38字节做小型复制往返检查即可，不必重跑网络矩阵。

## 已检查的关键边界：未据此编造缺陷

| 边界 | 当前实现与实际证据 | 本次判断 |
|---|---|---|
| 草稿、任务、目标笔记 | `runtime.py:644–686`在同一写事务调用`_draft`，核任务/owner及note目标，再核expected_revision；`_view:573–611`核packet/check/artifact/draft关系 | 正常请求不能单靠另一个合法ID跨任务保存。C20实际`note_scope`且笔记修订仍1；C29原件跨尝试实际`artifact_scope`。未发现授权绕过。 |
| 当前授权与来源修订 | `checking.py:9–21`、`runtime.py:564–634,719–744`；原操作重取经`_operation_scope:183–206` | C21实际historical且保存source_stale；C22实际redacted且保存source_forbidden。安装版撤权记录为200/redacted/空packet、draft、requested_artifact，旧令牌401。只读历史不是绕过范围的入口。 |
| 保存回执与CAS | `store.py:114–150`显式事务；`runtime.py:162–181,654–686`完整请求摘要去重及同事务note/receipt | C18同ID原回执、异内容operation_conflict且只有1修订；C19新ID旧revision也冲突。S01/S02事务内退出后无笔记/回执，S03 COMMIT后丢回复可重取revision1；S04/S05有明确ROLLBACK。不是断电耐久性认证。 |
| 人工审核与历史快照 | `runtime.py:688–717,719–731`；C15的实际ReviewRequest和读回NoteView | C15机械通过的反向主张由人工判unsupported，旧saved_review_state仍unreviewed、latest_review为unsupported。归并顺序、空主张不适用与正文一致；CLI呈现缺陷另列。 |
| 父/worker退出 | `network.py:155–293`拥有Popen句柄、有限队列/帧、正常退出后才complete；`network_worker.py:53–92`只做单次HTTP、不写业务库；`_recover:125–146`不按旧PID杀进程、不重发 | S08原父退出73，观察句柄在父子活跃时取得，父退出后worker曾仍活跃，最终退出120；观察期间业务库SHA一致、恢复生成请求0。不能把锁释放说成孤儿已退出，也不能把120说成正常响应。 |
| 取消与未知 | `_exchange:451–480`持久发送意图；生成状态独立于tokenize。实际安装版UI-cancelled中生成响应4 B、complete=false，cancelled/submitted_unknown、server_cleanup=unknown | 源码与正文5.4的限定观察一致；受控响应来自N01作者值，不是模型执行。未把取消回执当作远端停止证明。 |
| 输入/材料/worker容量 | `retrieval.py:144–164`完整末段移除；v3两条64 KiB扩展只作用extract原体和父到子start；worker stdout仍16 KiB | B01 6段/候选21854 B；B02 5段/候选35920 B；B03 messages21645 B/tokenize请求21845 B/generation请求21948 B实际经HTTP；B04假包未导入；W08超限stdout仍worker_protocol并确认退出。 |
| tokenize和生成IDs | `runtime.py:492–523`、`vllm.py:24–73`、wire Schema | N12输入[101,102,103]与生成[101,102,999]被backend_contract拒绝；N13的3+2≠6被拒绝；N26三次8000-token作者预检后input_budget且未生成。字节预算与token预算没有混为一谈。 |
| CLI/HTTP路由 | `cli.py:123–179`与`server.py:263–312`调用同一Runtime；Host/Origin/令牌、长度与路由绑定在server:196–224、291–308 | 未发现任意URL/文件/SQL入口；网页不能直接配置策略，也不提供replay_fixture模式。CLI默认摘要问题另列。 |
| 打包资源/doctor | `resources.py:39–82`核规范清单、必需文件和实际成员；doctor先核包，再核资产/数据，缺Schema不回源 | 自行按归档逐成员核验v5/v6与当前源码，见下；已有坏Schema实际doctor/init均package_integrity，无新库。此审阅未重新安装。 |

**关于事先指出的`server.load_web_assets`唯一性表达式**：`:29`确实用无前导斜线的path查最终带斜线的assets键，作为通用去重检查不正确。但当前可信内层清单实际只有`index.html`和两项不同assets路径；`ui/build-manifest.mjs:5–14`从目录项生成，不会生成重复文件名；正式Runtime/doctor先以外层发行清单校验这个内层清单的精确字节（`resources.py:70–79`、`runtime.py:21`）。篡改内层清单而不改可信外层预期会被拒绝。能一并改写所有预期清单不属于这里的来源真实性保证。因此未将此已知表达式升级成当前包可触发的独立缺陷。若以后扩展到可配置清单，可一并修正键归一化。

## 正文、六题与实验设计核对

- 第1–2节：attempt/operation分工、包资源与用户库分离、doctor无库ready、init已有库拒绝、serve写锁与CLI只读均找到实现。版本号与归档摘要不等价的解释正确。实际构建入口与命令参数能对应源码；此审阅没有重新构建。
- 第3节：BM25使用允许集合内非空token片段统计，query去重、正值IDF、自然对数、k1=1.2/b=0.75与源码/数据一致；显示舍入不参与排序。600码点切片和半开区间与`chunks`一致。12000/24576字节及8192窗口+512保留量明确区分。预检后服务可变化的限制已写明。
- 第4–6节：六层检查顺序、当前来源、逐字摘录相等、逐claim审核、不将语义判断改写机械记录、回执去重/CAS、旧资料historical与撤权redacted、重算强制extract等对应代码。一个完成尝试不等于已保存，这个解释正确；CLI无依据地断言未保存是实现问题P2-03。
- 第5节纸面时间：60+80+30=170 ms，区间并集[10,130)=120 ms，150−120=30 ms；未误称CPU时间。恢复耗时下界与代码同一process_instance限制一致。
- 第7节/model-design：4 profiles×8 cases=32计划位置；每配置M04/M08不生成，4×6=24计划生成；CPU/HF FP32、GPU/HF FP32/BF16、GPU/vLLM FP16分别列条件；当前只有vLLM HTTP适配器，HF是设计。多卡是完整副本分配独立题目，没有写成张量并行。3/4与3/6明确不同分母，失败/未知保留；没有把替身IDs算吞吐。
- 练习1：缺Schema与归档身份定位成立；不删工作库、不重跑模型有据。练习2：unsupported、子工作130 ms、保存未知三个判断正确。练习3：70+90+30=190，重叠50，并集140，总墙钟180，剩40；不同进程不按本合同直接相减为4 ms。练习4：show/operation、recompute强制extract、replay、显式新generate对应CLI；练习5：资料、策略、分词、原操作查询四种变化区分正确。练习6：给出的duplicate-key原字节为81 B，代码严格拒重复键，后层not_run；没有预造本次UUID或模型指标。
- 正文关于安装版UI清理状态的说明应在修复P2-01/P2-02后再闭合验证。没有重复主作者的VitePress网页验收。

## 发行身份与实际检查结果

本次只读归档，用Python标准库zipfile/tarfile/hashlib直接核对成员，没有安装、解包到磁盘或启动程序。

| 对象 | 实际字节/SHA-256与结果 |
|---|---|
| v5 wheel | 140092 B；`021322f3684faa6a6bbf9747e30e14e498425f0dc194d85b3ffe59ddc7712063` |
| v6 wheel | 140104 B；`bd9c8cfaaf2c0b9a12b15153e3fae512640640141c57162454731eeedf8c4bb0` |
| 两包中的package-manifest.json | `9b2c2d032dfec5c0f7708ba99d0f658cd16807466ebea69beed0dcb55d79a8ca`；46列入成员，另加清单自身=47文件；每项bytes/SHA全部相符 |
| v5→v6桥接 | 全47个package文件字节相等；两归档自身SHA不同不影响这个限定结论 |
| 当前15个运行模块→v6 | 全15个.py逐字节相等 |
| 当前UI→v6源码归档 | StudyAssistant.vue、AttemptPanel.vue、client.js逐字节相等；审阅对象没有偏离v6源UI |
| 原输入冻结 | input-freeze.json的147个文件逐个bytes/SHA核对均未变；不是逐文件阅读或重跑147测试的宣称 |

这些桥接只把相同运行字节关联到v5的既有安装版观察。它们**不把旧112案例变成在v6上全量执行**。`research/application-delivery-installed-product-acceptance-v1.json:55–56`明确该限制；后续维护不能把本审阅内存检查数叠进冻结120覆盖。

本次检查环境：PowerShell；Python3.13.7（标准库用于只读JSON、AST、归档、摘要）；Node内存执行组件函数及TextDecoder。查询到全局jsonschema为4.25.1，区别于目标包声明4.26.0；**没有用这个全局环境冒充正式Runtime/Schema验收**，也没有为审阅安装或改动依赖。所有Python检查使用`-B`；未新建临时数据库、临时结果目录或额外脚本文件。

## 补充阅读清单与证据取样范围

以下均实际展开正文/代码读取，不把JSON文件被解析过视作全文审阅。

### 完整读取

- 关键测试：`tests/run_core.py` 1–188；`run_network.py` 1–285；`run_workers.py` 1–68；`controlled_worker_peer.py` 1–36；`run_state.py` 1–307（1–180、181–307）；`state_actor.py` 1–143；`run_budget_boundaries.py` 1–126；`run_frontend_http.py` 1–80；`run_http_lifecycle.py` 1–201；`run_distribution.py` 1–178；`installed_ui_session.py` 1–212；`run_development_checks.py` 1–283（末段260–283另补读）。这些脚本均未执行。
- UI其余采用代码：`ui/src/main.js` 1–6、`ui/vite.config.js` 1–9、`ui/build-manifest.mjs` 1–15、`ui/package.json` 1–9、`ui/index.html` 1–11、`ui/SOURCES.md` 1–11、`ui/src/book-base.css` 1–16、`ui/src/style.css` 1–10（压缩CSS长行1–2另补读）。没有把源码审阅写成渲染检查。
- Lab96说明：`README.md` 1–31、`INSTALL.md` 1–55、`CLI.md` 1–34、`PACKAGE.md` 1–38、`SOURCES.md` 1–24、`MODEL-DESIGN.md` 1–52、`model-design.json` 1–338、`DISTRIBUTION.md` 1–41、`HTTP-AND-UI.md` 1–48、`IMPLEMENTATION.md` 1–92。README明确原合同“未实现”文字是冻结时历史状态，故未把这些历史标签编造成当前功能缺失。
- 包内数据：`data/course-pack.json` 1–107（14份原创材料全文，其中13份course、1份隔离演示）；`retrieval-config.json` 1–84；`prompt-template.json` 1–14；`limits.json` 1–41；`default-policy.json` 1–16；`default-config.json` 1–13；`runtime-extension-limits.json` 1–8；`vllm-profile.example.json` 1–19。
- Schema：`schemas/vllm-wire.schema.json` 1–468（分1–235、236–468）；`vllm-profile.schema.json`和`runtime-extension.schema.json`全文。
- 补读其余研究验收文件：`research/application-delivery-core-implementation-acceptance-v1.json` 1–117、`network-implementation-acceptance-v1.json` 1–108、`state-implementation-acceptance-v1.json` 1–120、`course-source-acceptance-v1.json` 1–37，以及`application-delivery-research-acceptance.json` 1–38、其v2 1–79、v3 1–87、v4 1–72、v5 1–74。缩写前缀均为`research/application-delivery-`。
- 实际小型结果全文展开：`results/distribution-v5/damaged-copy.json`、`results/missing-js-final-v1/report.json`、`results/installed-browser-v2/report.json`、`results/installed-serve-signal-v1/report.json`（JSON完整对象逐字段输出）。它们是作者既有执行记录，不是本审阅新执行。
- 研究采用合同：`research/reading/application-delivery-runtime-contract.md` 1–50全文。

### 明确限定的部分读取/结构读取

- `schemas/app.schema.json`不是3988行全文通读。本次读取下列`$defs`的**完整结构**：Id、AskRequest、Packet、Evidence、Answer、ModelAnswer、Draft、SaveRequest、ReviewRequest、GenerationProfile、RawArtifact、AttemptView、Citation、Claim、TokenPrecheck、Check、Attempt、Receipt、Note、Review、ArtifactView、RuntimeConfig、Policy、RecomputeRequest。采用了完整定义序列化输出而非摘要，逐字段核形状/上限/条件；其余定义未展开阅读。重要范围：Policy145–208、AskRequest500起、Recompute583–610、Evidence635起、TokenPrecheck847–895、Packet896起、Citation1049–1066、Claim1067–1089、Answer1090起、ModelAnswer1153起、RawArtifact1167起、Check1389–1615、Draft1616起、Attempt1718–1960、SaveRequest2100起、Note2150–2274、Receipt2275–2439、ReviewRequest2469起、Review2523–2602、AttemptView2674起、GenerationProfile3157起、RuntimeConfig3238–3298、ArtifactView3603–3620。
- `data/replay-fixtures.json`只完整展开并解码`receipt-duplicate-key`记录：81 B，SHA `40e842fe14797904c696d21f581514307c78d31ee2bcfcf376de85623abac53c`，与正文练习6一致；没有把其他Base64原件仅凭存在算作阅读。
- `fixtures/core-index.json`完整读取用于导航；C01–C29另只枚举title/步骤名定位。重点完整展开C15、C18、C19、C20、C21、C22、C28、C29的steps/input/expected，并对照`results/core-http-final/C*.json`的observed_steps、错误、真实ID、前后效果数量和相关审核/可见性字段；没有声称通读这八份大型结果的全部事件/正文重复副本。
- `fixtures/state/s01–s05,s08.json`读取fault、target_operation、expected；`results/state-http-final/S01–S05,S08.json`读取实际marker/outcome、事务语句、恢复回执、前后计数；S08另读actor、observer、实际请求数、数据库SHA与恢复尝试关键状态。先有故障输入/真实观察，再作判断，不仅取passed字段。
- `fixtures/network/n01–n38.json`的title/expected只作导航。重点N12/N13/N26/N29(v2)/N38读取controls及解码后的协议关键输入；对照`results/network-http-final`同案例的request paths、attempt终态、token预检/丢弃段、worker退出字段；N38另读`N38-raw.json`生成响应全部原字节并验证SHA。N26的8000个相同101 token用长度与取值集合作程序核对，未将打印截断的重复数组称全文阅读。
- `results/boundary-http-final/B01–B04.json`：读取实际view的evidence数、material/message字节、原件角色/大小、shadow_imported；对照已全文阅读的边界检查器输入构造。`results/worker-http-final/W08.json`读取actual及exit/thread字段，未冒称worker矩阵全审阅。
- `results/distribution-v5/reader-results.json`读取question、original_view、save_request、receipt、reopened_note关联及诊断需要字段；`results/installed-browser-v2/UI-cancelled.json`读取attempts中的完整目标AttemptView、审核、原件元数据，及用于定位取消的状态；其他重复body/全部动作流未通读。
- v5/v6 wheel与v6 sdist执行**字节清单核对**，不是把二进制/minified JS称为全文源码阅读；`input-freeze.json`执行147项身份核对，未逐行研读整个清单。`ui/package-lock.json`、licenses全文不在本次技术审阅中逐项复读，已被归档清单包含。

### 采用上游源码的具体回读

这些文件只作为固定版本资料读取，没有导入/安装/执行：

- `.references/application-delivery/runtime/vllm-tokenize-protocol.py` 1–190、`vllm-tokenize-serving.py` 1–195全文：`TokenizeChatRequest`完整messages与模板参数；`build_tok_params`不以模型窗口截断tokenize；实际response以input_ids长度及max_model_len构造。
- `.references/inference-service/protocol/source/vllm/entrypoints/openai/chat_completion/protocol.py` **1–148、213–305、571–626**：ChatMessage/Response/Choice、采用的部分请求默认值及build_chat_params/build_tok_params。未列出的范围不计已读，不称全文阅读。
- `.references/inference-service/protocol/source/vllm/entrypoints/serve/engine/protocol.py` 1–115全文：extra处理、ErrorResponse与UsageInfo字段。
- `.references/inference-service/generation/source/vllm/entrypoints/openai/chat_completion/serving.py` **1067–1181**：非流式结果的finish_reason、return_token_ids、usage长度算术、prompt_token_ids实际组装。该段明确支持本应用的wire核对逻辑；不等于真实服务兼容/ABI已验证。
- `research/reading/application-delivery-runtime-ledger.json`只把259–496的这些source_id/identity/ranges/观察用于定位；首次大输出其他部分被截断，不计全文阅读。前任作者的阅读声明不转记为本审阅者已通读。没有沿账本扩展审查所有上游产品。

## 实际检查命令与输出

所有命令在 `D:\零基础入门大模型` 执行。阅读用`Get-Content -LiteralPath ... -Encoding UTF8`按本报告列出的行段输出；`rg`只枚举/定位，未据此报全文已读。第一次目录枚举范围过宽导致输出截断，随后改为分组读取；该枚举不构成审阅证据。正文哈希用`Get-FileHash -Algorithm SHA256`核得指定值。

### 检查A：执行当前组件原函数的内存状态检查

下面是实际执行的PowerShell命令；不启动Vue应用、HTTP或浏览器，`ref/computed/api`为受控的最小状态测试替身，函数体直接读取当前SFC。该方法只证明函数状态转移，不替代挂载后的端到端UI验证。

```powershell
@'
const fs = require('node:fs'), vm = require('node:vm');
const source = fs.readFileSync('labs/96-assistant-delivery/ui/src/StudyAssistant.vue','utf8').split('<script setup>')[1].split('</script>')[0].replace(/^import .*$/mg,'');
const calls=[];
const ctx=vm.createContext({ref:value=>({value}),computed:fn=>({get value(){return fn()}}),onBeforeUnmount:()=>{},createClient:()=>async path=>{calls.push(path);if(path.includes('/source'))return {attempt:{attempt_id:'attempt-b'}};if(path==='/api/attempts/attempt-b')return {attempt:{attempt_id:'attempt-b',task_id:'task-b',status:'completed'},draft:{draft_id:'draft-b',origin:'extract',answer:{claims:[]}},visibility:'current',events:[],events_complete:true};throw Object.assign(new Error('controlled read failure'),{code:'record_missing'})},makeId:p=>p+'-new',requestObject:(kind,fields)=>({schema_version:'lab96.v1',kind,...fields}),statusLabels:{},reviewLabels:{},TextEncoder,TextDecoder,Uint8Array,atob,setTimeout:()=>0,clearTimeout:()=>{},console});
vm.runInContext(source,ctx);
(async()=>{
 await vm.runInContext(`(async()=>{taskId.value='task-a'; selectedAttempt.value='attempt-a';view.value={attempt:{attempt_id:'attempt-a',task_id:'task-a',status:'completed'},draft:{draft_id:'draft-a'},visibility:'current'};await action(()=>chooseAttempt('missing-attempt'));console.log(JSON.stringify({probe:'failed_selection',selected:selectedAttempt.value,displayed:view.value.attempt.attempt_id,saveable:!!saveable.value,error:errorCode.value}));})()`,ctx);
 await vm.runInContext(`(async()=>{history.value=[{attempt_id:'attempt-a',task_id:'task-a'}];historyCursor.value='cursor-for-a';query.value='UNSENT_A_QUESTION';pendingAsk.value={request_id:'request-a',task_id:'task-a'};noteView.value={note:{note_id:'note-b',task_id:'task-b',revision:1,title:'B',annotation:'B'}};await editNote();console.log(JSON.stringify({probe:'cross_task_note_edit',task:taskId.value,history:history.value,historyCursor:historyCursor.value,query:query.value,pending:pendingAsk.value,displayed:view.value.attempt.attempt_id,target:targetNote.value}));})()`,ctx);
 const raw=Uint8Array.from([239,187,191,123,125]); const text=new TextDecoder('utf-8',{fatal:true}).decode(raw);console.log(JSON.stringify({probe:'BOM_copy',original_bytes:raw.length,copied_utf8_bytes:new TextEncoder().encode(text).length,text}));
 console.log(JSON.stringify({calls}));
})().catch(e=>{console.error(e);process.exitCode=1});
'@ | node --input-type=commonjs
```

退出0，输出：

```json
{"probe":"failed_selection","selected":"missing-attempt","displayed":"attempt-a","saveable":true,"error":"record_missing"}
{"probe":"cross_task_note_edit","task":"task-b","history":[{"attempt_id":"attempt-a","task_id":"task-a"}],"historyCursor":"cursor-for-a","query":"UNSENT_A_QUESTION","pending":{"request_id":"request-a","task_id":"task-a"},"displayed":"attempt-b","target":{"note_id":"note-b","revision":1}}
{"probe":"BOM_copy","original_bytes":5,"copied_utf8_bytes":2,"text":"{}"}
{"calls":["/api/attempts/missing-attempt","/api/notes/note-b/source","/api/attempts/attempt-b"]}
```

### 检查B：真实N38原件的文本往返

```powershell
@'
const fs=require('node:fs'),crypto=require('node:crypto');
const rows=JSON.parse(fs.readFileSync('labs/96-assistant-delivery/results/network-http-final/N38-raw.json','utf8'));
const row=rows.find(x=>x.metadata.role==='generation_response');const raw=Buffer.from(row.body_base64,'base64');const text=new TextDecoder('utf-8',{fatal:true}).decode(raw);const copied=Buffer.from(text,'utf8');
console.log(JSON.stringify({probe:'actual_N38_copy',stored_bytes:row.metadata.byte_count,actual_bytes:raw.length,prefix:raw.subarray(0,3).toString('hex'),raw_sha:crypto.createHash('sha256').update(raw).digest('hex'),stored_sha:row.metadata.sha256,copied_bytes:copied.length,copied_sha:crypto.createHash('sha256').update(copied).digest('hex')}));
'@ | node --input-type=commonjs
```

退出0；580→577 B，原SHA与记录相符但复制后的SHA改变，精确值见P3-01。

### 检查C：归档、冻结身份和CLI显示

实际用`@' ... '@ | python -X utf8 -B -`运行标准库脚本。关键执行语句如下（摘自已执行主体，省略同次无关输出）：

```python
# 对v5/v6分别读取全部package成员，不向磁盘解压
with zipfile.ZipFile(p) as z:
    files={n:z.read(n) for n in z.namelist()
           if n.startswith('llm_study_assistant/') and not n.endswith('/')}
mraw=files['llm_study_assistant/package-manifest.json']; m=json.loads(mraw)
assert all(len(files['llm_study_assistant/'+e['path']])==e['bytes']
           and H(files['llm_study_assistant/'+e['path']])==e['sha256']
           for e in m['files'])
print('v5_v6_all47_equal',packages[0]==packages[1])
print('current_runtime15_equal',all((lab/'src'/n).read_bytes()==b
      for n,b in packages[1].items() if n.endswith('.py')))
# 当前CLI的原display函数，不导入整个应用、不新建工作库
s=ast.parse((lab/'src/llm_study_assistant/cli.py').read_text(encoding='utf-8'))
node=next(n for n in s.body if isinstance(n,ast.FunctionDef) and n.name=='display')
ns={'json':json}
exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual cli.display>','exec'),ns)
stream=io.StringIO()
with contextlib.redirect_stdout(stream):
    ns['display'](v,False)
```

其中`v`分别取`distribution-v5/reader-results.json`的original_view和`installed-browser-v2/UI-cancelled.json`内已有review的实际AttemptView。归档/当前源码/冻结147核验均true；默认显示两个错误分别见P2-03。全部检查退出0，0表示检查成功取得观察，不表示被审实现没有缺陷。

### 检查D：只读原始记录的针对性核对

实际命令同为标准库`python -X utf8 -B -`，按本报告“部分读取”中列出的具体文件执行`json.loads(Path.read_bytes())`、Base64解码、SHA核对及字段选择。没有调用任何`tests/run_*.py`的main或case_run，没有改期望或旧结果。关键观察如下：

- C18/C19/C20/C28/C29错误依次为operation_conflict、revision_conflict、note_scope、review_binding、artifact_scope；相关失败前后笔记/审核/操作数不增加。
- S01/S02只见BEGIN且退出时在事务中，重开无笔记/回执；S03见COMMIT，退出时不在事务中，重开committed/revision1；S04 BEGIN→ROLLBACK；S05 BEGIN→COMMIT尝试→ROLLBACK，transaction_not_committed。
- S08业务库在观察孤儿期间SHA均为`768aa80f4e838f942ec29620f6b49ef62aeeed4878788492a64647d7aefa2570`；生成请求1、恢复生成请求0。
- N12/N13完整响应后拒contract；N26作者输入数组长度8000、取值集合{101}，三次预检均(8000,8192,false)，最后未生成；N29修订输入deadline2000 ms，实际有tokenize和generation、终态deadline/submitted_unknown；N38完整580 B以BOM开头而backend_json。
- B01/B02/B03/B04及W08具体容量/退出观察见关键边界表。
- 缺Schema记录为doctor/init均package_integrity；缺JS记录为目标JS实际404、fallback文字存在、controls=0；这些是先前作者的实际测试，不是本次另起服务。
- 安装版取消记录为4 B前缀、无草稿、unknown服务清理；安装版Ctrl+C记录CLI退出0、端口关闭、stderr空。外层PowerShell会话退出1的限制按PRODUCT-CHECKS保留，没有改写成所有层均0。

## 未审范围、未完成项与交接

- 本报告完成的是明确分配给本审阅者的1514/Lab96审阅。没有审阅1503–1513正文、其他Lab、全仓、16/17编、家族专题或整书；没有接触主作者的HANDOFF/进度/整合文件。
- 本次没有重装wheel、重建前端、启动任何服务或浏览器、运行旧矩阵、调用模型/分词器/GPU/API、复做VitePress站点验收；也没有新做操作系统故障、物理断电或多平台测试。已有结果只在注明的版本与输入范围内采用。
- 未通读全部大型JSON原始转录、全部actions.jsonl/截图、全部app Schema定义、所有冻结fixtures、第三方许可证和依赖锁、全部上游文档或Datawhale Notebook。没有依据主作者的“已读”声明将这些算入本人的已读范围。相关包资源仅作完整性核对，不能当法律审查或上游全面审计。
- P2-01、P2-02、P2-03、P3-01均**未修改、未修复**。本审阅仅被授权新增本文件，具体修复与定点复验交主作者；修复UI/CLI后需更新实际包身份，旧9b2c2d清单的通过证据不能直接称为新字节已验证。
- 没有发现问题的关键路径不代表穷尽性安全证明。可确认的是当前代码分析与选定原始输入/结果之间的对应；不以“全部通过”覆盖未审范围。
- 本次只新增 `research/reading/application-delivery-independent-review.md`；未commit/push/公开/部署，未派代理。审阅报告的最终字节数与SHA在交接回复中给出，避免将自身摘要写入自身形成循环。

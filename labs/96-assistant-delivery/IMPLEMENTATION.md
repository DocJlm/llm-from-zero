# Lab96当前实现与实际检查

2026-10-06。开发版本0.1.0.dev1。当前可从源码运行共用服务/CLI、固定本地vLLM通信、HTTP队列与Vue网页；已有通过独立安装/CLI检查的开发包，安装身份见DISTRIBUTION.md；作者侧完整产品步骤现见PRODUCT-CHECKS.md，独立审阅仍待。默认摘录路径不需要模型服务；配置模型不会自动发请求。

## 已实现的路径

用户的新问题通过当前资料范围过滤、实际词法检索和BM25排序，进入带原文位置和摘要的材料包。extract逐字摘录；显式replay_fixture读取标有作者来源的原件，然后走同一严格解析、Schema、包绑定、引文和当前资料检查。正常问题不查fixtures目录。

父进程在单一app.sqlite3保存任务、请求、阶段事件、资料修订、包、候选原体、检查、草稿、人工审核、笔记和回执。独立writer-lock.sqlite3限制写者。短事务显式BEGIN IMMEDIATE/COMMIT/ROLLBACK，DELETE/EXTRA/FK配置读回确认。笔记和回执同事务；同ID同请求可重取，异内容冲突，更新有修订CAS。

历史读取使用只读连接与短快照，可与当前写者共存。原体查看核实际字节摘要及所属尝试；来源更新会将旧视图标为historical并拒绝新保存，撤权会隐藏原问题、包、候选和原体。重算创建新的extract尝试，不覆写旧尝试。

人工审核须覆盖实际主张索引、绑定候选与材料；旧笔记中的saved_review_state保持保存时快照，最新审核单独显示。机械通过不自动赋予语义支持。

## 源码运行

在本实验目录、Python 3.13且已安装jsonschema 4.26.0的环境运行。这里是开发入口；尚不能用下面命令证明wheel已发行或已独立安装。

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath '.\src').Path
python -X utf8 -B -m llm_study_assistant init --workspace '.\my-study'
python -X utf8 -B -m llm_study_assistant task create --workspace '.\my-study' --task-id reading --title '课程学习'
python -X utf8 -B -m llm_study_assistant ask --workspace '.\my-study' --task reading --query '为什么先查询保存回执？'
python -X utf8 -B -m llm_study_assistant history --workspace '.\my-study' --task reading --json
```

保存使用单独的SaveRequest JSON文件；将刚才返回的draft_id填入，保留operation_id以便重查。程序不把模型文字或CLI打印当成保存回执。完整对象形状见冻结app.schema.json，语法见CLI.md。

现在可运行init、task create、ask、replay、show、history、tasks、notes、note show/save、review、operation、recompute、corpus import、policy update、config model。模型配置只保存可信声明，不探测服务；明确ask --generate时才走分词预检/生成。没有配置会返回backend_not_configured，无材料则no_evidence。serve已接入实际HTTPService及Vue静态资源，启动时显示本次地址/令牌；共享writer锁。发行包的doctor实际核清单/资源/资料/工作库，完整包可ready；源码树没有发行清单时仍release_not_built，不回源伪装安装验收。

## 真实检查与首次失败

| 记录 | 实际范围 | 结果 |
|---|---|---|
| results/core-dev-v1 | 29项冻结核心案例，真实检索、SQLite、原体/检查/保存/重开 | 29通过，7.2901471秒 |
| results/development-v1 | 10项补充检查，包括包外临时目录运行源码CLI | 首轮失败：第二写者在PRAGMA初始化处被锁，异常连接未关闭；同一测试又触发临时目录清理错误 |
| results/development-v2 | 修复连接初始化异常关闭后，复查10项 | 10通过，11秒量级，精确输出见unittest.txt |
| results/core-dev-v2 | 修复及错误代码对齐后的29项冻结案例 | 29通过，8.4081766秒 |
| results/development-v3 | 12项补充检查，新增缺材料包与未知DB版本原文件保留 | 12通过，11.543秒 |

时间仅为这次检查器测得的限定运行时间，不代表应用服务延迟、模型速度或硬件成本。首批两轮核心案例是同29项输入重复验证，不能加成58项独立覆盖；该批当时只执行29项，后续网络覆盖见下节。补充12项不计入冻结120项。

首轮失败日志、报告及当时store.py在development-v1保留。修复使connect在初始化任何异常时关闭尚未转交的连接，并将SQLITE_BUSY/LOCKED统一报告workspace_busy，不删除锁文件、不影响原写者。失败测试生成的临时目录清理受到工具策略阻止，暂留本机临时区，不是发行成员。

CLI检查从与源码没有父子关系的临时目录开启独立进程，使用PYTHONPATH指向源码。它实际提出未在冻结题包内的新问题，保存并重开原笔记/操作，导入CLI_CARD_OCT06新文本并命中。它**不是脱离源码的wheel安装验收**。完整命令、stdout/stderr、退出码在development-v3/cli-observations.json。

其他补充检查有：JSON字节/深度/重复键/坏UTF-8/非有限数、手算BM25对照、原文600码点切分位置、私有资料不进入统计、导入原子性/相同内容不升修订、列表游标、显式回滚、只读前后数据库字节相同、原体损坏拒读、摘录不接受模型主张审核、第二写者被拒而只读可用。所有操作仅作用于检查器新建的临时库。

本节首批两份最终报告的开发源码清单摘要同为361988bea095432e29e1b97397611cfb12f51ffe9ae290898dfd296570365459，对应8bb03fe。该清单是实际.py/包内资源字节的development_source_snapshot，保存在数据库和结果目录；不是还没构建的发行package-manifest。后续网络实现的新身份见下节。

## 有界网络子进程与固定接口

新增transport_protocol、network_worker、network和vllm模块。父进程用自己创建的Popen句柄核PID/解释器/prefix；网络子进程不接收数据库路径或前台令牌，只建立固定loopback连接。父进程先把完整请求与可能提交的意图存入数据库，再给唯一grant_send。每次tokenize/生成各用新连接，不自动重试。

stdout NDJSON与stderr分别有上限，经有界队列送给父进程；HTTP正文只在base64 body字段内，不被解释为worker帧。父进程分批保存实际收到的实体前缀；HTTP头保留重复项。完整状态需要HTTP定界、end帧、正常退出同时成立。取消/期限触发时仅终止自己拥有的句柄，确认退出后保留生成submitted_unknown；本地退出不证明服务器/GPU计算已停止。

生成前核tokenize的count/IDs与输入预算，超预算只去掉最低排名的整段，最多六次。生成响应核model、prompt IDs、usage算术、终态/refusal/reasoning，再对message.content的原始UTF-8字节走候选检查。完整wire原体和候选文本的摘要分开：Check.candidate_artifact_id指generation_response原体，candidate_sha256指从中严格取得的content字节；历史读取重新核这条派生关系，不假装两份不同内容有同一SHA。

本地Python取消操作记录“已接收取消意图”的回执；当前HTTP队列已接入同一函数，支持一个执行项和至多四个等待项，详见HTTP-AND-UI.md。

| 新记录 | 范围 | 结果 |
|---|---|---|
| results/worker-dev-v1 | 12冻结作者stdout peer，真实Popen，无HTTP/模型 | 12通过 |
| results/network-dev-v1 | 38冻结HTTP原件，实际loopback请求、子进程和SQLite | 37通过，原N29失败保留 |
| results/network-amendment-v2 | 修订后的N29，其他断言不变 | 通过；实际生成请求1次，再由期限停止 |
| results/core-network-v1 | 网络接入后的29核心案例回归 | 29通过，7.6954351秒 |
| results/development-network-v1 | 源码CLI与边界/状态补充检查 | 12通过，12.060秒 |
| results/worker-network-v2 | 最终源码上的worker回归 | 12通过 |

当前上述最后五组报告绑定同一源码摘要4e3144efec042606ed7eb560696a9cc33bab65267a9efbbe0f75f95934638c28。网络原件里的token IDs/usage/候选均为作者给定值；本轮没有启动vLLM、真实分词器或模型，不证明服务ABI/模型质量/吞吐。

原N29将整个尝试的测试期限设为400ms，实际tokenize及第二worker启动已用尽预算，生成请求0；程序报deadline/not_sent，符合已观察到的发送边界，却未覆盖原题要求的提交后未知。input-amendment-v2.json把这一作者测试总期限改为2000ms，生产期限180000ms、替身最长hold5000ms、生成请求必须1次及退出确认等期望保持不变。147份v1原件和失败报告均未覆盖。修订后N29实际父尝试耗时2079.6641ms（含收尾），不能宣传为精确2秒硬实时停止。

N10即使收到合法完整JSON，但Content-Length仍欠字节，也保存为backend_incomplete/submitted_unknown。N26实际做三次tokenize，依次减少一个完整片段，生成请求0。N31由实际取消操作停止已发出的生成并确认子进程退出。N35仅接受1048576字节前缀，SHA f954ac8b009f965c052519c4e1e395a9f15328596a2b1eaf373d74fe7e169a5f，complete=false；超过128条事件通过分页取回核序号。

额外的network-transcript-audit逐条读39份实际网络转录，核请求体与已保存原件SHA、没有重复role/请求体、重复token请求每次严格删除末段、生成worker至多1个、进程与读取线程退出已确认。它不会把原N29的失败改成通过，也不是操作系统全流量抓包；未跟随重定向由固定请求代码及原端点记录共同支撑。

## 当前状态与容量修复

上节网络首批记录对应1557f66。后续已完成12项实际进程退出/事务故障检查、worker启动目录固定与同名模块控制，以及完整摘录/首帧容量补充v3。详细输入、真实失败、修复、原始结果和限定来源见[STATE-AND-LIMITS.md](STATE-AND-LIMITS.md)。

该状态批采用v1+N29 v2+容量v3的core29/network38/worker12/state12共91项通过，另17项补充检查通过；该批六份报告绑定源码93208d5d1419cdf37642724829e2796503df1db13794663b51ea1089eb0ec257。重复回归不增加独立覆盖。仍未调用真实模型/分词器，尚无安装包或网页验收。

## HTTP与Vue后续实现（当前）

同源码4e3371c1128863f7d47f96eed4382e596b90d50069affdc90bda8c0b2b0f468f的112采用案例及19补充检查通过。页面两视口真实建立任务、提问、核来源、保存/修改/刷新重连与键盘原件滚动通过，浏览器和服务均关闭。完整限定范围、首次驱动失败、操作未生效的实查和剩余项见[HTTP-AND-UI.md](HTTP-AND-UI.md)。原HTTP/CLI合同保留冻结文字，只读笔记来源入口另列HTTP-ADDENDUM-v4。

## 仍待实现与验证

- 独立发行许可/资源清单、sdist→wheel、新venv及P01/P02/P05作者侧检查已完成，见DISTRIBUTION.md；这五项后续已补齐作者侧步骤，最新见PRODUCT-CHECKS.md。
- 完整产品的独立复核；作者侧CLI联动、审核/受控取消、缺资产和重启撤权已记录，未测真实模型。
- 独立审阅、1514八节六题与书站接入；1510–1512源码互链。站点仍224内容+7导航，本批未构建书站或重跑旧Lab。

## 独立审阅后的显示修正（2026-10-06）

选择尝试时先撤下旧结果，保存入口同时绑定当前task_id与attempt_id；迟到读取还须匹配选择代次。跨任务编辑笔记复用完整的任务切换，清空问题与历史分页并重新读取所属任务。接收结果未知的ask按任务保留原请求ID，返回原任务后可重取；它不会显示在另一任务下，也不能被新提问覆盖。该恢复记录仅在当前页面连接内存中，不宣称刷新后可恢复。

CLI摘要显示最新人工审核；是否已经保存须查询操作回执或笔记，单次attempt读取不再断言“尚未保存”。诊断文本采用保留BOM的严格UTF-8解码，含BOM时明确提示，复制保持其字节；无法严格解码时仍显示和复制Base64。

原审阅在research/reading/application-delivery-independent-review.md；新增反例在research/application-review-fixes-v1。此前v6及其manifest对应历史字节，本次UI/CLI改动需要新的构建和安装验收，不能借用旧包通过结果。

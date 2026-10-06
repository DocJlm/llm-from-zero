# Lab96当前实现与实际检查

2026-10-06。开发版本0.1.0.dev1。当前可从源码运行共用服务和CLI，尚未提供安装产物与网页。默认摘录路径不需要模型服务。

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

现在可运行init、task create、ask、replay、show、history、tasks、notes、note show/save、review、operation、recompute、corpus import、policy update、config model。模型配置只保存可信声明，不探测服务。generate会明确返回generation_not_implemented（无材料时no_evidence），serve返回frontend_not_implemented，均不会偷偷改成摘录或固定响应。doctor实际核源码资源/资料/工作目录，但因release_not_built返回failed与退出1。

## 真实检查与首次失败

| 记录 | 实际范围 | 结果 |
|---|---|---|
| results/core-dev-v1 | 29项冻结核心案例，真实检索、SQLite、原体/检查/保存/重开 | 29通过，7.2901471秒 |
| results/development-v1 | 10项补充检查，包括包外临时目录运行源码CLI | 首轮失败：第二写者在PRAGMA初始化处被锁，异常连接未关闭；同一测试又触发临时目录清理错误 |
| results/development-v2 | 修复连接初始化异常关闭后，复查10项 | 10通过，11秒量级，精确输出见unittest.txt |
| results/core-dev-v2 | 修复及错误代码对齐后的29项冻结案例 | 29通过，8.4081766秒 |
| results/development-v3 | 12项补充检查，新增缺材料包与未知DB版本原文件保留 | 12通过，11.543秒 |

时间仅为这次检查器测得的限定运行时间，不代表应用服务延迟、模型速度或硬件成本。两轮核心案例是同29项输入重复验证，不能加成58项独立覆盖；冻结120项中当前只执行29项，其他91项仍待。补充12项不计入那120项。

首轮失败日志、报告及当时store.py在development-v1保留。修复使connect在初始化任何异常时关闭尚未转交的连接，并将SQLITE_BUSY/LOCKED统一报告workspace_busy，不删除锁文件、不影响原写者。失败测试生成的临时目录清理受到工具策略阻止，暂留本机临时区，不是发行成员。

CLI检查从与源码没有父子关系的临时目录开启独立进程，使用PYTHONPATH指向源码。它实际提出未在冻结题包内的新问题，保存并重开原笔记/操作，导入CLI_CARD_OCT06新文本并命中。它**不是脱离源码的wheel安装验收**。完整命令、stdout/stderr、退出码在development-v3/cli-observations.json。

其他补充检查有：JSON字节/深度/重复键/坏UTF-8/非有限数、手算BM25对照、原文600码点切分位置、私有资料不进入统计、导入原子性/相同内容不升修订、列表游标、显式回滚、只读前后数据库字节相同、原体损坏拒读、摘录不接受模型主张审核、第二写者被拒而只读可用。所有操作仅作用于检查器新建的临时库。

最终两份报告的开发源码清单摘要同为361988bea095432e29e1b97397611cfb12f51ffe9ae290898dfd296570365459。该清单是实际.py/包内资源字节的development_source_snapshot，保存在数据库和结果目录；不是还没构建的发行package-manifest。

## 仍待实现与验证

- 网络子进程、HTTP协议/令牌/队列/取消，以及38 network、12 worker、12 state和21 frontend冻结案例。
- Vue界面、独立构建/许可/源码归档/wheel资源清单、新venv安装与8 product冻结案例。
- 恢复代码已实现“取得写锁后标记遗留尝试为interrupted、从不自动重发”，但尚未执行进程退出故障输入。恢复耗时只取旧进程实际事件覆盖的下界，并留elapsed_observed_lower_bound事件；不能当丢失区间的精确总墙钟。
- 原文最多六段与候选原体16 KiB的组合，还需在大段UTF-8资料的实际边界中检查。若冻结输入本身出现矛盾，保留v1后另立修订，不能悄悄截原文。
- 独立审阅、1514八节六题与书站接入。当前未改站点，未构建网页、运行旧Lab或调用模型。

公开条件与整书Goal不变。此记录证明部分实现和实际执行范围，不宣告完整助手或整书验收。

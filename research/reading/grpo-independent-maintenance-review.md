# Lab62 N1 / N2 维护补丁独立审查

2026-09-20。范围先记于 `grpo-independent-maintenance-scope.md`。本文先记录维护 v1 的实际审查，再补批准文件身份窄修的终态。原有限数值报告不改写，原独立数值审校 `grpo-independent-numerical-review.md` 也不改写。

## 当前结论

维护 v1 已修复 N1（优化模式跳过 assert）和 N2（存储阶段后续异常丢失已完成记录）。旧正常 Python 首次结果仍成立；修复没有改数学核心。本轮发现历史 approval 未与固定旧计划比较的 M1（作者后续编号 N3），已反馈、修复并完成 v2 只读补丁复核。**在本文绑定的最终 v2 身份下，N1、N2、M1 均已关闭，没有剩余实质问题。** v2 只有静态与身份检查，不冒称新版本重新通过 CLI 或完整生成。

## 实际读取和执行范围

- 全文读取 `grpo-course-maintenance-plan.md` 1–28、`grpo-course-maintenance-handoff.md` 1–32、`grpo-course-maintenance-check.json` 1–193、`grpo-course-maintenance-run-plan.json` 1–62、旧 `grpo-course-run-plan.json` 1–64。
- 全文读取 `research/grpo-course-maintenance-check.py` 1–131、维护 v1 `protocol.py` 1–211、`run_lab.py` 1–81、`verify_saved.py` 1–42，以及当前 README 1–56。
- 完整阅读以上三个当前源相对 `archived-source/cpu-formal-v1/` 的全部文本 diff。原三源此前数值审查已全文读取，本轮只核差异及当前全源，不把原论文再列作新通读。
- 一次只读 JSON/文件身份检查：旧冻结 20 产物 + 2 依赖，固定三条归档映射，其余 19 项仍读原路径；当前计划六源、核验工具、计划引用；大报告只提取六来源和四 provenance。未输出或重算 4.5 MB 报告中的目标数组。
- 本轮只运行文件读取、文本 diff、SHA 和有限 JSON 身份比较。**0 作者模块导入，0 作者入口或维护脚本执行，0 新 FD、枚举、训练、抽样、自动求导、优化、故障注入或完整生成。** 保存维护检查的实际执行来自作者，不冒称独立复现。

## N1：入口在导入与目录操作之前拒绝优化模式

维护 v1 `run_lab.py:2–3`、`verify_saved.py:2–3` 在模块文档字符串之后，以普通 `if not __debug__` 抛出 RuntimeError。它们先于所有 import，也先于解析参数、读取报告及 `output_directory`；`-O` 去掉 assert 不会去掉这两个普通判断。源码逻辑覆盖 `-O`、`-OO` 和让 `__debug__` 为假的 Python 优化环境设置。

保存结果 `maintenance-check.json:27–55` 给出各一次 `-O` 命令、退出码 1、空 stdout，以及在入口第 3 行抛出的明确 RuntimeError。检查脚本 `maintenance-check.py:111–118` 在两次前后确认指定新目录不存在。没有实际单独执行 `-OO` 或环境变量组合；这些仅有同一 guard 的静态支持。本轮也没有重做两次拒绝。

本补丁保护文档指定的两个 CLI；不扩张为“所有 Python 内部函数的任意调用方式都是通用安全沙箱”。原报告由普通 Python 执行，N1 不否定其已保存数值结果。

## N2：driver 从调用前就持有已完成记录

`run_lab.py:58–62` 先把 `storage_checks=[]` 和带 variants/四项计数的 `available_partial` 放入 driver state，再将同一 state 传入 storage_contract。`protocol.py:172–174` 取这些容器的引用，未重建一个只能靠函数返回值交回的私有列表。

`protocol.py:175–180` 正例开始和完成分别更新真实计数，完成后立即 append。`181–200` 在第 27 项开始时加开始数，每个变体在 deepcopy/修改之前写 current_unit 和 variants_started；预期拒绝后立即保存名字、异常类型及 variants_completed。未捕获的 RuntimeError 会向 driver 传播，此前 append 的内容仍在共享 state；第 27 项只有六变体都完成才标 passed。第 28 项在开始时写名称/计数，完成相对/绝对身份和拒绝覆盖检查后才 append。未完成项不会被补成通过。

`run_lab.py:72–79` 的异常处理把这个同一 state 连同已完成快照、审计计数、异常栈保存到 failure.json；不能写盘时只如实输出第二次写失败。`protocol.py:95–102` 成功后才清空 current_unit/partial 并保存第 7 阶段；共享的 completed checks 列表不被清空，成功 schema 仍与原 `audit_snapshots` 兼容。

作者只执行一次**存储单元桩**：`maintenance-check.py:61–93` 替换 validate_report 为四次调用的固定桩，第一次返回、第二和第三次 ValueError、第四次 RuntimeError，finally 恢复原函数。它没有执行整段 driver。保存结果 `maintenance-check.json:131–178` 保留一个通过正例、old-probability 与 epsilon 两个拒绝、正在执行的 valid-denominator，checks started/completed=2/1、variants started/completed=3/2；JSON 序列化往返保持相同，真实 AUDIT 三计数均为零。

因此保存证据直接支持“后续异常时共享状态持有完成单元，且内容可序列化”；结合 driver 的只读控制流支持 failure.json 使用同一状态。没有执行实际 driver 故障、磁盘故障或所有异常分支，不能把该桩说成全范围故障验证。仓库根目录限制仍见 README:5，原相对路径合同未扩张。

## 来源、历史字节和当前计划

维护 v1 `protocol.py:45–58` 在读取旧计划前先对照固定 SHA，随后要求旧六来源路径顺序等于固定 SOURCE_NAMES；protocol/run 只能从固定 `archived-source/cpu-formal-v1/` 取字节，其余 fixture/mechanisms/oracle/checks 仍核当前原路径。实际字节与旧计划逐字段比较；归档路径不来自报告。这两条历史映射不会接受任意自报路径、缺少/增加来源或混合新旧源。

`accepted_generation:60–70` 的当前分支要求报告六源等于当前六源、四 provenance 等于当前完整字典，并要求新维护 run-plan 的六来源列表与现行完全一致。driver `run_lab.py:27–30` 也做该计划比较；现行计划由 PROVENANCE 指向，不能静默继续使用原首次计划。核验工具身份在 `verify_saved.py:35–39` 单独输出，没有冒充原生成来源或回写原报告。

本轮独立只读实核结果：旧 numerical-freeze 的 **20+2 项全部吻合**。三条改版源码映射到准确首次归档；另外 17 产物与 2 依赖仍为原字节。旧报告六源等于固定旧计划；报告四 provenance 当时都与现行原文件相同，approval 行也等于固定旧计划保存的行。当前计划六源、核验工具、maintenance_plan 和 historical_plan 引用全部吻合。这个当前事实不自动替代下面 M1 对接受规则本身的审查。

### M1：维护 v1 的旧 approval 未被历史身份固定

位置：维护 v1 `protocol.py:57`、`60–70`；对照固定旧 `grpo-course-run-plan.json:42–45`。

旧计划已有批准文件的准确 path/bytes/SHA，但 legacy_identities 仅重新计算现行 approval 身份，没有将其与旧计划该行比较。design/fixture 随后各受固定 SHA 限制，run-plan 本身也受固定 SHA 限制，唯 approval 不受这个旧白名单限制。只改现行 approval 会使原报告失败；然而若旧来源报告和快照的 approval 同步变成新身份并重建相关存储绑定，静态接受逻辑可以把它视为旧 provenance。这不是保存原结果当前已被改动的证据，也没有为审查实际构造或执行这种包。

建议只在 legacy_identities 加入现行 approval 与已 SHA 固定旧 plan['approval'] 的完整身份比较（或返回固定行并核它指向的固定字节）。维护 v1 和已有检查结果须留存，新来源改版应有新计划身份。root 已授权此窄修，无需新数值重建或故障注入。

## 作者实际维护执行账目

`maintenance-check.json:13–25` 记录一次新 verify_saved 子进程，status verified、28 项、历史归档模式；该进程 report_validation=1、numeric started/completed=1/1。这次会由未改的 oracle 重新计算同样 4 个固定 FD 坐标，保存最大误差仍为 `1.470495947231143e-11`。不能写成“零 FD”，也不是新增四种实验坐标。

另有 2 次入口 `-O` 拒绝及 1 次四调用存储桩。正常复核与存储桩属于不同进程上下文：桩中的 numeric reconstruction 为零不否定前一个子进程已有一次数值重建。`maintenance-check.py:95–129` 先存中间执行条目与已完成名称，finally 独占创建结果；预定 RuntimeError 在 storage_stub 内被捕获并核内容，整份脚本结果为首次 passed。当前 driver 全新成功生成路径没有重跑，保存记录与 README 都明确此限制。

## 维护 v1 的实核身份

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `grpo-course-maintenance-plan.md` | 3569 | `f0ddf95441325495ea67d9f64554aa992790200900577989bd089494a2c5fa1f` |
| `grpo-course-maintenance-handoff.md` | 4464 | `1ff056731e59bf9b2e8685a242253fa60be67c075c7cf5d23b4788222f312682` |
| `grpo-course-maintenance-check.json` | 8740 | `f0441aeee2d3720a79d2ca076dd2e8f8a8fb44fdcae012fc62ce83ee647ad73b` |
| `research/grpo-course-maintenance-check.py` | 8862 | `2f08f7684c4abe63a139fa0f6d6283a367e10bb3e32be1ff757684025e42d674` |
| `grpo-course-maintenance-run-plan.json` | 2181 | `9d314d895c4464955dd9e4264a1da20b7da40e85f7acafcf1b334b80538fac74` |
| 当前 `protocol.py`（维护 v1） | 13146 | `95bde1cdd2a426969a03417d56900911e409ca206ea13fbdad377128f9648321` |
| 当前 `run_lab.py` | 4948 | `35e2c22e0ed288ae4267d662d2f06bb8f9eb3ce29328bae9a8c05a4754b67298` |
| 当前 `verify_saved.py` | 3057 | `63f966ed9886953c3230c5e0ccffa03e26d36cb87ddf3eb59fe4ba036c72e14f` |
| 当前 `README.md` | 4636 | `78c76df047f305c795b8d91290ad892d70d3bd1930e2624fde823212a97d5f88` |
| 原 `report.json` | 4503808 | `a29e018fb07f7094f7c10148747d44007ba5266938c272871a711de199e78214` |
| 原 `storage-checks.json` | 1788 | `0a6c9c556ca7c398f9c8edb990602296f809c1d6db957516d4d84d436f6bad84` |
| 原 `grpo-course-numerical-freeze.json` | 4703 | `f6639cba25b7aedc828cb3548781039bd53639ca232cee4d3d2ab3a6a37f743d` |
| 原 `grpo-course-run-plan.json` | 2069 | `573096adada13f28145c50c0b0f3a0d9d1549327812ee482594d54704c710f7e` |

前三个首次源归档分别为 protocol 10712 字节 / `63a433f56c312b8970604211ff4981680d18d9405fc0ce2c7fcf47ad3adc6e35`；run 4636 / `1a3c2565bd163241d2dff8bb0e700a2267ae4e64148d1d51b5c22818426fb073`；verify 2862 / `8097914015a13e5653f65e4da1c7bb1230f3ecf862bad9307499a34273e2f5a5`。这些是原历史字节，不将维护源倒写成它们。

## M1 / 作者 N3：最终 v2 补丁窄复核

收到作者最终交接后，全文读 `grpo-course-maintenance-v2-plan.md` 1–13、`grpo-course-maintenance-v2-handoff.md` 1–26、`grpo-course-maintenance-run-plan-v2.json` 1–71、`grpo-course-maintenance-v2-freeze.json` 1–71，以及 `research/grpo-course-maintenance-v2-check.py` 1–92。实际展开新 protocol:15–65，并读取其相对准确维护 v1 归档的完整 diff。

新 protocol 相对维护 v1 只有两处：第 19 行的当前计划改指 maintenance-run-plan-v2；第 58 行在 legacy return 之前新增普通 `if canonical(provenance["approval"])!=canonical(plan["approval"]): raise ValueError(...)`。固定旧计划先在第 48 行受既知 SHA 核验，再解析成 plan；所以新的允许值来自固定历史计划，不来自被验证报告。比较包含 path/bytes/SHA 完整对象；批准文件只要其中一项变动就无法进入旧报告接受分支。设计、fixture、旧计划以及六生成源的原固定核验都保留。M1 因此关闭。

两个 CLI 的 guard、存储共享容器和异常保存逻辑没有被本次补丁修改。现行 run/verify 字节仍与维护 v1 表完全一致；当前 driver 和当前报告分支都会通过 PROVENANCE 读取新六源计划。原维护计划没有被倒写，维护 v1 protocol 原字节保存在 `archived-source/maintenance-v1/protocol.py`，大小/SHA 与本轮此前实读值完全一致。

v2 保存结果 JSON 共 638 行。首次合并输出在中段映射数组截断，故不将其计作全文逐行通读：实际读其头部身份、末尾预算，以及完整结构化解析 46 条 historical/resolved 映射，再与按固定路径独立取 SHA 的结果逐对象比较。46 条均相等；仅原 live protocol 这一条映射到维护 v1 归档，其他路径不变。原作者冻结 40 产物/6 依赖和此前 numerical 的 22 条历史映射均保持字节。新冻结 7 产物/4 依赖全部核实；新计划六源、独立验证工具、repair/prior/historical/approval 四引用全部吻合。实核 approval 也与旧固定计划及保存结果的两个批准行完全相等。

`maintenance-v2-check.py` 只导入标准库；主要逻辑做准确两处文本替换比对、AST、文件身份与映射检查，没有导入 Lab、启动子进程或调用数值函数。本代理只读这个脚本，没有运行它，包括它提供的 `--verify`。作者 v2 保存结果仅宣称静态通过，预算为 0 CLI、0 FD、0目标重算、0故障、0训练/抽样；与代码和交接一致。原维护 v1 的 1 正常重建、2 优化拒绝、1 桩仍属于原版本的执行事实，不标成新 protocol 的执行结果。

| v2 / 历史文件 | 字节 | SHA256 |
|---|---:|---|
| 当前 `protocol.py` | 13270 | `e6a16e8c8d7cafd94f1483a6cda045ea6dd6c19d43bcaf8191a9401775a9761b` |
| `archived-source/maintenance-v1/protocol.py` | 13146 | `95bde1cdd2a426969a03417d56900911e409ca206ea13fbdad377128f9648321` |
| `grpo-course-maintenance-v2-plan.md` | 1642 | `56f9426c6e2f9d49163a09b52c2271473301a61f32e8f0bd3b83942353293b72` |
| `grpo-course-maintenance-run-plan-v2.json` | 2487 | `b1067ae037af5d6640853c494e63bae7d943e438e3e0fc4405f00a775f869a46` |
| `research/grpo-course-maintenance-v2-check.py` | 6371 | `578731aef8eb7f7c0b9635758410ca5d3f6b3bf370a768dd792a53759dec7073` |
| `grpo-course-maintenance-v2-check.json` | 24375 | `28d303ae52eb3032afa9257c0a4a278603f9810e23b66c4dbf0b2194a740289e` |
| `grpo-course-maintenance-v2-handoff.md` | 2728 | `a056c90f4115bdfecd50f4de8df899495daadd36f8385122213a44fda968fc0a` |
| `grpo-course-maintenance-v2-freeze.json` | 2687 | `36491b54ae0e8e8be93e999056c81525daa4448ba9582d1510a2043bcd529789` |
| 原作者 `grpo-course-freeze.json` | 19962 | `c798e05aa3eb5d0410b936b676ca9fdf2e1316b30b05da706cd996e77e72aeb0` |

最终边界：本轮没有测试新完整成功生成路径、任何新参数、任何实际失败包或磁盘故障；这些也不是本次窄补丁的通过声明。没有改 docs/labs/Git/旧记录，仅新增并完成本次获准的独立审校记录。

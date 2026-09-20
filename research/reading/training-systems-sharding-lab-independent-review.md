# Lab73 独立静态代码审查

2026-09-21。审查者没有编写 Lab73；本记录只审读已有设计和实现。**没有运行 Lab、导入其模块、调用 CLI/verify、计算 fixture 更新或 sqrt，也没有 Torch、通信、模型、故障注入或性能实验。** 下文的调用数量是由控制流读出的正常完成合同，不是运行成绩。

## 结论与需要先改的一项

在固定的两 owner、13 个唯一参数、预给梯度、同布局一次保存往返范围内，没有发现数值路径、坐标寻址、tied 对象、AG/RS 生命周期或预算的静态阻塞。全量参照与候选更新没有共用打包、寻址或更新 helper；比较读取候选实际持有的 p/m/v，不只是比较两份日志。

**首次执行前需处理 README 身份绑定。** 初审版本 `protocol.py:9–10` 将 README 和五个 Python、config 一起列入 `SOURCE_NAMES`；`verify_saved()` 要求这些文件的当前字节身份与生成时完全一致。但 README:5、73 明确准备在实际结果产生后把“尚无结果”改成结果说明。只改这两处说明也会使已有包无法通过身份核验。这是根任务独立指出、我通过源码确认的交付维护冲突，不是数值错误。

支持根任务提出的最小修正：README 从强制生成源列表剔除，五个 Python、config 及三份冻结合同仍绑定；README 的初审身份保留在本记录和作者交接中即可。无需为文档维护引入机制重放、第二套验证器或额外试验。当前记录先登记初审版本，修订后的静态闭环另附在末节。除此以外，没有要求增加实现或测试的项目。

## 实际阅读与检查范围

完整阅读七份 Lab 文件：README 89 行、config 379 行、mechanisms 221 行、reference 52 行、checks 198 行、protocol 135 行、run_lab 195 行。完整阅读作者 `lab-author-check.md`、`lab-handoff.md`、`root-intake.md`；本轮也逐行复核冻结 `design.md` 99 行和 `design.json` 36 行。原研究 notes 已在此前 1211 独立章审全文阅读，本轮只核它的固定 SHA，不把此前阅读称作本轮重读 ZeRO 论文或 FSDP 源码。

实际执行的工具仅为标准库文件读取、JSON 解析/结构相等比较、SHA256、`ast.parse` 和 AST 遍历。五个 Python 语法解析通过，均无 `assert` 语句；没有执行 AST 或调用上述文件中的函数。`config["fixture"]` 与冻结 design.json 的 JSON 值逐字段相等；protocol 内三份合同的 SHA 与实际文件一致。检查时 Lab 目录只有七份源文件，没有 results 或 `__pycache__`。

作者检查是审读材料，不作为本次独立结论的替代。没有把作者计划的 8 组检查写成已运行通过。

## 1. 固定输入、坐标与共享关系

- `make_shards()`（mechanisms:8–40）按每个参数第一维分片；E 为每 owner 4 槽、W 为 2 槽、b 为 2 槽。E 的第二 owner 只前两槽有效，b 只第一槽有效，故有效数为 8/5，padding 共 3 槽。padding 的 p 置零且不建立 m/v，不进入有效坐标更新。
- canonical 坐标顺序与 owner-major 传输顺序被明确分开。root 的 packed 顺序是 `[0,1,2,3,10,11,4,5,None,None,12,None]`，child 是 `[6,7,8,9]`。root 第二 owner 的 b 在其本地 root 段的第 4 槽，不能因为 E 仅有两个有效值就把 b 移到第 2 槽。
- checks:9–21 另写逐参数坐标表、packed 坐标表以及 `(owner, parameter, local_slot)` 地址表；检查地址不是重新调用候选 `group_slots()`。这能约束“值碰巧相等，但取错坐标”的情况。
- 两个 E 别名指向实际同一参数字典；`partition()` 用 `is` 核对它们与 owner 的 E 对象。一次 deep copy 后的 `initial_shards` 是历史记录，不作为实际共享身份的证据；实际身份检查在候选/恢复对象上完成。全局参数覆盖按有效坐标检查一次，没有把两个名字扩成两个待更新参数。
- restored m/v 从 compact 保存值按 local 下标取回，在这个固定布局中有效位置恰为各参数本地前缀，因而地址一致。这里没有声称支持任意稀疏 local 地址或任意新拓扑恢复。

## 2. 参照、候选和比较是否独立

`reference.py` 全文件只导入标准库 math。它直接遍历 canonical 的 13 个坐标，从原 fixture 分别取每 rank 的 E 两条路径或 W/b 贡献，先把同 rank 的 E 路径相加，再对两 rank 等权平均；初始 p/m/v 也从 canonical 分子数组直接取。它不导入 mechanisms、不经过 owner 布局或 RS 输出，不调用候选 helper。

候选则在 `prescribed_gradients()`（mechanisms:110–125）构建 rank 贡献，`mean_reduce_scatter()`（128–158）按 owner-major 坐标装入两份输入，逐槽求平均并切出 owner 对应片。`owner_update()`（161–197）只从本地 RS 梯度 buffer 取有效位置；每个参数结束后，base 增加的是包括 padding 的槽数，而不是有效坐标数。这个差别保证 root 的 b 仍取正确地址。

参照与候选分别实现相同的无 weight decay、无 AMSGrad 的 Adam 公式：先更新 m/v，使用固定新步号 3 做偏差修正，epsilon 在 sqrt 外相加。两边只共享不可变 fixture 和标准库 sqrt，未共享更新表达式的 helper。初始 step=2 和给定 moments 是输入，不表示已实际执行两步训练。

`compare_states()`（checks:122–153）先按完成更新行收集 13 个梯度，再从候选 owner 的**实际参数对象**取 39 个 p/m/v；每个 canonical 坐标只允许填一次。52 个比较逐项先查 finite，再比较 `abs_error <= atol + rtol*abs(reference)`，并核逻辑步号。没有把 padding 当参数，也没有为比较再次执行 Adam 或 sqrt。当前输入是预给贡献，不涉及 CE、反向传播或不等 token 分母，不能替代 Lab72 的 P/N 证据。

## 3. AG/RS 顺序与逻辑载荷

run_lab:88–100 的静态顺序与设计一致：root 前向 AG；child 前向 AG 后释放；child 反向 AG；准备给定梯度后释放 child 完整参数；child mean-RS；释放 root 完整参数；root mean-RS；owner 更新；释放梯度。没有 root 反向重复 AG，也没有把反向阶段名叫作实际模型 backward。

每个 AG 操作先写入 report 持有的 operation/layout/output，再构建两个 owner 的输出，取值地址保留 owner/参数/局部槽/逻辑坐标。checks:88–119 用独立字面量地址和 canonical 初值核每个 AG 输出，用参照已构建的每 rank 梯度核 RS 输入和均值输出；不仅核总和或地址不越界。

`PayloadLedger` 为每次假设分配提供不复用的 storage_id。一个 root packed 输出的两个 E 视图标签不额外申请完整载荷。RS 的输入与输出是两个声明的 buffer；先记录二者同时活跃的快照，再释放输入。日志继续保留历史列表，不表示逻辑状态账中的载荷仍驻留，README:73 已说明预给梯度映射/日志与此模型的区别。

`payload()`（checks:156–191）独立按事件重建活跃 ID 集合，核无重复 ID、只能释放活跃对象、快照与事件一致、逐 rank 槽数，以及 root 保留/child 释放等特定时点。它由活跃集合求峰值，再与事前设计值比较，并非把预期峰值直接当输出。静态时序中 root RS 时点包含已保留 child 梯度 2 槽、root 输入 12 槽和输出 6 槽；该模型预期基线 192/144 B、峰值 352/304 B。这里复核的是已冻结的纸面计账关系，没有运行事件模型或新计算设备峰值。

不将这一模型称作 FSDP2 的内存上界：它排除了 Python 对象、参考路径、输入/日志、真实 copy-in/out、流暂存、激活和 allocator 等。代码和文档对此边界一致。

## 4. 正常路径预算与一次恢复边界

静态主流程只有一次全量参照更新和一次候选分片更新。每条路径遍历 13 个有效坐标、每坐标调用一次 sqrt；无数值比较重算、无恢复后第二次更新。预期共 26 sqrt、13+13 坐标更新、3 个逻辑 AG、2 个逻辑平均 RS，集合操作数与两个 rank 的参与次数分开。

各机制先增加 attempted、正常完成后增加 completed；当前数值行先进入 report 持有列表，再记录中间值。固定输入的正 v 和 beta 条件由不可变 fixture 保证；检查没有悄悄换输入、放宽容差或重试。

`roundtrip()`（run_lab:103–133）在梯度释放且 step=3 时，导出 39 个有效 p/m/v，连同世界大小、步号、超参、参数 specs/别名、owner 列表和来源；一次排他写入 checkpoint 后只读回一次。读回字节同时用于 SHA，不为了哈希多恢复一次。加载 JSON 与原导出对象精确相等后，构造新 owner 对象、重建 padding、再做 `is` 检查并在内存重新导出比较。

第 7 检查组（往返）先于第 6 组（最终预算）执行，因此最终预算检查包含已发生的读写成本；报告组号仍是 1–8。report/progress/manifest 的一般文件 I/O 不计作第二次数值 checkpoint 往返，独立 verify 也不增加恢复更新。

这证明范围最多是固定 JSON 协议下的一次同布局状态往返；没有后续训练轨迹、改变 world size、DCP、随机状态、模型 buffer 或 scheduler 的实现。后几项在这个模拟中不存在，不应借保存对象齐全推广成通用训练恢复系统。

## 5. 失败保存与只读验证边界

入口在其余 import 和 mkdir 前用非 assert 的 `__debug__` guard 拒绝优化模式。run 的排他 mkdir 在数值模块导入、候选/参照构造之前；已有目录不会进入机制计算。相对 output/result 路径仍由调用 cwd 解析，固定生成源和合同由 protocol.py 的路径定位。

`stage()` 先把未完成阶段加入 report 并落 progress，再调用操作，完成后保存；operations、数值行、贡献转换列表、比较行都由 report 间接持有。异常处理会把当前检查记 failed，保留已完成参照/候选、已有中间值及 attempted/completed。它不是仅返回空结果或只保存 traceback。依旧保留正常磁盘写失败、强制终止或介质故障无法确保全部持久化的边界；本次未做异常注入。

publication 在同一 try 内：progress/report 写入并核实际 SHA 后才写 manifest。若已把 report.complete 设为 true 后发生保存异常，except 会将 report.complete 改为 false、第 8 组改 failed，并尽力写 failure/progress。旧 report 可能仍在，但 failure 标记或 progress 不一致、无完整 manifest 都使 verify 拒绝；README 已明确单份 complete report 不足以成立。最终 manifest 不作自哈希，避免循环。

`verify` 分支只走 protocol；mechanisms/reference/checks 的 import 位于 run 内。protocol 只有标准库依赖，不从结果提供的路径导入模块，也不动态执行保存源码。它固定读取 checkpoint/report/progress，核 manifest 的实际 SHA、当前固定源/合同、report 与 progress 相同、8 组及其 details passed、52 比较坐标/标志、固定 fixture、预算、zero_work 和 checkpoint 内容/恢复标志。

因此它是保存身份和已存结构声明核验，不是重新推导全部数值正确，也不是阻止攻击者连 manifest 一起重写的签名系统。当前合同不要求跨版本/跨 Python 数值复现；该只读分支没有额外执行更新或 sqrt。本次只读源码判断其路径，没有实际调用 verify、异地 cwd、拒覆盖或 `-O` 行为。

## 初审文件身份

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `labs/73-sharded-training-state/checks.py` | 10995 | `cebaa3814d14d8272292482e71ce1b2a522b9ac74ef33cdf75733dcbd8ffc107` |
| `labs/73-sharded-training-state/config.json` | 7925 | `517995412e2520fe9b370a2216ad9b885bbe7b299ff739c8cc3e61c9c5d63505` |
| `labs/73-sharded-training-state/mechanisms.py` | 10658 | `de767618eddb933cffacbbc5bb7a911fe9b68d0d52b34d521014aa835736b73e` |
| `labs/73-sharded-training-state/protocol.py` | 6050 | `60ae68220717e52d1302d0601df00823e4db666b578276139bdbb210fe6542af` |
| `labs/73-sharded-training-state/README.md` | 8013 | `237051c5e98234beb56b509ee80665ee9447d7f54acd6e0c3c473863ed9b9a4a` |
| `labs/73-sharded-training-state/reference.py` | 2703 | `49480a60f1b7fdbb5b84c4e24297bcd75d57320d3c0a3536f862beaf40d24add` |
| `labs/73-sharded-training-state/run_lab.py` | 10744 | `e83626e131a55357a1a2dcd5cc67e042eb6ce282be502f25fbf106b7ba972253` |
| `research/reading/training-systems-sharding-design.md` | 11628 | `156502acc83e61b87af75f8246ee304f81aacc760e45be9d1514597de2ef5963` |
| `research/reading/training-systems-sharding-design.json` | 4290 | `464f734272f17e2c9ec519762aee550d30c52f3e1909cd2ecdf855c228540ef8` |
| `research/reading/training-systems-sharding-notes.md` | 15470 | `5b4e00dde8bb69fa62372808217f4244ccf5e166116562adea0dd1ea29fd4b64` |
| `research/reading/training-systems-sharding-lab-author-check.md` | 6535 | `f825a23981272ffd4e16441ca52c9f734198c952c063f631564c0710f7a0faa6` |
| `research/reading/training-systems-sharding-lab-handoff.md` | 4087 | `8883baa027e38866222d7d5c6fe3f84775f5bdd39ab17dbde0f31515a4a888f2` |
| `research/reading/training-systems-sharding-root-intake.md` | 2600 | `6eeedf3179b05fc23a0cb30882a116751076eac1f6657e78da49e991a800a98f` |

初审阶段未改上述任何文件。README 生成源修订等待根任务完成后，只需静态核差异和身份，不为此预跑实验。

## 根任务修订后的闭环

同日，根任务完成唯一修订：`protocol.py` 增加一行说明注释，从 `SOURCE_NAMES` 移除 README。当前为 **6119 B、136 行，SHA256 `bd154ab1573c66b2b4688e11c221d9a1eb4e257340fd36f1ffbe8c974741d9db`**。五个 Python、config 及三份冻结合同仍是强制身份；其中 protocol 自身使用这个修后版本。

本次只读该变更、AST 解析当前 protocol，并以字节逆向删除新注释/恢复 README 项：得到 6050 B、SHA `60ae68220717e52d1302d0601df00823e4db666b578276139bdbb210fe6542af`，与已全文审读的作者原版完全一致。该检查只在内存中处理源码文本，没有把逆向结果写回文件、导入或执行。其余六份 Lab 文件逐一再核字节/SHA，均与上表初审身份相同。作者原交接中的旧 protocol 身份作为历史记录保留，不伪装成作者已交这个修订版。

上述维护冲突已经闭环，当前固定源**独立静态审查无阻塞，可由根任务按原范围安排首次执行**。本记录不宣称 8 组数值检查、26 次 sqrt、一次 checkpoint 往返或只读 verify 已经运行；这些仍需真实运行产物。没有新增 fixture、计算分支、故障测试或性能检查。

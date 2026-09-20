# Lab73 作者静态检查

2026-09-21。作者也是1211研究/预设计作者；这份记录是**作者实现检查，不是独立设计或独立代码复核**。根任务另行组织复核与首次执行。本次只改 `labs/73-sharded-training-state/` 及本记录/同前缀lab-handoff，没有修改冻结研究、正文或Git。

## 实际执行边界

- 完整读 `AGENTS.md`、冻结design.md与design.json，对照实现。没有扩读上游或扩展fixture。
- 仅用标准库读写源码/Markdown/JSON，`ast.parse`静态解析5源码、遍历AST、读取文件SHA。配置写入是复制冻结JSON数据，不是计算fixture。
- 静态修订后再次解析受改源码及其余文件，最终5文件均AST通过。未使用import、compile执行、py_compile、CLI、smoke、机制函数、模型、通信、训练、数值参照、sqrt、计时或故障注入。实际这些调用均为0；代码中的计划计数不冒称已发生。
- 检查目录仅有7源/说明文件，未创建results或`__pycache__`。没有保存数值报告、checkpoint或验证器运行结果。

## 对冻结合同的实现映射

| 合同 | 实现位置（最终行号） | 静态结论与限制 |
|---|---|---|
| 13唯一坐标、8/5有效数、3padding、真实别名 | mechanisms.py 8–40；checks.py 58–85 | 按dim0构造本地坐标；padding不创建moment。两个E名字指向同一参数字典，检查实际`is`，不是只存相等性标志。另有独立字面量地址oracle，未共用候选寻址 |
| 3逻辑AG/2mean-RS | mechanisms.py 73–158；checks.py 88–119 | root F一次、child F/B各一次；参数owner与梯度贡献rank分列。布局逐坐标/来源地址核，RS输入来自预给路径贡献，输出按owner切片并平均；不是网络通信 |
| 全量参照独立 | reference.py 5–52 | 直接canonical坐标构造梯度和Adam更新；不调用候选更新/packing helper。仅共用固定输入与标准库功能 |
| 一次owner更新 | mechanisms.py 161–197 | 只更新有效坐标，读取RS output。每个数值行先进入report持有的列表，再记录旧值、m/v、修正值、sqrt和新p；attempt先增、completed在调用/更新实际完成后增 |
| 52对核心数值比较 | checks.py 122–153 | 13个g来自候选完成行，39个p/m/v取**实际owner参数对象**，非仅比较记录的计算表达式；与全量参照对齐。先finite，后绝对+相对容差。地址/集合/保存等另做结构检查，不混入52数量 |
| 时点活跃载荷并集 | mechanisms.py 43–70；checks.py 156–191 | 独立重放事件、核唯一ID与每时点live集合。root保留、child释放/重新AG、RS输入输出同时活跃；手算352/304仅是这个排除项明确的事件模型，不是设备/Python内存 |
| 一次状态往返 | run_lab.py中的roundtrip；mechanisms.py 208–221 | step3且梯度释放后，39个有效p/m/v及布局、超参、别名、source身份写1次/读1次。同一批读回字节用于SHA；新对象复原padding与`is`，重新导出在内存精确比较，不再更新或再写checkpoint |
| 8组检查 | checks.py的CHECK_NAMES；run_lab.py checked | report先持有全部检查项，逐组填running/passed/failed与details。第7组I/O在第6组最终预算前执行，组号固定，避免保存调用尚未发生就宣称最终预算通过 |
| 异常保留 | run_lab.py stage/except；所有机制sink | 先共享未完成stage/operation/row再填值，局部layout与路径转换逐项写共享sink；持有已完成reference、候选、原梯度/输出、检查和实际成本。检查点读成本在read_bytes返回后即标completed，即使随后JSON解析失败也不谎称没读过 |
| 文件身份与完成标记 | protocol.py 72–135；run_lab.py末段 | 固定脚本路径定位7源+3冻结合同；排他创建输出目录，report/progress写入后核字节SHA，manifest最后写。失败标记与未完成progress不能冒充完整包；没有自引用hash |

## 只读verify的真实范围

入口先经过非assert的普通Python模式guard；`verify`只进入protocol.py。AST显示verify函数没有import节点，调用集合只有固定路径的文件读取、JSON、SHA、结构/记录检查；没有候选/参照、AG、RS、更新或sqrt入口。代码既不从保存结果选模块，也不接受保存结果中的源路径作为要执行/任意读取的路径。固定来源相对于protocol.py所在Lab/仓库解析，输出/结果路径相对于调用cwd或用户给的绝对路径。

verify核manifest固定三产物集、实际文件SHA、当前固定源码/合同身份、report与最终progress相同、8项passed及其细节、52个保存比较坐标/通过标志、保存预算、fixture和checkpoint绑定/恢复标志。**它不重新证明算法数值正确，不是签名或防恶意重写整包的系统。** CLI未调用，异地cwd/-O拒绝/文件往返均只有静态合同判断，没有实际执行成绩。

run入口guard在其余import和mkdir之前；5源码没有`assert`语句。结果目录存在时在数值模块导入/状态构造前拒绝。保存出现IO异常时把publication失败记入第8组并保留failure/progress，磁盘本身无法再写的情况只可尽力在stderr报告，不声称实现通用断电一致性。

## 绑定身份

3冻结依赖只读SHA核对通过：design.md `156502acc83e61b87af75f8246ee304f81aacc760e45be9d1514597de2ef5963`；design.json `464f734272f17e2c9ec519762aee550d30c52f3e1909cd2ecdf855c228540ef8`；notes.md `5b4e00dde8bb69fa62372808217f4244ccf5e166116562adea0dd1ea29fd4b64`。配置内fixture与该JSON逐字段相等。

| Lab73文件 | 字节 | SHA256 |
|---|---:|---|
| checks.py | 10995 | `cebaa3814d14d8272292482e71ce1b2a522b9ac74ef33cdf75733dcbd8ffc107` |
| config.json | 7925 | `517995412e2520fe9b370a2216ad9b885bbe7b299ff739c8cc3e61c9c5d63505` |
| mechanisms.py | 10658 | `de767618eddb933cffacbbc5bb7a911fe9b68d0d52b34d521014aa835736b73e` |
| protocol.py | 6050 | `60ae68220717e52d1302d0601df00823e4db666b578276139bdbb210fe6542af` |
| README.md | 8013 | `237051c5e98234beb56b509ee80665ee9447d7f54acd6e0c3c473863ed9b9a4a` |
| reference.py | 2703 | `49480a60f1b7fdbb5b84c4e24297bcd75d57320d3c0a3536f862beaf40d24add` |
| run_lab.py | 10744 | `e83626e131a55357a1a2dcd5cc67e042eb6ce282be502f25fbf106b7ba972253` |

没有发现需要修改冻结设计的阻塞；源码正确性和预期数值仍待另行复核及首次执行。本记录不作“8检查已通过”“26sqrt已运行”或“保存恢复成功”的表述。

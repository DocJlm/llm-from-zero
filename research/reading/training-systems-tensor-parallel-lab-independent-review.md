# Lab74 独立静态实现审查

2026-09-21。本人未编写 Lab74 实现；此前负责其采用的 TP/SP/CP 研究与初始设计，本次独立阅读实现作者提交的九文件。**固定范围内没有发现静态阻塞，不要求修改源码或扩展实验。** 该结论允许根任务按原范围安排源码备份与首次运行，不代表数值比较、CLI 或保存验证已经运行通过。

唯一新增文件是本记录。没有修改 Lab、候选课程、研究设计、上游缓存、Git 或任何结果；没有创建 results。

## 实际读取与执行

完整读取 Lab74 九文件：scalar_ops.py 76 行、mlp.py 115 行、context_attention.py 100 行、references.py 65 行、checks.py 203 行、protocol.py 129 行、run_lab.py 171 行、config.json 288 行、README.md 81 行。完整读取实现作者 `lab-author-check.md` 60 行和 `lab-handoff.md` 45 行。冻结 design.md 77 行和 design.json 285 行已在紧接本任务之前的 1212 全文审查中完整回读，本次逐条对照其合同并重核 SHA，不冒称又全文阅读原论文或 Megatron 源码。

本次实际工具仅有文件/文本读取、SHA256、JSON 解析与相等比较、`ast.parse`、AST 遍历/字面量提取。七份 Python 均语法解析成功、无 assert 语句；config.fixture 与冻结 design.json 逐字段相同。protocol 字面量的三份合同 SHA 与实际文件一致。目录检查仅有这九份源文件，没有 results 或 `__pycache__`。

**实际 0 Lab/Torch 导入、0 CLI（包括 help、verify 和 run）、0 erf/exp/sqrt、0 矩阵或候选机制执行、0 autograd/F/B、0 更新、0 通信、0 故障注入。** 下列次数是静态正常路径预算；没有预填误差、通过成绩或实测性能。

## 1. 独立参照与精度合同

references.py 不导入 scalar_ops、mlp 或 context_attention，也不使用候选的切片/矩阵/解析导数 helper。其顶层没有 import；`load_torch()` 才导入 Torch、校验 `2.8.x+cpu` 并设单线程。此路径只在 run 中加载，verify 不进入。

MLP 参照直接由完整 fixture 创建 X/A/a/B/c 的 CPU float64 叶张量，dense 矩阵乘法、广播 bias、`gelu(approximate="none")` 得到一份 L；一次 `torch.autograd.grad` 对这五个输入整体求梯度。attention 参照直接用完整 Q/K/V、全局 positions 构造下三角 mask，dense score/softmax/output 得到一份 L；一次 autograd 对三个输入求导。

两个参照都将给定 upstream_numerator 乘输出并求和，然后仅除全局 token 数 4。复制输出没有再增加一个目标，均未创建优化器。QKV 是待求导输入，没有训练投影权重，不能把其24个导数称为模型权重训练。

候选使用 Python float 标量循环与解析式；GELU 的 CDF 在前向记录，反向复用 CDF 并加 `u*exp(-u²/2)/sqrt(2π)`。它对应精确 GELU，未换 tanh 近似。dense/autograd 与标量/解析路径的独立性来自实际代码依赖和求导方式不同，不是仅凭两个函数名或 AST 存在而判断。

## 2. TP/SP 的坐标、复制 c 和反向

mlp.forward:27–36 按全局 feature_indices 取 A 的列、a 的项、B 的行，两位 owner 分别为 `[0,1]`、`[2,3]`。每位 owner 用完整 X 算本地特征 U/H，再用相应 B 行算对完整输出的贡献。U/H 在最终记录按全局特征坐标拼回，Z_partial 则按同坐标 SUM，二者没有混用。

TP 的两个 c_replica 是 `list(fixture["c"])` 创建的不同列表，值相同；输出只给合并后的部分和加一次 c，再保存复制输出，逻辑 L 只算一次。checks:90–106 独立列 feature 坐标，核 A/a/B 覆盖、22个唯一参数与24个物理保存数，以及 c 的真实 `is not`；没有把复制c当作两个独立模型参数。

SP 先按 token `[0,1]`/`[2,3]` 保存输入分片，再记录来源与全局行号的 input_ag。当前固定 owner 顺序下恢复完整 X；输出部分和 SUM 后按 token 行分配，再各加本地 c。每份 local_loss 都除全局4，最后相加，没有本地除2后再等权混合。

反向共同起点为 upstream_numerator/4。SP 将其本地行及来源保存后 AG；每位特征 owner 依次计算 dB、dH、dU、dA、da、dX_partial。式子与设计逐项一致：`H_r.T @ G`、`G @ B_r.T`、GELU 链式、`X.T @ dU_r`、token 行和、`dU_r @ A_r.T`。不同参数片按对应全局坐标拼回；对同一 X 的各特征贡献 SUM。

TP 两份 dc 均来自全部 token 的同一逻辑 G，最终取其中一份而非重复相加。SP 每位 owner 的 dc 只来自自己的 token，最终 SUM 并记录同步后的两份副本。输入梯度在 SP 下按原 token owner 返回。checks:107–137 核 bias 只加一次、dX 部分和、全局分母、SP input/upstream 的确切来源顺序、输出/dX行归属及已冻结纸面dc；没有为了核错误AVG另跑一个网络。

实现硬编码 n=4 时的若干数组宽度/循环，是该唯一固定 fixture 的实现边界；config 与冻结输入相等的预检使其不冒充通用任意 shape 的 TP 层。

## 3. CP 的全局 mask、概率与 dKV 归还

context_attention.forward:11–21 从两个 owner 的全局位置收集 K/V，kv_gather 记录 source_owner/global_position。局部 Q 与完整 K/V 的行序一致。mask 比较 gathered key 的**全局位置**与当前 query 全局位置，不是局部行下标。固定四行各至少有一个合法 key，允许自身，共10个合法位置。

每行只对合法位置的 raw score 减最大值再调用 exp，非法位显式零，归一化后保存 P。未加 mask 的有限 raw score 与 bool mask 分开保存，不将参照内部 masked_fill 使用的负无穷序列化。候选保存完整 P/O 及每 owner 的中间值，remote_allowed_mass 只读既有 P，没有额外的独立片 attention 前向。

backward:69–95 使用同一全局分母的 dO。D=`dO @ V.T`；E=`P*(D-rowsum(P*D))`；dQ=`E @ K`、dK_partial=`E.T @ Q` 都乘前向已有 scale；dV_partial=`P.T @ dO`。mask位置 P=0，所以其E也为零。dQ填到对应query全局行；每位owner的dK/dV partial都是完整 `[4,2]` key坐标，先SUM，再按原KV owner的 `[0,1]`/`[2,3]` 返回，没有误按query行拼接或平均。

checks:153–188 另列固定mask与owner行，核10合法位、KV来源/值、每个query一次、partial形状、同坐标SUM、归还位置、概率归一化/非法位零和远端概率诊断；概率/全部输入梯度也和独立dense参照比较。这里没有实现ring通信、KV内存优化、训练权重同步或任意mask分支，README已如实限制。

## 4. 207 个比较与有限预算

`compare_array()` 先核形状并逐叶列坐标，再检查候选/参照finite，使用冻结 `atol=1e-12, rtol=1e-10`。每行比较先放入 report 的共享列表，记录候选/参照值、误差、容差及 passed。它没有通过重新调用前向/反向来验证，也没有只比较loss。

207 的静态组成正确：

| 比较对象 | 每候选数量 | 候选数 | 小计 |
|---|---:|---:|---:|
| MLP U/H/Z/L | 16+16+8+1 | 2 | 82 |
| MLP dX/dA/da/dB/dc | 8+8+4+8+2 | 2 | 60 |
| attention raw_scores/P/O/L | 16+16+8+1 | 1 | 41 |
| attention dQ/dK/dV | 8+8+8 | 1 | 24 |
| 合计 | | | 207 |

mask、owner、复制参数等是额外结构关系，不混入这207个数值对。参照不自比，MLP两个候选各与同一dense输出/梯度比较，CP与其dense参照比较。

run_lab:92–107 只有五个固定路径，各一次F与一次B：MLP dense/TP/TP+SP，attention dense/CP。两条dense各调用一次autograd；三候选各解析一次反向，无优化器、随机数、差分、预热或真实通信。

候选special调用按固定循环阅读得到：两个MLP前向各1次sqrt与16次erf，两个MLP反向各1次sqrt与16次exp；attention前向1次sqrt与10个合法位置exp。故候选计划sqrt5、erf32、exp42。attention解析反向复用scale和P，没有新sqrt/exp；GELU反向复用CDF，没有新erf。这是**显式候选标准库调用**，不统计Torch内部GELU/softmax/求根实现的内部算术。

checks.budget要求每路径F/B的attempted/completed恰为1，按reference/candidate分类核2+3，并核autograd和special计数。所有次数当前只静态核对，未宣称它们已发生。

## 5. 保留中间值与失败边界

run首先将五条路径登记为pending，forward/backward都已有共享字典。`phase()` 在调用前记录running并保存进度、增加attempted；正常返回后才增加completed并保存。每条路径F/B分别保存，不等待全部五路完成才第一次保留结果。

候选matmul、matrix_sum、GELU输出先进入report间接持有的sink，再逐项填；MLP owner与CP owner先标不完整，局部运算、中间partial和归属信息随执行填入。某些中间矩阵先完成原乘法后继续缩放或组装，仍须结合外层owner与路径phase是否完成判断，不能只看到个别局部 `*_complete` 就将整个路径当完成。README明确未完成阶段的预分配零/部分累计值不是完整输出。

参照逐阶段保存detach后的U/H/Z等前向数组。autograd本身若未返回，不能保存不存在的内部梯度；源码和作者说明没有承诺做到这一点。返回的梯度逐项放入共享sink。没有把数值失败处理成自动重试、换输入/容差，或者清空先前成功路径。

路径异常通过active_phase标failed；检查异常通过active_check标failed；report保留实际attempted/completed、先前完成路径及当前可用数组。正常publication也在try范围内：report/progress写后核字节，manifest最后写；若保存阶段出错，第7检查组和report标failed，并尽力写failure/progress。原report可能残留，但完整manifest/progress关系或failure标志会阻止其被当成功包。

上述是正常Python异常的静态保存合同，未注入故障。磁盘本身无法再写、硬终止、部分表达式尚未产生可持有对象的情况不保证恢复全部内存，不能从本次源码阅读扩大成通用事务或容错系统。

## 6. 输入身份、只读 verify 与 README

run的非assert `__debug__` guard位于其余import/创建目录之前；排他mkdir位于数值模块导入和Torch加载之前。源码相对protocol所在Lab/仓库解析，结果相对调用cwd或绝对路径。冻结design.json以原始字节复制为input.json；保留当时的设计状态字段，实际完成状态由新report/manifest给出，未回写历史设计。

生成绑定恰为7Python+config+3合同，共11项。README未放入SOURCE_NAMES，因此如实补运行说明不改变已有结果生成身份。config.fixture还须与固定设计JSON完全相等，不仅核shape或少数字段。七源、配置和三合同均已核实际SHA与作者/源码字面量一致。

verify分支仅调用protocol；run内才导入checks/context_attention/mlp/references，references.load_torch内才导入Torch。protocol只依赖标准库；verify函数无import节点。它使用固定源路径，不从report目录导入模块或执行其中源码，也不调用候选、参照、F/B、autograd或special。

其合同是核manifest绑定的input/report/progress字节、源身份、fixture、五条路径类别/计数、2autograd、候选special计数、zero_work、7组passed及其details、207个passed且唯一的field/coordinate。它没有宣称重新推导207个数值，不是防恶意重写manifest的签名系统。没有循环自哈希。

本次没有实际运行异地cwd、拒覆盖、优化模式、失败保存或verify；这些仍是待真实执行的行为。不得把本记录的静态可达性判断替换成CLI通过成绩。

## 文件身份与未完成项

| Lab74文件 | 字节 | SHA256 |
|---|---:|---|
| `checks.py` | 12518 | `cff395bbcc11eb8d9548862bec37f38e0403523291ef65fecf92390c005395cd` |
| `config.json` | 6451 | `7e58d610984856941d6764ff03a6ac9b101ee5bbe8a8b6e22960035598664847` |
| `context_attention.py` | 5711 | `9c9074625e8dffa43dbbf416b33857600d84a9383a7d16dd35b2bcbeea7502f7` |
| `mlp.py` | 6699 | `bf010728cb6cc91c384a23fe70d02004903c7a8ffa26ed6d45a13f25eeec4361` |
| `protocol.py` | 6064 | `db796d78f71ee20ef5ca3ff2f27ff1b74a28894ab14e1757d375962155d345ee` |
| `README.md` | 7769 | `ae2addbbfb55437f052e84e2848f788e78b5270da6c184b1dcc6647abff9ae7c` |
| `references.py` | 2844 | `ecae57875ec922da2977e6ad71d5ef1338ba5818b414532872070044c4e3be3e` |
| `run_lab.py` | 8691 | `110e5a58652c96d900c1ed8ee0f12e16c59d187dc527b5442de161e003a8f956` |
| `scalar_ops.py` | 2620 | `cb289705d5c1850898509c07f113f4ff035807d6db47f6f01b11a79d0fe4accf` |

采用的研究/交接文件（共同前缀 `research/reading/training-systems-tensor-parallel-`）：

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `design.md` | 8505 | `ff8aeea1e9f7525a51e767741663c34e9a1cc7948488f4054c5dfd35a24a9893` |
| `design.json` | 5832 | `3ff7b4feed10a82b4ed22ed110b0ce9b1939688868fa3a88cef1ae09e6cf8f01` |
| `notes.md` | 15351 | `e6af9b330397a0df6d1a2889aa61738c8bdfd7440e7a3fc0e2e9d0b286bf953c` |
| `lab-author-check.md` | 7705 | `364a1e0736a117f84b737c9ce4513844027c7746214d48b61fe126e1800cf9db` |
| `lab-handoff.md` | 4186 | `2f0c9ed532424e5c33b83737d74ce2e3ddbda49f3c169807a603282955387976` |

尚未发生的验收为：首次固定数值运行、保存结果独立审读、只读CLI实际核验。真实多卡/通信/内存性能、TE/Megatron兼容、任意shape/mask、LayerNorm/dropout/RNG与分布式容错始终在本Lab范围外。无需为本次静态审查扩展这些项目。

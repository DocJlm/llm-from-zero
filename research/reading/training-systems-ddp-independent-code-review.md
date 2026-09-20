# Lab72 独立静态代码审查

2026-09-20。结论：**完整静态审读与根任务最小修订的定点复核已完成，无剩余阻塞项。** 本轮没有 DDP、Gloo、Windows 连接或数值执行，静态通过不代表首次实际运行已通过。

本次只新增本文件。没有修改实现、设计、原审查、正式正文或 Git；没有导入作者模块、Torch，没有运行实验 CLI、worker、通信、模型、CE、反向或优化器，也没有制造结果包。标准库只用于文件读取、JSON、SHA 和 AST 分析。

## 阅读和身份

本轮全文阅读四个 Lab 文件、作者检查和交接、冻结设计 Markdown/JSON、执行补充及此前独立设计审查。合并读取中作者检查/交接的输出曾截断，随后单独补读全部文本；`run_lab.py` 分三段读完 672 行，没有把检索函数名当完整源码阅读。DDP notes 与固定 PyTorch 源码证据复用此前独立设计审查中的实际阅读；本轮没有声称重新通读原论文或上游库。

首次全文审读并逐个核验的实现与作者交接身份如下，均与作者封版记录相符。随后根任务只修订驱动的最后清单异常处理，当前驱动身份与修订范围列在末节；作者原交接不回改：

| 文件 | 行数 | 字节 | SHA-256 |
|---|---:|---:|---|
| `labs/72-data-parallel-training/model.py` | 54 | 2323 | `778a65289a3d26b29959e3d76a7dc3d6636f1417a85d7268a4267af4b3544950` |
| `labs/72-data-parallel-training/run_lab.py` | 672 | 35610 | `853ca0aa0abe5f992e8fff31363bf4c8388daedbd25d034e70472c82245ad868` |
| `labs/72-data-parallel-training/config.json` | 266 | 6223 | `7ce8d2c30cfb88057372c847b7efc1e38bc75296314d6fdb72daec99c68a8c06` |
| `labs/72-data-parallel-training/README.md` | 131 | 9842 | `a8bf1ba6f4795dbe287086451915aa41667d21cc4df4ea72088776dc9e915d78` |
| `research/reading/training-systems-ddp-lab-author-check.md` | 63 | 7485 | `6d014fd92ebbae08cceb57ef74be21aac029f60d1c236fac85489bbbb33cac59` |
| `research/reading/training-systems-ddp-lab-handoff.md` | 39 | 4204 | `88c124770de32af2a91d5e1a84565e4befd20dcbaab5600e7456ee8e6ab07e6d` |

驱动内 `CONFIG_SHA` 与当前 config 字节相符，`CONTRACTS` 五项也逐个实核相符：

| 合同（均位于 `research/reading/`） | SHA-256 |
|---|---|
| `training-systems-ddp-notes.md` | `4b142cc30a4b81326e195aa373e4e7502c62bf0e74552ae5608515efd6a97531` |
| `training-systems-ddp-design.md` | `d05e81de885c8d40402a74fa0bc8deadf77351025ff4cf121d5b0d95d44a48a1` |
| `training-systems-ddp-design.json` | `c7f1863fa5b26b1a8fc7e5906074f43870a8baa013c30747d1c44c424d7ba2e5` |
| `training-systems-ddp-execution-design.md` | `140c3f82e9d92f1411f26ca12f6a91af6280e9a176dadca5f393116884604146` |
| `training-systems-ddp-independent-design-review.md` | `adcfe97e24920a147bdd5ed37c7a89e663a880eaa71d292523fb44dbcdb93955` |

config 中 model、optimizer、ddp、rows、cases、loss_contract、comparison、budget、runtime_limits、storage 共十组与冻结 design.json 逐对象相同。新增 implementation 字段具体固定 Python 3.12、Torch `2.8.0+cpu`、单线程和连接清理方式，没有改变模型或运行臂。README 不作为生成源码，后续若只补结果说明，不应回改旧生成清单。

## 数学目标与参照独立性

`model.py` 直接创建三个 Parameter：`[6,4]` embedding、`[6,4]` head weight、`[6]` bias，共 54 个标量。空 `nn.Module` 只承担注册结构，字面张量构造不经过 Embedding/Linear 的随机初始化。参数顺序与固定初始化全局编号一致。运行时还会记录模型构造前后的 CPU RNG 摘要；当前没有把计划中的 RNG 不变冒称实测。

模型输入 `[B,3]`，functional embedding 后为 `[B,3,4]`，linear 后为 `[B,3,6]`。CE 显式展为 `[-1,6]`，目标展为 `[-1]`，逐位置结果再恢复目标形状。它没有重复 shift，也没有移除输出 PAD 类。逐位置 CE 是共享被比较对象的一部分，不声称本实验另有独立实现的交叉熵或 autograd。

全批参照在 `run_reference()`（185–219 行）独立拼四行、从全批 mask 计数 `n`，直接写 `loss_sum / n`。候选在 `run_rank_case()`（222–280 行）从本 rank 两行 mask 计局部数，经 int64 SUM 得窗口 N，另写 `world_size * loss_sum / n`。共享助手负责逐位置 CE 和证据快照，不共享目标归约或分母计算；参照不读取候选结果中的 N。AST 同时确认两处 loss 表达式分开存在，结论还依赖上述完整控制流阅读，不把 AST 名称匹配单独当语义证明。

固定默认 DDP 平均下，每 rank 两个微批反向 `P*S/N`，最终为 `sum(grad(S))/N`。P=2，N 对 A/B 分别是 6/5，覆盖整窗口；源码没有再除微批数。每例重新构造模型和无动量 SGD，例 B 不继承例 A 的更新。

第一微批的 `ddp(x)`、CE、loss 与 backward 全部处于 `no_sync()` 的 `with` 块（262–270 行），第二微批正常同步；窗口开始只清梯度一次，最终完整梯度快照后才 step。全零 mask 乘在有限 CE 上，保留三个 Parameter 的图连接，空微批和例 B 的整个空 rank 都未跳过 F/B。同步后空 rank 应获得全局梯度，代码只要求它的第一轮未同步零微批梯度为零，没有误要求最终梯度仍为零。

全组 N=0 分支位于共同计数归约之后，所有 rank 同样返回且不执行 F/B/step；它是未进入的静态边界，未扩成第三个测试例。

## 初始化与运行预算

rank 1 在 DDP 构造前每个值加 `1/8`，rank 0 与参照用原初值。DDP 设置 `init_sync=True`，关闭的只是本例没有的 buffer 广播。同步后保存 wrapped.module 参数，保存核验逐坐标要求两 rank 都精确等于 rank 0 字面初值；没有用梯度容差掩盖初始化差异。

结构上一次执行先完成两个参照，再 spawn 一组两个 worker；每个 worker 顺序执行两个独立案例。参照每例 1F/1B/1step，候选每例两 rank 各 2F/2B/1step，因此固定成功预算为 10F、10B、6step。有效目标呈现为候选 6+5，加参照 6+5，共 22；物理 CE 位置为候选 24、参照 24，共 48。这里是控制流和固定输入的检查，没有计算 logits、loss、梯度或更新数值。

构造 DDP 有四个 rank 侧调用，显式分母 SUM 也有四个 rank 侧调用；它们不等于全部底层通信次数。实现没有热身、额外评测前向、差分、随机扫描、模型恢复、自动重试或隐式单进程降级路径。

`boundary()` 在调用前保存 attempted；正常返回先增加 completed，再复制证据。这正确区分“函数已返回”和“其后证据或全局检查成功”。模型快照要求梯度不为 None、形状/设备/精度正确、数值有限，并用 `detach().reshape(-1).tolist()` 产生独立 Python 数字；更新不会反写保存的旧梯度或初值。CE/logits/loss 也保存为独立数字。SGD 无动量状态明确为空，本例每份优化器只 step 一次。

## Windows 连接、共享截止与清理

数值路径才加载 Torch，要求 Python 3.12、完整 Torch 版本 `2.8.0+cpu`、无 CUDA 构建、Gloo 编译可用，并设置 intra-op/inter-op 各 1。它还记录实际完整 Python/Torch、OS、CPU 和线程值；后端编译可用仍不等于连接已成功。

`prepare_rendezvous()`（507–524 行）使用父进程创建的 ASCII 临时子目录，store 路径创建前不存在；Windows 限定本地盘符，经 `Path.as_uri()` 形成 `file:///C:/.../store`。这与既有固定 PyTorch 文档证据支持的本地 FileStore 方案相符。没有 TCPStore/libuv、端口扫描或探测 collective。本轮没有实际建立 FileStore 或验证 Gloo/Windows 可用性。

worker 的组操作超时为 60 秒。父进程在参照完成后、首个 worker 启动前设置同一个 `deadline`（601 行），每次启动先查期限，两次 `join()` 都使用该截止减当前时刻的余量（617–620 行），不会顺序等待两份 120 秒。此期限限制 worker 启动后的等待；它不是整个程序含参照、文件系统和清理的严格 120 秒总墙钟保证，README 已分别交代参照和清理成本。

清理只遍历父进程持有的 `(rank, Process)` 对象。存活者 terminate 后共用 5 秒回收期限，必要的 kill 再共用 5 秒；没有无限 join、失败后的附加 barrier 或系统进程扫描。worker 自己在 finally 条件销毁已初始化进程组；若此处未及时返回，仍受父进程回收约束。实际后端退出行为尚未测试。

仅当自有 worker 均退出，临时清理才允许删除。它检查绝对父目录、专用目录前缀、精确 `store` 文件名和符号链接，使用单文件 unlink 与空目录 rmdir，不递归删除。仍有 worker、意外文件或路径异常时保留并令该次执行失败。源码满足本例的有限清理要求，无需扩成通用进程框架。

## 部分保存与标准库核验

在 Torch、参照模型或 spawn 前，输出目录以 `exist_ok=False` 创建，先保存 config、sources、run 和 reference-progress。来源清单包含两份 Python、config 与五份合同。每个 worker 有独立 progress；已完成案例另存且拒绝覆盖。每例先挂到角色 state，再开始计算，普通异常保留此前独立数字与计数；失败不会自动补跑已消耗的参照。

调用未返回的局部值、磁盘故障或强杀不能保证完整保存。step 抛错也不能推出权重绝未部分改变。README 和交接已明确这些范围。数值与清理部分先经两角色退出、完整保存值比较、来源一致性，再经过最终清理；清理异常能将状态改为 failed。最后清单写入另有下述缺口，不能把这一段成功扩大成完整包必然保存成功。

`verify_saved()` 只读身份和 JSON，连同其直接本地函数调用的传递闭包共 13 个函数：`check_role_values`、`config`、`expected_files`、`finite_tree`、`flat_snapshot`、`identity`、`inspect_saved_values`、`near`、`read_json`、`require`、`sha`、`source_manifest`、`verify_saved`。AST 及逐函数阅读均未发现通往 Torch、load_runtime、worker、execute 或模型路径的调用；所有顶层 import 都是标准库。动态 model 导入只出现在数值 `load_runtime()`，固定从当前实验目录加载，不从报告目录取 Python。

保存核验检查三个角色、两例、初值/同步、每微批 mask 与分母、由已存 CE 形成的 loss、两 rank 对参照的全部 54 梯度与 54 更新值、SGD 更新关系、空动量状态、同步完成后的检查点边界、实际调用预算、退出及清理身份。它不重新算 CE，不独立重做 autograd，也没有验证恢复后的轨迹。成功清单包含 12 个生成文件，另有清单本身；读取自带 SHA 能核追溯一致性，不是外部签名或任意协同篡改防护。

两份源码均已 `ast.parse`，没有 `assert` 运行校验；CLI 在进入执行/核验分支前显式拒绝 `-O`。本次没有调用该 CLI 来取得一个“拒绝通过”次数。静态核身份时 `results/` 尚不存在。

## 交接结论

**唯一需修项，现已修复：最终清单普通失败应更新 run 状态。** 这是根任务在并行全文阅读中指出、本人再次定位确认的问题，不能记为本人的首次独立发现。原版本 `run_lab.py` 第 654–655 行写 `artifacts.json`，位于数值执行的 try/except/finally 之外。若这次写入或原子替换普通失败，CLI 异常退出，但 651 行已经保存的 `run.json` 可仍为 `complete`。缺失或损坏清单会让后续 `verify_saved()` 拒绝，却不能使 `run.status` 本身符合 README 的完整保存成功合同。

最小建议是只将最终清单构造/写入包在普通异常处理内，失败时设置 `run.status=failed`、具体写清单阶段和 failure，并尽力保存 run 后重新抛出。磁盘故障下无法保证失败记录也成功落盘，应保留原有边界说明；不为此增加 F/B、通信或故障注入。另一做法是另设数值完成与包完成状态，但本例没有必要扩大状态机。

原设计提出的 CE 末轴、共同截止、独立数字快照与纯标准库核验四项实施条件均已落地，未见其他必改。完成下面的修复复核后，可由根任务按已批准的唯一首次执行取得真实成功或失败；当前不能预填误差、loss、Gloo 连接、回收或保存 CLI 通过结论。

## 根修订后的定点复核

根任务在首次执行前仅给最终 `artifacts.json` 构造/写入增加 try/except。新驱动为 35803 字节、678 行，SHA-256 `26e852cdec28a8ed4124e79f58cbfac1c4a1697783eecf22e3982aab564ee582`。现 654–661 行在异常时设置 `status=failed`、`current=write_artifacts`、保存 failure，调用 `save_run()` 后重新抛出。正常分支不额外调用模型、通信或其他计算，也不改变原固定输入。

本次只读新末段并重新 `ast.parse`。为确认没有夹带其他改动，在内存中将这唯一 try/except 块换回已全文读过的两行写入，重建字节恰得原 35610 字节与 SHA `853ca0aa0abe5f992e8fff31363bf4c8388daedbd25d034e70472c82245ad868`；没有将重建旧文件写盘。首次用于定位的字面模板因异常赋值分行不同未匹配，随后按实际末段边界定位并完成上述原 SHA 核对，属于只读文本定位，未运行任何失败场景。

`model.py`、config 和 README 的身份重新核对，仍与首表一致。作者原检查/交接保留修前真实身份，根任务另记当前修订，不把修后源假称原作者初版。

若清单异常后磁盘也无法写 `run.json`，失败状态仍不能保证落盘；这是原已披露的磁盘故障范围。本次没有注入这一故障，也没有声称已运行验证。当前修订满足普通清单错误可记账的最小要求，无剩余必改。

本次实际执行范围：标准库文件/JSON/SHA/AST；作者模块导入 0、CLI 0、Torch 0、worker 0、F/B/step 0、通信 0、GPU 0。除根任务上述驱动修订外，原作者文件不变，本人仅写此审查记录。

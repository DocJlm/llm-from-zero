# Lab67 首次执行前独立静态实现审查

日期：2026-09-20。结论：在下面明确读取的固定版本中，未发现阻止既定一次运行的技术问题；设计审查的 D1–D3 已在源码落实。此结论是静态审查通过，不是实验通过、trace 已生成或预算已实际花费。

## 实际范围与身份

全文连续读完以下四个文件，并在记录封版前重新读取 SHA-256；身份未变化。

| 文件 | 行数 | 字节数 | SHA-256 |
| --- | ---: | ---: | --- |
| `labs/67-training-profiling/workload.py` | 152 | 6,169 | `79877512854921b407918a6ab686afdf84a555b0a8a65ba44432e8577da39deb` |
| `labs/67-training-profiling/run_lab.py` | 415 | 23,447 | `42e5c530ea6a0adb63f0c986489af2cecfab39826e7298aa8bd9fc824b450862` |
| `labs/67-training-profiling/config.json` | 23 | 1,289 | `59093ef303a0220332bffc1a3b4ccf84825889b96ef87f79ecbb9f01bfff261d` |
| `labs/67-training-profiling/README.md` | 67 | 6,777 | `edc92d2c12c27dab134212bc5b30a5bf2f73726d43379a33aa5b17aaa5dd2e29` |

另只定点读取 `labs/28-transformer-block/decoder.py` 第 19、111–129 行及 dtype/构造位置的关键词结果，用于确认复用构造器内部的 float64 转换。其实际 SHA 为 `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`，与实现要求一致。没有重新审计 Lab28 全文或运行其入口。

设计与来源解释继承此前已读的固定设计 `f266cbe03893bda73967f6a497e9b4562156f6c9959542904acaa43e9c46793e` 和 `training-systems-profiler-independent-design-review.md` 所列实际来源范围。本轮未重开 PyTorch 整库或新增上游研究。

本次工具操作仅为文本、关键词、文件大小与哈希读取；没有执行 AST 脚本，也没有导入、exec 或运行作者模块、Torch、模型、Profiler、Timer、训练、差分、故障注入。只新增本记录，未改实现、设计、README、候选或 Git。

## 1. 固定输入、初始化与有限预算

`config.json:11–20` 与设计保持一致：两层宽度 8、两头、hidden 32、词表 7、context 8、未绑 head 的小解码器；固定 AdamW；T4/T8 的原序列经 shift 后分别产生 `[2,4]` 与 `[2,8]`，每次 8/16 个目标，无 PAD。

`workload.py:17–25` 先核 Lab28 原字节再导入定义，不调用其 main。`run_lab.py:378–390` 明确全局 default dtype 为 float32，随后才构造模型；Lab28 构造器 115–128 行先创建、初始化参数，末尾再转 CPU float64。因此 `workload.make_model` 没有再写一次 `.to(float64)` 不构成遗漏。AdamW 在模型构造完成后建立。

`run_lab.py:189–214` 对每个 shape 重新设相同种子、建立独立模型/优化器，把初始模型、buffer、梯度、optimizer、RNG 和 training 字段与 T4 的独立初始快照逐值比较。T8 不承接 T4 的已训练状态；比较不调用模型。配置身份固定，未开放种子、重复次数或超参数搜索入口。

实际源码只有三处调用 `workload.update`：

- `run_lab.py:215–218`：每 shape 3 次显式预热。
- `run_lab.py:222–226`：每 shape 10 次正式计时更新。
- `run_lab.py:258–262`：每 shape 一次 profiler warmup 和一次 active 更新。

故计划仍为 `2 × (3+10+2)=30` 次更新，每次各一次 forward、loss、backward、optimizer step；目标呈现为 `15×8+15×16=360`。其中 20 次正式计时对应 240 个目标，2 次 active 对应 24 个目标。没有 Timer/autorange、检查用额外 forward 或额外求导。此处是静态循环计数，不是已经完成这些调用。

## 2. D1：独立快照和恢复顺序已落实

位置：`workload.py:88–112,137–152`；`run_lab.py:205–214,219–245,268–277`。

`clone_tree` 对每个 Tensor 使用 `detach().clone()`，并递归重建 dict/list/tuple；模型、buffer、现有梯度、optimizer、CPU RNG、输入和目标均形成独立张量副本。配置与来源字段沿用只读元数据；已读调用链没有在保存后修改它们。S3 和基准 S5 不会因为继续更新活模型而自然漂移。

状态文件创建用 `xb`，在本次产生后登记大小和 SHA。读取入口只接收本次记录中的相对路径，读回前检查身份，使用 `torch.load(..., weights_only=True)`；无外部 checkpoint 输入选项。本合同用于可信自生成状态的一致性，不把它扩展成通用不可信 pickle 沙箱。

恢复时先核 schema、S3 步数、固定配置、来源和输入；再构造模型/optimizer，加载模型、核非持久 buffer、加载 optimizer、恢复梯度与 training，最后 `torch.set_rng_state`。随后立刻重新取快照，与原 S3 逐值比较。新模型构造消耗的 RNG 不会留在恢复后的状态中。

S5 比较覆盖模型状态、额外 buffer、梯度、优化器、RNG、输入和身份字段，并检查 Tensor 的值、dtype、device、shape 及容器结构。它不要求两份序列化字节相等，而是分别核各文件身份后比较内容。源码未用宽松容差追平两条分支，也没有为比较补跑前向。对照只检查已保存的初值、S3 和 S5；不能据此声称任意模型、任意中间事件或 GPU 下均等价。

## 3. D2：已完成工作和异常产物由共享记录持有

位置：`workload.py:41–85`；`run_lab.py:192–204,224–233,249–267,399–411`。

每个 shape 的 `counts`、原始计时数组、状态文件身份、诊断事件/聚合数组，在开始更新前就挂到顶层 `report`。forward/loss/backward/optimizer 分别记录 attempted/completed；完整更新结束、输出清理后才增加 update completed。失败时可以分清已经完成哪个阶段，不能把 attempted 自动当作 completed。

计时更新函数返回后，先将 `end-begin` 加入共享数组，再做 S5 快照等外围操作。诊断更新返回后，先登记 `diagnostic_final_step=4/5`，再增加 `p_step_attempted` 并调用 `profiler.step()`。因此回调失败不会把已成功的 S4/S5 更新计数抹去；`p_step_completed` 则只在推进成功后增加。

诊断 S5 张量快照在 profiler 上下文结束后的 269 行才产生，没有把状态复制插入唯一 active update 窗口。回调中的 trace 导出、events 和 aggregates 收集顺次进行，原始事件与聚合行逐行追加到共享结果；后来出错时，先前成功追加的行仍可交给最外层 `finally` 保存。成功导出的 trace 立即登记路径，已有文件在 finally 被列入实际产物及哈希；导出失败留下的部分文件也只作为当时实际存在的文件保留，不因此冒称 trace 校验通过。

最外层异常记录错误类型、消息、traceback 并重新抛出；finally 汇总实际计数、结束时间和现存产物，再原子替换 JSON 报告。没有 catch 后重做更新、换 profiler 模式、重新采 trace 或追加样本。输出根目录 `exist_ok=False` 在导入 Torch 和训练前拒绝覆盖；状态与 trace 也有创建/存在检查。

边界与 README 54 行一致：异常若发生在 profiler 结束前，诊断 S5 文件可能尚未产生，报告不承诺总能补存所有模型数值；普通异常保存也不涵盖磁盘故障、断电或强杀。本次只核到该控制流，不做故障注入来扩大一次运行的预算。

## 4. D3：self/total 的原始依据已保存

位置：`run_lab.py:110–183`；README 44 行。

每条原始事件保存索引、Kineto id、名称、device type、thread、node、is_async、annotation/legacy 标记、shape、count、原始开始/结束 us、total/self/avg、内存/FLOPs 字段以及父索引和直接子索引。完整聚合表另保存，按 shape 分组、按 self 排序而不截前十。现有字段足以让后续只读核对选中的父子关系，不是只留下一个“通过”布尔值。

`self_interval_check` 从这些保存的标量行选一个有直接子节点的 CPU 同步区间，要求子节点同线程、同 node、有正确父指针、完整包含且兄弟区间不重叠。它用父原始结束减开始得到 total，再减直接子跨度之和，核对工具给出的 total/self；容差在执行前固定为 `1e-6 us`。报告保留父索引、重建值、工具值、子区间合计与容差，可回到完整事件数组复查。

没有符合条件区间时返回失败原因，最终检查不允许把它伪造为通过；没有另采一份或构造“真实”替代树。这里验证的是一个合格原始区间，不是把所有事件 self 相加当 wall time，也不是独立重算全部事件树。

## 5. Schedule、统计与八类检查的实际含义

`run_lab.py:246–267` 严格使用固定配置的 CPU profile、wait/warmup/active/repeat 和开关，两次真实更新后各推进一次。运行时把 `current_action.name` 保存，回调数必须为 1；第二次 `p.step()` 的回调只负责导出和读取已有事件，不含模型调用。

`final_checks:306–320` 同时检查动作序列为 WARMUP、RECORD_AND_SAVE，两次 p.step 都完成，以及原始事件和 Chrome trace 中六个自定义阶段标签各出现一次。这会真实暴露活动支持或采集缺失，不能仅凭配置宣称“已采到一个更新”。CPU Kineto 支持预检失败时会保存失败，不自动改用其他模式。

正式计时位置在 `224–228` 行：输入和 progress 准备在外，完整 update 在内，包括同一段函数的计数、空上下文与局部输出清理。没有区间内的 loss.item、快照、序列化或 profiler。第二个样本后的 S5 复制仍可能影响后续缓存，README 已明确限制，不把这十条数据称为理想无扰动稳态。

`timing_summary:51–70` 使用排序后的 `p(n−1)` 线性插值，保存正整数原始 ns 的最小、最大、中位数、Q1/Q3、IQR、合计；合并吞吐是 `总目标×10^9/总ns`，逐步吞吐中位数是对各步 `目标×10^9/ns` 再取分位数，两者没有混用。没有挑最快样本、显著性检验或动态扩充次数。

八类最终检查覆盖固定来源/shift 输入、各阶段调用计数、采集动作与标签、初值/S3/S5、选中 self 区间、计时摘要、CPU 诊断产物、状态文件身份；检查只消费本次已有状态与文件，不调用模型。计时摘要检查与摘要生成复用同一函数，它是内部一致性检查，不能被介绍为独立统计程序的验证。最终没有靠 Python `assert` 执行这些判定，而是显式条件和异常；本次不因优化模式再增加 CLI 测试。

实际环境记录区分完整 Python 版本、Torch 版本、OS/CPU 标识、intra/inter-op 线程、default dtype、deterministic 状态及支持活动；固定入口只要求 Python 3.12 和精确 PyTorch 2.8.0+cpu，报告保留实际完整 Python 版本。没有把配置声明直接伪装成实测环境。

README 仍明确“尚未执行”，没有通过数量或速度排行。其对 CPU 内存、部分 FLOPs、数据驻留、Profiler 观察开销、S5 文件缺失与失败边界的说明与代码相符。`with_stack=False` 没有调用 memory timeline，也没有生成实测 CUDA、GPU 峰值或 MFU 字段。

## 未验证项与交接

尚未产生或读取 Lab67 结果。没有验证实际平台是否支持所需 CPU Kineto 活动、trace schema 是否在真实执行中完整可序列化、选中区间是否满足检查、两分支 S5 是否实际逐值相等、八类检查是否全部通过、耗时分布或真实瓶颈。以上只能由获批的一次固定运行及其保存产物回答。

没有要求重跑 Lab28/Lab66、隐藏预热探测、更多计时样本、故障注入、性能调优、GPU 运行或通用恢复/安全框架。下一步由根代理按既定预算执行；若真实执行失败，先保留现有报告和已完成工作，再按具体失败处理，不能把本静态审查当作自动重跑授权。

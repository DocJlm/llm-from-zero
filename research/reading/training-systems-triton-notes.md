# 1207 Triton：先找出一行数据去了哪里

状态：限定来源阅读与机制笔记已完成，交接/身份见 handoff.md 和 freeze.json。固定官方 3.4.0 `c817b9b63d40ead1ed023b7663f5ea14f676f4bc`；实际逐文件范围见 reading.md，下载身份见 acquisition.json。0 GPU／Triton／模型／benchmark 执行。

## 从具体问题进入

学习助手的一行词分数要做 softmax。减最大值、指数、求和、除法并不难；难的是每一步都把一整行写回较慢的存储，再被下一步读走。1203 已解释搬运可限制速度，1204 已区分算子时间与更新总时长。本章可问：怎样让同一小块数据留在一个 program 的计算过程中，完成这些操作再写出？

1207 不重讲完整训练循环或 Adam 状态，不把 fused forward 直接当作训练替换件；未写 backward 的内核只完成前向机制。1205 的输入、累积、输出精度区分，在 `tl.dot` 和归约时继续使用。1206 改变反向需用信息的取得方式；本章 fusion 改变运算之间的物化/搬运，不是同一个优化。

## 2019 论文的历史位置

论文 [Triton: An Intermediate Language and Compiler for Tiled Neural Network Computations](https://www.eecs.harvard.edu/~htk/publication/2019-mapl-tillet-kung-cox.pdf)，MAPL 2019，10 页。tile 抽象让程序员表达数据块，编译器安排线程布局、共享存储与同步；本文是 C-like 前端和 LLVM 扩展，不能据其语法教授现代 Python API。图 2 的调优环包含编译和 benchmark，图 3 的程序视角不是 GPU 实际只用一个线程；图 5–7 把层次分块、合并访存和存储生命周期分开。图 8–11 是当时 GTX1070 的限定任务：矩阵库有胜出的形状，卷积仅比较指定算法，shift 融合收益也不是通用倍数。第 8 页还把 Tensor Core 支持列为未来工作。全件无附录。

教学采用上述抽象与证据边界；不照抄历史清单当可运行实现。Listing 1 的 B 指针初值步长与后续步进写法不一致，Listing 5 算出 mask 后没有在展示的 load/store 中使用，Listing 7 的末行预取指针也需独立核对；这些印刷清单不适合充当本书正确性 oracle。此为静态文本观察，没有执行古代码或扩大成历史编译器审计。

## 三个现代教程的采用与修正

### 向量加法：编号不是线程编号

`01-vector-add.py:29–78`：program p 处理 `p*B + arange(0,B)`；grid 为 ceil(N/B)。B 是该 program 的逻辑元素范围，不直接等于 CUDA threads 或 warps。尾部必须同时保护读取与写入。`offsets` 是整数偏移，43 行注释把它称作 pointers 不够准确；`x_ptr+offsets` 才是指针集合。

load 未指定 other，在无效 lane 上没有可用的数值保证，但本例只做逐元素相加且 store 同 mask，不把无效 lane 归约进有效输出。迁移为 sum/max 时不能照搬。wrapper 只核 device，不验证 y 长度、dtype、连续布局，不能被课程描述成任意 Tensor 的安全通用算子。正确性段只打印最大差，没有失败即停止的断言；应另订 finite/覆盖/误差合同。

### Softmax：补齐值要服从归约

`02-fused-softmax.py:84–109`：第 p 个持久 program 从行 p 开始，以 program 总数为步长处理后续行。列范围补到下一 2 的幂，`other=-inf` 令虚构列不影响有限输入的 max，exp 后为 0，不进入分母；store 排除虚构列。本例要求每行至少一个有限有效值；空行、全 -inf、NaN、+inf 的语义需要另定，不能称减 max 后永不出问题。行 stride 被显式传入，列地址却是 `+col_offsets`，因此列 stride 必须为 1；任意转置并不自动受支持。

该版本主机 wrapper 先 `.warmup` 取得编译资源元数据，再按寄存器/shared-memory 粗估 occupancy 后启动持久 programs；这不是“每行永远独占一个 program”。num_warps=8 也不是 8 个元素。shared memory/resource 估算是实现策略，不证明任意行长度都能放得下或都最快。

搬运表 48–68 行相加是朴素路径读 `5MN+2M`、写 `3MN+2M` **元素**，融合理想输入输出合计 `2MN` 元素。67 行把 MN 写作 bytes 是单位问题，实际须乘 element_size。约 4 倍是此理想物化账的大 N 比，不是任意 softmax 的性能定律；真实缓存/临时区/归约和启动也会影响。199–230 行的当前 benchmark 只有 Triton 与 torch.softmax，未跑 naive 或 Torch JIT，234 行旧 JIT 结论不能从当前脚本产生。190 行 allclose 是容差正确，不是 193 行口语所称逐位 identical。

### 矩阵乘：三种尾部和一个输出所有者

`03-matrix-multiplication.py:244–350`：一个 program 负责 C 的 BM×BN 块，沿 K 累积；A 为 BM×BK、B 为 BK×BN，指针由两个 stride 构造。M/N 无效输出 lane 使用 `%M/%N` 环绕读取合法行列，最后 C 的真正坐标用 mask 丢弃；K 尾块必须填 0，防止虚构乘积影响有效 C。不能把 M/N 环绕当作所有输出都允许写回，也不能把 K 误补成非零值。正 M/N 为该写法的前提。

grouped program mapping 需用末组的实际 group_size_m，保持每个有效输出块恰好一个所有者。它改善复用机会，不规定硬件实际执行顺序，不能静态保证特定 L2 命中率。FP16 输入、FP32 accumulator、最后 FP16 输出是三个不同位置；CPU 双精度参照不会证明硬件 dot 的舍入行为。wrapper 明确 A 连续，B 走 stride；输出固定 FP16，不是任意输入 dtype 的同型返回。

CUDA 配置共 16 个、HIP 配置 5 个；M/N/K 变化会触发调优，具体缓存与额外调用见后续实现笔记。测试的失败只是打印 ❌ 并继续，不应直接当本书通过闸门。FP8 与 CUDA 架构另有条件，首个教学实验不需扩入 FP8。

## benchmark 与 autotune 实际调用账

以下均来自已固定源码的静态阅读，不是本次计时。

### `do_bench` 不是一次 fn

`python/triton/testing.py:127–190` 实际签名默认 `warmup=25, rep=100, return_mode="mean"`，25/100 的单位为毫秒，不是执行次数。129–130 行文档声称默认 median 加 20/80 分位，但代码只有显式 quantiles 时才返回这些分位；否则默认 mean。向量与矩阵教程明确传 `[0.5,0.2,0.8]`，softmax 未传，因此其默认摘要是均值。

在成功返回、估时 e>0、fn 每次本身恰做一次目标操作的限定下，源码调用数是：

`1 + 5 + max(1, floor(25/e)) + max(1, floor(100/e))`。

前一项是首次调用与同步，5 是估时；另两项才是预热与正式重复。e 是毫秒估计，前面估时区间还包含清缓存调用。CUDA backend `driver.py:742–756` 将默认 benchmark 指到 do_bench，并申请 256MiB int 缓冲后用 zero_ 触碰它；正式样本的清缓存位于 start_event 之前。这个动作不是“已证明完全冷掉所有硬件缓存”的物理保证，也有内存/执行成本。helper 不提供预先固定调用上限；fn 有训练副作用时，清 `.grad` 不会恢复参数、Adam 或 RNG。

`testing.py:26–57` 用排序后线性插值取得分位。教程输出中叫 min/max 的两列，其实常是 20/80 分位换算；吞吐反比于时间，`gbps(max_ms),gbps(min_ms)` 的顺序因此反转。它们不是最快/最慢样本，也不是置信区间。`Mark._run:373–383` 最终 CSV 只留 x 与中心列，不能把 CSV 称作全部逐次计时原件。`perf_report` 只是把函数装进 Mark；真正 `.run()` 会遍历所有横轴与 provider，三个教程末尾都直接调用，导入教学文件本身就会触发设备逻辑与基准。

### 自动调优多了一层重复

`autotuner.py:211–257`：多配置时，用声明的 key 和实际 Tensor dtype 构造内存缓存键；未命中则裁剪配置、逐配置 `_bench`，按其时间序列选择最小项，记录 config，最后**另外执行选中配置一次**作为本次调用。CUDA 默认 backend 仍是 do_bench，因此每个配置内部又有上述首次/估时/预热/重复。不能把“16 个配置”记成恰好 16 次 kernel。缓存命中会改变执行预算，磁盘缓存还受 knobs 与 `cache_results` 控制；默认参数 false 不足以忽略环境开关。

本教程 key 是 M/N/K，代码还加 dtype，但没有把 B 的 stride 或 ACTIVATION 自动纳入该选优键。同 shape 的不同布局可能复用此前的选优结果，不能说缓存命中就重新验证了它仍最快；JIT 的专门化/编译缓存与 autotune 的选择缓存也不是同一张表。首个原创机制实验固定配置，不需要照抄这个搜索空间。

`reset_to_zero`、`restore_value` 默认 hooks 在每次候选执行周围处理**显式指定**的对象；用户 pre/post hook 会覆盖相应默认逻辑，不会自动复位未知模型或全部副作用。单配置路线不走候选 benchmark；最终实际调用还会应用 config 自带 pre_hook。因此教学应把“每次调用将做什么”写清，而不是对装饰器名称作计数。

### 另两种 warmup

`runtime/jit.py:547–619,706–707`：JIT `.warmup` 传 `warmup=True`，会查/编译对应内核，但 `if not warmup` 的 launch 分支不执行。在没有自定义 pre-run/compile hooks 的本设计条件下，它不启动目标用户 kernel；仍可能触发设备环境、缓存与编译行为，不能称为完全没有成本。softmax 教程143–145行用这个路径获取资源信息，不是再算一遍输出。

`autotuner.py:283–293` 的 warmup 对候选调用 JIT warmup，也不是选择最快配置的计时。相反，`testing.do_bench_cudagraph:60–124` 有一次 fn、5 次估计、捕获时若干 fn 调用，再重放十次含多次操作的图。host fn 调用数、图内操作数、设备实际 kernel 数必须分别记。1207 不需再跑一次 CUDA Graph 实验来说明这个差别。

## 精度、mask 与复用应怎样写

固定 `language/core.py:2011–2045` 明确：FP32×FP32 的 `tl.dot` 默认策略可由 backend 支持与 `TRITON_F32_DEFAULT` 改变；dtype 为 FP32 不自动表示完整 IEEE FP32 输入乘法。若将来设计 FP32 matmul 对照，应显式固定 input_precision 与 PyTorch TF32 策略；本次 GPU 预设计仅用可精确表示的 FP16 输入、FP32 累积与 FP16 输出，另记并限制数值范围，不扩 FP8。

`standard.py:170–188` 的 max 在该路径可提升窄类型；`sum:266–290` 默认类型选择并不写出“所有浮点输入必然升为FP32”的合同。因此原创 softmax 明确在 load 后转 FP32，并以 FP32 的 max/exp/sum/divide 工作，不能把一般归约统称精确或任意精度。归约次序、近似 exp、最终输出舍入仍需容差/有限值检查。

`load/store` 合同见 core.py2094–2216。mask 是对相应内存操作的保护，不是把整个程序里所有危险表达式自动短路；输出越界与归约污染是两件事。零填充适合 K 点积缺项，负无穷适合有限行的 max/softmax补列；不能为了“都叫padding”统一替换成0。

已看官方 `grouped_vs_row_major_ordering.png`：首9个 C块，示意行序关联A9+B81块，分组序关联A27+B27块。它展示需要复用的数据块集合与访问机会；不能把90/54直接当作硬件实测的DRAM事务数、L2命中数或保证的执行顺序。1203 的 Q 必须指定边界；`3N*element_size` 的向量有效带宽、`2MN*element_size` 的 softmax 有效带宽也只是声明的逻辑数据量除时间，不是总线计数器读数。

## 当前演进只作版本提示

截至2026-09-20，官方 [latest](https://github.com/triton-lang/triton/releases/latest) 指到 [3.8.0](https://github.com/triton-lang/triton/releases/tag/v3.8.0)，2026-08-28，提交 `c01b6774b1865984607d89d89d3a10833de92037`。本次定点读到 aggregate、autotuning listener、Gluon/layout 和 sanitizer 等发布说明；没有逐PR核查或使用新API。3.4已含Gluon等实验/高级路径，但1207继续以固定 `triton.language` 三教程的最小机制为主，不能让当前 main 教程悄悄替换已读快照。

后续真正采用新版本或硬件时再固定其精确来源与支持合同；不把2019、3.4与3.8的语法、默认值和历史性能混成一个恒定事实。

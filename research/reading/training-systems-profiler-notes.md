# 1204一手笔记：先确定计时区间，再看Profiler表

2026-09-20。研究与设计；没有执行模型、profiler、Timer、benchmark、CUDA或上游源码。版本固定PyTorch v2.8.0提交`ba56102387ef21a3b04b357e5b183d48f0afefc7`，来源身份见同前缀acquisition.json，真实范围见reading.md。

## 1. 新章节解决什么，704已经解决什么

704已经解释设备搬运、有效目标分母、CUDA异步与同步计时。本章不再用“忘了synchronize”的单一例子讲完性能分析。新增的问题是：程序一次更新有几个阶段；哪段是Python在发出工作，哪段是设备执行；统计表如何对到嵌套调用与时间线；一次采集自身又改变了什么。

从一个学习助手更新的实际问题进入：从取下一批数据到更新结束，墙钟用了多久？前向在里面占多少？前向里面的矩阵乘法又占多少？后两个区间互相嵌套，不能和整次更新三者相加。

需要三类结果，名字分开：

| 结果 | 问什么 | 实施原则 |
| --- | --- | --- |
| 明确区间的墙钟计时 | 我等多久才完成这段工作 | 不带profiler，重复值全存；说明是否包括数据、初始化、日志/保存和同步 |
| 重复语句的Timer测量 | 同一语句重复执行时每次大致多久 | 理解隐含预热、block大小、setup、线程和同步，不能拿重复数当训练预算 |
| profiler诊断 | 发生了哪些算子、怎样嵌套、设备有什么活动 | 记录时间线与聚合表；采集开销不当生产耗时 |

输入流水也沿真实区间讲：读原文/已分词数据、组batch、搬运、消费。主进程的`record_function("input")`只标该进程这一段，不自动记录所有worker内部、磁盘或网络活动。此轮的设计数据已经驻留CPU，不声称测过真实DataLoader等待。

## 2. 当前采用API的范围

采用`torch.profiler.profile`、`ProfilerActivity.CPU`、`schedule`、`record_function`、`key_averages(group_by_input_shape=True)`、`events()`、`export_chrome_trace`。版本对应API文档由Sphinx从同版docstring生成，已逐个完整读这些说明及相关实现。

`torch.profiler.record_function`在`__init__.py`中导入自`torch.autograd.profiler`；因此查其真实实现要进后一个文件，但新实验仍使用新入口。`record_function`给代码区间一个名字，需要CPU activity才能出现在标签记录中。它是观测标签，不是梯度函数，也不是一个完整的设备同步器。[入口导出](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/__init__.py#L1-L53)、[record_function完整类](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler.py#L726-L840)

`with_modules=True`的官方支持说明限TorchScript模型，不是普通eager模型的完整模块树保证。本章使用自定义`record_function`标阶段，不借这个开关宣称自动看到了每层模块。不能递归嵌套两个profiler实例；嵌套的是record_function区间。[profile参数与警告](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/profiler.py#L552-L686)、[底层警告](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler.py#L107-L198)

## 3. schedule控制采集，不替你完成训练步

`schedule`接收零开始的step号，返回`NONE/WARMUP/RECORD/RECORD_AND_SAVE`。context进入时已经查询step0；每次`p.step()`结束上一标记区间，step_num加1，再执行相应采集状态转换。它不调用optimizer，也不决定训练循环执行几次。[schedule完整函数](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/profiler.py#L446-L511)、[进入/步进/退出](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/profiler.py#L688-L884)

本设计选择`wait=0,warmup=1,active=1,repeat=1`，并且仅执行两次更新：

| context中的更新 | 当前step_num | 动作 | 更新本身是否执行 |
| --- | ---: | --- | --- |
| 第一次 | 0 | WARMUP | 是；不作为正式采集窗口 |
| 调用p.step后第二次 | 1 | RECORD_AND_SAVE | 是；记录这一更新 |
| 第二次结束后p.step | 2 | NONE；停止并回调 | 不凭空新增一次更新 |

WARMUP是准备profiler，不意味着数据和模型没有改变；训练循环照常执行的更新也必须计成本。`repeat=0`代表一直重复，不是零次。为了避免采集无限循环，本设计明确repeat=1。官方函数允许warmup=0，但会警告可能偏斜结果，这里不采用。

`export_chrome_trace`在Kineto路径只导出最后一个采集cycle；多个cycle要在每次`on_trace_ready`里用独立名字导出，不能运行多个cycle后导一次就说全部都在。当前每个shape仅一个cycle，仍在回调中导出，回调不算训练区间的运行时间。[导出实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/profiler.py#L257-L273)

## 4. self、inclusive和avg究竟是什么

对同步CPU事件，`cpu_time_total`是该区间结束减开始；`self_cpu_time_total`减去直接CPU子事件的total时间。建子树时按同一thread和node划分，排除异步事件，要求子区间完整包含在父区间中；部分重叠不直接形成父子关系。[建树](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L68-L135)、[total/self定义](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L580-L639)

原创纸上区间，单位ms，不是实测：同一线程上`update=[0,10]`，直接子区间`forward=[1,7]`、`optimizer=[8,9]`；forward里另有`matmul=[2,6]`。

| 区间 | inclusive/total | self |
| --- | ---: | ---: |
| update | 10 | 10−6−1=3 |
| forward | 6 | 6−4=2 |
| matmul | 4 | 4 |
| optimizer | 1 | 1 |

全部total相加21ms，重复计算；这棵完整同步树的self相加10ms。不能把后一句推广到所有真实表：多个线程可能同时工作，异步区间、未采集工作和边界还有各自条件。若另一线程也在[0,8]忙8ms，两线程累计工作时间可以为18ms，而整个区间墙钟仍为10ms。

`key_averages`的名称容易误导。它先按key聚合事件，累计count、total、self及其他字段；`CPU time avg`再用组内total除count，不是每次训练更新的平均时间，也不是多个独立benchmark的中位数。默认key还含node、设备类型、legacy/user annotation身份；可额外按输入shape、stack或overload分组。[聚合实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L297-L359)、[avg分母](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L414-L440)、[累加字段](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L668-L745)

表格百分比的分母也不是调用者自行测得的墙钟：CPU列使用收集到的self CPU时间总和。total百分比可能因嵌套超过读者期待，不能把行百分比强行加成100%。`row_limit`只是显示截断，应同时保存完整结构数据。[表格分母与输出](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L999-L1150)

## 5. CPU发射时间，不等于CUDA完成时间

CPU区间内可以只是把工作排入GPU队列。设备kernel另有执行区间；不同stream的kernel还可能重叠。源码中的device总时长关联kernel及CPU子事件，不能直接与CPU total相加当端到端时间。[事件关联](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler.py#L542-L724)

另一个纸上例子：kernel A=[0,6]ms，kernel B=[2,7]ms，两者累计11ms但跨度7ms。还需要CPU提交、数据传输、依赖和空闲区间，才可能解释端到端墙钟。本例只解释重叠，不推论真实硬件一定有这种并行。

704的同步计时合同直接继承；本次没有重新测试CUDA。后续可在同一已选择stream中用CUDA Events看设备区间，同时用同步包围的墙钟看端到端区间，但必须写清哪些CPU、传输与同步在边界内。不能把事件计时当全流程，也不能用CPU结果比较GPU内核优化。

底层profiler退出时可同步所用设备，并处理事件；事件解析、建树、聚合和JSON导出也要时间。profiler context外面的总耗时会包括额外工作，不能当无profiler训练速度。[退出与惰性处理](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler.py#L375-L458)

## 6. 采集本身会改变被观察的程序

`record_shapes=True`临时持有Tensor引用，可能阻止依赖引用计数的优化并带来额外拷贝；stack与memory采集也增加成本。每个开关不是“免费多一列”。本设计只在单独诊断分支启用shape、memory和公式FLOPs；stack/modules关闭。[官方开销说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/profiler.py#L95-L133)

`with_flops`只对支持的算子（文档列矩阵乘和2D卷积）按形状估计，不是硬件全指令计数，不覆盖整次训练所有操作。底层构造明确执行`self.record_shapes |= self.with_flops`，即使外层写record_shapes=False，也不能承诺with_flops不会触发shape记录。[底层选项](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler.py#L199-L261)

本轮不根据该FLOPs字段计算MFU/HFU。将来如果使用这些比值，模型FLOPs分母/分子与含重计算的执行FLOPs必须另有定义；设备峰值也要同精度、稠密/稀疏条件一致。

CPU memory列来自事件区间内的Tensor分配/释放记录及其归属，不是进程RSS，也不是那行独占峰值；负数可能来自释放，父子又可能包含同一事件。可以用它寻找分配线索，不把行的内存值相加当整个程序峰值。[内存事件归属](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler.py#L542-L724)、[self memory](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/profiler_util.py#L553-L572)

`export_memory_timeline`不是“只要profile_memory=True就可导出”：2.8另外要求record_shapes、with_stack。本设计关闭stack，所以只导出Chrome trace和表，不调用memory timeline；不为了多一张图再加一次采集。[条件校验](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/profiler/profiler.py#L386-L445)

## 7. Timer隐藏的重复次数

Timer的Python路径基于`timeit.Timer`，复制globals字典，但不是深复制模型和优化器。把模型对象放进globals后，stmt更新它会改变原对象；setup是每次底层timeit批次的准备，并不是每个stmt循环自动恢复一次模型。

固定实现的`Timer.timeit(number=n)`先执行`max(n//100,2)`次stmt预热，再执行n次计时，返回一个Measurement。因此`timeit(1)`实际执行stmt三次；`timeit(10)`实际执行十二次。调用十次timeit(1)来凑十个样本，会有二十次额外预热。对纯算子无状态输入，这可能合适；对有副作用的训练更新，必须把这些步数与状态变化算清。[Timer构造和timeit](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/timer.py#L79-L284)

`blocked_autorange`还会用递增block探测计时开销，再多次执行选定的block；`adaptive_autorange`额外根据IQR/median等条件停止。运行多少次依测得耗时而变。本阶段固定训练预算选择显式循环，不在update上调用这两个方法。源码的估计阈值与docstring概括不完全同字面，这里不依赖该常数或声称自动方法恰好执行某个次数。[探测和重复循环](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/timer.py#L292-L457)

默认Timer在可用CUDA路径的时钟读取前同步CUDA；CPU-only路径使用perf_counter对应的默认时钟。还可能选择XPU等路径，本章不采用它们。用户显式传一个不同timer会改变同步合同，不能把Timer类名当自动正确计时的保证。[时钟选择](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/timer.py#L1-L34)

Timer默认把PyTorch线程数设置为1，并在测量上下文结束恢复原值。比较时必须固定线程数；这不是与任意默认多线程训练天然相同的工作负载。[线程上下文](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/common.py#L289-L297)

`Measurement.raw_times`存每个block的时长，`number_per_run`是block内stmt次数；`times`先做除法，mean/median/IQR据这些每次摊销值计算。只调用一次timeit得到的一个raw值不提供重复间离散程度。库的IQR告警是启发式，不是模型性能的统计显著性证明。[Measurement](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/benchmark/utils/common.py#L75-L254)

## 8. 适合新手的写作顺序

先给同一更新里的嵌套区间，让读者手算10、21的差别；再看真实trace中对应标签。之后解释聚合表的一行可能合并许多调用，按shape分组后是否仍是同一种工作。最后讨论不同线程/设备的重叠和工具开销。

原始计时保存全部重复值，中位数加IQR或范围用于描述这一小次运行；不挑最小值当一般表现，不在看到抖动后无限加轮次追稳定。有效目标/s与执行位置/s分别给分母；PAD若不计loss但参与稠密计算，两种吞吐不会自动相等。

没有真实trace前，不先认定哪个算子最慢，更不承诺某种优化一定更快。此有限设计可以得出“这份采集需要什么证据”，不能事先得出瓶颈结论。后续若选单个改动，应先固定正确性、重复数和独立计时路径，不把profiler排行当性能收益保证。

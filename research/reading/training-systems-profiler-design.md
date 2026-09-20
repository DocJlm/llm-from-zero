# 1204 / TS-B：两种shape的计时与有限诊断设计

2026-09-20。**root已全文审阅并认可有限方案；本轮仍只做研究，当前执行量为0。** 已按审阅意见把输入长度标签统一为T4/T8，并明确更新计时在局部输出引用清理、函数返回之后结束；配置与预算不变。本文件不是新Lab，不创建CLI、模型输出、trace、性能数字或训练结果。只用既有CPU依赖；可选CUDA部分另有前提，不授权云GPU或安装。没有重跑或重新审计Lab66。

## 1. 一次想回答的问题

同一小因果语言模型在两个固定输入shape下，完整更新耗时的重复值是什么；一份只捕获一个更新的CPU trace能否把前向、loss、反向、优化器区间对应到算子和输入shape。

这不是新语言能力实验，没有测试集或训练收敛指标；旧符号词表与模型只作系统工作负载。没有先指定“瓶颈必须是矩阵乘”或承诺长shape按某个倍数变慢。一次诊断不做参数搜索、线程搜索、路径自动选择、额外seed或无限autorange。

## 2. 固定模型、输入与更新

优先复用Lab28的`TinyDecoder/Config/language_loss`定义，不执行其main，也不改旧文件；源身份沿用已固定`446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。这不是重新运行Lab66：新问题是时间测量和算子trace，不再次核包装弱引用/保存槽/状态字节。

模型保留词表7、context8、width8、heads2、hidden32、layers2、eps1e-5、非绑定head、无dropout、CPU float64；先固定global default float32，再按旧构造初始化并转float64。固定seed20261204，线程1、确定性算法；不编译，不混合精度，不梯度累积，不切换memory layout。

AdamW使用lr0.001、betas(0.9,0.95)、eps1e-8、weight_decay0，foreach/fused/amsgrad/capturable全部False。每次先`zero_grad(set_to_none=True)`，前向、交叉熵、backward、step。保存完整更新后的状态，不增加critic/采样/评估生成。

两个数据条件在实施前保持不变：

| 条件 | 原始两行符号序列 | 输入/标签shape | 每次执行位置与有效目标 |
| --- | --- | --- | ---: |
| T4 | `[0,1,3,4,6]`、`[0,2,3,4,6]` | 输入各去末项、标签各去首项，`[2,4]` | 都为8 |
| T8 | `[0,1,3,4,5,1,3,4,6]`、`[0,2,3,4,5,2,3,4,6]` | 同一shift规则，`[2,8]` | 都为16 |

输入/标签是CPU long，预先创建连续clone；无PAD、无ignored标签。两种shape共享模型初值，但训练时看到的数据不同，只用于同一个模型的工作量条件，不把损失差解读为模型质量比较，也不称新盲测。两种shape分别从同一初始化独立进行，不能先跑T4再接着其训练状态跑T8。T标签表示输入长度；后面的S3/S4/S5表示完成第几次更新后的状态，两种编号不混用。

数据已驻留内存。当前测量不包括读取原始文本、分词、DataLoader worker、网络、磁盘或主机到GPU传输。可以标`batch_ready`领取预建输入引用，但不能称这测出了真实数据流水瓶颈，不用人为sleep制造“瓶颈”。

## 3. 先定区间，再定预算

每个shape有两个分支，使用同一段更新函数，但计时分支不加profiler或record_function。诊断分支才加阶段标签。

### A：无profiler的重复计时

1. 初始化，执行3次显式预热更新。它们真实改变模型和优化器，不计为3条性能样本，但计入工作预算。
2. 在第三步结束状态S3保存一个可供恢复的状态包：模型、优化器、实际使用的CPU RNG、步数及固定输入身份。复制/保存发生在计时之外。
3. 再连续执行10次更新，对每一次分别用`time.perf_counter_ns()`包围完整更新函数调用：函数内从`zero_grad`开始，做前向、loss、backward、step，显式删除命名的logits/loss局部引用，然后返回`None`；计时终点在函数返回之后。函数外不保留输出Tensor，不在区间内调用loss.item或保存loss标量。此边界包括本函数局部引用的清理，不声称清除了模型、梯度、优化器持有的数据。预建输入获取放在该区间之前，不把它称端到端数据到更新计时。
4. 记录十个原始纳秒值；不含初始化、3次预热、checkpoint复制、报告打印/JSON写入。没有profiler、分阶段计时器或shape hooks的测量开销。
5. 第二个计时更新结束时为全局状态S5，保存该状态用于后续诊断分支的数值对照。比较副本/序列化在本次计时结束后完成；明确这可能影响之后的缓存条件，不能把十个样本宣称为完全不受观察扰动的理想稳态。状态很小，不为复制再执行forward。
6. 计时分支最终到S13。不要在每次重复前重新初始化模型并仍称“稳态连续更新”；如果未来改成固定状态重复，必须另写恢复边界和恢复成本。

报告每个shape的十个原始值、中位数、范围和IQR。使用标准库固定分位数约定（建议线性插值p*(n−1)），把约定写入报告。IQR是这十次观测的描述，不是显著性证明。出现大抖动如实保留；不看到结果后增加重复或只挑最快样本。

### B：单独的Profiler诊断

1. 从同一个S3状态恢复到一份新模型/优化器，恢复CPU RNG，固定输入不变；恢复不在trace的更新区间内。不能复用已到S13的权重冒充相同条件。
2. `activities=[ProfilerActivity.CPU]`；`record_shapes=True, profile_memory=True, with_flops=True, with_stack=False, with_modules=False, acc_events=False`。
3. `schedule(wait=0,warmup=1,active=1,repeat=1)`，准确执行两次更新，每次后调用一次`p.step()`。第一更新对应S3→S4，属于profiler WARMUP；第二更新对应S4→S5，记录。两个shape一共只捕获2个update。
4. 用`record_function`标注`update/forward/loss/backward/optimizer`；若包含`batch_ready`，明确它只读取驻留的输入，不模拟真实取数。`zero_grad`可单列；不能让同一标签分别有不同含义。
5. 回调中保存Chrome JSON和聚合表，`key_averages(group_by_input_shape=True)`，按`self_cpu_time_total`排序但保留完整行而不是只留前十。导出、聚合、状态比较放在更新区间之外，不当基准速度样本。
6. 保存诊断终态S5，与A分支已存S5比较模型/优化器/实际RNG；不额外执行检查更新或另跑前向。若不一致，保存差异、源身份和已完成计数，不调整输入或门槛追通过。

关闭stack意味着**不调用`export_memory_timeline`**；2.8此功能要求stack+shape+memory同时开。CPU memory字段只作分配/释放归属线索，不报RSS、GPU峰值或完整进程内存。

### 所有实际工作都在账里

| 分支 | 每个shape更新 | 两个shape更新 | 是否提供正式计时样本 |
| --- | ---: | ---: | --- |
| 显式预热 | 3 | 6 | 否 |
| 无profiler计时 | 10 | 20 | 各10个原始值 |
| profiler预热 | 1 | 2 | 否 |
| profiler活动窗口 | 1 | 2 | 诊断时间，不混入无profiler计时 |
| 合计 | 15 | 30 | 无其他隐含更新 |

计划总计30次forward、backward、optimizer.step。T4有15×8=120个目标呈现，T8有15×16=240个，合计360；其中20次计时更新对应240个目标呈现，正式被profile捕获的2次更新对应24个目标呈现。3步预热共72、profiler预热共24、活动窗口共24，彼此不漏不重。所有均为计划数，本轮实际为0。

当前不用Timer执行训练；因此没有Timer.timeit额外预热，也没有blocked/adaptive的隐含探测更新。Timer合同在讲解中保留，帮助读者避免把它用于有状态更新时漏算工作。

## 4. API流程摘录（待实现，不是已运行CLI）

下面只固定调用顺序；`restore_S3`、`update`、`save_trace_and_table`由后续获批实验实现，不假称这些函数已经存在。

```text
state = restore_S3()
with profile(
    activities=[ProfilerActivity.CPU],
    schedule=schedule(wait=0, warmup=1, active=1, repeat=1),
    record_shapes=True, profile_memory=True, with_flops=True,
    with_stack=False, with_modules=False, acc_events=False,
    on_trace_ready=save_trace_and_table,
) as p:
    for j in range(2):
        update(state, stage_annotations=True)
        p.step()
# 此处只比较已得到的S5，不额外执行模型
```

没有依赖最新recipe中的ResNet、torchvision、TensorBoard或其他模型。Chrome trace是结果数据格式；具体查看器在后续实施时选一个可用版本，原始JSON必须保留。活动支持缺失、导出失败或trace没有预定更新标签时，应报告有限失败，不静默拿其他模式代替。

## 5. 保存与有限正确性门槛

只需一份固定配置/来源身份、一份按shape分类的原始计时JSON、两个Chrome trace、各自完整聚合事件行、计划/实际调用计数和简短检查报告；复用现有保存工具和状态约定。不新增多代freeze框架，不重新复制旧Lab66结果。

计时字段明确`ns`；profiler事件/API时间通常是`us`，不能混用。每个聚合行至少存key、input_shapes、device_type、count、cpu_time_total、self_cpu_time_total、cpu_time(avg)、memory字段与FLOPs字段，并保留缺失/未知而不是擅自补0。wall时间与诊断时间分别命名。

采用不超过8类必要检查，无FD/训练扩展：

1. 固定来源、配置、两个shape与shift/有效目标计数。
2. 计划/实际调用数匹配；失败保留已经完成的阶段、当前步骤和异常。不承诺进程被强杀仍能保存所有数组。
3. schedule实际只导出每shape一个活动update；每个trace含预定标签。
4. 恢复S3身份与诊断S5对照A分支S5；只比较既有结果，不再求梯度。
5. 从原始事件的一个有直接子节点的同步同线程CPU区间，复核self=total−直接子total。若没有符合条件区间就记录无法完成，不造一棵满足条件的真实树。纸上嵌套例子另有明确假设。
6. 十个计时原始值全部有限且正，摘要和目标/s从这些值按固定公式产生，不能混用profiler耗时。
7. 输出文件可读、trace/事件行身份完整、CPU报告不出现实测CUDA字段或虚构设备性能。
8. 输出目录必须新建；保存一次结果后作者只读核验，不为了生成新结果反复重跑。

峰值不在本设计的断言里；内存部分不会重审Lab66弱引用方案。with_flops不是完整模型运算计数；不据它添加MFU“成绩”。

## 6. 吞吐的分母与一个排错方向

对计时样本i，执行位置/s是`B*T / seconds_i`，有效目标/s是`valid_count / seconds_i`。本设计无PAD，两者恰相同；教材用一个明确纸上PAD例解释何时不同，不再加第三种实跑shape。

聚合吞吐可报告总有效目标数除十次耗时之和，并与“每次吞吐的中位数”分别命名。前者是整批更新的合并速度，后者描述典型一次；不混成同一个平均。

先通过trace确定在哪些区间花时间，再决定是否值得做一个改动。当前没有运行，不预判瓶颈、不提出未经证据支持的优化收益。如果时间主要落在Python/许多小算子，CPU的小模型现象不能用来宣称大GPU同样受限。若本阶段只得到诊断方法和噪声边界，也可如实完成，不追加训练追求“好看的加速”。

## 7. CUDA条件层，当前不执行

旧Lab28入口硬性要求CPU与float64，不能直接给它加一个`--device cuda`就声称同程序支持GPU。未来若获批CUDA层，先做最小设备可移植适配并独立验证相同目标/形状/参数布局，再固定软件与设备；本文件不修改旧实现，也不提供不存在的命令。

未来最多比较两条已明确正确性的执行路径。每个shape、每条路径仍限3预热+10计时，共52次更新；profiler只对指定基准路径的两个shape各warmup1+active1，另4次，总上限56。是否真的需要两条路径须由当时的瓶颈证据决定，不自动使用此上限。此预算不并入当前CPU30次计划。

同一设备、精度、输入与目标；计时前后有明确同步。CUDA层仍避免在更新函数内loss.item造成额外同步；如要保存loss数值，必须另定区间外读取时点，不能默默沿用CPU标量访问成本。若同时记CUDA Events与墙钟，复用同一次更新，不额外跑一批模型；事件属于指定stream的设备区间，墙钟明确是否包含输入搬运、CPU发射、局部输出引用清理和尾同步。不得把每个子阶段都插同步后再称原始并行流水速度。

检查PyTorch CUDA activity/Kineto实际支持和trace中的真实kernel，不把缺设备或CPU fallback的表头视作GPU执行证据。GPU的编译/自动调优、预热、时钟/功率、其他任务与allocator条件写进记录。没有GPU就保留设计与未知字段，不填写推算曲线或CPU/GPU优化排名。

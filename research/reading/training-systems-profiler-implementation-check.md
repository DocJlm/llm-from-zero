# Lab67静态实现审查

2026-09-20。作者只完成实现与静态检查，**实验实际执行量为0**。本记录不把代码解析通过写成8类运行检查通过；没有导入Torch或Lab模块、执行model、backward、optimizer、Profiler、Timer、benchmark、checkpoint读取或生成trace。

## 实际输入与读取范围

- 本轮全文复读封版`training-systems-profiler-design.md`，SHA `f266cbe03893bda73967f6a497e9b4562156f6c9959542904acaa43e9c46793e`；配置、输入、seed与30次更新预算未改。
- 本轮全文读取Lab28 `decoder.py`，271行，SHA `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。采用定义范围为Config、TinyDecoder依赖的模块和language_loss；不会执行其run/main。原文件未改。
- 本轮读取Lab66 README用于确认旧实验边界；没有读取或复制其观察器、结果，也没有重审其内存数值。
- 针对实现字段，局部回读此前已采用的固定2.8源码：`torch/profiler/__init__.py`全文、`profiler.py`约800–865的步进与退出、`autograd/profiler_util.py`1–168的建树/去重，以及440–750的FunctionEvent/Avg字段。这是既有来源的局部核对，没有新增上游范围或重新记整文件通读。
- 作者逐段检查本轮两源码的全部函数、config、README；尚无独立执行结论。首次rg使用Windows不展开的目录glob报错，改用`rg --files labs`定位；它没有启动或影响实验。

## 已实际完成的纯静态检查

使用现有Python，仅导入标准库ast/hashlib/json/pathlib；以文本读取新文件，执行`ast.parse`和对AST的内存`compile`。没有`exec`编译对象，没有import被检查模块，没有py_compile缓存。第一次检查后只补了写中间report时刷新汇总计数，随后重新解析实际最终源码。

| 文件 | 最终行数 | AST/内存compile | assert节点 | `.item()`调用点 |
| --- | ---: | --- | ---: | ---: |
| `labs/67-training-profiling/workload.py` | 152 | 通过 | 0 | 0 |
| `labs/67-training-profiling/run_lab.py` | 415 | 通过 | 0 | 0 |

JSON能解析，按固定文本配置核T4/T8分别为`[2,4]`、`[2,8]`；预定`2×(3+10+1+1)=30`次更新，`15×(8+16)=360`个目标呈现。这只是配置算术，不是模型实跑。静态找到唯一一次`.backward()`调用点，位于共享update；driver没有额外反向调用点。

固定config、Lab28源和封版design的实际SHA均与CLI中的预期常量匹配。Lab目录当前只有2个Python、config和README，没有results、trace或计时文件。没有安装或Git操作。

## 作者逐项检查的合同

1. **同一更新与计时边界。** update包含清梯度、前向、loss、反向、step、`del logits, loss`和返回`None`；driver的结束时钟在函数返回后。普通分支不创建record_function；共享的少量计数与空上下文成本在README中说明。没有loss.item，也不让输出Tensor越过函数边界。
2. **独立快照与恢复。** Tensor一律detach+clone，字典/列表/tuple递归复制。S3保存原始模型、buffer、梯度、optimizer、CPU RNG、输入和来源；构造/load模型与optimizer后最后设置CPU RNG，再核S3。两个S5保留原始Tensor，并比较dtype/device/shape/逐值及容器身份；没有为了比较再做模型调用。
3. **诊断预算与失败时点。** 每个shape先3+10次普通更新，再从S3做两次诊断更新。更新完成数在update返回前登记，driver在p.step之前记录诊断S4/S5；回调/导出异常不会让已完成更新变成“没跑”。S5张量复制在整个profile上下文退出后，不混入活动窗口。
4. **原始输出。** 原始ns即时追加至共享shape记录；事件与聚合行也逐行追加至共享diagnostic。trace在回调中按shape导出，保存完整事件/聚合行，缺失FLOPs保持None；不虚构GPU字段。原始父子事件包含thread/node/is_async、起止/total/self与直接索引，可只读复核选定区间。
5. **有限检查。** driver只声明8类最终检查，依据已经得到的计数、数值、事件和文件；没有FD、额外求导、训练探针或上游实验。计时摘要与目标数除数来自原始十个样本；不挑最好值、不延长预算。
6. **失败保存。** report始终持有共享current、分阶段attempted/completed、已完成timing/events，异常保存类型、消息、traceback与成功文件身份。回调错误不重试更新、不补trace。普通异常能走finally；强杀、断电或保存本身失败没有保证。若失败阻止S5生成，不称该文件已经存在。
7. **环境与来源。** 只在CLI运行时检测Python3.12、Torch2.8.0+cpu、CPU activity与Kineto；缺少支持真实失败。来源身份包括config、两个生成源码、旧decoder和封版design；新目录以exist_ok=False创建。OS/CPU/实际线程等只写维护结果。
8. **可信内部加载边界。** CLI不接受checkpoint路径；读取键来自本次save_state登记的内部文件，先核bytes/SHA，再用weights_only=True。它不支持任意中断点续训，也没有对外部pickle给出安全承诺。

## 尚未验证

尚未验证本平台CPU Kineto是否可用、PyTorch实际事件/trace是否具有预期字段、回调次数、两个S5的逐值一致性、原始时间分布、只读self关系或8类运行检查。没有做故障注入、模拟输出或隐藏的试运行。首次固定执行交给root；若机械失败，应保留原输入、已完成量和错误，不能为了通过修改计时数据或追加更新。

最终文件身份集中列在implementation-handoff，不再另建多层冻结工具。

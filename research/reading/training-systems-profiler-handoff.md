# 1204 Profiler与计时研究交接

2026-09-20。已完成本轮限定的一手阅读、教学笔记和两种输入长度的有限测量设计。root已全文审阅设计；后续实施仍需分配实际写入路径。本轮没有教材、Lab或实测结果，没有运行或导入torch，没有模型、profiler、Timer、benchmark、CUDA、安装或Git操作。

## 交付与身份

固定PyTorch **v2.8.0**，官方提交`ba56102387ef21a3b04b357e5b183d48f0afefc7`。tag与提交关系继承已冻结memory研究，未重新把旧版本核查算成本批新读。上游缓存仅在`.references/training-systems-profiler/`；最终以文件字节数和SHA256逐一复核，**10项来源身份全部匹配**。下载状态与真实阅读范围分别保存。

下表文件均位于`research/reading/`，是本轮最终身份；本交接自身不放循环自哈希。

| 文件 | bytes | SHA256 |
| --- | ---: | --- |
| `training-systems-profiler-acquisition.json` | 4662 | `76c35a937fd63ed41d8f767cd46a60cc98c18819b6735b98abe83523e3c125be` |
| `training-systems-profiler-reading.md` | 6493 | `8956eee30d39676ecaa3410209703f6015ffaa5c0fa3c56da4d47e9944bcfe1b` |
| `training-systems-profiler-notes.md` | 14591 | `fb23f878ec23faa48931814a1560a49276d30c2e56d9e8316eb24183bbf57036` |
| `training-systems-profiler-design.md` | 13023 | `f266cbe03893bda73967f6a497e9b4562156f6c9959542904acaa43e9c46793e` |

本轮没有额外多代freeze工具。获取中404、403和GitHub错误页面已写入acquisition/reading，不把失败返回记成正文。最终复核只有字节/来源身份，没有执行上游代码。

## 真正读到哪里

本批全文读2份固定文档入口和`torch/profiler/__init__.py`；入口的Sphinx指令不代替API正文。采用API的完整docstring、schedule/record_function/key_averages/export_chrome_trace及相应启停/事件处理范围已逐段读原源码；Timer的构造、timeit、blocked/adaptive autorange与Measurement也读到实际合同。完整行范围、文件总行数、未读部分见reading.md。

这是有界读取8份源码，不是8份整文件都通读。2份官方2.8 HTML只用于版本、说明和source交叉定位；被截断的页面没有记作全文。C++/CUPTI/ExecutionTraceObserver、Callgrind/Valgrind、ITT/NVTX和非采用排版工具等未全面读取；没有扩大到整个PyTorch或全部平台。

704与旧计时实验只继承其来源记录，本次全文读`training-upgrade-sources.md`并读规划1204/TS-B范围。没有重新执行704，也没有重审Lab66。所有纸上时间区间都是明确假设，不是本地性能数据。

## 已解决的实施条件

1. **计时和诊断分支分开。** 无profiler分支记录10次连续更新的原始墙钟值；另一分支只捕获一个更新的trace，不能把仪器开销当普通训练速度。
2. **Timer隐藏的工作必须入账。** 固定实现`timeit(n)`先做`max(n//100,2)`次stmt预热；autorange还有动态探测。本设计不以Timer执行有状态更新，用显式循环固定成本。
3. **Profiler步进不是训练步。** `wait=0,warmup=1,active=1,repeat=1`从step0开始，真实执行两次更新，第二次记录。`p.step()`推进采集状态，不替用户执行optimizer。trace在回调导出；多cycle结束后才导一次不能代表全部周期。
4. **表格不能逐行加成墙钟。** self减去直接同步CPU子节点，total含嵌套；key_averages按事件聚合，avg分母是count。线程/设备重叠进一步阻止简单相加。笔记给出10ms/21ms原创纸上区间，并精确链接固定实现。
5. **采集选项有代价和范围。** shape记录持有引用；with_flops强制shape，且仅覆盖支持算子的公式估计。CPU memory不是RSS/峰值；stack关闭时不调用要求stack+shape+memory的memory timeline。

## 最终设计与实际量

输入长度标签已按root意见改为**T4/T8**，状态仍是S3/S4/S5；数字、输入、随机种子与预算未改。更新计时从函数内zero_grad到局部logits/loss引用显式清理并返回`None`之后结束；区间内不做loss.item，不让函数外持有输出Tensor，不声称模型和优化器状态也被释放。GPU条件层另要求说明同步与loss数值读取边界。

每种输入：3次显式预热+10次无profiler计时+1次profiler预热+1次活动窗口；两种输入合计**30次forward/backward/step，360个有效目标呈现**。其中正式计时20次、240个目标；trace只捕获2次、24个目标。两条分支从同一S3开始，诊断S5只与计时分支已经保存的S5比较，不为比较另做前向。有限检查不超过8类，无FD、抽样或追加训练。本轮实际更新次数为**0**。

CUDA部分仅给未来前提与上限，不是已获执行的预算：旧Lab28有CPU/float64限制，不能虚构设备参数即支持GPU。未来须先做获批适配与正确性核对，才可比较至多两条路径；当前无CUDA trace、速度、MFU或CPU/GPU排名。

## 交给后续作者的边界

- 先用嵌套纸上区间解释self/total，再对到真实trace；表格和命名区间的关系先讲清楚，不用“最慢算子”排行代替教学。
- 本设计数据驻留CPU，只测模型更新与诊断，不冒充DataLoader、worker、分词、磁盘、网络或主机到设备流水实测。
- 本轮尚未验证当前平台Kineto活动、trace导出、具体查看器、实际时间离散程度或诊断与基准S5一致性；这些须在获批实施时验证。
- 规划1204的“一个有解释的改动”仍需先有真实瓶颈证据。本轮不预判瓶颈、不挑优化，不以CPU小模型推论GPU表现；如后续没有足够证据，就保留未知，不为制造加速追加搜索。
- 本轮未制作正式1204页面或运行命令。root可依据design分配实验路径后实施；当前方案不要求下载新模型、租GPU或重新安装依赖。

# 训练执行观察：root当前资料范围

2026-09-20。只记录实际看到的范围；当前没有新实验执行，设计在 `training-systems-execution-design.md`。

## 已有内容的承接

- 完整读 `training-upgrade-sources.md`，包括2.8 AMP/CUDA的旧阅读范围、Lab32固定CPU对照及未运行GPU的边界。这是继承台账，不新计旧来源全文。
- 读现行704 `moving-training-to-gpu.md` 前150行：设备与精度、autocast、按真实目标分母累积。后半本轮没有重读。
- 读413 `cpu-to-gpu.md` 前140行：设备检测、Tensor.to与Module.to、buffer及dtype约定。本轮没有重读后半。
- 读901 `architecture-budgets.md` 前120行与902 `scaling-laws.md` 前90行：原配置手算、共享参数、模型/数据分配。后续章节不会把这些基础另写成重复的一整章。
- 读资源页 `memory-ledger.md` 前165行：状态倍数的前提、KV、LoRA和ZeRO理想分片；具体条件不能改写成普遍显存实测。
- 完整读Lab28 `decoder.py` 271行，SHA256 `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。本次只是源代码阅读，未调用run或导入模块。另读Lab32的Block/PortableDecoder/loss_sum段（159—243附近），用于决定复用边界；Lab66暂选更小且设备明确的Lab28。

## 新打开的一手网页

1. [PyTorch2.8 Autograd mechanics](https://docs.pytorch.org/docs/2.8/notes/autograd.html)：实际读web返回的66—199行，history、saved tensors、非光滑/除零及grad modes；200行之后输出局部截断，未记为已读。采用问题是“保存的Tensor对象不同，底层storage仍可能相同”。当前完整/限定后续研究另交memory代理。
2. [PyTorch2.8 CUDA semantics](https://docs.pytorch.org/docs/2.8/notes/cuda.html)、[Tensor Views](https://docs.pytorch.org/docs/2.8/tensor_view.html)：这次批量工具只展示元数据，没有把正文登记成root已读；相关研究已独立分配。
3. [PyTorch2.8 profiler](https://docs.pytorch.org/docs/2.8/profiler.html)：实际读66—212行，包括overview、_KinetoProfile字段、events/key_averages、trace/memory导出和profile参数前半。后续页未读。明确该版本with_flops仅按特定算子公式估算，非硬件完整运算计数；record_shapes可能持有引用并改变优化/复制行为，所以观察工具自身也会影响资源。
4. [官方Profiler Recipe](https://docs.pytorch.org/tutorials/recipes/recipes/profiler_recipe.html)：本次只返回元数据，页面标2.14.0+cu130，未读正文、未当作2.8示例或已验证程序。后续性能分析章节需独立确定采用版本。

以上编号3支持区分“模块调用/算子/设备kernel/时间线”，但本次没有运行profiler、CUDA或上游代码。设计中的hook只留元信息，未宣称能观察完整分配器峰值；此定义还在静态审查。

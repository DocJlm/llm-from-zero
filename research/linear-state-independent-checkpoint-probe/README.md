# 故意损坏检查点元数据的独立反例

这里复制了 Lab50 `runs/cpu-fixed-v2/` 的 report、fixture 和两份检查点，仅把线性检查点 `epsilon` 从 0 改成 0.25，用于复现保存验证器漏核配置。

这些文件不是新的通过验收的实验结果，也不能用于宣称 epsilon=0.25 的数值通过；原作者结果未改。详情和修补建议见 `research/reading/linear-state-independent-review.md`。该副本只应以反例资料保留。

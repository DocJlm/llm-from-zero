# Lab55 实现过程记录

2026-09-20。输入fixture、seed5501、head扰动、模型840参数、学习率与一步预算均保持设计值。

首次 `--quick --output .../initial-quick` 完成模型前向、一次SGD、标量前向/640logit核对和内存恢复；这是显式quick，没有执行840参数差分。磁盘保存两份checkpoint后，在weights_only=True读取时报Unsupported global `torch.torch_version.TorchVersion`。原因是identity把 `torch.__version__` 对象直接放入torch.save，该对象是str子类，JSON看起来普通但pickle保留类身份。

修复仅把runtime版本写成内建 `str(torch.__version__)`，继续保持weights_only=True，不添加allowlist、不改为不受限pickle加载。失败版本源代码逐字节保存 `research/dpo-lab-initial-core.py`；`labs/55-dpo/outputs/initial-quick/step0.pt`、`step1.pt`保留，不覆盖、不作为完整结果，没有report.json。正式实验另用新目录。

同时补充输入/恢复边界：手列labels/IDs必须真int而非浮点/布尔（Python的列表相等会把1.0当1）；恢复时SGD所有参数组必须等于本协议新建的无momentum状态；step计数拒绝布尔。属于输入验证的机械补足，未改数学目标、数据或预算。

正式第一次完整运行 `outputs/cpu-formal` 的840差分、640logit梯度和实际一步均通过。随后检查恶意/错误恢复边界，发现identity虽哈希了磁盘fixture，却没有完整哈希传入内存fixture；手动改一个labels元素后identity仍相同。只做identity比较即重现，未用改坏标签训练；记录 `research/dpo-lab-identity-regression.json`。旧程序保存在 `research/dpo-lab-before-identity-fix.py`，旧完整报告和两checkpoint不覆盖。

修复为对传入fixture完整规范JSON另做SHA，并深拷贝identity，防止调用方后续修改字典连带更改旧快照身份。新正式运行使用 `outputs/cpu-formal-identity-v2`，所有训练输入/seed/预算不变。此修复不改变前向、梯度或更新数值，只强化保存身份；将另独立比较两次核心数值完全相同。

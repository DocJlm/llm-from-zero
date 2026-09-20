# 第十二编训练内存来源交接

2026-09-20，作者限定研究完成。所有新增内容在本次授权memory前缀与缓存目录内；没有修改docs/labs/旧冻结、Git或共享设计。

## 可接用的文件

- `training-systems-memory-primary-notes.md`：从一次更新解释生命周期、别名、梯度清理、AdamW状态和CUDA读数，逐项给固定源码行链接。
- `training-systems-memory-reading-ledger.json`：实际读取区间、来源SHA、继承台账范围和未读边界。原acquisition中的“已获取未读”状态保留，不反写历史状态。
- `training-systems-memory-example-design.md`：六格表的原创讲解设计；形状、符号导数与条件字节账，0执行，不新增Lab或训练预算。
- `training-systems-memory-lab66-review.md`：root预设计及weakref消息的窄范围审读；不宣称完整独立审过Lab28decoder。
- `training-systems-memory-freeze.json`：本批身份清单。`research/training-systems-memory-finalize.py`只做源码哈希、读取范围边界和身份汇总；不执行缓存中的上游代码。

## 主要结论

1. 官方v2.8.0固定提交为`ba56102387ef21a3b04b357e5b183d48f0afefc7`。完整读Tensor Views源码和AdamW文件；Autograd/CUDA/Adam/Optimizer/graph/memory按台账选定区间读取。snapshot说明全文文字已读，两个截图未看。
2. `pack=t.detach()`符合官方接口，返回对象共享storage；日志不能强持原Tensor。历史保存槽事件不等于前向结束活跃storage，更不是峰值。weakref版本只报告该时点经packed包装对象可访问的storage，dead不等于底层storage已释放。
3. AdamW按参数首次非None梯度的step懒建状态；None与零梯度有不同更新语义。两个矩按zeros_like参数创建；step按Parameter对象数，dtype依全局default dtype及fused条件，不能由参数float64猜测。
4. `state[p]`会给defaultdict插空项，只读观察用get。`zero_grad(False)`不创建原来不存在的梯度，不清Adam历史。
5. CPU元素字节账、storage容量、CUDA allocated/reserved/峰值/外部设备占用是不同口径；snapshot仅看PyTorch分配器，history有窗口与自身成本。没有GPU结果。

## 真实检查与边界

工具动作仅获取官方文本、阅读、写原创笔记和标准库身份整理。源清单中的18个已获取文件逐一复核SHA/bytes，10个固定源码文件记录明确读取区间并核区间没有越界。没有Torch导入、forward、backward、optimizer更新、CUDA、模型/API、benchmark或安装。没有把官方性能文字变成项目实测。

初次GitHub API403、web API错误及误猜`.rst`404保留在获取记录；后续经官方release固定commit并由源码链接修正为`.md`。这些获取失败与研究范围不影响所核固定文件身份。

后续由root选定Lab66最终观察定义并实现。pending项目包括weakref实际行为、具体保存槽数量、decoder hook/control数值一致性、运行数组与释放、任何GPU测量；本包没有预填这些结果。所有未读C++内核、另两种Adam更新内核、其他版本与外链材料也不计全文。当前源与研究身份冻结后不再回写；root共享设计的后续修改不属于本包冻结对象。

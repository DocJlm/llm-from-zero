# Lab67 首次运行与导出修复记录

2026-09-20。首次执行来源为已 push 的 efe3e72f19172b12b41e28191092960877a3f524；run_lab.py SHA 42e5c530ea6a0adb63f0c986489af2cecfab39826e7298aa8bd9fc824b450862。此前 root 全文读取独立源码审查，静态未发现阻塞项。以下保留真实失败，不用后续修复覆盖第一次记录。

## 首次运行：更新完成，原生 trace 写文件失败

唯一首次命令使用固定 Python 3.12 / Torch 2.8.0+cpu，输出 labs/67-training-profiling/results/reference-v1。执行约 4.2 秒，退出码 1。控制台原文保存于同目录前缀 execution-console.txt。

原报告显示两种 shape 总计 30 次 update/forward/loss/backward/optimizer 全部 attempted=completed=30，360 个目标呈现。20 条普通计时已经保存，没有重复计时、延长运行或重新选样本。两种 shape 各自的 S3 磁盘往返、恢复和 S5 三项对照均为空差异；这些是程序已执行的比较，不是 root 独立重算模型。

| 条件 | 普通中位数/ms | IQR/ms | 范围/ms | 合并有效目标/s | 原始事件/聚合行 |
| --- | ---: | ---: | --- | ---: | --- |
| T4 | 1.47815 | 0.2995 | 1.2719—2.1398 | 5138.6471 | 1777 / 358 |
| T8 | 1.4263 | 0.159525 | 1.334—1.7807 | 10794.6189 | 1771 / 408 |

Kineto 两次输出 Failed to open 含中文绝对路径及 Failed to write to log file；Python 的 export_chrome_trace 没有抛异常，程序继续收到了完整事件和聚合行，最终读取不存在的 T4 trace.json 时才失败。两份 trace 都不存在。另有采集前分配对象的释放事件无法追溯警告，不能把 CPU memory 表当完整内存账。

最终八类检查只写入身份/输入、预算两项通过；第三项中断，后六项不能称通过。七份原始 Tensor 状态、run-start 和完整 report 保留。原报告当前状态继续是 failed，不改成 complete，不从 FunctionEvent 标量重建并冒称原生 Kineto trace。

root 此后只用标准库读取报告，确认原始 ns、摘要、比较列表及完整事件数；另直接读固定 autograd/profiler.py 481—525 行，确认 Kineto 路径直接调用底层 save。没有额外模型、Timer 或计时运行。

## 下一步的必要修复范围

先做一个不调用模型、反向或优化器的单区间导出探针：用 ASCII 临时文件路径交给底层导出，检查文件存在、非空、JSON 事件，再由 Python 复制到中文工作区并核字节身份。探针只核导出，不产生训练性能成绩。

若修复有效，为履行原生 Chrome trace 交付，仅从已保存的 T4/T8 各自 S3 各补一次 warmup 和一次 active 更新，共 4 次更新、48 个目标呈现。保留新的采集身份，不能将补采时间线说成首次运行原事件；原 20 条普通计时不重跑。总实际工作如发生补采应写为 34 次更新、408 个目标，而不是继续声称只有 30 次。本段截至记录时仍为计划，实际修复与补采结果后续追加。

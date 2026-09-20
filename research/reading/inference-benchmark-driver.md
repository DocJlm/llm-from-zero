# 1311：有限请求驱动器的 Python 边界

2026-09-21。root 阅读 CPython **v3.12.10** 的两个文档选段与两个源码选段，为 Lab81 的设计明确等待与取消。四个文件均为部分阅读；获取不算全文通读。未 import 或执行所下载源码，没有子进程、线程池、服务或模型请求实验。

先通过 web 打开官方 3.12 两页，浮动网页当时显示 **3.12.14**。它们用于定位；本次可追溯采用以随后获取的 v3.12.10 原始 rst/py 为准。manifest 和 ledger 给出固定 URL、SHA 与实际行段。一次 rg 搜索输出截断，不登记其不可见部分；随后有限行段均单独完整读取。

## 采用的方法

`subprocess.run` 先创建 Popen，再把 timeout 传给 communicate。等待超时后，它终止直接子进程，等待或再次收集输出，然后重新抛出 TimeoutExpired。**60 秒是等待超时参数，不能保证整个函数在第 60.000 秒返回**：创建进程的操作在很多平台不可中断，终止和回收也有耗时。原先设计沟通中的“硬 deadline”应改为“子进程等待超时 60 秒”。[固定文档](https://github.com/python/cpython/blob/v3.12.10/Doc/library/subprocess.rst#L62)、[run 完整实现](https://github.com/python/cpython/blob/v3.12.10/Lib/subprocess.py#L506)

Lab81 可以用参数列表和 `shell=False` 调用当前 Python 解释器执行 Lab80 CLI，标准输出和错误直接交给独立二进制文件句柄。它不需要 shell 拼接，不必把流全部存进父进程内存。Lab80 自己的请求/响应文件继续保留。子进程被终止时，其 finally 可能没有执行，因此父进程另存超时和缺结果状态，不能根据“有 response.body”就判为完成。这一最后结论是对两层程序的设计推断，不是已经发生的故障成绩。

`ThreadPoolExecutor.submit` 将一项任务交给池并返回 Future；有限 `max_workers` 限制的是本地工作任务。工作项在开始前调用 set_running_or_notify_cancel。`shutdown(wait=True, cancel_futures=True)` 会取消仍未开始的排队任务，等待正在运行的任务结束；它不替正在运行的函数强制停机。`Future.cancel()` 对已在运行的工作会失败。这足以支持 Ctrl+C 后“停后续轮次、取消未开始工作、等待活动客户端各自返回”的设计，不能承诺按键时所有网络立刻断开。[Executor 与 Future 文档](https://github.com/python/cpython/blob/v3.12.10/Doc/library/concurrent.futures.rst#L71)、[ThreadPool shutdown](https://github.com/python/cpython/blob/v3.12.10/Lib/concurrent/futures/thread.py#L220)

`as_completed` 可按 Future 完成次序接收，但不能据此改写事先的输入顺序或漏掉取消项。父进程必须事前保存全部六个 ID，收尾逐项区分已开始、未开始取消、驱动错误和仍缺结果。父层排队、子进程准备/清理、Lab80 内部计时是不同区间；不能拿父层时间戳减去另一进程的任意时钟值来声称纯模型延迟。

## 没有覆盖

没有阅读所有 Popen 平台实现、OS 调度/信号/驱动、futures 基类全部内部状态或进程树清理。只有 Lab80 这个直接客户端子进程；不把 kill 子进程说成杀掉 vLLM 服务。磁盘耗尽、重复强制中断、系统断电的持久化保证不属于这个小型教学驱动器。Lab80 的 30 秒 socket 操作超时与外层等待超时分别记录，不合并成“单请求最多 30 秒”。

本次来源不决定新增实测范围。读者运行步骤可完整提供；制作中的验证预算另由设计和审校记录冻结。

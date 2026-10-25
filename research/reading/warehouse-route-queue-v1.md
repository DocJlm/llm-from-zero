# Lab157运行层与前缀队列核查

2026-10-26，父cb3012bb。本回合实际推进完整命令计划、报告、虚拟调度、真实版本前缀队列与分组采样。无新增论文全文/Datawhale信用。

采用已读Seed/VAPO/DAPO及既有系统记录的概念，不声称新通读HybridFlow/AReaL。内部只读Lab156 reservation_queue.py第1–130行的OS lease/签名/分母实现，形成新的独立前缀队列，未修改或导入旧Lab156。

补查[Python3.13 msvcrt的文件锁说明](https://docs.python.org/3.13/library/msvcrt.html#msvcrt.locking)：锁区从当前位置起，可超出EOF；非阻塞模式冲突时抛异常；解锁须针对已有锁区。只采用File Operations的locking/LK常量部分，不记整页通读。[Microsoft TerminateProcess参数及Remarks](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess)确认自终止不返回，终止其它进程要等待句柄终态；本实验只让自己的测试工作进程自终止，并保留查询/同步句柄核实际退出码。没有终止外部用户应用。

21个完整CPU配置编排为147命令并锁源码/数据，未执行全预算。报告重算固定分母和节点数/预算/划分切片，full完成seeds为空，平均null。11项控制包含虚拟时间、全0/全1/混合/缺组、全局token及DDP平均梯度算术、OS锁、状态/报告与seed门槛。

真实版本0/2/4另做4actor/6critic更新、40次反向，和旧core-v3相应行为hash匹配。版本回放队列连续、7事件分段和真正强制终止后恢复均相等：56生成token，48最终保留、8前缀丢弃；0/8。模型仍不会解该诊断集，不能称调度改善正确率。

16组64响应/296token的实际分组抽样，严格奖励0保留组，漏检奖励在同池保留7组；原始组和被拒原因保留。虚拟3种release比例仍保留全部8任务、服务量141、完成时刻63，仅早释放时刻不同；不是GPU加速证据。

首次fault试验因terminate.ready读取PermissionError，未成功进入自终止，旧代码/日志/6提交＋1未提交计算保留，不给强制终止信用。修复控制文件读等待后，实际worker PID34468与launcher35988不同；其句柄从STILL_ACTIVE259转为退出86，随后才恢复。15成员包外移动部分队列、改ID、完成复开0加载/推理、跨进程写锁冲突与10种篡改拒绝均通过。

CPU至2/4GPU设计补清global32/micro2累积8/4、全局token分母与RNG/world-size恢复边界；没有GPU运行。下一步进入三正式页及交互/下载/搜索/进度/书签/移动端验收，再继续其它家族及全书范围。

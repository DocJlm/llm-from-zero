# 六步校对，怎样少等三分钟

需要 Python 3.10 或更新版，仅用标准库。解压后在能同时看到 labs 和 LICENSE.md 的目录打开终端。不需要安装模型、注册账号或填写密钥。

## 先排一张纸上的时间表

A 选定同一版材料，B 查出处，C 读表格，D 核图注，E 用表格复算，F 合并结论。A 完成后 B、C、D 就各自可以做。E 必须等 C，F 必须等 B、D 和 E 的结果。每个任务占用一个工位，开始后不中断。时长单位为假设的分钟。

```sh
python -B -X utf8 labs/204-tool-queues/tool_queues.py
python -B -X utf8 labs/204-tool-queues/tool_queues.py --priority BDCE
python -B -X utf8 labs/204-tool-queues/tool_queues.py --slots 1
python -B -X utf8 labs/204-tool-queues/tool_queues.py --slots 10
python -B -X utf8 labs/204-tool-queues/tool_queues.py --priority BCDE --recheck 1
python -B -X utf8 labs/204-tool-queues/tool_queues.py --check
python -B -X utf8 -m unittest discover -s labs/204-tool-queues
```

先看每一行的开始和结束，时间碰到边界就能换人。从左往右挑尚未开始又已经具备输入的任务。默认 BCED。若 E 的输入没到，可以跳过 E。第一、二次总工作量都是 22，分别用 13 和 16 分钟。第三、四次是一人做与十个工位可用，分别用 22 和 13 分钟。第五次把 E 改成 1 分钟，BCDE 的结果为 11 分钟。最长依赖链只有 10 分钟，这个下界不一定达到。

`schedule` 每次推进到下一个完成事件。`best` 试遍中间四项的排列和工位队列分割，允许队列等待前一项完成。出现循环等待就跳过那种排法。测试程序另按每一分钟试所有可开工子集，检查 1 到 10 个工位、1 到 9 分钟复算耗时的 90 个最优值，再核 2160 种优先级与参数组合。表中的 108 行是网页使用的子集。每行依次记录工位数、复算时间、优先级、总工作量、最长链、两个基本下界的较大值、最短用时、这次排法的用时和 A 至 F 各自的工位号、起止时刻。

## 再看真实的本地调用

```sh
python -B -X utf8 labs/204-tool-queues/tool_queues.py --threads
python -B -X utf8 labs/204-tool-queues/tool_queues.py --missing
```

线程模式做的是很小的本地校对，输入保存在代码里。时间按本次运行开始后的纳秒记录，没有把假设的分钟换算成等待。events_ns 中每行依次是临时线程号、开始、结束、状态。工位数至少为二时，前两个并行任务先在会合点互相等待，两个线程都到达后才继续。它让人能观察并发，也会改变时长，不能用于测速。线程号、顺序和耗时允许变化。用 --slots 可限制线程数。

正常情况下返回“校对表 v1，件数合计 11”。第二次故意让 C 无法读到表格。即便 B 和 D 成功，E 与 F 仍应列在 blocked 中，最终结论为 null。该模式不会读写真实表格或调用站外工具。未实现生产系统中的重试、权限、限流和取消。

## 来源

题目、时长、数据和程序为本书原创。讨论背景见 [DeepSeek 1214 发布文](https://api-docs.deepseek.com/news/news261214/)和 [Kimi K3.2 Flash 发布文](https://www.kimi.com/news/kimi-k3-2-flash)。原厂图表、评测数据和模型文件不在包中。授权和来源见 LICENSE.md、THIRD_PARTY_NOTICES.md。

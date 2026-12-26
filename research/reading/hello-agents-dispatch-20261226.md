# 线程池有两个工位，第二件事什么时候进去

2026-12-26。接续[第 1511 课的工位预算](../../docs/zh-cn/course/15-applications/agent-control-loop.md#dispatch)和[六步校对](../../docs/zh-cn/labs/tool-queues.md)。针对 Datawhale 的 [hello-agents 第七章](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter7/第七章%20构建你的Agent框架.md#L98-L109)说明的两种学习方式，分别核对读者按讲义写执行器、使用指定版本包里的执行器时会观察到什么。没有安装整个项目，也没有发起真实搜索或工具请求。

## 哪两份实现可以对照

1. 固定提交 b4aca1af 的中文第七章，重读第 98–109 行、1402–1451 行及 [1985–2142 行](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter7/第七章%20构建你的Agent框架.md#L1985-L2142)的工具链、异步执行器与示例。工具链先从模板取变量，随后把返回值写进上下文。第 2007–2010 行有值就按字符串长度打印完成，没有在这里判断业务成功。第 2123 行示例假定已注册工具，本次显式注册本地替身。第 2107 行使用 gather。对照[英文第 2027–2066 行](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter7/Chapter7-Building-Your-Agent-Framework.md#L2027-L2066)，40 行对应代码的不同处是文档字符串、提示输出和注释。只重读所列范围，没有把中英文两份再登记为新增通读。
2. 按讲义第 101 行查 [PyPI 的 0.1.1 版](https://pypi.org/project/hello-agents/0.1.1/#files)。取 43089 字节的 wheel，逐一核对下载摘要和其中两份源码摘要。读完 tools/registry.py 的 137 行和 tools/async_executor.py 的 184 行。注册表对象和普通函数走两条路径。异步执行器第 51–58 行先存协程对象，接着在循环中逐一等待。不会因为池里设了两个工位，就自动把未启动的协程也送进去。
3. [第七章习题 5](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter7/第七章%20构建你的Agent框架.md#L2189-L2193)问串联、接口和并行适用条件。[第九章习题 4](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter9/第九章%20上下文工程.md#L2802-L2806)又问中断恢复和依赖管理。把这两道题放在一起，能发现两个不同的问题。B、C 都准备好了，执行器会不会一起派出？C 给出一段报错文字，E 该不该接着做？前者要查实际提交事件，后者要查结果内容。

工具包元数据写明 CC-BY-NC-SA-4.0，另查包内许可标题。外部原件都只存在忽略目录。未假定整章可以用一个类的检查结论概括。下文有关 Python 行为分别对应官方的 [gather 说明](https://docs.python.org/3.13/library/asyncio-task.html#asyncio.gather)与[事件循环回调次序](https://docs.python.org/3.13/library/asyncio-eventloop.html#asyncio.loop.call_soon)。

## 不靠两次耗时之差判断并发

[核对程序](hello-agents-dispatch-20261226.py)在文件标识吻合后，只编译讲义第 2077–2115 行的类及上述 wheel 中的两个类。保留实际的协程、线程池和注册函数路径，未运行包初始化、示例、联网接口和第三方模型。类型标注里的 Tool 用占位类型替代，本次只调用普通函数。

输入固定为按 B、C 顺序提交的两个独立查询。第一项不能自行结束。线程池的提交入口先记名次，第一次提交时约定在事件循环下一次可处理回调时点数。若当时只提交了一项，放行 B。若两项都已提交，就让 C 确认 B 已进函数，再让 C 先交结果、放行 B。等候超过十秒视为失败。用这种人为的先后条件检查可否重叠，不能拿它测加速倍数。

| 执行器 | 首次检查时已提交 | 函数区间是否重叠 | 先发出完成标记 | 调用方读到的结果顺序 |
| --- | ---: | --- | --- | --- |
| 讲义类 | 2 | 是 | C | B、C |
| wheel 中的类 | 1 | 否 | B | B、C |

仅从最后一列不能区分两条路径。CPython 3.13.7 与 32 位 3.12.4 下各用两个类分别重复 12 次，再分别重新运行整份检查，除 Python 版本外输出相同。[两版记录](../manifests/hello-agents-dispatch-20261226.json)保留每一版本的一次汇总，未做逐次速度计量。检查前须有上述冻结的章节、PyPI 描述和 wheel，在根目录用 `python -IB -X utf8 research/reading/hello-agents-dispatch-20261226.py` 运行。

## 为什么返回了三次成功，却只收到一个数字

给 wheel 中的执行器四项任务。第一项正常返回字符串形式的零，第二项的本地函数主动抛出异常，第三项没有注册，第四项名称为空。注册表第 92–101 行把后两种非空名称的失败变成文字。执行器收到了返回值，给前三项都标记成功。空名称在第 47–48 行被跳过，返回的任务编号只有 0、1、2。

如果只对返回行里的状态计数，得到三次成功。若按提交清单核对可用数字，四项里只有第一项符合预期。实际工具要检查请求标识、独立的成功状态、数据类型和内容，再决定能否解锁下一步。零是可以接受的计数，缺资料不能自动改成零。Lab204 的失败分支专门保留这个差别。

这项观察限定在指定 wheel 和选定入口。讲义说明了从零实现的学习路线，没有承诺代码和安装包逐字相同。没有核对更高版本、完整应用或生产环境。

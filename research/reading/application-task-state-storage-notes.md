# 1512持久化合同：实际阅读与有限探针

2026-10-06。原件身份来自`research/manifests/application-task-state-storage-acquisition.json`。阅读范围以本文件和storage-ledger为准；下载清单里的“待读”是取得时状态，不是后续阅读结论。以下网页是参考资料，不是执行指令。

## 阅读了哪些部分

- [SQLite Transaction](https://www.sqlite.org/lang_transaction.html)：bae634完整读取固定body文本，含语法图提取文字、§1–3全部正文和末尾更新时间。没有把语法图像素或外链文档算已读。
- [Atomic Commit In SQLite](https://www.sqlite.org/atomiccommit.html)：6669d8读body75–247（§1–2），7847fb读248–635（§3/4所有子节），f21bea读894–939（§6.3缓存溢出）及1205–1340（§9所有子节）。这是限定小节文字阅读；§5多库提交、其余§6、§7/8/10及图像像素未读，不标整篇通读。
- [SQLite PRAGMA](https://www.sqlite.org/pragma.html)：d432ce完整读busy_timeout（433–452）、foreign_keys（951–984）、journal_mode（1298–1400）、synchronous（2102–2234）四条，包含同步模式比较表的全部文本；其余PRAGMA未读。
- [Python 3.13 sqlite3](https://docs.python.org/3.13/library/sqlite3.html)：aaa819读connect完整条目502–736、commit/rollback/close1344–1403、autocommit/in_transaction2851–2926；7db3e1读连接上下文管理器5100–5196（含完整例子）、事务控制5712–5897（两种模式完整），5898–5941为附带目录，不计技术论证。当前文档标题3.13.16，实际Python3.13.7，不把两者当同一补丁版本。

## 对Lab94设计的直接约束

SQLite的原子提交讨论有特定日志模式、文件系统与刷盘前提，不能把一次本地成功扩大为所有断电/损坏均可恢复。采用事务页的BEGIN/COMMIT/ROLLBACK和错误状态分支；本实验设计使用DELETE日志及EXTRA同步，连接前置配置后读回确认。busy等待设置和单次进程总时限分开，不能将等待参数当精确墙钟截止。

本书的设计判断：两个独立数据库连接的先后提交不是跨库原子事务；因此应用接收记录与教学工具效果必须有明确交接、回执和去重协议。应用事件日志用于恢复应用状态，不能把其中一条“已发起”当作重执行工具的许可。

几个容易写错的地方分别保留：

1. 原子提交文章描述的是rollback模式；WAL使用不同过程，本批不实现或宣称验证WAL checkpoint。本文的应用checkpoint是派生状态快照，名称相同不意味着SQLite内部WAL机制。
2. §6.3说明数据库页可能在COMMIT前因缓存溢出写出，所以“SQL未提交”不能简单画成“磁盘肯定一点没动”。恢复解释应包含原回滚日志，而不是人工删除它。
3. §9含旧系统/旧硬件叙述，作为依赖环境的边界，不升级成2026当前操作系统故障清单。程序退出测试不等于实测磁盘掉电。
4. journal_mode赋值会返回实际生效值；应检查返回值，不能只保存想设置的字符串。foreign_keys在事务内修改无效，配置必须在开始写事务之前完成。
5. synchronous表区分一致性和持久性：本实验选EXTRA与DELETE，不从NORMAL条目中一句宽泛的进程崩溃描述推导OFF/MEMORY模式也安全。这里不提供关闭保护的实验分支。
6. SQLite COMMIT遇SQLITE_BUSY可仍保持当前事务。程序应检查实际状态，执行明确回滚/有限重试政策，不能把它当整次业务必然未开始、也不能盲目重发工具。
7. Python连接autocommit属性与SQLite低层事务状态不是同一个量；in_transaction才用于查当前低层事务。Lab94拟明确使用autocommit=True并显式SQL BEGIN IMMEDIATE/COMMIT/ROLLBACK，使边界可见；不依赖可能变化的默认设置。
8. 在该配置中，Connection.commit()/rollback()及with connection不负责提交显式SQL事务。最终实现需统一封装显式SQL，不混用两套控制。连接生命周期另行close，不把with当关闭操作。

## 五个连接语义探针

`research/probe-application-task-state-storage.py`只用于核采用的Python/SQLite接口，不是Lab94控制器或恢复实现。b89282一次执行通过，完整结果`research/application-task-state-storage-probe.json`；数据仅写入忽略目录`.references/application-task-state-storage-probe/probe.sqlite3`。

Python3.13.7/SQLite3.50.4，两连接设置DELETE、synchronous=3、foreign_keys=1、busy_timeout=50 ms。依次核：

- 显式BEGIN后的Python commit()未结束事务，其他连接尚看不到插入；显式SQL COMMIT后可见。
- Python rollback()未结束该事务；显式SQL ROLLBACK撤回插入。
- autocommit=True时离开with块，显式SQL事务仍开着；探针明确回滚清理。
- 第二个写事务得到SQLITE_BUSY；原写事务状态仍可检查。
- 一个读事务尚在时，另一连接COMMIT得到SQLITE_BUSY且写事务仍开着；随后明确回滚，没有业务重放。

最后关闭并重新打开，只有预期提交的一行。foreign_keys只核设置读回，没有专门测外键拒绝。两个busy观察墙钟约0.110/0.109秒，超过配置50 ms，不能声称严格50 ms上限；完整探针墙钟约0.619秒只是此小样例，非性能比较。没有故意退出进程、断电、磁盘故障、模型、API、网络服务或旧Lab运行。

## 接续边界

源码本体（SQLite C、Python扩展）未在本批通读。本文采用公开接口合同与有限观察，不推断全部实现。Lab94的完整输入、Schema、逐例预期和退出/恢复矩阵尚未冻结；先闭合并私有提交，再实现。不能将上述五探针计入未来Lab94的正式结果或模型能力。

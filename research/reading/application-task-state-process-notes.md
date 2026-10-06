# 1512采用的进程接口：限定阅读记录

2026-10-06。原件身份见`research/manifests/application-task-state-process-acquisition.json`。网页是Python 3.13当前文档，页脚版本3.13.16；本地探针解释器是3.13.7，不能把二者混称同一次安装。cb6fc1获取两HTML及正文提取；74c4c8实际读完下面所列完整条目。不是两份模块文档全文通读，没有执行子进程测试。

| 原件正文位置 | 实际阅读 | 本实验采用与限制 |
|---|---|---|
| os.body.txt 8991–9019 | `_exit(n)`及其说明 | 立即退出而不执行清理或stdio刷新；因此教学worker必须先flush边界标记，再`os._exit(73)`。该调用用于有意跳过清理的隔离故障注入，不是正常服务退出建议。未读fork整体合同。 |
| subprocess.body.txt 1766–1978 | poll、wait、communicate、send_signal、terminate、kill完整条目 | poll为None表示未确认退出。PIPE存在时只wait可能死锁；communicate负责读输出并等待。TimeoutExpired自身不杀子进程，需对自己仍存活的Popen执行kill，再communicate收尾；第二次communicate不重传input。返回码及实际收集输出独立保存。 |
| subprocess.body.txt 2459–2468 | CREATE_NO_WINDOW | Windows启动教学worker不创建可见控制台。此标志不提供进程隔离、权限隔离或子孙树统一取消。 |

Windows的kill是terminate别名，走TerminateProcess；不能在报告里写成收到POSIX SIGKILL。只掌管父驱动器亲自创建的Popen，禁止按名称扫描和终止其他Python进程。communicate会把数据缓存在内存，因此worker协议必须给每行、总输出与事件数量上限；本文的受控worker不是运行任意不可信程序。未来模型适配器的外部取消能力另记，不能用本地Popen结果代替远程取消确认。

启动新恢复worker前先确认前worker实际退出；已刷新标记也不等于数据库已提交，提交前后边界分别取证。父驱动器单调时钟不随worker更替清零。若父驱动器本身崩溃，墙钟截止恢复属于本实验未验证范围，持久计数也不能因此删除。进程结束不等于断电；SQLite恢复机制的限定阅读另见storage-notes。

在线原页：[os](https://docs.python.org/3.13/library/os.html)、[subprocess](https://docs.python.org/3.13/library/subprocess.html)。本次只采用上述接口，没有把导航、其他方法、链接库或整份Python文档计为已读。

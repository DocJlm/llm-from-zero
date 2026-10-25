# 暂存检查范围更正

第一次staged-v1在git add句柄仍运行时提前执行，记录了`staged_files_checked: 0`。其文件hash/JSON/ZIP检查确实完成，但不能作为暂存内容已核验的证据。保留原记录，不覆盖成成功暂存检查。

随后沿原git add句柄等待到exit_code=0，没有重启暂存进程；check-staged.py增加“暂存非空”和“全部501个Lab文件及维护文件均已暂存”的硬断言。

staged-v2发现已执行的data.py末尾有一个额外空行。该源文件字节已绑定数据/训练检查点及源码快照，保留原字节；只对这个已确认的EOF空行列明例外，其他空白规则仍检查该文件，其余源文件照旧严格检查。没有改动模型或用格式清理破坏旧checkpoint恢复。

staged-v3省略blank-at-eof仍会继承Git默认检查，故同一空行再次被报告；已改为仅该文件显式`-blank-at-eof`，先单独确认此命令通过。

最终采用staged-v4与staged-check-v4.json。以上均未重复神经训练。

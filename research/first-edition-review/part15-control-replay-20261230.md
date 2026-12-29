# 从读者包复跑 Lab93 至 Lab96

私有作者库 `98b85f7b64967f3dc44f05bf949aa3cee39cbe6e` 的 assistant-workbook.zip 共 1,799,022 字节，1,057 个成员。核下载清单后分别在独立临时目录操作。运行完释放解包目录、数据库、日志和临时虚拟环境。四项都没有调用模型。

| 项目 | 已经复跑的部分 | 不能据此推出的结论 |
| --- | --- | --- |
| [Lab93](part15-control-replay-20261230-93.json) | 7 组测试，67 条作者场景、3 条代码流程、20 个非法输入 | 24 份旧作者评阅不构成模型准确率 |
| [Lab94](part15-control-replay-20261230-94.json) | 单独重跑 52 个场景和 14 项补充检查全部通过，核验 1,251 份产物 | 不能保证任意机器或负载都在时限内 |
| [Lab95](part15-control-replay-20261230-95-v1.json) | 重评 5 份固定记录，42 题各 3 种设置，共 126 次与预设一致。另核 10 个解析检查、7 个评估器对照和 1,649 份产物 | 符合预设不等于系统安全率，也没有做线上测试 |
| [Lab96](part15-assistant-v9-20261230.md) | v9 命令行安装、摘录、保存、复查同一操作与冲突 | 本轮未启动网页服务，旧版网页结果不能自动算作本次验证 |

### 两个容易误判的地方

Lab93 两套 639 件清单均先核字节数和摘要。70 份 run.json 分别核实际耗时与对应报告是否相等，再从两版逐条比较中去掉耗时本身和由此变化的文件标识。逻辑时钟及所有其他字段照常比较。代码副本中 README.md 和 test_controller.py 两件更新，另 567 件字节相同。Lab95 使用提交 `534ec93c2f115590eb422fe8fb305c8c90a145b9` 的驱动，之后只修正了 Lab93 的差异检查。下面的程序也比对了两版驱动中 Lab93 以外的部分。

Lab94 首轮与其他实验并行，51/52。[N01 首次记录](part15-control-replay-20261230-94-first.json)保存退出、管道与失败项的摘要。该记录的 pin 指采集时作者库，程序核该提交与复跑提交的 ZIP 字节相同。首轮计时显示子进程超时并已回收，未把它算作完成。随后单独启动整组，使用同一包、同一配置，单个子进程仍限 5,000 ms，单场景仍限 30,000 ms。没有隔离出超时的具体原因。

### 复核方式

第一条命令核保存的记录、压缩包、程序和实现绑定。后三条命令在已有 jsonschema 4.26.0 的 Python 3.13 环境复跑对应实验。Lab95 如果用当前驱动另跑，会写入新的 -95.json，原始记录保留 -95-v1.json。安装版步骤见上表。

```powershell
python -B -X utf8 research/first-edition-review/part15-control-replay-20261230-check.py
python -B -X utf8 research/first-edition-review/part15-control-replay-20261230.py 93
python -B -X utf8 research/first-edition-review/part15-control-replay-20261230.py 94
python -B -X utf8 research/first-edition-review/part15-control-replay-20261230.py 95
```

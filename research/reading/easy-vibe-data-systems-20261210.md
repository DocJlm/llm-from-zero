# 数据与系统设计附录的八篇译本对读

2026-12-10。沿用 datawhalechina/easy-vibe [固定清单](../manifests/datawhalechina--easy-vibe.json)及原许可记录，快照 `130e9b75b28b524e8cc74e615fd9733a4e2b330d` 留在本地。与 `c104e00ae` 的[文本清单](../reading-audit-20261108/text-queue.json)按仓库、提交、路径、blob 比较，移出 64 条，全部为已有简中篇目的翻译重复。四份英文逐行读完，其余 60 份只按各自的选段登记。独立通读计数未增加，待核由 777 降至 713。

| 观察与阅读范围 | 简中通读位置 | 英文逐行读的非空行数 / 末行号 | 另选读份数 | 译本原行号 |
|---|---|---:|---:|---|
| [数据治理](easy-vibe-data-governance-20261210.jsonl) | [第 9 批第 2 行](easy-vibe-root-09.jsonl#L2) | 无 | 7 | [逐版核验](easy-vibe-data-governance-20261210.json) |
| [事件采集](easy-vibe-data-tracking-20261210.jsonl) | [第 21 批第 3 行](easy-vibe-root-21.jsonl#L3) | 124 / 221 | 8 | [逐版核验](easy-vibe-data-tracking-20261210.json) |
| [数据可视化](easy-vibe-data-visualization-20261210.jsonl) | [第 18 批第 5 行](easy-vibe-root-18.jsonl#L5) | 175 / 247 | 8 | [逐版核验](easy-vibe-data-visualization-20261210.json) |
| [数据库基础](easy-vibe-database-fundamentals-20261210.jsonl) | [第 44 批第 1 行](easy-vibe-root-44.jsonl#L1) | 501 / 713 | 8 | [逐版核验](easy-vibe-database-fundamentals-20261210.json) |
| [分布式系统](easy-vibe-distributed-systems-20261210.jsonl) | [第 13 批第 3 行](easy-vibe-root-13.jsonl#L3) | 178 / 253 | 8 | [逐版核验](easy-vibe-distributed-systems-20261210.json) |
| [高可用](easy-vibe-high-availability-20261210.jsonl) | [第 13 批第 4 行](easy-vibe-root-13.jsonl#L4) | 无 | 7 | [逐版核验](easy-vibe-high-availability-20261210.json) |
| [单体到微服务](easy-vibe-monolith-to-microservices-20261210.jsonl) | [第 13 批第 5 行](easy-vibe-root-13.jsonl#L5) | 无 | 7 | [逐版核验](easy-vibe-monolith-to-microservices-20261210.json) |
| [系统设计方法](easy-vibe-system-design-methodology-20261210.jsonl) | [第 13 批第 6 行](easy-vibe-root-13.jsonl#L6) | 无 | 7 | [逐版核验](easy-vibe-system-design-methodology-20261210.json) |

[读取器](easy_vibe_backend_map.py)对照字节数、SHA-256、Git blob，识别带属性的独行自闭合组件。事件采集页的四次组件调用保留各自的 tab 值。[对位脚本](easy_vibe_server_review.py)将围栏外的行按标题层次、表格分隔符、列表等逐一对齐，另核组件、链接、围栏标签与次序。`reviewed_nonempty` 是实际对读行号，展示时合并空白。德、西、法、日文微服务示意图把域名与服务名分行，图内各有 13 行，其余三份各 11 行，均逐行核过。结构对得上仍可能漏译。例如法文熔断图中还留着中文“正常”。未执行上游代码、审组件实现或通读外链。

## 换一个输入会怎样

**点击和人数。** 一个人点两次、第一次记录又重发一次，会收到三条消息。若重发保留事件编号，去掉重复后有两次点击，按账号数仍是一人。要比较两张月活表，还得说明哪些动作计入、按什么标识去重、在哪个时区切月。可视化篇中的 98 和 95 相差 3，柱子从 90 起画会让可见长度变成 8 和 5。读者看到的长度比已经变成 1.6。

**同日下午三点。** [程序](easy-vibe-clock-check-20261210.py)从 tzdata 2025.2（IANA 2025b）直接读出七个时区文件，保留各自散列。[九版复算](easy-vibe-clock-check-20261210.json)用 2025 年 1 月、3 月、7 月的 15 日，取纽约当地 15 时对应的时刻减去另一地同日 15 时对应的时刻。北京按上海规则，德国举柏林。北京或台北依次相差 13、12、12 小时，东京或首尔为 14、13、13，巴黎或柏林为 6、5、6。不能把某一天的差值当作全年固定值。参见 [Python 时区数据来源](https://docs.python.org/3/library/zoneinfo.html)。书中另用[带明确偏移的索引记录](../../docs/zh-cn/course/15-applications/retrieval-grounded-answers.md#join-evidence)区分时间换算与选择证据。

**漏掉的那一行。** [自编 SQLite 检查](easy-vibe-cursor-20261210.py)在内存放四行，先按秒、再按唯一编号降序。每页两条，第一页末行是第 3 秒的 31 号。若下一页只要严格早于第 3 秒的记录，同秒的 27 号就消失了。把上一页末行的两个值都留下，用 `(second, seq) < (?, ?)` 续查，就能先取到 27。枚举 24 种插入次序和 4 个页长，[结果](easy-vibe-cursor-20261210.json)中只按时间续查漏掉 48 组，联合续查 96 组均与整表顺序相同。这个比例只反映固定四行和所选页长。另核对含有与前缀匹配，以及略过两行和取编号大于二的差别。只测静态、非空键，未测并发、速度或其他数据库。参见 SQLite 的[排序规则](https://www.sqlite.org/lang_select.html#orderby)与[行值续查](https://www.sqlite.org/rowvalue.html#scrolling_window_queries)。

**月度停机和五年存储。** [算术脚本](easy-vibe-capacity-20261210.py)对照两篇各七份的取数行，单位经人工核对，用整毫秒检查预算。[计算结果](easy-vibe-capacity-20261210.json)采用题内口径。

- 30 天共 43,200 分钟。停机 43 分钟对应可用性约 99.900463%。从两个九到五个九，对应 7.2 小时、43.2 分钟、4.32 分钟、25.92 秒。表中 7.3 小时可由全年 365 天平均分到 12 个月得到，和题设的 30 天不同。严格核限额时，26 秒也已超过 25.92 秒。
- 每天一亿次读，读写比 100 比 1，得到每天一百万次写。五年按每年 365 天、每条 100 字节、全部保留算，共 182,500,000,000 字节，即十进制 182.5 GB。若缓存正好存五分之一的原始字节，则为 36.5 GB。原表给出约 18 GB 和 3.6 GB。这里没加索引、副本和存储开销，也不能从五分之一的容量推出八成命中率。
- 日均约每秒读 1,157.41 次，直接按三倍估约 3,472 次，先舍入为 1,200 再乘三得 3,600。三倍来自题设，未测峰值、故障、排队或实际服务成本。

## 恢复核验

在根目录用保留固定快照的环境执行。三个算例会重写同名 JSON，重现原时区规则与数据库版本需 tzdata 2025.2 和 SQLite 3.50.4。逐版阅读说明单独保留在上表的 JSONL。

```powershell
python -B -X utf8 research/reading/easy_vibe_server_review.py
python -B -X utf8 research/reading/easy-vibe-clock-check-20261210.py
python -B -X utf8 research/reading/easy-vibe-cursor-20261210.py
python -B -X utf8 research/reading/easy-vibe-capacity-20261210.py
```

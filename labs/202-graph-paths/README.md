# Lab202　同名课的教室

这八条校园记录和评分规则由本书为检索练习构造。真实任务是从摄影社出发，找到它开设的课程，再沿这门课的上课地点找教室。只检验固定记录的连接、排序和取证。无需联网、GPU、数据库服务或模型。程序使用 Python 3.10 或更新版本的标准库，独立对照测试用标准库 sqlite3。

解压后进入含 labs 的目录，逐行执行。

```sh
python -B -X utf8 labs/202-graph-paths/graph_paths.py
python -B -X utf8 labs/202-graph-paths/graph_paths.py --join id --hops 3
python -B -X utf8 labs/202-graph-paths/graph_paths.py --join id --hops 3 --require
python -B -X utf8 labs/202-graph-paths/graph_paths.py --require --missing
python -B -X utf8 labs/202-graph-paths/graph_paths.py --check
python -B -X utf8 -m unittest discover -s labs/202-graph-paths
```

- cards.json 的 rows 各列依次为记录号、起点编号、关系、终点编号。names 是编号到显示名的映射。places 是可以作为候选的地点。P7、V4 都叫入门课。
- 默认按名称连接，走到地点就停，最多走两步。第一条记录从 PHOTO 出发。按名字会把 01 接到 04。用 `--join id` 要求中间编号相等。用 `--hops 3` 允许从 05 再走到 06。
- 每个地点按现存表里指向它的记录条数计分。末步写着“上课地点”时再加一分。用 `--require` 将这个条件改为候选入选要求，分数公式不变。用 `--missing` 在查找前撤掉 03，不改文件。
- 送出最高分的全部路径，记录号仅决定同分时的展示次序。复核时只看送出的路径。逐个核对编号连续、两步的关系依次为“开设”和“上课地点”。本固定数据最多只有一个受支持地点。没有时答资料不足。
- observed.json 来自 graph_paths.py 的 cases()，收录全部 16 种开关组合。candidates 记录每条路径的行号、地点、分数、编号连续性与能否支持问题。delivered 是送审地点，answer 是复核输出。测试另用 SQL 的 JOIN、UNION ALL 和计数核对固定表。修改实验时请另存输入和结果。

这个例子的下一步是固定 01 至 06，把 07、08 一起拿掉。东厅失去两条入边，原有候选路径还在。解释为什么排序和回答会改变。该改动不属于原始十六组。

本文、数据和示例代码由《零基础入门大模型》编写，按随附的 [CC BY-NC-SA 4.0 说明](../../LICENSE.md)共享。[来源与修改说明](../../THIRD_PARTY_NOTICES.md)与许可在压缩包根目录。按 [SQLite 的 SELECT 文档](https://www.sqlite.org/lang_select.html)查连接条件。[Datawhale 的图检索示例](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/code/C9/rag_modules/graph_rag_retrieval.py#L263-L351)供比较路径筛选和加分。这里采用独立的简化算式和原创校园数据，包内未放上游代码与图片。

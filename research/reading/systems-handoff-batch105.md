# 第 105 批：存储与情景记忆

已全文读取该社区框架副本的存储入口、SQLite/Qdrant/Neo4j 三个后端及 episodic 类型。新增 4 条源码全文、1 条非教程入口；episodic 24779 个脱敏展示字符分两段读完。记录在 `systems-batch105-storage-and-episodic-state.jsonl`。

5 份原始 AST 通过。`systems-storage-static-examples.json` 保存独立属性检查、zip 长度示例和 AST 参数交叉验证；未导入上游、启动数据库或执行 SQL/Cypher。

本书可用的核查点：

- pipeline 的 `from_id/to_id/rel_type` 与内置图存储实际参数不一致，调用处吞异常；节点存在不能证明关系已创建。
- 向量写入 zip 会截到最短输入，部分合法点入库也返回成功；必须核对向量、原文、ID 的数量和对应。
- 情景记忆的 SQLite 可持久检索，但内存缓存未重建，重启后的 count/has_memory/forget 与原始数据库不同；要分别测这些行为。
- `episode.metadata` 未定义、缓存时间差用不存在的 `timedelta.hours`；这些是静态及语言语义问题，不是假称数据库复现结果。
- 查询重要性阈值在 Manager 与 EpisodicMemory 间命名不同；简单配置值未必传到真正筛选处。

累计 2056 条记录 / 592 篇独立全文，2945 SHA 全过。余 1043 条（P2 587、P3 456）。下一批继续 semantic/perceptual 两个大模块。该副本不替代第八章外部框架版本证据。

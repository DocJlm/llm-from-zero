# 第93批交接：图检索能力与证据粒度

完整读完 C9 五个下层大模块：graph_data_preparation、graph_indexing、milvus_index_construction、hybrid_retrieval、graph_rag_retrieval。已记录 systems-batch93-graph-retrieval-evidence.jsonl；5份原文件AST解析通过，仅语法，未执行上游/数据库/模型。

对本书有用：实际 hybrid 是三路 RRF，每源同node_id只计最佳rank，最终只保留一个chunk，可选父文档回填。这应与Round-robin区分，且要说明不同证据chunk如何丢失/补回。旧向量集合与重新读取的Neo4j/BM25/父文档无快照指纹对照。按二级标题切块不保证500字符上限。

图检索的重要边界：直接关系/最短路径方法仍return []；所谓验证推理链只是截取前三条固定模板；constraints提示虽生成却未传进GraphQuery；子图page_content仅节点/关系计数。不能把注释中的完整知识推理当已完成算法。无向路径统一画单向箭头、关系路径列表当边列表的子图处理等是静态疑点，没有Neo4j运行证据。键值索引按name合并实体不重映射关系端点，主题检索可能跳过原关系。

累计1953条阅读记录/592独立完整正文；2926下载SHA均通过；余1146（P2=690/P3=456），图像/PDF及剩余配套材料仍未清空。继续C9生成数据流水线，然后其他模型/系统辅助代码。不改正文，不发布。

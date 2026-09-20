# 系统与应用资料：第 219 批交接

2026-09-20。all-in-rag固定583a61b09869bc3afc4552289171f6ec188f2c76。本批15图：13可见静态全幅读，2SVG partial。后者已逐一读完17/7个foreignObject标签文字，Sharp144dpi光栅图也实际看过；fallback图中的轴/Similarity文字裁切、部分嵌图不见，不能等同原SVG浏览器原生验收，保留缺口。10RGBA白底展平，另4原像素crop。正文图片前后8行实际读，补Neo4j191–288与Omni1–100/目录101–117，不增加旧正文数。没有运行上游/Cypher/服务。

对本书有用的具体核对：
- RAG框图需单画原问题传给生成器；当前正文说明有、图连线不清。密集分类图已有Retriever FT、Generator FT，与另一段RAG完全不改权重应加推理期组合限定；Hybrid四格也不能被解释成必须先提示再RAG最后微调。图是设计分类而非收益保证，Hard/Soft Prompt在此指是否仅依检索证据，并不是连续可训练提示的定义。
- Neo4j实际图MATCH p=()-[]->()查询双向两类边，选木须肉→猪里脊150g；正文举只包含、鱼香肉丝250g。全库6节点、结果图5节点是孤立青椒不匹配边，并非数据丢失。3节点结果LIMIT25不能推广为总显示全部节点；单条RETURN1与全库3分开。截图猪肉产地香港与正文杭州不同；只观察数据一致性，不做领域事实审查。
- Desktop2.0.4、DB2025.08.0、Cypher5、速查表4.4是不同版本范围。浏览器入口HTTP7474与连接neo4j7687分开。旧界面成功/耗时都是作者记录，不当实测。
- Jina Omni图全部标签与冻/热标记已看：fc_vision_2×4、fc_audio×4和四特殊token训练；图像/音频塔及Transformer/LoRA冻结。README参数占比及文本几何不变为作者陈述，未核权重或实测；PDF未被画成独立编码塔。该图在本专题README只目录列出，未冒称内嵌。

文件systems-batch219-rag-graph-and-neo4j-images.jsonl、systems-media-context-batch219.jsonl、systems-image-evidence/rag-batch219-preflight.json及rag219-*导出/crop。累计3528批记录/3567有记录路径，3589下载SHA全过，无缺字段/unmapped，602独立完整正文不变。6060母集full2573/non884/duplicate98/partial12/unrecorded2493。媒体2579中2121无逐项记录，正文引用待看下限1323；上下文380已分类/2199待。全部旧缺口保留，资料/发布验收未完成。

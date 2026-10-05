# Faiss索引资料补读

2026-10-06，root。为1507解释精确扫描与ANN而补，不安装Faiss或运行性能测试。

- Faiss-indexes：固定12626B，SHA 0d8a0ef1eaf7cd8c94f600bd537dee1545b63f0dd4697768a7e3da81954f9cbe。实际读Markdown1–104行，93db0c；覆盖方法表、Flat、编码种类、IVF/cell-probe、HNSW全部小节。IndexLSH及后续正文未读，不记全文。此前e0a84c范围定位因PowerShell吞掉反引号而失败，不计阅读。
- Guidelines-to-choose-an-index：固定7009B，SHA ea092c6db681526e1ecc2c0b46faed4c560dc01f25acf0738e91f4a51986fe7a。a778f3全文Markdown文字已读；**末尾外链决策树图片未看**，链接的Notebook、Panorama论文/源码及其他索引实现未读。因此状态为full_text_read_images_pending，不称完整图文通读。

来源：https://github.com/facebookresearch/faiss/wiki/Faiss-indexes 及 https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index 。同时保存官方wiki raw Markdown快照；是日期快照，不是已锁Faiss发行版。

采用要点：IndexFlatL2/IP用于简单精确参照；IVF先分桶，只查选中的桶可能漏掉真正近邻；HNSW沿图探索，M、efConstruction、efSearch分别影响结构/建图/查询工作；PQ改变表示精度，扫描压缩码不保证与原始浮点向量的近邻相同。正文将用原创小候选集演示遗漏，并把算法近邻召回与人工相关性分开。

教学观察：先问查询次数、是否要精确结果、存储预算，再谈数据规模，能避免把建索引成本藏掉。应用不必因为向量多了一个字段就立刻引入复杂服务。

采用限制：

- 不照搬文档中“best”“faster”等条件不足的推荐，也不把M增大写成每个数据集准确率严格单调提高。
- 索引表中的Exhaustive指扫描范围，不能自动等同“原向量上的精确”；量化是另一种近似来源。
- IVF说明第56行将database分桶写作靠近query，结合上下文应按被入库向量做分配；不沿用这个措辞混淆建库与查询。
- 不把“All Faiss indexes stored in RAM”或“only Flat exact”当覆盖所有磁盘变体/退化参数设置的定理。本章只解释所选简单baseline和部分候选搜索，不全面审计Faiss。
- 表内内存项与经验系数不直接做读者机器预算；正文的4Nd只是未压缩float32向量矩阵的算术，不含图、ID、文本、模型或工作区。
- RaBitQ、SVSVamana、OPQ、Panorama等在已读文字中出现，不因此成为本章必讲或已核机制；外链图像未读的缺口只限制该页图文状态，不影响已读取小节的采用。

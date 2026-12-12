# Lab199 · 九份题名里的检索方向

把九份文档的词频表压成两维，为什么能找到没有查询词的 c3？再多留一维，为什么有两份相关文档掉到阈值以下？

在能看到 `labs` 的目录运行。第一步只要 Python 3.10 或更高版本的标准库。程序读入保存的分解结果，核对两个基底的正交性，用原表投影计算每个方向上的文档坐标，再重新计算九档维数下的分数。输出最后一列的 yes 表示分数达到阈值。

~~~text
python -X utf8 labs/199-latent-index/replay.py
python -X utf8 labs/199-latent-index/replay.py --rank 3
python -X utf8 labs/199-latent-index/replay.py --rank 2 --threshold 0.95
~~~

第二步需要 NumPy。用自己的环境重新分解表 2 对应的计数，输出到新文件。第一次实算使用 NumPy 1.26.4，CPU 双精度。若文件名已被占用，请换新名字。

~~~text
python -X utf8 labs/199-latent-index/latent_index.py --out new-factors.json
python -X utf8 labs/199-latent-index/replay.py --input new-factors.json
~~~

核对二维结果时，取重建表各数乘以 100 后舍入到整数，按行优先、小端有符号 16 位编码，再算 SHA-256。参照值来自对论文第 406 页右栏的独立读表。不同程序可能给某个方向同时换号。先对齐方向或比较乘积与余弦。程序对接近零的投影拒绝给出余弦。对算出的余弦，若它与 0 或 ±1 的距离小于 1e−12，将它吸收到相应的整数值，避免浮点误差改变边界判定。

## 在更大的词表上怎样复做

先固定语料、词表、分词、权重与查询，分开选维数用的验证题和最终评测题。这个算例仅用作者演示的一道查询。用真实题时同时保存每题相关文档集合、阈值和同分处理规则，报告召回和误收。没有可用词的查询另计。

- 设词表大小为 $m$，文档数为 $n$，保留 $k$ 个方向。双精度稠密输入占 $8mn$ 字节。只存两个薄因子及奇异值向量需要 $8k(m+n+1)$ 字节。例中原表 864 字节，二维因子 352 字节。完整九维反而要 1,584 字节。这里只算指定数组，不含分解工作区、索引和中间副本。
- 先在 CPU 上建立对照。真实的大词频表通常很稀疏，可记录非零项和索引数组大小，另试只求前几项的算法。换到单 GPU 时用同一小表核对重建误差和九个分数，再计一次预热后的设备同步时间与峰值内存。
- 多 GPU 查询时用同一套已拟合的基底，按文档编号互斥分片。两片分 5、4 篇，四片分 3、2、2、2 篇。广播相同投影，收集全部达到阈值的编号和分数，逐项与单机对照。若求前几名，所有分片使用同一分数及编号排序规则。独立对各片做分解会让坐标系改变。
- 恢复时核对文档清单、词表顺序、因子摘要与查询编号。缺失分片重算，同一编号重复交付只接收内容相同的一项。单卡与多卡步骤是扩展设计。

## 来源和边界

计数由 Deerwester、Dumais、Furnas、Landauer 和 Harshman 1990 年论文表 2 逐列转录，程序以词项序号及重复次数编码。题名、原图和原 PDF 可从论文查阅。代码和计算记录由本书另行编写。[作者的文献页](https://www.microsoft.com/en-us/research/publication/indexing-by-latent-semantic-analysis/) · [论文第 396 页](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=6) · [附录第 406 页](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=16)

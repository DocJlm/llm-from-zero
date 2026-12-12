# 两张榜单各命中了谁

下载包里有五种设置的逐题排名记录和复核程序。打开能看到 `labs` 和 `research` 的目录。下面按需要选择做法。

## 只用标准库读回已保存的榜单

使用 Python 3.10 或更高版本。第一条查看 MED 第 1 题。第二条查看同一题的前五名。第三条切到 CISI 第 11 题。

~~~text
python -X utf8 labs/199-latent-index/compare_rankings.py
python -X utf8 labs/199-latent-index/compare_rankings.py --depth 5
python -X utf8 labs/199-latent-index/compare_rankings.py --collection CISI --query 11 --dimensions 100
~~~

- `term` 和 `projected` 按排名列出文档编号。`term_hits` 与 `projected_hits` 只留下有相关标注的编号。
- 比较两份命中名单。`kept` 是两边都有的，`gained` 是投影后新出现的，`lost` 是投影后未进入所选范围的。换了排名仍在两份名单里，也算保留。
- `positives` 是这一题在整个资料集合中的已标相关数。`summary` 按同一档维数和同一截取深度汇总全部参与的查询。每题命中数增加、相同、减少分别写作 `improved`、`tied` 和 `declined`。`tied_but_changed` 是相同组里命中编号有变化的题数。
- MED 可选 1–30，CISI 可选 1–35。维数可选 10、20、50、100，深度可选 1–10。程序每次会核对两套记录的题号、分母、相关名次、无重复编号、跨榜单标注一致性和前十汇总。

## 用原始集合重算

使用带 NumPy 的 Python 环境。保存的数值来自 Python 3.13.7、NumPy 1.26.4。以下第一条带 `--fetch` 的命令会从格拉斯哥大学下载两个数据包，按固定摘要核对，留在解压目录的 `.references/lsa-20261212` 中。原件齐全后去掉 `--fetch` 可以离线跑。给输出文件取一个新名字。

~~~text
python -X utf8 research/reading/lsi-collections-20261212.py --fetch --out my-scores.json
python -X utf8 labs/199-latent-index/compare_rankings.py --report my-scores.json --cache .references/lsa-20261212 --collection MED --query 12
~~~

第二条只用标准库。它同时核对两个归档的摘要和相关性文件，把每个查询的已标相关总数及每个榜单前十的全部位置对回原始编号。去掉 `--report my-scores.json`，就能用同样的标注检查书内记录。MED 的相关文档编号在标注文件第三列，CISI 在第二列。未列入正例的文档统一按没有命中计算。

想核查数值差异，可以分别用 `--report` 指向自己的记录和书中的 `research/reading/lsi-collections-20261212.json`。同一台机器上可先核前十编号。不同数值环境下，极接近的得分可能交换次序。排名规则见复算程序的 `metrics` 函数。

## 数据、方法和来源

本书用英文连续字母作词，统一小写，只保留出现在至少两篇、至多一半文档中的词。MED 取文档的 W 字段，CISI 取 T 与 W 字段。两个集合都取查询 W 字段，空格分开字段。词表仅由文档生成。各方法共享词表及原始词频，按余弦从高到低排，分数取到小数点后十二位时相同就按文档编号升序。CISI 取前 35 题，与论文第 403 页所用题号范围一致。读者练习使用前十命中，原文在九个召回水平统计查准率。原文停用词处理与这里的词表规则有差异。

资料和标注原件由格拉斯哥大学提供下载。包内附本书自己的程序和计算记录，保留原件网址与摘要。使用原始数据时请查看相应来源说明。[MED 集合](https://ir.dcs.gla.ac.uk/resources/test_collections/medl/) · [CISI 集合](https://ir.dcs.gla.ac.uk/resources/test_collections/cisi/) · [Deerwester 等的论文](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=10)

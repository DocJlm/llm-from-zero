# 同样切 200 个字符，为什么一张表比另一张多命中 10 题

2026-12-28，按 [Datawhale 固定提交的第七章](https://github.com/datawhalechina/llm-universe/tree/77beb748047e8a0d8ff708716606a8e0b132dc45/notebook/C7%20高级%20RAG%20技巧)核查。新增[两个 CSV 的逐行阅读](rag-chunk-order-20261228.jsonl)。复读[方法附录](https://github.com/datawhalechina/llm-universe/blob/77beb748047e8a0d8ff708716606a8e0b132dc45/notebook/C7%20高级%20RAG%20技巧/2.%20数据处理/附分块方法评估.ipynb)与[长度附录](https://github.com/datawhalechina/llm-universe/blob/77beb748047e8a0d8ff708716606a8e0b132dc45/notebook/C7%20高级%20RAG%20技巧/2.%20数据处理/附分块长度评估.ipynb)全部源码单元，重复单元比对原字符串，核对第 5、6 格的筛选输出。另查[主讲义](https://github.com/datawhalechina/llm-universe/blob/77beb748047e8a0d8ff708716606a8e0b132dc45/notebook/C7%20高级%20RAG%20技巧/2.%20数据处理/2.分块优化.ipynb)第 31 格、依赖文件、问题加载与页号记录段落和数据表的结构。既有 Notebook 全文记录见 [第 10 批](systems-batch10-universe01.jsonl)，不增加教程篇数。上游清单未列明仓库许可，本书仅记录出处、计算和教学观察。

## 先确认两个分母

两份附录都读同一路径的 PDF、同一区间、同一清洗函数、同一份问题文件，使用同名嵌入模型。筛选与得分函数源码相同。保存的进度条显示遍历 119 条，长度大于 10 的问句才进入分母。对固定问题文件复算，9 条为空，余下 110 条各有不同问句、不同目标页。保存的比例等于 110/119。这只说明通过长度判断，未逐条评定问答质量。

每题取前 k 张卡，目标页出现在返回页号中就加一，重复出现也只加一。把[方法表](https://github.com/datawhalechina/llm-universe/blob/77beb748047e8a0d8ff708716606a8e0b132dc45/notebook/C7%20高级%20RAG%20技巧/2.%20数据处理/chunk_mode_recall.csv)和[长度表](https://github.com/datawhalechina/llm-universe/blob/77beb748047e8a0d8ff708716606a8e0b132dc45/notebook/C7%20高级%20RAG%20技巧/2.%20数据处理/chunksize_recall.csv)的数据逐格乘以 110 再取最近整数。全部 28 个整数除回 110，转为浮点后与各自文件相等，保留两位小数也与讲义一致。因此不能用显示取整解释两表的差别。

| 只列相同的递归切分设置 | 前 1 | 前 3 | 前 5 | 前 10 |
| --- | ---: | ---: | ---: | ---: |
| 方法表 | 69 | 76 | 84 | 91 |
| 长度表的 200 行 | 71 | 86 | 89 | 93 |

比较同一个 k，两次都命中的题数至少是两列总命中数之和减去 110，最多是两数中较小的一个。取前 3 时是 52 到 76 题，逐题判定不同的有 10 到 58 题。各个 k 独立计算，没有假设不同 k 的返回列表相互嵌套。未取得逐题清单，无法从这些边界还原哪道题发生了变化。

[核对程序](rag-chunk-order-20261228.py)读取同一固定仓库的一个或多个快照根目录，对照 Git 文件对象、字节数和已有 SHA-256。两份快照上都存在时还需逐字节相同。读取代码只用语法树，不运行 Notebook。[结果](../manifests/rag-chunk-order-20261228.json)保留八项文件身份和各列计算。两份附录第 1–3 格与读取、筛选、打分六对单元相同。方法附录第 9 格给循环变量重新赋字符串，并没有改回每页正文。这个问题涉及第三种切法，不能用来解释上表的递归行。

## 用四张自造卡检查同一进程中的第二次建库

两处递归切分都用中文句号、逗号、空串，长度 200、重叠 50。方法附录先测定长再测递归，长度附录先测递归 200。建库调用都只有片段和嵌入器两个显式参数。原[第 10 批笔记](systems-batch10-universe01.jsonl)把集合可能累加列作疑点。下面把这一个疑点单独拿出来验证。

依据第七章的[依赖表](https://github.com/datawhalechina/llm-universe/blob/77beb748047e8a0d8ff708716606a8e0b132dc45/notebook/C7%20高级%20RAG%20技巧/requirements.txt)选定四项核心版本，另查相应发行包。原环境实际安装记录和具体运行进程没有随两张表保存。本轮只安装小实验需要的依赖。以下均是选读位置，哈希为下载的 PyPI 通用 wheel 的 SHA-256。

- [LangChain 0.1.11](https://pypi.org/project/langchain/0.1.11/) 为 MIT，`langchain/vectorstores/__init__.py` 第 31–58 行定位转发，`b5e678ac50d85370b9bc28f2c97ad5f029aac1c0cca79cac9354adf72741bc6e`。
- [LangChain Community 0.0.29](https://pypi.org/project/langchain-community/0.0.29/) 元数据为 MIT，`vectorstores/chroma.py` 第 67–131、682–789 行定位默认集合名、取回或创建集合的调用和未传入记录编号时的生成逻辑，`1652dddf257089b7b5066974b636262b4a5b680339f4539be133b14ae351e67d`。
- [Chroma 0.4.14](https://pypi.org/project/chromadb/0.4.14/) 为 Apache-2.0，`c1b59bdfb4b35a40bad0b8927c5ed757adf191ff9db2b9a384dc46a76e1ff10f`。`chromadb/__init__.py` 第 145–158 行每次构造系统。`config.py` 第 82、86、99 行定位默认后端。`db/impl/sqlite.py` 第 69–83 行使用共享内存 URI，`sqlite_pool.py` 第 15–23 行传入 URI 开关。`api/segment.py` 第 114–130 行取得同名既有集合。参见 [SQLite 的内存数据库说明](https://www.sqlite.org/inmemorydb.html)。新建 Python 客户端变量与另起独立数据库是两件事。

[实测程序](../first-edition-review/chunk-order-20261228.py)在一次性 Python 3.11.9 x64 环境用 SQLite 3.45.1 和 chroma-hnswlib 0.7.3。Python 嵌入包来自[官方发行页](https://www.python.org/downloads/release/python-3119/)，SHA-256 为 `009d6bf7e3b2ddca3d784fa09f90fe54336d5b60f0e0f305c37f400bf83cfd3b`。运行时禁用遥测，移除凭据相关环境变量，禁止 Python 网络连接，使用自造向量，无远程模型或真实 PDF。每项另起进程，两轮输出逐项相同。[完整结果与已装版本](../first-edition-review/chunk-order-20261228.json)保留 78 项发行包版本。复算时在另建的隔离环境按该文件的 `versions.distribution_versions` 安装，用 `python -I -B -X utf8 research/first-edition-review/chunk-order-20261228.py --compare` 输出结果。只依据实际输出比较，不要求其他系统的依赖清单完全相同。

| 同一个进程里的写入顺序 | 每轮查到的记录总数 | 最后一轮第一名的页号 |
| --- | --- | ---: |
| 只写乙 | 2 | 6 |
| 甲、乙，用默认集合 | 2、4 | 8 |
| 甲、乙，各指定不同名字 | 2、2 | 6 |
| 乙、甲，用默认集合 | 2、4 | 8 |
| 甲、乙、甲，用默认集合 | 2、4、6 | 8 |

甲有第 8 页的领取地点和第 7 页的押金，乙只有第 3、6 页。查询向量为零，四张卡的平方距离分别为 1、16、9、4。默认集合下第二轮旧卡能排第一。第三次写甲时同一正文会占前两名，六个记录编号却各不相同。每轮用同一个变量接收新库，未额外保存客户端列表。

只能确认这个小例在指定版本、设置和执行顺序下的行为。原两次运行是否同进程、是否清空集合、是否使用依赖表指定的安装、嵌入和索引是否一致，均没有逐次运行证据。真正复核应先做每种设置独立建库的对照，核写入数与回读身份，保留每道题的有序结果和证据片段，然后交换实验顺序复查。

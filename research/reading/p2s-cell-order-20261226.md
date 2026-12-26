# 同一个编号下面，为什么多出一行结果

2026-12-26。原课表上的六份作业入口仍缺题面。沿 Datawhale 官方仓库的公开分支查作业文件时，找到[第 7 至 11 章的另一个版本](https://github.com/datawhalechina/learn-python-the-smart-way-v2/commit/2f438c1aa5ad04309528230465b9e16b3516c0df)。这批单独读了三份 Notebook。[逐篇记录](p2s-cell-order-20261226.jsonl)与[文件、差异和执行数据](../manifests/p2s-cell-order-20261226.json)分别保存。格号从 1 开始，包含文字格。

## 分支与教材版本

固定主线版本 `9c683d720` 是此提交唯一的父提交。按文件路径和 Git 对象核对，原有 126 个文件保留了 124 个相同对象，另外两个位置变更，增加五个位置，合计 131 个。七份差异文件合计 316793 字节。比较 GitHub 的目录树接口时，直接用提交号取树得到的响应首层标识沿用提交号。另用提交记录的树标识 `a0dc09e35` 请求，核对两份目录树逐项相同，未截断。

- [第 7 章](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/2f438c1aa5ad04309528230465b9e16b3516c0df/slides/chapter_7-Lists_and_Tuples.ipynb)同路径更新。原来 119 格，这次 136 格。
- [第 8、9 章](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/2f438c1aa5ad04309528230465b9e16b3516c0df/slides/chapter_8_9-Sets_and_Dictionaries.ipynb)和[第 10、11 章](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/2f438c1aa5ad04309528230465b9e16b3516c0df/slides/chapter_10_11-Object_Oriented_Programming.ipynb)新增两份合讲版本，旧的四个单章文件仍在。原单章分别为 33、38、41、50 格，合讲版本为 85、78 格。之前的阅读记录见[第 7 至 10 章](foundations-001.jsonl)与[第 11 章](foundations-002.jsonl)。
- 用单元类型与完整源码作顺序对齐，差异算法对三份分别配到 7、0、0 个逐字相同的位置。代码注释、空白、换行或单元拆分都会影响结果。不能由此说几乎所有知识都是新内容。每篇按新版本逐格读过，不改主分支分母。
- 读过环境声明和变更后的忽略表。分支要求 Python 至少 3.13，项目列出 Jupyter、JupyterLab RISE 和 Notebook。锁文件只解析结构、Python 条件和 103 个包条目数，没有把依赖下载记录视为教程通读。末格推广图沿用同一 Git 对象，只核引用，没有解码或访问二维码。仓库[许可](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/2f438c1aa5ad04309528230465b9e16b3516c0df/LICENSE)为 CC BY-NC-SA 4.0。上游文件保留在忽略目录，不随书打包。

## 四处输出和两种解释

| 文件与格号 | 从空状态按页面顺序实际得到 | 保存内容与可核事实 |
| --- | --- | --- |
| 列表 77、78 | 先取出 5，再取出 6 | 第 78 格写出 7。先后执行 77、78、78 可以得到这个结果。 |
| 列表 80 | 取出末尾的 8，还有四个元素 | 同样取出 8，却只留三个元素。沿上行的重复操作继续运行第 80 格，两格的显示都能重现。 |
| 列表 128、130、132 | 先建字符列表，再拆成五个词，拼接时产生四个分隔符 | 保存输出有八个分隔符。三格保存的执行编号依次为 66、64、67。改按 130、128、132 执行，后写入的是字符列表，拼接结果与保存输出吻合。 |
| 类 56 | 比较表达式只打印一次假值 | 同一条已保存的输出里有两行假值。文件没有交代多出来那一行从何而来。 |

最容易漏看的是第二行。只查取出的 8，两次都会通过。要把操作以后还剩哪些元素一同查清。上面的操作顺序说明存在这样的重现方法，无法据此还原讲者的真实操作历史。[Notebook 格式](https://nbformat.readthedocs.io/en/stable/format_description.html#code-cells)把源代码、执行编号和输出分开保存。

## 两个与讲义有关的版本问题

集合的打印次序不作为判据。字典有不同的约定。[Python 3.13 内置类型文档](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict)说明键按插入次序出现，更新已有键保留位置，删去再加入则排在末尾。第 8、9 章第 50、72、73 格对次序的解说不能直接沿用。字典键和集合成员看的是[可哈希性](https://docs.python.org/3.13/glossary.html#term-hashable)。含有列表的元组仍无法作键，默认按身份比较的普通实例可以有可变的属性。

第 10、11 章第 48 格创建的容器会持有对象。第 53 格再次定义同名类后，早先保存的实例不会自动转成新类的实例。阅读多个版本时，先找出每个对象建立时执行的是哪一次定义，再讨论实例检查或相等运算。[类定义与命名空间](https://docs.python.org/3.13/tutorial/classes.html#class-definition-syntax)给出了相关规则。

## 阅读和执行的边界

- 共 299 格，171 个 Markdown 格、128 个代码格。逐格读了文字、注释、代码与 124 项保存输出。第 7 章第 107 格和第 8、9 章第 76 格为空代码。其余 126 格分别在每篇独立的命名空间中执行。文件记录的 Python 为 3.13.9，本次 CPython 为 3.13.7。
- 对 11 个故意触发的异常逐项核类型和消息，核过才继续下一格。另有 10 个非空代码格没有保存执行编号，单列而不与保存输出比较。其余分开比对普通标准输出、无打印、集合成员、交互输入和对象地址。第 41、43 格按文件显示的城市和整数顺序模拟输入。未复刻交互界面的表达式回显、菜单或执行计数器。
- [核对程序](p2s-cell-order-20261226.py)先核三个已检查文件的 SHA-256，再仅对这三个输入执行代码。不能用于任意外部 Notebook。运行 `python -I -S -B -X utf8 research/reading/p2s-cell-order-20261226.py`。复跑需在 `.references/p2s-supplement-20261226` 有七份差异文件的同名副本和四份来源响应。目录响应 feature.json、tree.json 和 gh-pages.json 对应分支提交、实际树和发布分支提交的递归树，parent.json 是新提交的 Git 记录。原主线材料沿用冻结快照。
- 此分支的课表和四个作业路径都与原主线同字节。另查发布分支 `701a8fa66` 的全部 143 个树位置，没有 Notebook 路径。原[外部作业入口](foundations-external-access.md)的限制不变。

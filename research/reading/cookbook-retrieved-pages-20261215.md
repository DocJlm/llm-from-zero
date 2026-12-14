# 同一讲的三页，哪一页真能回答问题

2026-12-15。读回 Datawhale [第四章的向量库实验](https://github.com/datawhalechina/llm-cookbook/blob/92440ede735a6c450228cb924a5ee488a6ae6415/content/必修四-LangChain%20Chat%20with%20Your%20Data/4.向量数据库与词向量%20Vectorstores%20and%20Embeddings.ipynb)与[第五章的检索实验](https://github.com/datawhalechina/llm-cookbook/blob/92440ede735a6c450228cb924a5ee488a6ae6415/content/必修四-LangChain%20Chat%20with%20Your%20Data/5.检索%20retrieval.ipynb)。两份 Notebook 的 Git 文件标识与固定提交相符。重点对照第四章单元 9–17、39–47、54–57、64–81 及第五章单元 6–12、30–56、69–72 中相关的加载、计数、查询、文字和保存输出。单元号、页字段和 Parquet 行号从 0 起，下面说 PDF 第几页则从 1 起。没有重跑上游单元、加载索引程序、调用模型或重建数据库。

## 一张表的三种证据

第四章第 47 格的讲解写了 30 个中文块。第 17 格切分长度、第 46 格库内计数和第五章第 12 格重开后的计数依次为 27、27、27。归档的中文表也是 27 行。第一份讲义加载两次，每次 3 块，第二份 16 块，第三份 5 块。英文对应三次计数和表长均为 209。这里可以确认文字与留存结果不一致，无法确定早期环境有没有出现过 30。

把输出中的完整正文、来源文件、页字段同时与归档行比较。第四章第 69、70 格的英文输出一致，各自可能是第 21 或 78 行。第 71、72 格的中文输出也一致，各自可能是第 0 或 3 行。四处都没有暴露足以确定行号的标识。即使知道有两个副本，也不该给第一个强行配上较小的行号。

第五章用普通相似度和最大边际相关性各取三条，却只打印前两条的前 100 个字符。按保存字符串比对，普通搜索的首两段及更换方法后的首段仍能匹配上述两行。第二段的英文前缀可对应第 37 或 94 行，中文只匹配第三回第 25 行。这支持“展示的第二段变了”，不能由此算出前三条的不同原件数，更不能判定回答质量。另一个自动构造条件的例子在第 72 格没有保存输出，不能用手工过滤的结果替代。

## 先筛五条，还是限定来源再取三条

- 英文问第三讲中的回归。第四章第 76 格前五条中有一条来自第二讲，筛去后剩页字段 0、14、6、2。第五章第 55 格限定第三讲得到 0、14、6。前三个页号一样，但每个位置都能对应三块不同文本。从第五名实际打印的正文才能进一步把那一项对应到归档第 168 行。
- 中文问第二回的 Figure。第四章第 80 格里只有第一和第五名满足来源限制，页字段为 9、0。第五章第 56 格限定来源再取三条，页字段为 9、0、3。各自只匹配归档第 16、6、9 行。原五条里没有最后一页。这里比较的是两份保存结果，不推断库内部的过滤顺序或两个运行环境完全相同。
- 把信息需求收窄到“怎样从图中移去一个子图”。[第二回 PDF](https://github.com/datawhalechina/llm-cookbook/blob/92440ede735a6c450228cb924a5ee488a6ae6415/content/必修四-LangChain%20Chat%20with%20Your%20Data/docs/matplotlib/第二回：艺术画笔见乾坤.pdf)第 10 页和第 16 行都明确给出 `Figure.delaxes`。第 1 页是层次概览，第 4 页主要讲线与误差线。这两页都不含这个方法。方法由 [Figure.axes 说明](https://matplotlib.org/stable/api/_as_gen/matplotlib.figure.Figure.axes.html)交叉核对。这个更具体的问题用来判断证据，没有向原系统重新提问。

## 三份中文原页与练习

逐页看了固定目录三份 PDF 的可见正文、代码、输出、图表和练习，共 3、13、5 页。先按文件、页字段定位所有归档块，保留第一次出现，按 NFKC 归一化并忽略空白，仅用于比较。第二回第 8、11、12 页各有两段，衔接处重叠 93、90、124 个归一后字符。其余页面的去重文本各成一段。逐页与 pypdf 提取结果对上，不能由文字相符推出图片也交给了模型。

| 原件 | 页和观察 | 练习与检查 |
| --- | --- | --- |
| [第一回](https://github.com/datawhalechina/fantastic-matplotlib/blob/e77c393d4ba48db26f681f69cae3b1eb8d1aac9d/source/第一回：Matplotlib初相识/index.md) | 第 1 页把四个点用两种入口画出。第 2 页结构图将整张图、绘图区和坐标轴分层。第 3 页模板画的是平方，图例却沿用了 linear。 | 两道题涉及接口选择与改写。显式保留 Axes 便于多子图定位，单图可让 pyplot 选中当前对象。用同一组平方值分别写两种调用，取回折线坐标逐点相同。没有用图例反推函数。 |
| [第二回](https://github.com/datawhalechina/fantastic-matplotlib/blob/e77c393d4ba48db26f681f69cae3b1eb8d1aac9d/source/第二回：艺术画笔见乾坤/index.md) | 第 1–4 页从对象表到折线与误差线。第 5–9 页从矩形、填充和扇形到散点、插值。第 10–13 页分图、绘图区、坐标轴、刻度四层。第 7 页手造柱的最后一个左端已经超过横轴上限。 | 三道题分别要求辨认元素和容器、按年和州汇总、比较两种面积图。给同一绘图区添加线和点，再增删第二个绘图区。24,062 行按两字段汇成 40 组，PA 八个年份从 19,814 到 27,894。另对题中二次函数算得精确积分 308/3，70 个等宽中点矩形得到 41069/400，多 7/1200。没有把示意图当成精确积分值。 |
| [第三回](https://github.com/datawhalechina/fantastic-matplotlib/blob/e77c393d4ba48db26f681f69cae3b1eb8d1aac9d/source/第三回：布局格式定方圆/index.md) | 第 1–3 页从共享坐标到极坐标、跨行与跨列。第 4 页的文字举横轴为例，实际代码调整纵轴。最后一道题跨第 4、5 页，题面与目标图分开。 | 另有极坐标练习，取三个示例值、相同圆心角和非零内半径，使外半径平方减内半径平方按值变化。两道章末题中，逐月核对 1981–1990 年的 120 行，按十个绘图区各放 12 点。用同一组 150 个二维点按网格和显式位置分别布局，两边各自的直方图计数均为 150。 |

第二回第 4 页将 yerr 对应的方向写成了水平，但图上的红线沿纵向。对照 [Axes.errorbar 的返回对象](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.errorbar.html)，给点 (3,5) 单设 yerr=2，实际取得线段 (3,3) 到 (3,7)。另用当前环境查到省去 x 的 plot 从 0 起，scatter 的对象为 PathCollection。这些是新写的小检查，没有逐行执行全部原例或对照像素复刻原图。

第二回 PDF 首页分类图处只见占位，末页练习缺三张图。沿源文件另取[对象关系](https://img-blog.csdnimg.cn/20201122230916134.jpeg)、[分组折线](https://img-blog.csdnimg.cn/20210523162430365.png)、[矩形](https://img-blog.csdnimg.cn/20201126105910781.png)和[填充](https://img-blog.csdnimg.cn/20201126105910780.png)四个原链接，逐张看过。外框、绘图区与轴分别用三种颜色标出，折线图强调 PA，面积例分别显示窄柱间隙和连续填色。另核 [Drugs.csv](https://github.com/datawhalechina/fantastic-matplotlib/blob/e77c393d4ba48db26f681f69cae3b1eb8d1aac9d/data/Drugs.csv) 和 [layout_ex1.csv](https://github.com/datawhalechina/fantastic-matplotlib/blob/e77c393d4ba48db26f681f69cae3b1eb8d1aac9d/data/layout_ex1.csv)。未将外链图计为 PDF 内已有的图。第三回第 2 页旧海报只看了构图，未核细字和历史统计。

## 复查与范围

[程序](cookbook-retrieved-pages-20261215.py)与[输入、图页和输出对应表](../manifests/cookbook-retrieved-pages-20261215.json)接续[前次数据库检查](llm-cookbook-cs229-20261214.md)。固定库的资料从项目或另存缓存读取，练习仓库的提交、根树与 Git 文件原件在本地应用数据目录的 llm-from-zero/.references/mpl-1510-20261215。分别保存为 latest.json、root.json 与对应 Git 对象号，四张外链图按原文件名保存。复查运行 `python -B -X utf8 research/reading/cookbook-retrieved-pages-20261215.py`，无需联网。首轮按文件名渲染，复核时从相同输入字节渲染，21 张 PNG 的 SHA-256 逐一相符。

前述 PDF 是原课的检索材料。此次单独登记图页与练习，未将两个原已读 Notebook 再计，也未把三个源 Markdown 的练习对照记为另三篇全文阅读。[图表课程许可](https://github.com/datawhalechina/fantastic-matplotlib/blob/e77c393d4ba48db26f681f69cae3b1eb8d1aac9d/LICENSE.txt)及 [llm-cookbook 说明](https://github.com/datawhalechina/llm-cookbook/blob/92440ede735a6c450228cb924a5ee488a6ae6415/README.md)标示 CC BY-NC-SA 4.0，外部材料各自保留来源。未打包上游 PDF、图片、数据库、原代码或原数据。

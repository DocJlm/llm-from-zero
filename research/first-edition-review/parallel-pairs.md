# 六张卡配好以后，怎样核对 4,000 行

2026-12-13。两套本地站点都来自 `f91971923425285ee3b05a18aef5c5ad49c5da5b`。[汇总与文件摘要](parallel-pairs-review.json) · [聚合检查](parallel-pairs-verify.py) · [实验源码](../../labs/34-data-pipeline/parallel/README.md)

## 读者会遇到的两个问题

从[数据来源](../../docs/zh-cn/course/08-data-pretraining/data-provenance.md)进入[第 802 节](../../docs/zh-cn/course/08-data-pretraining/data-cleaning-dedup.md#parallel-cards)，按英文找卡片，试第三种排法。六个英文、六个译文全相同，编号却只对了四个。第一张和第五张卡的内容相同，若逐条校对，仍须用编号找回各自的记录。换第五种排法就能看出差别。

后半段从[两份测试输入](../../docs/zh-cn/course/08-data-pretraining/data-cleaning-dedup.md#test-order)转到[评测污染里的比较单位](../../docs/zh-cn/course/14-evaluation-reliability/test-contamination.md#_4-1-先说清比较单位)。留存版本的 4,000 行能逐条核对频次，同一行号下却没有一句英文相同。用原文找，3,982 行有唯一对应，另有 18 行需补充信息。中文测试文件只有占位符。不能用它验证翻译质量。原始发布文件身份和再分发权未据此确认。见[来源和逐格阅读范围](../reading/leedl-hw5-split-20261213.md)。

## 实际下载与网页操作

- [普通版](parallel-pairs-reader-normal.json)和[本地分包](parallel-pairs-reader-pages.json)分别从第 802 节下载。每份 ZIP 只含五个原创文件，逐文件对回仓库，分别在空目录用 Python 3.13.7 关闭 site 加载，运行六卡默认输出、核对命令和六个测试。再读两份测试文件及各一份训练开发包。训练包字节相同。改坏第三种排法的答案或交换两份测试包，程序都拒绝继续。没有将语料打入 ZIP。
- 两次均复得 390,041 条训练和 3,939 条验证记录。除行数外，划分成员哈希也对回[上游清洗程序的输出核查](../manifests/leedl-hw5-split-20261213.json)。清洗后有 69 行命中英文，55 行命中中文，42 行命中完整句对。[单独追查 41 变 42 的原因](../reading/leedl-hw5-overlap-20261213.md)还核出 7 行两列分开查会误判。后者是维护侧补充复算，不计入网页练习的六个测试。
- 两版分别在 320、390、1280 像素宽和 360 像素宽的深色模拟触屏检查。每种宽度看按行号、按英文的六种排列和按编号，共 64 次状态、384 行。用下载包中的卡片和 Python 穷举结果核文字、编号、甲乙行号、数量、错位标记、当前选择与切换复位。另查原有近重复滑块不丢状态、表格和折叠解答、24 次段落跳转。
- 320 宽时组件比视口高，整块截图会叠上固定导航。另用 [320×568 和 360×740 的普通版](parallel-pairs-short-normal.json)与[分包版](parallel-pairs-short-pages.json)核短屏。前三个按钮和下拉框通过 Tab 聚焦，用方向键选第三种。另在模拟触屏点按后直接选择该项。分别把错位的第一、第五行滚到屏幕中部，检查上、中、下三个取样点的实际命中元素，人工查看选项、编号和判定文字。没有声称真机或系统原生选项弹窗实测。

## 整站复核

| 范围 | 结果 |
| --- | --- |
| [构建](parallel-pairs-build.json)、[分包](parallel-pairs-stage.json)与[测试](parallel-pairs-test.json) | 637 项通过，两次构建均有压缩后超过 500 kB 的分块提示。 |
| [站内链接和下载表](parallel-pairs-verified.json) | 两版各 554 页、13,082 处站内链接、10,182 处片段引用。195 个现用包，408 处 ZIP 入口。 |
| [课程路径](parallel-pairs-routes.json)与[源码](parallel-pairs-code.json) | 547 篇内容，4,083 条关系。367 篇非主线内容均能从至少一篇主线课程直接进入。两版重新核过 308 处源码地址和对应 Git 对象，与[前次列表](meta-step-code.json)一致。 |
| [标题与索引](parallel-pairs-index.json) | 各 555 条站点地图记录，含根入口。554 个目录页面上的 9,509 个标题锚点和索引一一对应，含 15 个标题中的 20 个公式。原 9,505 项的标题及层次摘要保持一致。 |
| [搜索](parallel-pairs-search.json) | 723 组查询的命中集合及前 16 位次序均一致。部分浮点分数有细微差别，最大绝对差约 1.1 × 10⁻¹¹。分别搜索四个新问题时，目标小节均排在首位，两版三档宽度共 24 次键盘搜索，核实跳转、可见和焦点。 |
| [下载](parallel-pairs-downloads.json)、[附件](parallel-pairs-release.json)与[资源](parallel-pairs-assets.json) | 普通版实取 195 包，查顶层成员及 1,120 份 Markdown 或许可文档中的 822 处相对引用。分包站内留 166 包，另核 50 页的 62 处链接，对 29 个不同的本地附件各激活一次下载，合计 738,664,716 字节。20 个仅供历史核对的文件未进分包。 |
| [Pages 本地归档](parallel-pairs-payload.json) | 分包目录 6,240 个文件，按预演规则略过两个 .gitignore。回读 6,238 个文件，tar 为 805,509,120 字节，gzip 为 298,316,749 字节。 |

## 复核环境

本地端口 4313 和 4314，预览根目录名 `parallel-pairs-20261213`，子目录为 `normal` 和 `pages-34gfkd/pages`。两个目录的实际树摘要见[普通版](parallel-pairs-normal-tree.json)和[分包](parallel-pairs-stage.json)。[下载辅助程序](release-downloads.py)增加可选的 `--scratch tmp`，让本轮附件下载使用仓库忽略的临时目录，仍逐件比较字节。系统盘空间紧张，本轮预览根目录使用 NTFS 压缩。只对本项目以前生成的本地预览中的 HTML、JS、JSON、TXT 做了透明压缩，见[前后内容核对](parallel-pairs-ntfs.json)。条目中的 `tree` 核整个预览子目录，`selected` 仅核四类文件。没有删除历史预览、改动上游材料或改写读者包。

[交互脚本](parallel-pairs-reader.js)通过[下载复跑程序](parallel-pairs-reader.py)调用。短屏另用[操作脚本](parallel-pairs-short.js)和[驱动](parallel-pairs-short.py)。截图留在预览目录，仓库只记摘要。搜索走两个站点自己的本地索引。附件网址由测试浏览器精确匹配并在回环地址提供文件。没有上传 Release、运行公开站点或验证公网下载。整书最终冻结检查、资料缺口和分发依据仍见[剩余范围](../first-edition-remaining-20261021.md)。

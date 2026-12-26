# 从生成网页查到原稿，哪一版才带作业

2026-12-27。先查固定清单里的全部 HTML 文件，再把两套基础教程编译出的页面对回源稿、现有阅读记录和练习。基准为作者库 3b5ae56ad 的[仓库分组](../datawhale-repos.json)。这次查的是同一提交里的不同载体，不能当成 95 篇新增全文。

## 只搜目录会漏哪些材料

从 [thorough-pytorch 固定树](https://github.com/datawhalechina/thorough-pytorch/tree/4fe55664dc6b37dd32d551a96e317a61ba69e83e/docs)和 [easy-grokking-deep-learning 固定树](https://github.com/datawhalechina/easy-grokking-deep-learning/tree/382b49ba3da0a75e0881344c383c43e2aa0dcbc5/docs)提取页面正文。每套均另有两份模板、一个索引页和一个搜索页，表中不计这四个位置。搜索清单列出的名称来自 searchindex.js 的 docnames，同时对齐 filenames 与标题数组长度。这里只读数据，不运行上游脚本。

| 仓库 | 有 main 正文的 HTML 路径 | 搜索清单列出的路径 | 正文目录链接命中的不同页面 | 目录链接数 |
| --- | ---: | ---: | ---: | ---: |
| thorough-pytorch | 78 | 71 | 63 | 338 |
| easy-grokking-deep-learning | 17 | 17 | 16 | 16 |

“正文目录链接”限定为 main 内 toctree-wrapper 里的链接。逐个解析目标和非空锚点，全部存在。没有把页头、侧栏、搜索入口和外站跳转计入。easy-grokking 的 16 个章节页在这个版本主要给出章名，[第一章导出稿](https://github.com/datawhalechina/easy-grokking-deep-learning/blob/382b49ba3da0a75e0881344c383c43e2aa0dcbc5/docs/_sources/chapter1/index.md.txt)可直接核查。17 个位置的终点均是引言、导航或占位记录。

thorough-pytorch 的 78 个页面中，53 个能追到既有全文读记，25 个指向非独立教程记录。后者包含框架简介和资源列表，原记录仍给出实际检查范围。搜索清单未列出的七处是 0.1 深度学习基础知识、0.2 数学基础知识、2.4 其他加速设备、transforms 实操、两个第六章训练技巧版本和一份第四章旧实验。另有三份第九章导出稿没有同名 HTML，分别是早期图像分类标题、目标检测短稿和空白分割文件。短稿另有[与第十章版本的差异记录](foundations-004.jsonl#L55)。这些都不能凭当前目录里是否出现来判断读过与否。

## 两种时装分类页面差在哪里

- [早期页的导出稿](https://github.com/datawhalechina/thorough-pytorch/blob/4fe55664dc6b37dd32d551a96e317a61ba69e83e/docs/_sources/第四章/基础实战——FashionMNIST时装分类.md.txt)在第 325 行结束，末尾保存模型。它对应[已核 Notebook 源单元](foundations-004.jsonl#L28)和[旧版差异记录](foundations-004.jsonl#L63)。
- [带编号的源稿](https://github.com/datawhalechina/thorough-pytorch/blob/4fe55664dc6b37dd32d551a96e317a61ba69e83e/source/第四章/4.4%20FashionMNIST图像分类.md#L327-L338)在第 327 行出现作业。对照导出稿和 [HTML](https://github.com/datawhalechina/thorough-pytorch/blob/4fe55664dc6b37dd32d551a96e317a61ba69e83e/docs/第四章/4.4%20FashionMNIST图像分类.html) 的两段有序列表，八项文字逐字相符。此前对应[第 2 条全文笔记](foundations-004.jsonl#L2)。这次重读题面和示例的分批、损失、验证及保存段落，未重跑训练。
- 第 329 至 333 行分别让读者试学习率调整、已有模型微调、增强、可视化、多卡训练。第 336 至 338 行要求重新读取模型、生成分类报告、转换推理格式。做学习率比较要先确认实际送入优化器的数，第 51 行保存的数和第 212 行直接传入的数不同。用验证记录比较前还要检查第 128、237–238 行的训练丢尾与分母，以及第 129、257–260 行的另一套取数方法。八条作业所在行和内容摘要逐项保留，未宣称已经完成上游八项实验。

## 怎样判定重复，哪些地方仍有差异

[逐项程序](datawhale-sites-20261227-review.py)逐一读出 main，去掉标题跳转符、脚本、样式和已另查的目录。以非空文本片段为单位，规范化 HTML 实体、Unicode 兼容形式、字母大小写，再去除标点、空白和下划线，在同名导出源中查找。这种检查会忽略排版差别、次序和重复次数，不能用来证明全文逐字相同。

1. 两组分别获得 28 和 49,590 个片段。前者全部命中，后者有 49,577 个直接命中。另 8 个数学片段去掉渲染时增加的 split 环境后命中。三处“备注”来自 RTMDet 文章的提示框标题。
2. 另外两处是 [argparse 原稿](https://github.com/datawhalechina/thorough-pytorch/blob/4fe55664dc6b37dd32d551a96e317a61ba69e83e/source/第六章/6.6%20使用argparse进行调参.md)第 59、153 行。对照网页核过“实用”与“使用”、“的”与“地”、“连接”与“链接”及少一个主语的区别。两处均为行文修改。此前的[第 13 条笔记](foundations-004.jsonl#L13)已记录布尔开关、默认值和字段不一致。本轮重新读该页的示例、说明及预期输出，不把网页文字改动当成程序问题已经解决。
3. 对所有 pre 另按行检查，不去除标点。706 个块中 624 个去除结尾换行后能直接定位，另 74 个按整块去公共缩进、逐行去尾空白后能定位，8 个为空。保留块内相对缩进及顺序。这里既有程序，也有终端输出和报错。定位到记录不等于执行过代码。

## 另外 41 页及重查方法

29 个仓库有 19 个含 HTML，合计 144 个路径。上面两个仓库占 103 个。余下 41 个位置查了静态文字量、预格式块、先前登记及四个中文练习标记，13 个带 Docsify 特征。31 处能对回既有记录。页面可能在运行后加载正文，不能从初始 HTML 断言没有额外材料。两套站点还各有 45 个主题翻译文件，按同路径逐项比较消息键，合计 25 个不同键，含空头部。脚本清单每套 12 个路径，结构检查限于上述范围，没有把主题翻译计为课程翻译。

[获取程序](datawhale-sites-20261227.py)按固定清单核原件，共 357 条路径、345 个文件对象、按路径计 20,122,658 字节。原始请求中有 19 个对象遇到 503，按固定对象号从 GitHub 另取并核对清单后补齐。临时上游文件已释放。[回执](datawhale-sites-20261227-review.json)保存各页的路径、原有笔记行号和查验结果。沿用[原稿核对记录](datawhale-texts-20261227.md)的固定阅读范围，不复制上游正文，不改其许可。

复查时以 Python 启用断言，保留原仓库的固定清单、源稿与历史阅读记录，先给获取程序传一个临时父目录。等它输出 ready，给[补取程序](datawhale-sites-20261227-retry.py)传入实际生成的工作目录，再对同一目录运行逐项程序。依赖版本见回执。两次运行结果相同。复核完在该目录创建 release 文件通知退出，获取程序会释放本次工作目录。

# 2026-12-11 同一组输入，谁分到多少权重

[第十二编](../../docs/zh-cn/course/12-training-systems/data-parallel-training.md#half-on-one-side)先给两个进程各放四个输入位置，右端没有一个有效目标。若给这端保留半份，它产生的梯度是零，另一端的权重也只剩一半。[探针带读](../../docs/zh-cn/papers/probe-controls.md#word-or-position)则让读者换一张选票。每个位置一票时，出现四次的单词能投四票。按词形各投一票时，该词的四次判断先在内部求平均。两处交互都可以逐项对回实验数据。

## 增补和计算范围

| 位置 | 新增题解 | 核验内容 |
| --- | ---: | --- |
| [数据并行](../../docs/zh-cn/course/12-training-systems/data-parallel-training.md#half-on-one-side)、[Lab193](../../docs/zh-cn/labs/microbatch-reduction.md#same-eight-different-split)、[训练手册](../../docs/zh-cn/papers/ultrascale-pipeline.md#bucket-or-log) | 3＋2＋2 | [两端的首次读数、最终梯度和桶内除法](../reading/rank-shares-20261211.md) |
| [Tülu](../../docs/zh-cn/models/tulu-post-training.md#receipt-credit)、[Lab129](../../docs/zh-cn/labs/glm45-reward-gradients.md#same-reward-new-start)、[MiniMax M4](../../docs/zh-cn/models/minimax-m4.md#separate-pairs) | 2＋3＋3 | [两份回执、520 个梯度、六帧的 32 种分段和命中块数](../reading/three-exercises-20261211.md) |
| [原文带读](../../docs/zh-cn/papers/probe-controls.md#word-or-position)、[第十四编](../../docs/zh-cn/course/14-evaluation-reliability/observing-and-intervening.md) | 4＋1 | [开发和测试集中的位置、词形、已见和未见输入](../reading/probe-types-20261211.md) |

[数据生成程序](rank-shares-data.py)先复查 255 种非空掩码的三种规则及全空跳过，再从[完整记录](../reading/rank-shares-20261211.json)抽取七个预设。份额由分数相加得到，第一次和第二次反向的读数取自 Gloo 记录。词性图按两份划分、五组词形、两张控制映射读出结果。条形及差值都以未舍入的比例计算，显示时再舍入。[网页数据摘要](rank-shares-data.json)

[双进程包](rank-shares-replay.json)有 11 个成员，120,733 字节，解压后另起两个 CPU 进程重跑。[词性包](probe-types-replay.json)有 8 个成员，15,483 字节，重新下载四份固定输入并用缓存再跑一次。两包的结果都与存档逐字节相同。三处网页下载另核双进程包中的标量检查器和词性包的缓存计算。没有以浏览器下载次数增加实验样本数。

## 普通构建与预演中的读者操作

[618 项测试](rank-shares-test.json)及[生产构建](rank-shares-build.json)基于 `f6786006d`。[浏览器脚本](rank-shares.js)和[解压复算程序](rank-shares.py)在两个站点各走一遍，分别保存[普通站](rank-shares-ordinary-browser.json)与[本地分包](rank-shares-staged-browser.json)的读数。

- 320 像素暗色、390 和 1280 像素浅色。两个新控件各试 16、19 和 22 像素正文，未检出横向溢出。每种屏宽遍历 21 种双副本选择、20 种词性选择，另在原有 Lab129 控件输入五个起点。核对每一条分数、百分比、差值、条长、同步读数及空值状态。
- 每种宽度用回车打开 20 个题解、用空格收起，点击八条正文链接。搜索“给每个词形一票”，收藏后从书架返回同一段。各自的段落纵坐标前后差均为零。无脚本捕获的页面异常和水合不匹配。
- 逐对比对 12 张控件截图，抽看三比一、一端全空、所有词形和多词性四种画面。11 对散列相同。另对 320 像素的空端图逐像素比较并查看两张原图，272×929 图中斜纹右下角三个像素的蓝色通道各差 1，其余相同。[比较方法](rank-shares-pixels.py) · [差异坐标](rank-shares-pixels.json)

## 全站范围

[课程到专题的路径](rank-shares-routes.json)覆盖 536 篇正文、3,773 条连接。从 180 节课可以到达全部专题、带读、实验和资源页。[543 个目录页](rank-shares-links.json)共核 12,634 条正文内链、9,788 个页内定位。[带读入口](rank-shares-sources.json)核到 144 张卡和 142 个原文地址。外站的可用性与时效保留原验收范围。

[手写折叠框](rank-shares-entries.json)共 2,719 个，仍不能用总数代替习题数。没有这类折叠框的 24 页包括[第十六编末课](exercise-entries.md)和 [23 个实验页](lab-deliverables.md)。另查这 23 页的 36 个不同下载包中的 89 个指定文件，重放 Lab04 和 Lab115 的计数作业。全站[普通预览下载](../reader-archive-audit-v1/production-downloads.json)有 279 个来源页、176 个不同 ZIP，核到 1,020 份 Markdown 或许可文件中的 737 条相对引用。

## 本地分包

[预演清单](rank-shares-stage.json)与普通站使用相同的正文、脚本及实验文件。站内保留 147 个 ZIP，另有 29 个待发附件。站点共 6,178 个文件、761,368,281 字节。两次构建均提示部分文件压缩后超过 500 kB。[分包核对](rank-shares-staged.json)逐页对照图片、20,514 处公式及其中 4,181 处独立公式，另查链接、下载地址和许可说明。[课程翻页](rank-shares-pagers.json)覆盖 180 节课，前后两个方向各 179 对，跨 16 个编界。

[普通站](rank-shares-index.json)分成 182 份检索索引，[预演站](rank-shares-pages.json)分成 182 份。两边都有 9,413 份检索文档、201,308 个词项。按页面和标题锚点核对 3,924,272 条词频记录。626 个查询的命中集合及前 16 名逐位一致，新增七个查询都把目标段落排在第一位。

预演只在本地完成，没有上传附件或开放站点。[首版清单](../first-edition-remaining-20261021.md)另列其余阅读、技术复查和发布条件。

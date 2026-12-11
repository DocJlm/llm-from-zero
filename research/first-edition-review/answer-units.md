# 从四次作答到一幅图的权重

2026-12-11。检查范围含 11 个读者页、4 个交互和一份补充包。原件、表格与评分代码见[技术核读](../reading/answer-units-20261211.md)。上游仓库未随本书分发。

## 读者能自己改变哪些量

| 入口 | 保持不动 | 读者能改变的量 | 本次怎样核 |
| --- | --- | --- | --- |
| [o1 带读](../../docs/zh-cn/papers/o1-learning-to-reason.md#eight-ticks) | 每题作答四次 | 把八个对勾集中给两题，或给每题各分两个 | 枚举 65,536 张表，再按每行对几次做独立组合计数。两题全对对应 6 张表。四题都对过又没有一题全对的共有 9,744 张，其中每题恰对两次有 1,296 张 |
| [R1 家族](../../docs/zh-cn/models/deepseek-r1.md#copy-the-ids) | 选择同一份原文 | 把编号交给另一套分词器，或把文字交给它重新读 | 五段文字、三个编码端、三个解码端。查编号、读回文字和缺失编号。另核[原文区间](../reading/r1-offsets-20261211.md) |
| [R1 带读](../../docs/zh-cn/papers/deepseek-r1.md#forty-wrong) | 64 份中有 24 份给出正确答案 | 在其余两种答案间挪动 40 张错票 | 逐份比较 41 种分配和条长。分给乙 16 或 24 票时并列，17 到 23 票时甲单独胜出 |
| [ChartQA 带读](../../docs/zh-cn/papers/chartqa.md#one-chart-one-vote) | 同一批图和题 | 改变哪几组图上的题全对 | 对全部 32 种选法分别核 2,500 行、1,509 个文件名和 2,490 个不同三元组的分子、分母、百分数与条长 |

四个交互用的是公开材料的有限统计或本书构造的答卷。R1 练习的分票不来自发布方的逐题输出。ChartQA 的三种平均用来解释权重变化，不给原论文重排成绩。

[第二编的调试练习](../../docs/zh-cn/course/02-computer-python/exceptions-and-debugging.md#type-or-count)使用另一个程序检查“返回值是整数”到底能排除哪些错误。正文的例子和修订版另有[执行记录](../reading/answer-units-20261211.json)。第十、十一、十六编的课文和 Lab192、Claude 视觉专题提供了进到具体题目的路径。[八条跳转](answer-units.js)在三个屏宽下逐项点击并确认到达目标标题。

## 复算包

[程序](../../labs/180-card-ballots/answer_units.py)、[打包清单](answer-units-bundle.json)与[读者下载](../../docs/public/labs/answer-units/answer-units.zip)对应。压缩包有 8 个成员，共 13,795 字节。`votes`、`charts`、`tokens` 三个入口的默认输出逐个与页面数据比对。两项选做复算先在空目录尝试离线重放，再按[固定清单](../manifests/answer-units-20261211.json)取两份测试表和三份分词器文件，校验摘要后离线再算一次。故意破坏临时副本也会被拒绝。另查重复分组、越界票数和不存在的示例。[重新取件记录](answer-units-replay.json)和[读者检查入口](answer-units.py)分别保留联网和缓存重放的范围。

## 普通版和本地分包

`f0a7a587d` 对应[普通构建](answer-units-build.json)、[测试](answer-units-test.json)和[分包预演](answer-units-stage.json)。测试通过 618 项。两次构建均提示有文件压缩后超过 500 kB。站点和附件只在本地生成，未上传。

- [普通版](answer-units-ordinary-browser.json)和[分包版](answer-units-staged-browser.json)用相同浏览器脚本。在 390 像素宽下核表中四项交互的 55、45、41、32 种结果，从三个页面下载同一压缩包并核对摘要与重放。320、390、1280 像素下各用 16、19、22 像素的字号检查四个交互，共 36 组布局。另看普通版 12 张截图。两份记录逐字段一致，含截图摘要。
- 每个屏宽都用键盘打开再收起七页共 18 项解答，另打开调试题检查示例。首次尝试用“只换平票规则”直接取第一项时，选到了已有的实验页。保留这个查询，改为在结果里按“哪两组会改判”选定 o1 带读，再按回车。三个宽度下从收藏返回，目标段落的纵坐标差均为零。
- [普通检索](answer-units-index.json)有 182 个索引文件，[分包检索](answer-units-pages.json)有 181 个。两版均有 9,396 个检索文档和 200,975 个词项。[检索程序](search-parts-pages.mjs)按页面地址和锚点对齐编号，核对标题、字段长度和 3,913,021 条词频记录。605 个查询的命中集合相同，前 16 位逐位一致。新增九个检索词的目标段落均排第一。
- [普通版下载](../reader-archive-audit-v1/production-downloads.json)查 278 个来源页指向的 172 个 ZIP、1,012 份 Markdown 或许可文件和 733 条相对引用，无缺失。[分包](answer-units-staged.json)内有 143 个站内包，另有 29 个待发附件。站点共 6,173 个文件，760,809,134 字节。核 543 个目录页、12,590 条正文内链、9,744 个页内定位和 20,452 处公式，其中 4,180 处为独立公式。[课程翻页](answer-units-pagers.json)覆盖 180 节课，正反各 179 对，跨 16 个编界。
- [正文可达性](answer-units-routes.json)覆盖 536 个正文入口、3,765 条边。180 节课能通到 102 个模型专题、144 篇带读、109 个实验和资源指南。[来源核对](answer-units-sources.json)复查渲染位置，外链响应沿用此前记录。[四类正文](answer-units-entries.json)共 2,674 个手写折叠框，比上一版增加 19 个。没有这类框的 36 页中，第十六编末课的[六道行内题](exercise-entries.md)已另核，其余 35 页需要按题型逐页看。折叠框数量不代表练习完整性。

## 在两次渲染之间连改两个选择

[复现脚本](chart-switches.js)先等每次点击完成，再在同一段同步代码里连续点两个框。分开点时，去掉一行组再选二行组，页面正确显示 1,374 行。连着调用两次 `click()` 时，第二次更新仍带着第一组的 687 行。[修订前](chart-switches-before.json)三个屏宽均显示 2,061 行。这里特意控制事件发生的顺序，没有据此估计真实读者出现问题的频率。

`14e3795b2` 只改[图表选择器](../../docs/.vitepress/theme/components/ChartDenominators.vue)，在每次变动时从最新选择计算下一组。通过[普通生产构建](chart-switches-build.json)和 [618 项测试](chart-switches-test.json)，仍有大文件提示。[复查入口](chart-switches.py)在三个屏宽下各查 32 个起点到 32 个终点，共 [3,072 次切换](chart-switches-after.json)。逐次检查勾选状态和三种计数。原例在三个宽度下都回到 1,374 行。另在[修订版普通预览](answer-units-revised-browser.json)重跑四项交互、布局、键盘、搜索、收藏和下载，记录与前两版一致。以上分包数据仍对应修订前版本。

[首版剩余项目](../first-edition-remaining-20261021.md)继续分项核对。

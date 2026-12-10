# 从发布步数、权重片段读到十份终点答卷

[Pythia 家族](../../docs/zh-cn/models/pythia.md#seed-starting-weights)、[原文带读](../../docs/zh-cn/papers/pythia.md#ten-seed-reports)与[检查点观察实验](../../docs/zh-cn/labs/checkpoint-observer.md#seed-median)已接入同一条阅读路径。家族页比较 160M 的起点与后续两个步数，带读页辨认 410M 十条轨迹的报告归属，实验页从十个答对数重算中位数。原 70M 的三检查点实测继续沿用其原始证据。此次 160M 样本是权重片段，410M 是作者的已发布评测汇总。[逐样本与报告复核范围](../reading/pythia-release-20261211.md)

在普通生产站的 320、390、1280 像素宽度，通过搜索进入家族页的同一起点问题，核对“只换初始化种子”一行的三个状态，再循正文链接进入带读和 CPU 练习。手机的表格可用方向键到达最右列，320 和 390 宽的可横向滚动距离分别为 129、59 CSS 像素。网页显示的代码块由独立 Python 进程执行，得到 `[2590, 2610]` 和 `50.46%`。键盘展开练习答案，交集下界是 67。三处新段落各自的标题检索均排在首位。[读者操作及源码摘要](pythia-release-ordinary-browser.json) · [普通索引](pythia-release-index.json)

同期核了模型来源字段的可访问性，修复两个失效入口，五篇正式页引用到新地址。两个文件来源的历史语境与本轮检查范围分开保留。[来源入口核对与修复](model-source-links-20261211.md)

同源本地 Pages 分包以相同三档宽度再次实走三页、运行所显示的代码；两版核到 533 个目录页、12,386 条本地正文链接、9,578 条带片段链接和 20,274 处公式。541 条查询的前 16 项在两版一致。180 节课的相邻翻页实际双向各走 179 次，覆盖 16 次跨编。分包中 129 个留站 ZIP 和 29 个附件候选逐个对回现用包。本次 618 项测试通过，构建保留大分块提示，上传数为零。[分包与来源点击位置](pythia-release-staged.json) · [分包实际走读](pythia-release-staged-browser.json) · [逐课翻页](pythia-release-pagers.json) · [查询对照](pythia-release-pages.json)

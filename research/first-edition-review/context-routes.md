# 从课程里已经遇到的问题进入模型专题

在 533 个目录入口中，180 篇课程、97 篇模型专题、140 篇原文带读、108 篇实验和一篇资源指南构成 526 篇文章。把每篇正文、先修提示和相关阅读中的站内链接按目标文章去重，去掉本页片段，对每篇非课程文章寻找离它最近的课程起点。目录卡片、站顶菜单和搜索另有用途，这里要看读者能否顺着刚读完的解释往下走。[逐页查对程序](context-routes.py)

补链接前，有 3,660 条不同的文章间有向连接。从课程可走到 93 篇模型专题、133 篇带读、104 篇实验以及资源指南。余下的 15 篇集中在 Gemini、Gemma 4、Kimi K2、Kimi K3 四组。它们各有读者目录入口和组内配套链接，缺口出在从已学内容进入这一组的方向。[原有可达路径与 15 篇明细](context-routes-smol.json)

- 评测章介绍 Gemini 1.5 的污染干预后，可以继续看长材料检索，分别记下两项实验给了模型什么输入、怎样判断答案。[测试污染](../../docs/zh-cn/course/14-evaluation-reliability/test-contamination.md) · [Gemini 家族](../../docs/zh-cn/models/gemini.md)
- Gemma 3n 的每层嵌入表按词表规模、层数、每层宽度相乘。同样规模的词表、同样宽度，从 30 层换成 35 层使表增加 335,544,320 个参数。[Gemma 3n](../../docs/zh-cn/models/gemma-3n.md) · [Gemma 4 的表](../../docs/zh-cn/models/gemma-4.md)
- Kimi Linear 提到两种更新。K2 的矩阵例子追踪训练中一次参数更新，K3 的算例追踪推理中一次状态保持。两条链接各落到所用算式。[Kimi Linear](../../docs/zh-cn/models/kimi-linear.md) · [K2](../../docs/zh-cn/models/kimi-k2.md) · [K3](../../docs/zh-cn/models/kimi-k3.md)

普通生产站有 3,664 条文章间有向连接。四处新连接接入了原先的四组内容。对每篇文章取 180 个课程起点中的最少步数。346 篇非课程文章中有 245 篇走一步可以进入，81 篇需要两步，18 篇需要三步，余下两篇需要四步。四条新连接都以 320 和 1280 像素宽度在浏览器打开，并核对落点标题、专题关联的带读和实验标题。这项检查回答“从这一段能走到哪里”，文章的事实、时效和讲解质量仍按各自来源审阅。[可复查的最短路径](context-routes-complete.json) · [实际点击](site-notices-ordinary-browser.json)

同一源码的本地 Pages 分包也得到相同的 526 篇可达路径。两个宽度重新点击八条来源页到专题的路径，并从专题分别打开其带读与实验。全站另实走 180 节课程的 179 条正向、179 条反向翻页，含 16 次跨编；538 条站内搜索前 16 项在两套构建中一致。[分包点击](site-notices-staged-browser.json) · [分包路径、图文与下载](site-notices-staged.json) · [逐课翻页](site-notices-pagers.json)

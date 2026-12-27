# 同一条来源，内容还和先前一样吗

作者输入 `ad67eb2fbf4556eb50a940974fdcfd0a66fa8e3a`。2026-12-27。下面用三个例子区分网页跳转、文件改名和文档修订。只读到列出的地方，未把这些记录当作上游全文通读或发布授权。

## 分清文档、示范和评判

[2023 年文章](https://www.anthropic.com/news/claudes-constitution)核正文中的两种用途、原则来源、每次用一条原则的段落和顶部 1 月 21 日更新提示。[2026 年 1 月文章](https://www.anthropic.com/news/claude-new-constitution)页面标为 1 月 22 日，核前两节关于材料形式和解释理由的说明。二者的日期各自保留。[系统卡目录](https://www.anthropic.com/system-cards)此次首项为 2026 年 12 月的 Opus 5.6 和 Sonnet 5.6。这里只核对入口，未将目录当成每份卡的测试结果。

[12 月更新](https://www.anthropic.com/news/updating-claudes-constitution)核开头、训练用途和变更摘要的相关段落。1 月与 12 月的文本在这里分别称作 v1、v2。注意不要与 2022 年论文的 arXiv 版本号混用。[12 月正文](https://github.com/anthropics/claude-constitution/blob/6ac324c75ae4c1e52c222b0a4c7ad10a2269a6f6/20261221-constitution.md#L432-L438)把继续预测文档、学习合意回答和强化学习列作后训练的三类操作。第 77 行写到生成训练材料。[改动记录](https://github.com/anthropics/claude-constitution/blob/6ac324c75ae4c1e52c222b0a4c7ad10a2269a6f6/CHANGELOG.md#L22-L26)最后两项把评分和故事举例的措辞分别修订。第一处针对特定评判提示下的直接影响。删除举例不足以证明过去从未使用过故事，删除评分表述也不能推出训练中不存在模型评判。

[对齐训练说明](https://alignment.anthropic.com/training/interventions/)核图 1 及说明、监督微调中的文档和示范、强化学习环境与通用行为奖励、图 4 图注及方法沿革段落。图 1 的分组比前一份材料更细，预测文档和示范都归入 SFT，强化学习又单独分成两段。图 4 的宽度不能用于估算两段的训练时长。特意引出错误行为的评测不代表部署中的自然发生率。未将图中文字当作可精确提取的每个点值。

[核查脚本](post-training-revisions-20261227.py)与[摘要记录](post-training-revisions-20261227.json)中 1 月文件只核身份。另对回 12 月文本的五个行号以及更正的两行。三份上游文件只在内存中处理，不写进仓库。

[实验](../../docs/zh-cn/labs/constitutional-feedback.md#who-said-24)的三行文字由本书自拟，预测器只区分两个数字。它复用 Lab22 的两个标量更新，与现有实验共享算式，不将数字预测叫作真实的偏好标注。逐项计算时用了三种起点、四种掩码。各掩码分别除以选中数及原位置总数，全选时两者重合，所以共有 $3\times(1+2+2+2)=21$ 种情况。对每组单独扰动两个分数，核对数值梯度。两个 Python 版本直接执行读者看到的代码，复核三行输出。见[程序](answer-mask-20261227.py)及[运行回执](answer-mask-20261227.json)。未调用 Claude，未测量真实模型的训练行为。

## 一个跳转能不能证明两个日期

[腾讯云旧地址](https://cloud.tencent.com/document/product/1729/131925)现在到达 [TokenHub 迁移指南](https://cloud.tencent.com/document/product/1823/131382)。指南标注 2026-08-05。核「涉及范围」的模型参数和前面关于旧平台的说明，页面中两个 latest 参数解释的是迁移限制。原公告的两项日期要用先前保存的原件核。

[Lab147 的事件文件](../../docs/public/labs/147-state-budget/references/lineage-review.json)中记录的解码 HTML 长度 333,911 字节、SHA-256 均与上游存档相符。复核文本第 24–25、36–38 行及第 45–129 行的参数位置。第 45、49、53 行有三条 HY2.0 参数，第 57 到 85 行有八条 T1，第 89 到 125 行有十条 TurboS，相邻参数行之间隔四个行号。第 129 行已是另一名称。核到的 21 项是这三个前缀的局部计数，公告中还有其他模型。第 37 行给出 6 月 22 日起停止接入的安排，第 38 行另写平台的 9 月 30 日安排。未据此推断各个接口的实测可用性。

## 文件搬家和函数变化分别发生在哪次提交

[先前固定的 204 行文件](https://github.com/sgl-project/sglang/blob/bffef64776ad9003ef93415a76d016952c39a19a/python/sglang/srt/speculative/reject_sampling.py#L159)在引用版本仍能读取。当次默认分支按旧路径返回 404。查了该路径的[改名提交](https://github.com/sgl-project/sglang/commit/216b750c8f5b80c3875b27b198b39a09bae871a0)，核对变更类型、旧路径、新路径、文件对象号和两个版本的实际字节。移动前后文件逐字节相同。

[后来的固定版本](https://github.com/sgl-project/sglang/blob/41fef804426dff5190b361ebb41a7deb5ec7844b/python/sglang/kernels/ops/speculative/reject_sampling.py#L1127-L1162)已是 1,230 行。对照入口参数和第 1,157 行开始的分支。第一次用 Python 还原的表达式文本做比较，括号排版造成断言不通过，改为比较两棵表达式语法树。开关、目标与草稿各两种类型、批量取 127 和 128，形成 16 组判断，只有一组满足这条分支。见[核对脚本](kernel-move-20261227.py)和[真值表](kernel-move-20261227.json)。未导入或运行第三方核函数，不能据此声称速度或接受率变化。

# 605/606与Lab28分批验收

2026-09-20，root。该记录只覆盖两章与对应小实验，不代表整书或完整首版通过。

## 正文和代码

逐字读完两篇草稿（含12题解答）、decoder.py、check_examples.py、README、依赖和研究笔记。复制前核对冻结清单全部SHA；没有修改原冻结稿、原报告或冻结历史。集成到docs/zh-cn/course/06-transformer/residual-normalization-ffn.md、decoder-block.md。

24项CPU检查复跑通过，CLI报告与validation/default/report.json逐字段相同；已发表路径中的独立LN代码块实际运行通过。606中的代码明确是完整源码摘段，没有把它们虚报成可独立运行的脚本。

root新增research/verify-transformer-block-root.py，对照PyTorch2.8的TransformerEncoderLayer（norm_first、无dropout、显式因果遮罩），在三个宽度/头数/FFN/深度配置、三个序列长度和是否共享词表共18组上比较全前向、输入梯度与模块参数梯度。最大前向差2.22e−16，参数梯度差1.33e−15；另以不共享模型的两个梯度之和验证共享参数梯度，误差0。无优化器更新，不测语言能力/性能。

结果在reading/transformer-block-root-validation.json和transformer-block-root-cli-validation.json。代码SHA446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1，原参考报告SHA5d9bb0c80808a6cb051ca1f3b434a1ee8c18b30871c29b8e1379896f38ddba58。

## 构建和真实浏览器

84篇正文+7导航构建首次19.66秒、修正后19.23秒；27项JS检查全过。仅既有大chunk提示，无构建错误。初次在390×844发现605方差/FFN参数式和606总参数式共三处超宽，分别分行；没有缩小字体或隐藏公式。

最终4195预览中605/606分别116/37处数学，0个KaTeX错误、0条溢出display公式，文档宽390。两页12个答案均逐个真实点击，等待每页循环结束后读取open=6；没有以点击命令成功代替状态验证。4194首次查看曾在点击循环未返回完成时读到open=5，该轮未作为最终通过证据。

实际点击605文末相关入口到606；中文全文搜索“共享参数的梯度来源”，等待索引后出现606“因果性要检查整个模型”，点击后URL锚点正确、标题top123.7、搜索框关闭。实际点击上一节回605。桌面1440×1000、手机390×844、浅/深色、参数表和归一化公式截图均检查；console/errors为空。

已生成并实际查看：screenshots/block-norm-mobile.png、block-causality-search-mobile.png、block-parameters-mobile.png、block-parameters-dark-mobile.png、block-decoder-desktop.png、block-residual-desktop.png。截图是页面检查，不是训练结果。

完成后关闭llm0-qa浏览器与4194/4195预览；Ctrl+C退出码1为主动关闭。未公开仓库或站点。

## 研究边界

协作者GLU v1五页文字和所有页图已读；LN/RMS/PreLN/残差论文仍按具体页码partial，不能写为四篇完整精读。root本批完整审阅这些阅读笔记和引用表，但没有把审阅笔记算成亲自阅读全文原论文。完整通读仍在总goal待办内。

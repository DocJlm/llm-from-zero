# ROUGE 原论文有限来源笔记

2026-09-21，状态：进行中。已从官方 ACL Anthology 固定 W04-1013（Chin-Yew Lin，2004，Text Summarization Branches Out，74–81页）8页原件；已实际读取物理页1–4全文与对应PNG，页5–8尚未读。获取/渲染不计阅读，不声称现代工具默认或运行了指标。

原PDF：`.references/evaluation-text/rouge/W04-1013.pdf`，77520 B，SHA-256 `d8100065f4ed5134fcde1a3e8689be0c05c4624d9580128109c576ed1d8a922e`。官方入口 https://aclanthology.org/W04-1013/ ，PDF https://aclanthology.org/W04-1013.pdf 。本篇没有arXiv版本号；以本次官方原件字节固定。

## 当前可采用的要点

- §2原始ROUGE-N式(1)是参考侧n-gram分母的召回式；单参考时重合次数有重复计数上限，不能先去重。教材若同时报告precision与对称F1，应明确是所选扩展报告方式，不能把式(1)直接叫F1。
- §3.1式(2)–(4)：参考长度m，候选长度n，LCS长度L；R=L/m，P=L/n，Fβ=(1+β²)RP/(R+β²P)。教学β=1时是2L/(m+n)。原文DUC实验强调β很大、只考虑recall；不能用这份论文证明所有现代ROUGE-L默认F1。
- §2.1多参考逐对分数取最大值，另外描述leave-one-reference-out Jackknife再平均；这不等于把参考文本拼接。本页显示argmax而文字要求最大分数，教材应写max；两种对象的差别保留在维护记录。
- §3.2多句summary的union-LCS不是把整篇当单序列求一次LCS；本章建议明确只实现单序列／逐参考sentence-style LCS-F1，不宣称实现原包全部summary口径。

## 正在核读的排印／定义边界

Poppler输出缺Symbol、ArialUnicode字体和Times替代字体警告。页2的“very big number”括号符号在TXT与PNG都不能可靠识别，不将渲染出的“? 8”当作正式数值设置。正文明确“only R”可以直接采用；β趋于无穷的数学极限另属按式(4)推导。

页2β=P/R与偏导相等的句子不能直接教成已验证规则；按式(4)把β视为固定参数求两个偏导，需重新核其方向。页3union-LCS示例把4/5写在本应进入分子的LCS_union符号后，亦需区分命中数量4与recall4/5。后续最终笔记会给明确采用边界，不把本章变成上游勘误清单。


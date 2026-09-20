# Kimi K3专题与Lab35验收

2026-09-20，root实际执行。模型、带读、实验三稿与18份解答全文审读；Lab35核心、入口、检查及README全文已读。18份作者冻结文件SHA/字节通过，另外166份既有冻结内容未变。4个直接来源与11份HF源码SHA一致。

`verify-kimi-k3-root.py`独立调用PyTorch SDPA，使用3种不等宽形状、每种因果/非因果两设置，最大前向差4.45e-16、全输入及投影梯度差2.67e-15。AttnRes另用NumPy逐token/来源标量循环，前向差2.23e-16；全部sources/query/gain坐标中心差分最大误差2.89e-10。作者24测试重新运行通过。外部cwd重跑report完整对象与保存输出一致，新目录保存、已有目录拒绝且字节不变。记录`kimi-k3-root-independent-validation.json`。仅CPU小张量，无权重、API、GPU、FLA内核、生产缓存或模型能力测量。

正式集成models/papers/labs/kimi-k3.md。手机发现带读两条公式宽364/347、实验两条439/386px，正文容器342px；仅在docs按计算步骤拆行，数学内容与作者冻结包不改。首次104篇+7导航build22.30秒，修改后22.16秒通过。无JS改动，沿用之前27项通过记录，不声称本批重复运行。

390×844下三页分别37/62/35，共134处数学无KaTeX错误，18个折叠答案逐一真实点击展开。调整后两页全部显示公式没有超出自身342px容器，文档宽390。related模型→带读→实验真实点击；全文搜索“深度来源”点到“为什么可以在线合并深度来源”，搜索关闭，锚点距顶部123.75px。1440×1000桌面与手机深色局部检查，最终browser errors为空。

8张截图实际经image viewer查看：model/paper/lab-answers-mobile、search-mobile、paper-formula-mobile、lab-memory-mobile、lab-memory-dark-mobile、model-desktop（均`kimi-k3-`前缀）。其中名为paper-formula-mobile的图实际截到标题/正文引入和第一小节开头，不能声称它展示了全部修正公式；公式完整性另由DOM宽度与KaTeX检查确认。实验缓存公式浅/深色截图实际可见。

浏览器和4204两次预览进程均已关闭。这里只完成K3三页/Lab35，不代表Kimi家族所有分支、独立AttnRes完整带读或整书完成。未发布。

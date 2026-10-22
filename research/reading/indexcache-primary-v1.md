# IndexCache v1实际阅读记录

2026-10-22，接GLM5.1/5.2正式集成批。原文[IndexCache: Accelerating Sparse Attention via Cross-Layer Index Reuse](https://arxiv.org/abs/2603.12201v1)，2026-03-12，8名作者，18页全文含参考文献/附录A—D实际读完。13页原图实际看，覆盖4编号图、2未编号图、5表、1编号算法及公式；图4未逐格数字化2209个热图值。页范围与观察见[indexcache-v1-pages.jsonl](indexcache-v1-pages.jsonl)。

PDF533208B，SHA `fc2112da624ec7852e20fc83df36cafe1f32e58b5aa9c44b840f0bf157c9beb2`。PDF/HTML/摘要3对象HTTP200，UTF-8文本抽取exit0；首PNG渲染字体warning保留。arXiv许可为非独占分发，不是CC-BY，原文及图片不纳入公开产物。获取记录见[manifest](../manifests/indexcache-primary-v1.json)。

## 方法与采用边界

F层计算top-k位置，S复用最近先前F；不是共用Q/K/V权重，也不证明主KV显存按层数同比下降。训练free从全F开始，固定校准数据、每轮试删当前各候选，按LM loss贪心选；没有全局最优保证。PP分块要固定每块首层F，改变可搜索空间。

Training-aware使用多层目标的正向KL平均。目标stop-gradient、权重与归一化支持固定时，与平均目标的KL梯度相同，loss值差一个常数；不能无条件改成反向KL或把目标一起求导。原创CPU检查24组双目标形式的48次反向和144个有限差分，另18个N=4/6/8的DP穷举对照。DP递推外还需最后一个F之后的S尾段得分；原文省略终端聚合细节，不据此断言作者实际实现漏算。

正文3.2说“只传q”节省训练开销，指该论文实现设计；选定Transformers代码来自另一个晚期框架版本，不能补造论文训练实现。没有新下载/运行GLM4.7Flash权重、数据集或作者GPU代码。

## 图表不能合并的口径

- 30B-A3B47层底座，free校准batch768/context200K；aware1000warmup+4000sparse。校准batch不能拿来乘训练步数伪算总token，batch数B与训练batch等未完整公开。
- H100节点/SGLang attention DP8。表1的200K预填充19.5/10.7≈1.8224倍、单请求每GPU86/58≈1.4828倍、满KV每GPU297/197≈1.5076倍不同；不是全系统四倍。超过200K是本篇外推，不是实测。
- 表2原baseline Long50.2/G&R74.6；表3用短pipeline，baseline51.0/74.2。1/4-aware50.6/74.1是相差0.4/0.1百分点，不是同样的相对百分比。无误差条不能从小升值证明正则化因果。
- GLM5三月生产模型只给training-free，半保留图1约1.2倍，四分之一正文说至少1.3倍；training-aware是当时后续计划，不能倒填六月5.2证据。
- 附录五串布局长度47/47/47/78/78，F24/12/7/40/22。标签比例是粗口径；GLM5“1/4”的22/78与5.2固定config21/78分开。
- 热图重合率是交集/k，不是Jaccard；局部余弦相似度DP最优不保证端到端LM/任务最优。表5只均3任务（54.0→49.8），不混前表5项Long Avg。
- 评测temp1、top-p.95、top-k40；长任务200K总窗留32K输出，输入168K。MRCR/GW排除超长例，LB2/RULER/LCR中截断；G&R最多64K输出。不是全套原始长文都完整输入。

## 与正文、实验的关系

主要解释已接[GLM5.1到5.2](../../docs/zh-cn/models/glm51-glm52.md)第3—4节，含多目标梯度手算与原创八层索引复用交互。128种示意布局的2048个标量值与独立CPU参考比对；局部输出差异不当真实模型任务分数。[数学检查](../glm-next-formal-v1/indexcache-math-v1.json)不是语言模型训练。

本篇全文是本批新增阅读；旧GLM5/Bebop/Datawhale读态不重复授信。媒体和全部参考文献链接未因本篇书目而算全文。正式网页、便携包与阅读功能的最终范围以本批formal验收为准，不能从本文件单独推定网页已验收或整书可发布。

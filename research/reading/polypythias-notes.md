# PolyPythias 原文核查

2026-09-19。ICLR 2025 proceedings PDF 全部25页文字、公式、表、图注、参考文献和附录已读；实际渲染查看4、5、6、8、9、19、22、23、24页，覆盖全部8幅编号图。PDF SHA256 `4d888c22868eb9608ee3bb1e01c2e83e621328943ce4bd37043c7e8050b3805c`。本地 `.references/papers/polypythias/`。OpenReview网页/API/PDF先返回403，改用官方ICLR proceedings同名论文。引用列表不计作引用论文已读。

## 可用证据

- 14M/31M/70M/160M/410M各10条训练轨迹，其中45条新增。原seed1234在本文表里简称seed0；不要误改原训练配置为seed0。
- 同一seed同时控制初始化和batch composition。文档先打乱再打包成2049-token片段，因此不同seed不只是将相同2048-token样本重新排序。2049个连续token产生2048个输入—标签位置。
- 主要分析联合改变两种随机性，不能单凭这50条轨迹独立归因初始化或数据。附录表5另列160M只改数据/只改参数各3条辅助轨迹，可设计进一步解耦实验，但正文没有充分展开这些辅助对照。
- 下游图1/2及附图6—8画跨种子的中位数与四分位范围；表示探针图3则画均值与标准差。两种阴影不能互换，更不能称95%置信区间。
- inter-seed agreement以seed0预测为参照，self-consistency以最终检查点为参照。Cohen kappa衡量一致性，不是准确率；两个模型可以稳定地答错。self-consistency末点1是与自己比较所致，不是突发完美能力。
- 410M seed3/4为启发式2标准差异常点，并有训练loss尖峰；作者明确没有做正式显著性检验。低方差的近随机表现不意味着任务已学会；附图6的ARC-Challenge/LogiQA/WinoGrande/WSC需单独读。
- 7类语言现象用带稀疏先验的MDL线性探针、学习层权重；探针可读出的信息不等于模型决策一定使用该信息。
- HMM训练图用14类参数统计，5个隐状态；隐状态标签是拟合分类，不是证明模型内部存在5个离散认知阶段。特征已跨seed标准化，HMM估计及跨模型迁移依赖此预处理。
- 跨尺度训练图描述异常有价值，但最终分数回归需至少120k/143k（约84%）训练进度；不能宣传早期可靠止损。R2是本文拟合口径，没有单独新seed测试证据时不可称未见样本的预测准确率。

## 公式/表述须回查的疑点

- p5式1把明确称为cross-entropy loss的LCE前加负号，图像确认确有负号。若LCE按常规非负负对数似然定义，应是期望CE+KL；不要直接照抄负CE。探针实现/原始方法论文未查，保留原文符号歧义。
- p6 Fisher平均公式包含所有(i,j)，若含对角i=j则arctanh(1)发散。实施时应明确排除对角等处理；未取得实际相关计算源码，不宣称作者程序真含此bug。
- p5 codelength ratio文字说random vs probe，但接近0为高效，需核实际分子分母。正文可解释MDL，不凭此句固定实现。
- p9表3标题叫regression coefficients，却列每个seed共10值，而输入bag-of-states为5维；更像每seed预测值，未查原回归源码不擅改。
- p10“critical”标题104—105、紧随句103—104范围不一致；p7概括两次转换103—104也与表2数万步转换不一致。讲解使用表/具体实验口径，避免当通用阶段定律。
- 附录BLiMP gender agreement的描述混入bias，需区分语法一致性与社会刻板印象。数据集定义原文另查，不能把三指标归为同一方向的公平性分数。

## 配套文件

固定Pythia提交 `a19eecb807ec2c79a39ebf18108816e6ffffc1d5` 的 `polypythias/README.md` 与 `plots.ipynb` 全文读取。Notebook19格文字/代码全部读取，无存储输出。未运行上游Notebook。它提供汇总/绘图流程，不含完整MDL探针、HMM拟合、回归/相关实现。

Notebook使用外部HF评测JSON及self_consistency/inter_seed TSV；同任务/种子/规模/step取最新timestamp，缺失检查统计只是总唯一数量而非逐组合完整性。绘图可见median/q25/q75，step0直接传log轴须注意不可显示。training map使用预先算好的TSV，seed3/4硬编码异常分组，不是绘图脚本自己发现异常；shape表只有9个符号对10个seed需要修正或移除无必要的shape映射。数据、TSV、原始评测运行配置尚未阅读全文，不把可视化代码误称完整研究复现。

辅助环境已开始安装CPU PyTorch/Transformers供独立检查点实验，尚未在本条阅读记录中宣称得到任何实测模型结果。

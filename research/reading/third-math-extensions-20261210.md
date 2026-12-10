# 三个深入练习的依据与复算范围

本批对应[第三编原设计](../curriculum-foundations.md)第 14–16 项。PCA 的四对计数与混合模型的六个用时由本书构造。Beta 练习沿用[上批选读的两份 MIT 18.05 讲义](beta-counts-20261210.jsonl)。以下选读不计入 Datawhale 全文通读增量。

- 第 303 节采用 CS229 对中心化、单位方向和投影方差的解释。在同一数据上独立用协方差特征分解和薄 SVD 核投影矩阵，允许特征向量整体反号。总体分母为 4，两个特征值 4、1 对应奇异值 4、2。[Andrew Ng，Principal Components Analysis](https://cs229.stanford.edu/notes2020spring/cs229-notes10.pdf)
- 第 314 节对照 CS229 高斯混合讲义第 2–3 页 E/M 更新段。检查行责任度归一化、旧责任度和新均值在方差更新中的位置。本书额外设一维方差下界和一个权重上界，分别比较明显分离的初值、相同初值及迭代步数上限。[Andrew Ng，Mixtures of Gaussians and the EM algorithm](https://cs229.stanford.edu/notes_archive/cs229-notes7b.pdf)
- 凸优化部分选读 Boyd 与 Vandenberghe §5.5.3 关于 KKT 在凸问题中的充分性及严格可行条件。四张卡的权重子问题给出精确乘子 5/2。完整高斯混合用不同初始化可得到不同的固定点，子问题的最优性证明不推广到整个拟合。[Convex Optimization](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf#page=257)

Datawhale `math-for-ai` 固定提交 `8a73d6b3c037981f575b877c77b7c7eda9ea32cc`。本次将 PDF 与 Markdown 两份文件分别按 Git blob 核回原清单。PDF 共 518 页，本次只重新渲染、查看物理第 478 页的式 11.50–11.52，另核 Markdown 对应三行。初值 1/2、1/3、1/3 合计 7/6；终值 0.29、0.29、0.42 合计 1。等权重设与按原比例归一化会给出两种不同起点。先前已读的全 PDF 和第 11.2 节仍沿用原阅读范围。[固定 Markdown](https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch11/ch11_2.md) · [PDF 阅读记录](foundations-009.jsonl) · [原章节记录](foundations-005.jsonl)

PDF 的 SHA-256 为 `5ac6fe5f3bef09b211c0eecdaa6c528b0811ea5133a2c7a071cef647010ceb29`，Markdown 为 `b5fdefd29d8964f4cb9a195ddf42f1dd5555d547235ddbc4fcb0cb7b3ac236cf`。上游文件和页面裁图只用于核对。读者包保留本项目许可和来源说明，不包含讲义、裁图、依赖或模型权重。

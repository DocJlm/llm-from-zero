# 来源与改写说明

- Mistral 7B，arXiv:2310.06825 **v1**（9页）：https://arxiv.org/abs/2310.06825v1 。采用GQA、窗口、层间传播和缓存讨论；窗口W在本实验明确包含自身。
- Mixtral of Experts，arXiv:2401.04088 **v1**（13页含附录）：https://arxiv.org/abs/2401.04088v1 。采用每位置FFN的8选2、选中权重归一与路由统计的区分。Mixtral报告采用完整32K注意力，不能照搬7B滑窗。
- 7B发布日历史实现，提交 `85448190c8cecaa746e6153020fc7f80bc65b160`：https://github.com/mistralai/mistral-inference/tree/85448190c8cecaa746e6153020fc7f80bc65b160 。历史单文件prefill的 `diagonal=-W` 是W+1格反例；本包不调用它。
- Mixtral初始支持，提交 `eb3d6c271eedd52a30e9d2125c959b97a36d9f72`：https://github.com/mistralai/mistral-inference/tree/eb3d6c271eedd52a30e9d2125c959b97a36d9f72 。路由输出门、cache身份和长度预算核查的历史依据；不是训练源码或当前安装教程。

上游报告和采用实现的实际阅读范围，分别在项目 `research/reading/mistral-intake-v1.*` 与 `mistral-early-code-v1.*` 中记录。本批复用这些阅读，不新增论文或Datawhale通读信用。

本包全部Python、抽屉数据、有限算例和教学设计均为原创，未随包复制上游源码、图像、论文或权重。算法由已核读机制重新表达；数据规模、22符号词表、两层64宽度、训练与分布式对照是本书自行设计，不是Mistral的训练配方。小模型参数账和真实Mixtral参数账分别标注，不以矩阵数推断实测吞吐。

`DESIGN.md` 接续项目 `research/mistral-early-code-v1/teaching-design.md`。原设计保持不变；新增实施状态见设计文件开头。随机生成、解释评分、有限算术和未来神经训练四种执行范围分别记录。

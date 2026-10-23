# 来源与实际范围

- 方法问题来自[MaxProof报告v1](https://arxiv.org/abs/2606.13473v1)和[官方博客](https://www.minimax.io/blog/minimax-maxproof-math-proof-evolution)：生成/验证/修补/排序、保守聚合与候选池选择。累计71页文字和37页原图的范围见本项目research/reading/maxproof-outputs-v1.md。论文、原图及上游实现不进入本包。
- 博客与报告在修补接收、早停后候选集合和评分量纲上有差异；本包把两种最终选择配置显式命名，不宣称重建发布系统。
- 640个多项式/归纳题、受限证书内核、规则裁判、搜索/恢复代码及错误配方是本书原创教学实现。不同协议的标签、分数和规则输出不冒充MiniMax实测。
- 两个有限见证承接本书对附录的独立检查：五数相邻合并的失败/成功路径，以及4×4五矩形覆盖。它们是小算例，不复制完整比赛题解，不解决一般游戏或2025规模铺砖。
- 严格JSON、非覆盖输出与版本/SHA检查的工程约定沿用本项目先前实验。`proposal.py`用稠密系数生成，`kernel.py`用稀疏系数验证，另有直接整数代入；代入只作辅查，最终恒等式判定仍依精确符号规则。
- 本页所述规则核心仅用标准库。新增neural目录已有原创小模型训练与实际采样，采用Python3.13.7、numpy2.3.5、torch2.9.1的既有环境；短诊断范围见neural/README.md。没有使用MiniMax权重、生成API、GPU或付费服务，完整训练与GPU仍属可选设计。
- 神经实现定点核对[PyTorch 2.9 SDPA](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html)、[DDP](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)和[torch.load](https://docs.pytorch.org/docs/2.9/generated/torch.load.html)的采用段落。阅读范围和HTML快照下载403记录在research/proof-population-neural-v1/api-reading.md，不计全文通读。

规则模式按JSON词法单位计量预算；neural目录的在线搜索采用冻结词表，分列逻辑提示词、采样/评分输出与实际处理上下文token。PATCH/RANK适配是本书原创分工，来源和诊断范围见neural/ONLINE.md，不宣称重建原团队私有系统，也不把规则模式数字当作模型成本。

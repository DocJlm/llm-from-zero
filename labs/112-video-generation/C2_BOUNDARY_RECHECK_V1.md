# C207异常类型修正，保留首轮失败

首轮 `e6ed8a` 的八组中，七项有限检查通过；C207实际在所预期的 `torch.cat(recons, dim=2)` 空列表处停止，但PyTorch 2.9.1+cpu抛出的是 **ValueError**，不是规格预判的RuntimeError。首轮脚本、规格、输入和report原样保留，不能将首轮描述为8/8通过。

本次只复核C207，其他七项不重跑。依然调用相同来源的原decode_first_stage；只给1个latent位置，scale=0.7，无分批。预期ValueError、消息包含non-empty、first-stage decode调用为0。此例没有进入wrapper或decoder，使用一旦调用就报错的哨兵来明确这一边界。记录首轮报告SHA、原方法AST身份、本规格与复核脚本身份和异常栈。

这是预期输入边界异常的正确分类，不是模型推理功能成功，也不是修复上游。完整读者入口仍须另行设计帧数校验。

# 来源、原创范围与实际验证

- 算法来源：[MiniMax Sparse Attention v2](https://arxiv.org/abs/2606.13392v2)，30页文字、21页原图、14图6表19式已核；详research/reading/minimax-m3-primary-v1.md。
- 实现合同：[MSA固定提交80434d7](https://github.com/MiniMax-AI/MSA/tree/80434d7f67877c6570ca19cac444b84bc9855dac)。根/CuTe README与adapter先读；本批sparse_index_utils.py411行全文，interface.py2011行中的1–301、600–767、1221–1330定点读。不是完整CUDA源码审计。
- 实际接口要求cu_seqlens_k与page_table同时存在，分页布局为[num_pages,Hkv,page_size,D]、页等于块，输入BF16/FP8；与旧README不同。CPU只抽取两段已读元数据验证函数，一正四负通过，不调用GPU内核；这些上游函数不打包。
- 背景：[固定M3卡片/配置](https://huggingface.co/MiniMaxAI/MiniMax-M3/tree/f0e1c1e04d40177e4673a22097036854f536e9c0)、[固定M3.1卡片/配置](https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash/tree/9e7ebacac350497ad4a1272a2e817639bf11561c)。无需下载权重运行本实验。

本包世界、词表、规则检索、严格CSR、标量算例、微型decoder与检查程序为原创教学实现。没有复制作者模型权重、训练数据、图表或CUDA内核；不把作者结果标成本包实测。两视图来自同世界，程序键匹配不是学习出来的索引器。

实际检查记录区分标准库算术、程序控制和97280参数CPU诊断。PyTorch使用完整矩阵mask，不能测稀疏kernel加速；三步诊断及重放不等于完整训练。GPU/多卡/自由生成仍按training-design.md设计。

上游权重MiniMax Community、MSA自有代码MIT及其第三方声明分别适用；本包许可独立，不暗示上游背书。

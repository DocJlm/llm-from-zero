# 来源与修改范围

- [Cola v1论文](https://arxiv.org/abs/2605.06548v1)，A/B概率与密度估计，D/E风险、率失真和shift条件，G/H噪声与实验协议。书稿保留一般推论所需条件，不把解析反例当作原模型性能。
- [ByteDance-Seed/Cola-DLM固定源码](https://github.com/ByteDance-Seed/Cola-DLM/tree/7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c)，采用生成、mask、评分和必要训练入口的核读结论；本包不含上游实现、权重、PDF、图像或评测数据。官方软件保留其Apache-2.0及NOTICE要求，本包没有将其重新许可。
- [发布配置固定revision](https://huggingface.co/ByteDance-Seed/Cola-DLM/tree/c1eafdd9cfd8064aeb917d569ef70a075b353eed)，DiT块16、VAE块1、两处patch1。包内默认块4用于手算，不冒称发布配置或真实推理。

`analytic_checks.py`字节复用《零基础入门大模型》此前的原创`research/cola-primary-v1/mechanism-checks.py`，11组/49数值检查不新增论文阅读信用。原始结果在`analytic-reference.json`，验证时对数值用1e−11容差、对结构与其他字段精确比较，避免把平台数学库的末位差异误作实验失败；源码和输入仍核字节摘要，研究证据保留最初执行记录。

本包其余程序、符号、题册、严格预算/EOS合同和评分解析均为本书原创。可见性是公开机制的独立教学表达；种子编码、预算裁切、无效答案处理刻意采用明确合同，不声称与上游边界逐项相同。解析固定输出不代表语言能力，调用账本不代表实测速率。

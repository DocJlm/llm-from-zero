# 来源与原创边界

本实验独立编写64×64场景、8个点阵字符、指令协议、模型、连续目标、评分和恢复方案，不复制上游图片、权重或训练数据。上游源码快照不随实验包分发。

- HunyuanDiT：[固定代码](https://github.com/Tencent-Hunyuan/HunyuanDiT/tree/bf37693476a86e281006173ddd364debbb3c3624)，[论文v1](https://arxiv.org/abs/2405.08748v1)。用于双文本、QK、位置取整、参数化与评价口径讲解；本实验没有CLIP/mT5、v-prediction或learned sigma。
- Image2.1：[固定代码](https://github.com/Tencent-Hunyuan/HunyuanImage-2.1/tree/307df8801d176740dafb67b2872c831cb9362cf9)。用于字形条件与细化形状说明；本实验没有ByT5、Glyph权重、VAE帧重排或细化器。
- Image3.0：[固定代码](https://github.com/Tencent-Hunyuan/HunyuanImage-3.0/tree/6e9113a692a27a0751d82aba3b2015a876646c03)，[报告v3](https://arxiv.org/abs/2509.23951v3)。用于条件前缀、双向图像块、连续生成和缓存区分；本实验不实现MoE、文字规划、MeanFlow蒸馏或私有训练掩码。

原文/代码实际阅读范围和社区许可证身份见research/manifests/hunyuan-image-primary-v1.json、hunyuan-image-code-v1.json及对应阅读台账。源码中的接口问题留在维护资料，不照搬进原创实验。数学目标是明确的线性flow，采样只用原创Euler实现；不因借鉴机制而声称上游框架兼容或质量复现。

运行依赖只使用已有Python、NumPy、Pillow和PyTorch；保留各依赖原许可，不把它们打进数据包。没有第三方字体、模型下载或外部生成服务。

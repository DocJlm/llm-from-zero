# Lab100来源与原创范围

采用论文/代码阅读记录：

- [原始LLaVA论文](../../research/reading/multimodal-llava-paper-v1.md)与[早期实现](../../research/reading/multimodal-llava-code-v1.md)：线性投影、输入插入、视觉冻结、边界embedding及原始mask限制。
- [BLIP-2论文](../../research/reading/multimodal-blip2-paper-v1.md)与[实现修订](../../research/reading/multimodal-blip2-code-v1.md)：learned query、三种信息流、OPT/T5注入位置；早期freeze代码修订不隐去。
- [Flamingo主文](../../research/reading/multimodal-flamingo-main-v1.md)、[附录前批](../../research/reading/multimodal-flamingo-supplement-v1.md)、[附录完整续读](../../research/reading/multimodal-flamingo-supplement-v2.md)：latent-inclusive KV、两个tanh门、图像可见性与历史路径、原实现专有。
- [本节设计](../../research/reading/multimodal-connector-intake-design.md)：原创输入的选择和完整后续范围。

全部fixture为本项目给定数值/符号。未拷贝作者实现或图片；原始论文和上游源码保存在忽略目录，来源及版本校验值在research。NumPy处理器与标准库参考程序将分别原创实现。小实验删除的高维模块、FFW/归一化/预训练、真实tokenizer等必须保留范围说明，不能把缺省模块说成原模型不存在。

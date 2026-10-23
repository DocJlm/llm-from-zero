# 来源与原创改动

- [混元A13B固定报告](https://github.com/Tencent-Hunyuan/Hunyuan-A13B/blob/2798f3c8b6a69e0ce93950b0d2417203cf950fa0/report/Hunyuan_A13B_Technical_Report.pdf)：快慢模式、64选8专家与训练阶段背景。
- [七月Dense固定仓库](https://github.com/Tencent-Hunyuan/Hunyuan-7B/tree/49c25a00ec7e9cd57b9914408eecad9754c77462)：尺寸、显式头维、模板与finetune监督边界。
- [0124固定仓库](https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-7B-0124/tree/e79ba85e925e2d6ee7c8ffe4ca3228979af37645)：早期发布身份与现代版本的区别。
- [Transformers4.57.3原生Dense源码定位](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/hunyuan_v1_dense/modeling_hunyuan_v1_dense.py)、[原生MoE源码定位](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/hunyuan_v1_moe/modeling_hunyuan_v1_moe.py)：核查采用本地固定版本及SHA，完整范围在本书research台账。

`source-contracts.json`保留12当前和2历史配置的固定URL、revision、SHA与所采用的形状字段。其回归检查只验证元数据与算术，不重新运行原模型，也不代表256K能力已经在本实验测试。

本包的整数世界、文字解释器、双模式字节协议、模型、解析器和检查均为本书原创。文件与身份辅助函数及恢复流程沿用本书Lab145的原创建构并改造：267词元、成对样本、无容量丢弃TopK、逐层独立KV、固定RoPE、逐样本损失、独立答案与演算评分。没有复制上游完整模型源码、词表、权重或数据。源中的容量反例、默认头维问题和位置更新差异用于解释为何必须明确合同，不声称复现腾讯内部训练或服务。

第三方方法与依赖仍归各自作者及原许可。本项目没有腾讯、Hugging Face或Datawhale的官方背书。所有数字中的参考答案、受控夹具、公式估算与真实短运行在文件中分别注明。

数据v2修正了以错误声明字段区分重复初值的问题，改按a/b/c/d初值四元组去重后划分；相关训练、生成和评分重新执行。原v1源、数据、运行与包均保留为历史证据，最终采用范围另列。

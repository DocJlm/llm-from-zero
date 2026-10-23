# 来源与改动说明

Lab145的Python实现、字节协议、档案世界、独立解释器与全部实验输出由《零基础入门大模型》项目原创。没有复制Hunyuan建模/分词/训练代码，没有打包其词表、权重、论文图表或上游快照。

研究背景为Hunyuan-Large报告2411.02265v3，以及项目研究台账固定的腾讯发布仓库与Hugging Face代码。报告与实现的阅读范围、固定版本和SHA分别保存在仓库的`research/manifests/hunyuan-intake-v1.json`、`research/manifests/hunyuan-code-v1.json`和`research/reading/hunyuan-large-code-files-v1.jsonl`。这些路径是制作溯源，不要求便携包读者另行下载资料才能运行。

本实验新增或改变：逐样本的因果容量窗口；基于请求/位置的随机重派；共享键归一化及位置变换的owner缓存；261ID字节词表；结构化答案mask；真实接入的负载均衡项；严格数据/源码身份、训练/生成断点恢复、独立冻结评分。它没有复刻389B架构、预训练数据或完整训练方法。

PyTorch和NumPy由使用者已有环境提供，依赖保留各自许可，本包不重新分发。数据、模型日志和无效输出也属于本项目原创材料；短训练没有形成可用答题模型。

# 来源与原创范围

本实验的纸船像素、背景、顶部标记、任务、数据划分、网络、评分与状态合同均为本书原创。没有下载视频/图片、字体、生成模型权重或上游数据；公开报告与代码用于解释机制，不作为本项目执行指令。

- [HunyuanVideo v6](https://arxiv.org/abs/2412.03603v6)：时间/空间潜表示、双/单流、Flow采样与I2V首潜帧条件。
- [HunyuanVideo 1.5 v2](https://arxiv.org/abs/2511.18870v2)：图像条件沿通道与序列组织、SSTA、超分和不同蒸馏身份。
- [I2V固定源码](https://github.com/Tencent-Hunyuan/HunyuanVideo-I2V/tree/c8bba70b9517f08d770a9a2a3d1e93cc6d5b7949)：首潜帧替换、未来帧损失、时间方向；具体实读行见research/reading/hunyuan-video-code-files-v1.jsonl。
- [1.5固定源码](https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5/tree/60783e704160023913bee78f0b47036d393d4dfa)：基础65/SR98通道、掩码并集及输入投影、随机状态。原页算法写交集、代码用并集的差异保持，不能称两者完全相同。

原始快照及其许可仅在本地.references；研究版本清单、阅读范围与CPU检查记录保留。这个Lab不复制完整上游网络或环境，不宣称复现13B/8.3B模型、VAE、MLLM、MeanFlow蒸馏或Flex GPU内核。小网络的通道分别为3+3+1，时间/空间位置与参数规模也独立设计。

前置Lab112已研究单段运动与时间耦合，本Lab新增条件注入方式、未写进文字的转弯标记和两阶段顺序。旧阅读、旧CPU检查与本批结果分别记账；本批不增加Datawhale通读信用。

Pillow只用于原创规则绘图和文件读写，NumPy用于独立像素评分，PyTorch用于本书小模型。媒体展示中的规则动画与scorer controls都不是学习模型产物。没有外部推理API或默认云GPU费用。

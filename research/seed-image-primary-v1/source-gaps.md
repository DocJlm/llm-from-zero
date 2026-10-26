# 当前来源边界与待接资料

2026-10-27固定来源。四报告全文63页及5.0 Pro数据披露7页已读；5篇发布博客与3产品页只记可获取文字，网页图片/视频没有独立看核。报告页图实际看48页，不能把全部70页渲染当70页原图查看。

## 本批未解决的技术细节

- Seedream 3.0缺陷区域到latent损失/注意力的精确传播、归约方式；TF-IDF/检索采样权重；跨模态RoPE坐标全定义；分辨率shift函数。
- SeedEdit 3.0各专家奖励函数和符号、时间门槛、任务/标签张量与过滤阈值；完整训练数据、超参、可重放评测输入。
- Seedream 4.x的确切DiT结构/参数数、VAE压缩比；4.5同时扩模型/数据的单因素消融；DreamEval全部题目、裁判提示、逐样本分数和聚合权重。
- 5.0 Lite/Pro的完整技术架构、权重、训练配方和展示功能对应的可编辑文件/API合同。数据披露说明同架构及规模下界，不能填补这些缺口。

## 已核到的冲突需保留

1. Seedream 3博客奖励起点0.8B，报告1B；博客1K/3秒称端到端，报告明确排除PE。
2. SeedEdit 3博客可用率提升17.46%，报告38.4→56.1对应17.7个百分点；没有足够材料消去差异。
3. Seedream 4同一v3的HTML摘要1.8秒，PDF摘要1.4秒，均为2K且不含PE；正文超过10倍另注明FLOPs。
4. Seedream 4博客投机解码描述容易指向扩散采样，报告明确为PE；4报告多处图号及SeedEdit引用编号有误，以真正图示和已读原报告身份为准。

## 有界发现，未冒称不存在

本批以`Seedream 5.0 technical report site:arxiv.org`、官方Seed域同主题、`SeedEdit Seedream official code repository site:github.com/bytedance`做补充检索。未在已核官方入口取得完整5.0技术报告或本体推理权重，不据搜索未命中宣称全网不存在。第三方提示库、同名“official”账号与API包装器没有当官方实现。

检索新增[ByteDance OneReward](https://github.com/bytedance/OneReward)线索：官方仓库摘要提到多任务mask编辑和Seedream 3.0 Fill，并公开相关FLUX-Fill变体。当前仅搜索发现，README/论文/代码未通读、未下载/执行。后续若在专题采用Fill与通用指令编辑的区别，再固定该仓库与原报告；不能把FLUX衍生权重写成Seedream本体开放。

## 为正文深讲优先接的原文

以下URL来自已读报告参考文献，本批仍为发现状态：

- [Seedream 2.0](https://arxiv.org/abs/2503.07703)：补双语文本生成、Refiner、预测目标与3.0演进的历史基线。
- [RewardDance](https://arxiv.org/abs/2509.08826)：核生成式奖励的归一化/训练/评价，不能只据Yes token概述实现。
- [Hyper-BAGEL](https://arxiv.org/abs/2509.18824)：核PE投机与图像加速的分工，先对账旧BAGEL已采用路径，避免重做全仓库审计。
- [RayFlow](https://arxiv.org/abs/2503.07699)、[ADM](https://arxiv.org/abs/2507.18569)：只有正文要展开轨迹/对抗蒸馏时接关键机制，不能把概述编成可运行官方算法。

不把每篇参考文献都自动扩成必读项目；先明确本书实际采用的概念、公式与结论。其余Seed分支和其他家族继续按总计划推进。

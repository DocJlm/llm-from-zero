# A：沿用已保存的有限算例

1613写作过程中已经对九组问题做过有限检查。Lab109使用这些冻结结果，不通过再次运行增加实验次数，也不把研究检查改称完整图像模型复现。`a-evidence-v1.json`只保存路径、SHA与实际检查数量，原报告的环境、方法、失败和限制均保留。

| 报告 | 读者先核对的问题 | 实际边界 |
|---|---|---|
| latent-image-foundations-check-v1.json | 空间/元素/字节比、碰撞、潜尺度和观测引导符号 | 24项给定算术，没有学习生成分布 |
| latent-image-vae-cfg-check-v1.json | 高斯ELBO、重参数化、CFG尺度与幂分布反例 | 27项有限数值/枚举，没有训练VAE或CFG模型 |
| latent-image-vq-check-v1.json | 最近码、停止梯度、位数与重建FID边界 | 28项算术/局部梯度，不是Inception分数 |
| latent-image-implementation-check-v1.json | 原VQ梯度、感知/对抗损失归约与实现缺口 | 10项局部路径；第一次缺einops的失败记录另保留，未加载感知权重 |
| latent-image-training-check-v1.json | 后验sample/mode、尺度、冻结和DDIM时间表 | 10项小方法检查，未执行原训练入口 |
| latent-image-conditioning-check-v1.json | Q/K/V、mask、单条件、零初始化和条件包装 | 7项手工矩阵/小模块，未跑完整UNet |
| latent-image-guidance-check-v1.json | 分类器梯度、均值/噪声更新、clip与时间映射 | 7项有限路径，未跑生成模型 |
| latent-image-execution-check-v1.json | EMA调用时钟、dtype影子和worker分片 | 3项，手工改参数、mock worker，没有优化器/Trainer/DDP |
| latent-image-evaluation-check-v1.json | 条件交换、计数/几何、统计分母与条件多解 | 5项，未运行检测器、CLIP或图像FID |

总计121项是九份既有报告中的检查数，不是121次模型训练或121项独立模型质量实验。旧研究路径在`../../research/`。对应推导在候选正文第1—7节；不能只看通过数量而跳过每份报告的输入和范围。

后续B输入新增的评分器对照单列为“材料检查”，不混入这121项。完整A层读者运行入口如何整理，待第8节统筹；本文件没有声称已将九个研究脚本改造成统一教学CLI。

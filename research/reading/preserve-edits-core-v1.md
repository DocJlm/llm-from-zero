# 原创条件编辑Lab151：完整设计与核心制作

2026-10-24；父0a7f7022；Goal active。本批没有新增外部论文/源码阅读或Datawhale信用，使用已核混元图像机制设计原创实验。

完整设计位于labs/151-preserve-edits/training-design.md，冻结三组条件、原始场景/指令/连通划分、连续目标、全局损失分母、独立评分阈值、三种子完整预算、训练和生成恢复、CPU至8GPU与正式集成要求。它不缩小为仅纸面演示，下一步明确接真实小模型训练和可恢复生成。

当前512世界、4096像素身份、3584请求；train/val/test为402/53/57世界，所有源/目标/链式状态同组。独立oracle逐像素核4608物理图片、3584非空编辑、512链与跨split身份；样例24图和8字形已经实际查看。生成最后才写manifest；首次data-check提前启动失败，原日志保留，成功记录为data-check-v2。

原创模型155744参数，默认64×64/8patch/137位置/3层H64；51项数值检查通过，22次Editor入口（15full/4prefill/3cached）及1单独Attention，3autograd、0优化更新。只有1个full为默认尺寸，其余缩小模型；source梯度与差分、2DRoPE/attention独立参考、前缀依赖、缓存、padding、批量一致和noisy陈旧前缀反例都有具体结果。资源是形状/参数条件算术，不是峰值实测。

22项协议检查覆盖3584请求与非法输入、组件hash划分；11项评分检查包含全部3584 oracle/copy/white对照。oracle全过、copy保持全过却编辑/整图全0，white删除项512命中但整图全0。没有神经学习质量结果。包外重建与复跑的实际状态以package-v1.status.json和package-check.json为准，不把计划写成已成功。

下一按preserve-edits-core-v1/adoption-next.md接训练/生成恢复、文件级独立评分、真实读权限和完整包，再四正式页/两交互。正式仍337+7；所有旧实验/源/张量保持。无权重下载、依赖安装、GPU、推理API、新代理或费用；整书目标继续。

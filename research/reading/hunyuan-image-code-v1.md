# 混元图像采用源码阅读与小组件核对

2026-10-24，父94777751，Goal active。本批接续hunyuan-image-primary-v1，完成三篇候选采用的代码路径。没有新增论文、Datawhale或展示图的阅读信用。

获取35个固定GitHub Python文件，33全文、1部分、1未读。逐项范围、哈希和教学观察见[hunyuan-image-code-files-v1.jsonl](hunyuan-image-code-files-v1.jsonl)。DiT GaussianDiffusion只读列明5段；Image3可选Taylor缓存容器未读，不因下载而计已读。主干输出曾局部截断，补读后才落全文记录。

关键修订：77+256=333与填充分支；DiT先归一再旋转而Image3相反；坐标取整和共同平移条件；2.1原生32通道经重排到64再concat128；3.0论文训练洞与生成方块mask分开；7查询实际缓存更新；当前37分辨率；有效配置与命令文本不一定相同。

详细来源和限制见[adoption-contract.md](../hunyuan-image-code-v1/adoption-contract.md)。四个CPU结果共131检查，15次真实小神经组件顶层前向、9autograd、0优化器，均终态exit0。小ByT5映射器不是预训练编码器，小注意力不是完整生成器。tokenizer/encoder/VAE/pipeline/storage替身与有限重排adapter已披露。8与3+5 Euler恢复只用原创解析场，不称神经生成恢复。

三篇v2在`research/hunyuan-image-code-v1/candidates/`，各8节6题；旧候选、正式源、实验和张量保持。正式仍337内容+7导航。原创“改一格，留住其他格”只有方向，完整设计/实现/正式交互待续。

源快照在不提交的.references；许可证、HF配置身份沿用上一批。新增驱动仅执行明确已读定义，不复制上游源进Git、不加载权重。无新依赖/GPU/推理API/代理/费用。全部家族、17方向、Datawhale实际阅读与最终验收公开继续，局部通过不等于整书完成。

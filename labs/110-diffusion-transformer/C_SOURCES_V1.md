# C采用来源与修改边界

完整可核身份在[c-sources-v1.json](c-sources-v1.json)，实际阅读与未读边界在[来源记录](../../research/reading/multimodal-dit-c-sources-v1.md)及其ledger。上游快照不提交，本仓库没有附带预训练权重、ImageNet图集或Inception图。

- [DiT作者仓库](https://github.com/facebookresearch/DiT/tree/ed81ce2229091fd4ecc9a223645f95cf379d582b)：保留原模型/扩散实现，H为选定依赖的移植配置与观测包装，P增加按ID确定的随机输入和受控CFG/采样器对照；不修改缓存源。CC BY-NC4.0原文见[许可](licenses/DiT-CC-BY-NC-4.0.txt)。
- [guided-diffusion评测器](https://github.com/openai/guided-diffusion/tree/22e0df8183507e13a7813f8d38d51b072ca1e67c/evaluations)：采用其五指标和参考入口；有限核查如需运行函数，从固定缓存按名称提取，保留范围，不运行模型下载入口。MIT原文见[许可](licenses/guided-diffusion-MIT.txt)。
- [diffusers v0.35.2](https://github.com/huggingface/diffusers/tree/b71269675ec1b85193107a691dd35c308e46f0a5)：采用明确AutoencoderKL config、decoder、旧attention键改名与选定注意力路径。只核所列范围，不声称整库审阅；Apache2原文见[许可](licenses/diffusers-Apache-2.0.txt)。
- [VAE EMA](https://huggingface.co/stabilityai/sd-vae-ft-ema/tree/f04b2c4b98319346dad8c65879f680b1997b204a)、[VAE MSE](https://huggingface.co/stabilityai/sd-vae-ft-mse/tree/31f26fdeee1355a5c34592e401dd41e45d25a493)：模型卡标MIT，配置/元数据只用于固定实验输入；模型正文尚未下载，六幅卡图未查看，不把软件许可概括成所有训练图像均可再分发。
- [Keras类别映射来源](https://github.com/keras-team/keras/blob/15fdc4ed5f28722ef49c757f71c83dd387e70e7c/keras/src/applications/imagenet_utils.py)：只读类别资源URL和发布MD5，采用八个作者demo的ID/WNID/名称并记录旧LDM两项冲突；其余类别没有人工通读信用。

所有新增中文实验设计、作业矩阵、输入命名与审计包装由本项目编写。已执行的只有标明的来源获取、元数据核查和有限机制检查；论文历史分数不改写成本项目成绩。完整模型运行前必须另存实际环境、资产hash、任何源码改动及结果。

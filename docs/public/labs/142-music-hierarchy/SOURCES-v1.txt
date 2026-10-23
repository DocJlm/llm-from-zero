# 来源、复用与范围

- Music3模型：[固定HF fbdf52fb](https://huggingface.co/MiniMaxAI/MiniMax-Music3/tree/fbdf52fbaaca799592917417eb05f1899f1255ec)。模型卡、配置、许可和实际阅读范围见research/reading/minimax-music3-primary-v1.md。未下载权重。
- 所选端口：[Diffusers d035dcd7](https://github.com/huggingface/diffusers/tree/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_music3)。八层深度、25Hz帧、连续状态融合、200/100窗口、172传递和86/258裁切来自已读执行路径；本包参考为独立实现，不包含上游源码。
- 原创数据、码本拟合、数值模型、程序波形与示例均为教学材料。短动机由程序直接定义，不引用第三方歌曲、录音或人声。拟合的原创数值码本随包保存，神经模型检查点及上游权重不入包。
- I/O严格类型与检查点验证复用本项目Lab141的既有实现，并适配为两种独立模型；保留先验证再修改、RNG身份和优化器深复制。AR/Flow拓扑和数据特征为本实验原创。
- 微型模型与Music3的差别：固定长度、数值条件、无生产KV缓存、无预备迭代/EOS预测、无CFG、8kHz程序声码器；这些生产规则在A算术中单独解释，不能把小模型称为Music3复现。
- 原版Music3研究574项是带明确替身的上游函数检查；本包实际神经模型检查使用原创145864/76785参数网络。码本拟合、有限梯度恢复、短采样与完整训练/听评分开记录，不能把任一层通过扩大为另一层通过。
- 新WAV仅完成程序解码与数值检查，没有写成已实际试听。旧Lab114 B音频用户确认不充作本包听评证据。

本包遵循项目CC BY-NC-SA4.0。Music3权重社区许可、Diffusers Apache2.0和其他组件许可分别保留其边界，不暗示原作者背书。

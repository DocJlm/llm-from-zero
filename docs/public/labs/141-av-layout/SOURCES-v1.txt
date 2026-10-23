# 来源、许可与实际范围

- H3固定模型：[MiniMaxAI/MiniMax-H3，42ed227e](https://huggingface.co/MiniMaxAI/MiniMax-H3/tree/42ed227ee7df40d41602854ae760620d6eb651fe)。H3模型卡/配置/许可及五张历史/架构图的实际阅读见research/reading/minimax-h3-primary-v1.md。
- 采用实现：[Diffusers0.40.0，d035dcd7](https://github.com/huggingface/diffusers/tree/d035dcd7cc7c88e0a154609b62887d50bba9fdc2)。本批完整读before_encoder.py518行与references.py318行，新增读Ref2VA编码378–760、布局/条件/时间454–1247行；前批已有范围单独对账。没有把整个Diffusers或H3模型实现标成通读。
- 研究侧AST隔离执行原布局、素材规范化、编号和时间函数，使用小画布、框架状态接线及字符分词器替身。231项检查不包含真实Qwen/VAE前向、异采样率音频重采样、文件视频解码、GPU或H3生成。
- 本包worlds、布局数学参考、微型网络、诊断、训练/特征采样入口和素材渲染为原创教学实现。没有复制上游源码到便携包。H3参考视觉条件的.999与音频参考的1在数学参考中保留；微型网络特意简化为干净条件，不声称复刻H3。
- 微型模型最终诊断每次16前向/11反向/6更新，最长连续3步；恢复含真实优化器/RNG/dropout。旧版共享优化器状态问题有两步实际对照，修复为载入前深复制；原失败范围不抹去。
- PNG/WAV是程序构造输入；音频仅数字校验，没有把它或官方演示写成已实际听辨。用户已确认的旧B材料音频不作为本包听评证据。

本包采用项目CC BY-NC-SA4.0。参考的Diffusers实现为Apache2.0，H3权重为其社区许可，其他组件各有许可；各自独立，不暗示上游团队背书。没有上游快照、第三方音乐/人声、模型权重、依赖或凭据进入便携包。

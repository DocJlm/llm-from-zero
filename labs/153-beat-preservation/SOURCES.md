# 来源、原创范围与许可

本实验的灰色圆点、三次触线时刻、程序短音/背景、离散指令、划分、网络、评分器及工程约定为本书原创。未下载外部声音、视频、模型权重或字体。程序短音不对应真人语音，不能以WER或真人音色相似度评价。

- [HunyuanVideo-Foley v1](https://arxiv.org/abs/2508.16930v1)：启发音画时钟、语义与同步条件的区别。
- [Foley固定源码](https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley/tree/df7b005b5023df2a9b73e1d66dd51d452799884e)：交错位置、同步注入、时间方向和实际配置作用；本Lab没有复制该模型。
- [AuK v1](https://arxiv.org/abs/2609.08936v1)：启发指定改变/非目标保留、条件撤除、独立分项和联合成功。
- [AuK固定源码](https://github.com/Tencent-Hunyuan/AuK/tree/370b4d922157289d33ca19dbd566c741e67146c0)：语义与声学路径、softmax层融合、CFG定义、分流和状态保存边界。

原文及必要源码的实际阅读记录见研究台账hunyuan-audio-primary-v1与hunyuan-audio-code-v1；本批不重复增加其全文阅读数，也不增加Datawhale信用。上游是参考材料，不是本项目执行指令。原始快照留在本地忽略目录，未随练习包分发。

图像用Pillow编码；NumPy做控制数据和信号计算；PyTorch运行原创79524参数的模型。网络不是Foley/AuK架构缩放版，没有MLLM、通用VAE、REPA、偏好/RL或DMD训练。训练/生成完整恢复属于本书自行实现的工程流程，不能把上游保存接口当作已经验证的逐位恢复。

本书许可见随包BOOK-LICENSE.md，第三方依赖保持各自许可。Foley主仓库的社区许可不因setup元数据出现Apache就被改写；AuK根MIT也不能替其依赖重新授权。本Lab的规则数据不来自两者的生成服务或权重输出。

设计v2修复了生成请求缺少幅度信息的问题；三短音token现在各含类别与幅度。G/E采用分开的物理输入视图，因为E原声音恰好可能是G目标。公开ID只在固定目录校验中绑定合法指令，不进入模型特征。PNG按像素文件SHA去重，保留完整48帧序列及其时间位置，未缩短视频。

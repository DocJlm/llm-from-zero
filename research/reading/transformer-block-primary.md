# 605/606 原始资料有界阅读记录

日期：2026-09-20。用途：残差/归一化/FFN与完整decoder主线。没有开展另一个模型家族调查。本记录仅证明下列实际范围；获取全文、提取页面和渲染都不自动计为阅读。

## 与已交付内容的衔接

已复核`research/curriculum-foundations.md`相关目录、第四编实际页面与第六编601—604。405已推导GELU、解释初始化；403已有多路梯度相加；410已讲BatchNorm运行统计。本批在605用链接承接这些基础，新增逐token归一化轴、残差和Pre/Post-Norm；606才把完整网络接起来。没有重复第四编完整训练循环，也没有提前塞入第七编的数据流水线或优化器训练配方。

新增草稿ID：`course-residual-normalization-ffn`（605）、`course-decoder-block`（606）。预期目标路径分别为`docs/zh-cn/course/06-transformer/residual-normalization-ffn.md`与`decoder-block.md`；由root审校集成，本代理不修改docs。

## 1. Layer Normalization v1（14页，partial）

URL：<https://arxiv.org/pdf/1607.06450v1>。SHA见`research/manifests/transformer-block-layernorm-v1.json`。

- 实际文字范围：物理1—4页完整读取。物理2页图像查看，核公式1—3的排版。其余页面图像没有查看；物理5—14页未读。
- p2式3沿同一层的隐藏单元计算均值与标准差，分母为H。不同样本有不同统计量，mini-batch大小不改变这一计算。p3按RNN每时间步各算统计量，gain/bias跨时间步共享。
- p3/4关于缩放不变性在理论公式中省略eps，应注意正缩放条件。正文不照抄“任何缩放不变”的泛化。现代工程公式由PyTorch2.8文档补充eps与最后维约定。
- p4开始黎曼几何分析，但只读到本页末尾，未完成5.2.1，不能记完整梯度/几何理论精读。本文不采用后续实验中的速度结论。
- 教学采用：三维向量手算、统计量和参数区别、每token最后维，以及LayerNorm不维护running统计。原文内部协变量偏移动机是作者当时解释，正文不将其作为唯一已证实机制。

## 2. RMSNorm v1（14页，partial）

URL：<https://arxiv.org/pdf/1910.07467v1>。文字物理1—4页全读，图像3、4页查看。未读5—14页，没有复核全部实验/附录。图1仅文本与说明读到，未查看其图像。

- 第3节式2/3先重述LN，第4节式4去中心化，仅RMS重缩放。一般神经网络式5仍带后续bias/activation；“常用RMSNorm模块无bias”必须归到具体工程实现，不误称原论文所有网络均无bias。
- 式6写RMS(alpha x)=alpha RMS(x)，这里严格应为abs(alpha)，原文随后的不变性推导需正缩放。带eps时正缩放不变也仅近似。605正文明确两个边界，测试负数和大eps反例。
- 第4.2节梯度分析仅读到p4引言，未读实际推导；不声称完成RMSNorm梯度论文通读。
- p1—2提到7%—64%速度范围，但未读取实验硬件/配置，不采用该数值为课程资源或性能结论。正文只陈述省掉中心化改变计算，实际速度需测。
- 教学采用：同一输入的LN/RMS结果、加常数后差异、C与2C参数数目需要绑定具体有无偏移设置。

## 3. Pre-LN/Post-LN研究 v1（17页，partial）

URL：<https://arxiv.org/pdf/2002.04745v1>。文字物理1—5页读取；首次并发输出发生截断，已单独重读2—4页补齐。图像2、4、5页查看。未读物理6—17页及后续理论证明与实验。

- 图1与表1核顺序：Post-LN在残差加法后LN；Pre-LN在注意力/FFN之前LN，并在堆叠末端另加final LN。
- 表1的Pre-LN FFN作用于第二次归一化的当前残差流；不能把两条子分支都输入同一个最初X，除非明确采用其他架构。
- 图2在IWSLT14 De-En比较Adam/SGD和不同warmup，不能泛化为所有现代模型可取消warmup。理论p5简化为单头、全d×d、Q/K零初始化、其他高斯假设；注意定理表达的是带条件的高概率上界，不是任何参数状态的梯度下界。
- 原文背景关于若干具体预训练模型的Post-LN归类没有在本批逐家验证，不采用该背景归类。
- 教学采用：零子分支反例区分计算图，残差主路与final norm的位置；正文仅有限描述初始化研究，不宣称复现论文训练结果。

## 4. Identity Mappings in Deep Residual Networks v3（15页，partial）

URL：<https://arxiv.org/pdf/1603.05027v3>。物理1—4页文字全读，图像2、3页查看。物理5—15页未读。

- p3式3—5在skip和加法后变换都为恒等时展开前向和梯度直接项。脚注明确变宽/下采样unit不严格适用推导。
- p4原文说mini-batch上恰好抵消不太可能，而不是数学上绝不可能。605使用F(x)=-x给出确切抵消反例，避免“残差梯度至少1”的误讲。
- p2图1区分原版/预激活的视觉残差unit，不能将其全部细节直接映射成语言Transformer。仅采用恒等路径的分析思路；不引入CIFAR结果为语言模型性能证据。
- p4式7/8的skip缩放乘积能解释非恒等跳线为何再次引入梯度连乘，但605只讲必要的I+J_F入口，不提前扩展深度缩放配方。

## 5. GLU Variants Improve Transformer v1（5页，full_text_read）

URL：<https://arxiv.org/pdf/2002.05202v1>。物理1—5页文字和全部页面图像都看完，包含表1—4、脚注、结论与参考文献。无独立附录。没有点击并阅读全文参考文献。

- 式1为原FFN带bias，随后T5式实验省略bias；SwiGLU的式6有三个矩阵，逐元素乘而非矩阵乘。Swish beta=1对应SiLU。
- 为匹配参数/计算，普通FFN dff3072，门控版本2048，而不是都设同样中间宽度。模型编码器/解码器各12层，dmodel768，12头、dk=dv64。
- 表1是held-out log-perplexity，524288步：ReLU1.677，GELU1.679，GEGLU1.633，SwiGLU1.636。不能把表中数值当PPL本身；本批正文不搬用这些结果数值，仅说具体任务下有改善证据。
- 65536步短训练每种跑4次，以估计波动；长训练不是同样4次重复证明。C4 span filling，不是纯decoder next-token；预训练不使用dropout，微调0.1，embed冻结、131072步、任务混合一次微调，逐任务选记录checkpoint最优dev值。与T5原表比较同时有配方差异。
- 表2 GLUE平均ReGLU84.67高于SwiGLU84.36；表3 SuperGLUE SwiGLU74.56最高；表4 SQuAD F1 ReGLU91.18、GEGLU91.12、SwiGLU91.03，不是每任务SwiGLU第一。
- 教学采用：门控支路不是0—1概率；三矩阵预算及2/3宽度；把任务/预算/配方条件放进证据解释。没有以一句“门控更强”替代条件。

## 6. nanoGPT固定源码（partial，前204行）

固定提交`3adf61e154c3fe3fca428ad6bc3818b27a3b8291`，模型文件SHA`7c01703240dbec5d554527dc666e35b3df8391d0b117fddc07afcf325a21d11c`。本批重新全文读第1—204行，与601—604部分重合，标明复核不重复计独立正文。205行以后本批未读，不声称完整项目复现。

- 自定义LN用eps1e-5；注释关于不支持bias=False是旧版本背景，不能覆盖PyTorch2.8接口。
- 第29—77行QKV投影、形状、SDPA/显式回退、输出投影。存在SDPA API不代表当前设备必定跑FlashAttention CUDA kernel；606不重复旧注释的过强表达。
- 第78—106行MLP用nn.GELU默认exact，4C隐藏、回投影和dropout；Block两次Pre-Norm残差。
- 第118—168行wte/wpe、ModuleList、final norm、共享head/wte；一般normal std.02，c_proj另按sqrt(2L)缩放。Lab28不复制这个初始化配方，明确自定.1。
- 第170—193行调用者提供已错位targets；没有内部再次shift；ignore=-1。无targets时只投影最后位置。Lab28使用-100、全位置输出并验证无有效token错误，不能说两份接口完全相同。
- 第195—204行crop只缩短配置、位置表和回退mask，不是扩展上下文的训练方法。

## 7. PyTorch2.8 API正文（两篇 full_text_read，限API文章）

已通过官方网页全文读取LayerNorm主文章（签名至示例）和RMSNorm主文章（签名至reset_parameters条目），HTML缓存并锁SHA。导航、同站其他文章和底层C++ kernel未通读，未按“整站”记。

- LN均值/方差跨normalized_shape指定的末尾维，方差biased estimator；训练/推理均当前输入统计。默认eps1e-5、elementwise_affine=True、bias=True。
- RMSNorm的eps=None对应输入dtype的finfo.eps。默认只有可训练weight，没有bias。两种模块对照必须显式相同eps。
- 已有本地环境只读核Python3.12.10与torch2.8.0+cpu，没有安装或切换共享环境。Lab28实际以该解释器执行，API行为用手算检查，不声称已读其底层kernel。

## 8. 原Attention资料复用范围

本批没有重新计Attention v7通读。此前`multihead-position-primary.md`记录v7物理3—6、8—9页文字/图像；其中3.1—3.5节支持原模型为encoder-decoder、FFN/位置/残差的结构对照。缓存与SHA继续引用原有manifest，文件未修改。605606的原创架构与原始论文Post-Norm/ReLU译码结构明确区分。

## 实验与采用边界

Lab28是原创PyTorch CPU微型模型，七个手工词符，两个原始短序列，未训练。24项实际测试通过；数值见`labs/28-transformer-block/validation/default/report.json`。归一化手算、错误时间轴反例、残差抵消、完整前后向因果性和一个参数有限差分为独立验证。参数1936/1880来自明确配置与逐项清单，没有测GPU性能或训练收敛。

本批仍未读LN/RMS/PreLN/残差论文其余范围，状态保留partial。这些剩余论文页不伪装成已完成整套论文带读；当前主线只采用已经复核的方法定义与条件。原Datawhale余项阅读队列保留原路径，未撤销。

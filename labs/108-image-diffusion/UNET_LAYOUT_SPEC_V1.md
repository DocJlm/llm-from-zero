# DDPM CIFAR10 U-Net的形状与参数算表

这是从固定源码声明推导的整数/形状算术，不创建真实TensorFlow变量、不执行卷积或网络、不测显存。原A1与其结果不重跑。本工具为第5节解释提供逐模块/逐变量清单，不代替后续B/C/D完整实验。

固定采用hojonathanho/diffusion的`1e0dceb3b3495bbe19116a5e1b3596cd0706c543`：run_cifar的输入32×32×3、base128、倍率[1,2,2,2]、每层2下行残差块、attention分辨率16、固定方差输出3。每层上行多一个残差块，中间2残差块夹一个attention；最近邻上采样之后接3×3卷积。没有类/文本条件。

GroupNorm按TensorFlow1.15固定`590d6eef7e91a6a7392c8ffffb7b58f2e0c8bc6b`：groups32，NHWC，gamma/beta各[C]，epsilon1e−6；只采用group_norm函数及文件头，不算完整TensorFlow源码阅读。DDPM的`normalize`未直接使用temb，时间投影另加到卷积特征。

输入`unet-layout-input-v1.json`将模型配置、人工列明的22个残差块通道对、6个attention以及12个skip形状固定。计算器只根据config构建清单；参考字段仅在完整构建后独立求和/比较。所有参数以各自唯一名称和shape计数，不因同一网络被调用1000次而重复。GroupNorm为2C，3×3卷积为9CiCo+Co，dense为CiCo+Co，1×1通道投影为CiCo+Co。可学习方差输出6仅作为head差分算例，不运行训练。

列出shape账本、参数类别/阶段/总数，逐个skip的推入/弹出匹配，attention投影/score形状，以及给定B=1/16/128的稠密float32存储。缓存12个skip和保留全部score分别是明确假设的存储量，不能相加冒充实际峰值；不含其他反向张量、卷积工作区、临时副本和分配器。模型状态示例只在权重/梯度/Adam两矩/EMA各一份float32时用20P字节。

时间嵌入仅用标准库计算给定索引0/1/999的128维sin/cos值；其512维MLP只计参数，不执行。GroupNorm小例是本书另外指定的1×1×4、2组数组，展示均值/方差/常量组边界，明确不是原128通道模型的一次前向。

`--out`须不存在。输出保存输入与本计算器/合同副本、结果和校验记录；先明确算术范围，再标记计算成功，不使用“模型已通过”措辞。

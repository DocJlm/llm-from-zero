# H3 时间分块，为什么 8 秒正好对齐

2026-12-09。下一篇原文带读的研究记录。承接[已有来源说明](../minimax-h3-primary-v1/source-findings.md)，本批新增[固定视频 VAE 源码清单](../manifests/h3-duration-grid-20261209.json)。没有新增正式带读页。

## 读者首先看到的是两个范围

[固定模型卡](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/README.md)通用规格为 4 至 15 秒、每秒 24 帧。本轮重核规格行。固定 Diffusers 入口使用[整数帧对齐](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/modular_pipeline.py#L97-L132)，随后在[准备布局时检查对齐后的时长](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/before_denoise.py#L397-L401)。上限与下限来自同提交组件属性。仅重核上述函数、属性和调用点，保留原来的模块阅读范围。

把请求帧数记成 R，把允许的对齐长度写成 F = 17n + 5。先满足 120 ≤ F ≤ 360，得到 7 ≤ n ≤ 20。固定一个 F 时，能向上取到它的整数输入为 F−16 至 F，包含两个端点。总共 14 个区间，每段 17 个输入。于是受理范围为 108 至 345，一共 238 个整数。若错误地先用 120 至 360 检查请求，就会误拒 108 至 119，误收 346 至 360。

把这道题倒过来问，哪些长度 F 能被 24 整除？17 乘以 17 除以 24 余 1，于是 n 除以 24 要余 11。在 7 至 20 中只有 11 符合，得到 192 帧，也就是 8 秒。注意 F 恰好是 192 的请求有 17 个，从 176 到 192。若本来就要求整数秒且不想补帧，请求本身还要能被 24 整除。这个结论没有计入任何前端后续裁切或重采样。

[独立算术](../first-edition-review/h3-duration-grid.py)从输出反推输入，另用闭式向上取整遍历 1 至 400。结果与[之前真实执行过的 10 个入口用例](../minimax-h3-primary-v1/duration-entry-check.json)对齐，保留[14 段边界与整数秒请求结果](../first-edition-review/h3-duration-grid.json)。请求时长、对齐长度、潜在长度应分栏。

## 先看循环外面有没有切片

只读视频 VAE 文件第 1 至 14、478 至 500、541 至 605、667 至 686、710 至 853 行以及其余少量检索命中行。[配置](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/vae/config.json)的时间因子相乘是 4。[构造函数](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/autoencoders/autoencoder_kl_minimax_h3.py#L593-L599)给出每块 17 帧、向上取整后 5 个潜在位置、前置填充 3 帧、重叠 2 个潜在位置，对应 5 个像素帧的重叠。

[编码与解码](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/autoencoders/autoencoder_kl_minimax_h3.py#L765-L842)有两处容易误读。第 771 行注释示意用了整除，真正的每块潜在位置数使用向上取整。第 797 行注释若理解成对每块分别去尾，会得到错误的长度。第 782 至 790 行先拼接全部块，最后才从整个序列末尾裁掉 3 个位置。单帧在第 776 至 777 行单独返回。

以请求 240 帧为例，对齐后 243 帧。编码时再重复末帧补 12 帧，分成 15 块。先有 15 × 5 个位置，最后保留 72 个。若逐块去尾会得到 30 个。解码每次取 7 个潜在位置，起点每次前进 5 个。按时间投影宽度 4，一次展开 28 帧，前 20 和后 8 帧分别去掉前导 3 帧，得到 17 与 5。上一块的尾部与下一块的开头融合，最后只多留一段 5 帧。14 × 17 + 5 还原为 243。

## 实际执行范围

[隔离检查](../first-edition-review/h3-duration-grid-chunks.py)先对照脚本中写死的文件摘要与行号，再仅提取 `_encode`、`_decode` 和 `_blend`。使用 PyTorch CPU 零张量，每个空间维度只占一格。编码和解码网络用按已知压缩规则改变时间长度的计数函数代替。这样能查出循环次数、拼接先后、重复填充、尾部裁切与重叠处理，但不能独立证明实际神经网络的每块输出形状，更不能判断视觉连续性或质量。

[本次记录](../first-edition-review/h3-duration-grid-chunks.json)的 14 个对齐长度都能还原，另核单帧和整 17 帧编码的不同路径。未加载上游权重、导入完整框架、创建视频、使用托管接口或调用 GPU。源码 Apache-2.0 与模型权重条款分开。上游文件留在忽略目录。

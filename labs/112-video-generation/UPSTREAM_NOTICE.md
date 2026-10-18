# SVD有限源码检查的来源

C1动态读取本地缓存中指定AST定义，来源为 [Stability-AI/generative-models](https://github.com/Stability-AI/generative-models/tree/e8cd657656fa5d61688191730d0e03242bf4ed44)。缓存和上游源码不提交到本项目。检查保留原函数体，使用缩小的随机配置、固定权重算子和明确替代的依赖；这些修改范围在C1规格与运行报告中列出。

代码的 [LICENSE-CODE](https://github.com/Stability-AI/generative-models/blob/e8cd657656fa5d61688191730d0e03242bf4ed44/LICENSE-CODE) 为MIT，版权归Stability AI，2023。模型另有 [LICENSE-SVD](https://github.com/Stability-AI/generative-models/blob/e8cd657656fa5d61688191730d0e03242bf4ed44/model_licenses/LICENSE-SVD)，不由代码的MIT许可替代。没有在此分发模型或宣称获得其他许可。

以下保留代码许可声明，适用于所采用源码：

MIT License

Copyright (c) 2023 Stability AI

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## CogVideoX有限源码检查

C2采用 [zai-org/CogVideo固定提交](https://github.com/zai-org/CogVideo/tree/7a1af7154511e0ce4e4be8d62faa8c5e5a3532d2) 中已实际阅读的定义，来源行范围、完整文件SHA与实际AST节点保存在研究台账和运行报告。上游函数语句未修改；缩小随机网络、受控权重、size1分布式查询替代和记录父类等实验适配已在 [C2规格](C2_COG_TEMPORAL_SPEC_V1.md) 中逐项声明。上游源码仍只在不提交的.references缓存里。

代码为Apache License 2.0，归属 `Copyright 2024 CogVideo Model Team @ Zhipu AI`。本目录保留原始完整许可字节：[LICENSE-COG-APACHE-2.0.txt](LICENSE-COG-APACHE-2.0.txt)。README对2B和5B模型使用不同许可说明，本批未下载、加载或分发任何模型权重，也没有把代码许可扩展为所有模型的许可。论文图像、视频和全文快照仅用于本地阅读，没有复制进课程或发行包。

C3沿用相同固定提交和代码许可，实际提取范围见运行报告；基础Mixin、依赖工厂、toy网络、文本嵌入、size1并行查询与广播等替代见 [C3规格](C3_CONDITIONING_SPEC_V1.md)。没有在本项目复制SAT或T5完整实现。B两版数据生成器与像素审计为本项目原创，方块图像由规则绘制，不来自上游论文样图或模型输出。

## Self Forcing有限源码检查

R06/R07采用 [guandeh17/Self-Forcing固定提交](https://github.com/guandeh17/Self-Forcing/tree/33593df3e81fa3ec10239271dd2c100facac6de1) 的FlowMatchScheduler、flow预测转换、CausalWanSelfAttention及causal_rope_apply，共三个来源文件、四个AST定义。完整文件身份与节点字节摘要在首轮报告中记录；上游函数体保留，快照只存在不提交的.references目录。

修改范围是执行环境与依赖：缩小成一层一头的两槽缓存，采用恒等投影、不启用QK归一化，并用明确的CPU缩放点积softmax替代外部注意力核。R07另将实例的注意力窗口设为2以检查驱逐边界。没有执行原CUDA Flash/Flex内核、完整Wan模型或训练入口。其余R检查是本项目的解析/标量教学例，不归为上游模型运行。细节见 [R规格](R_CONTINUATION_SPEC_V1.md)。

保留上游Apache License 2.0原始完整字节：[LICENSE-SELF-FORCING-APACHE-2.0.txt](LICENSE-SELF-FORCING-APACHE-2.0.txt)。上游许可附录使用字面版权占位符，本项目不代填年份或版权人。源仓库归属通过上述固定链接保留；代码许可不替代Wan及其他模型权重的许可，本批没有下载或分发权重。论文和网页图像只用于本地阅读，没有作为本书原创图片或实验结果发布。

## CogVideoX SAT v1.0采用路径

C4采用官方[v1.0提交4aebdb4](https://github.com/zai-org/CogVideo/tree/4aebdb4b661d351f35c329d8433dfce3b3929907)。该提交的代码LICENSE与已保存的LICENSE-COG-APACHE-2.0.txt逐字节相同。原版模型参数另见[固定MODEL_LICENSE](https://github.com/zai-org/CogVideo/blob/4aebdb4b661d351f35c329d8433dfce3b3929907/MODEL_LICENSE)，本项目未下载或分发模型。

原AST定义与采样入口选定语句保留；C4的小卷积、双Upsample代替完整VAE、记录编码器、常值/线性预测替身与白名单依赖替代在规格和报告中明示。首轮脚手架遗漏常量的失败原样保留，限定复核不修改上游。c_release_interfaces_v1.py为本项目的显式几何预处理与进度CFG适配；派生sampler仍使用原solver更新，但denoise/CFG政策改变，不应归属为上游官方修复或模型质量结果。

## FVD/VBench评价来源

本批阅读[google-research固定提交](https://github.com/google-research/google-research/tree/3ef52111c1fabc301880818f5a547570e926a76b/frechet_video_distance)的FVD调用层，没有在E执行其TensorFlow/TF-GAN/I3D模型；高斯距离帮助函数是本项目原创代数例。来源文件保留Google Research Authors版权头于本地缓存，代码根许可完整字节另存[LICENSE-FVD-APACHE-2.0.txt](LICENSE-FVD-APACHE-2.0.txt)。

E按白名单动态提取[VBench固定提交](https://github.com/Vchitect/VBench/tree/fd18b3d055cb0fc6f066ca90fe2c3c8cbb698490)的7文件、22个AST节点（15定义与7常量），原函数体保持，文本快照不提交。人工帧/特征/光流/检测标签、恒等模型、模拟rank汇总及未运行的依赖在规格明确；首轮报告器失败后只修JSON标量转换，未改上游。项目归属与固定路径保存在manifest和报告，许可完整字节见[LICENSE-VBENCH-APACHE-2.0.txt](LICENSE-VBENCH-APACHE-2.0.txt)。根LICENSE附录的字面年份/姓名占位符不代填；两仓库许可空白等价，字节SHA分别保存。

代码许可不等于I3D、DINO、CLIP、RAFT、AMT、GRiT、MUSIQ等模型或训练数据的许可。本批没有下载或分发它们的权重，不执行排行榜提交。论文原图/全文仅本地阅读；本章使用原创文字、公式与人工控制例，不把作者视频或原实验分数称为本项目结果。

## B完整实验与C原创输入

b_flow_experiment_v1.py、b_design_probe_v1.py和c_job_plan_v1.py为本项目原创。B用PyTorch基本卷积/归一化/优化器构造小模型，没有复制SVD/Cog预训练骨干。results/b-design-first-v1中的一步checkpoint来自本项目有限检查，另外两份刻意无效checkpoint用于拒绝测试；它们不是上游预训练模型。NumPy/PyTorch/Pillow依赖不随项目分发。

C四张首图按Pillow几何规则生成，8张预处理图来自本项目已声明的prepare_image，不含上游图片或模型输出。C运行设计保留采用SVD的水印/过滤流程；明确7fps媒体输出和完整模型恢复仍是待实际运行时接入验证的适配要求，不冒称上游已有该接口。本批没有下载模型权重、改变外部仓库或调用收费服务。

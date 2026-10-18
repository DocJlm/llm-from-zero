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

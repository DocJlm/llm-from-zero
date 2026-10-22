# 来源与修改说明

本批原创核查脚本通过AST读取ignored缓存中的上游函数体，或直接导入固定Transformers实现；不随本批分发上游完整模型源码/模型权重。原始文件均未修改。旧版的底层Flash函数仅在测试实例上替换为参数记录器，相关报告明确不验证GPU内核；内置实现没有替换函数。

text-vl-difference.patch是两个固定版本的原样文本差异，包含少量MiniMax代码片段，来源为[Text a7351bf2](https://huggingface.co/MiniMaxAI/MiniMax-Text-01/blob/a7351bf2bee0e1253919d349f1ad304e6dac13e9/modeling_minimax_text_01.py)与[VL308b7993](https://huggingface.co/MiniMaxAI/MiniMax-VL-01/blob/308b79934be140a43a0fb80f82b4e20d0ebe3cb8/modeling_minimax_text_01.py)。此补丁只是研究对照，不应用到源文件。按[MiniMax仓库代码许可](https://github.com/MiniMax-AI/MiniMax-01/blob/57cf223b177e99636c7711a0f179e9fdc9c38e8a/LICENSE-CODE)保留下列声明；排版去掉行尾空格，文字不改。

MIT License

Copyright 2025 MiniMax AI

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the “Software”), to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software,
and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in all copies or substantial portions
of the Software.
THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED
TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL
THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
IN THE SOFTWARE.

模型权重的[独立许可](https://github.com/MiniMax-AI/MiniMax-01/blob/57cf223b177e99636c7711a0f179e9fdc9c38e8a/LICENSE-MODEL)不被上述代码许可替代。论文和作者图片也不随本批分发。

Transformers固定[360d22e2](https://github.com/huggingface/transformers/tree/360d22e2d1183af882ad437bfc74ce3337065f5d)源文件头为Apache License 2.0，Copyright 2025 MiniMaxAI and HuggingFace Inc. teams；仅在ignored缓存中原样执行。[原许可](https://github.com/huggingface/transformers/blob/360d22e2d1183af882ad437bfc74ce3337065f5d/LICENSE)保留于原归档。einops0.8.1元数据标MIT，仅用于ignored环境，不作为本批资产分发。

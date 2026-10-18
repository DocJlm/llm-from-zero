# Janus适配来源与许可

本实验c_runtime_v1.py的生成循环按DeepSeek原版generation_inference.py（78aa8ad49dfb6f97470b230e0c4258a3454f65f7）改写：单图/设备与dtype显式、float32 CFG、CPU请求随机流、local-only加载、PNG/raw/图码及逐请求身份保存。代码许可如下；模型另受同提交LICENSE-MODEL约束，本仓库不分发模型权重。

c_runtime_v2.py沿用同一适配，仅增加hashlib导入，修改原因与原始失败保存在C_RUNTIME_ADDENDUM_V2.md及配套检查记录；以下许可同样适用。

MIT License

Copyright (c) 2023 DeepSeek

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

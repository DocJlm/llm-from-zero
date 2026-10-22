# 来源、许可与修改说明

run.py是本项目原创精确算术程序，从研究稿check-formulas.py整理而来，原研究稿SHA256为1732b9a7acd34ac410f899549e3eeea04c672f1e0d5d339882eed580e3674d37。本版增加恢复状态的维数与Fraction类型校验，原243组合法数值输入不变；不包含上游模型函数。

resource-budget.py、训练设计、请求导出与响应关联代码为本项目制作。本项目教材、原创图文按仓库[LICENSE.md](https://github.com/DocJlm/llm-from-zero/blob/main/LICENSE.md)执行CC BY-NC-SA 4.0；本实验不改变第三方文件许可。

架构与公式来源：[MiniMax‑01报告2501.08313v1](https://arxiv.org/abs/2501.08313v1)，以及[固定Text配置](https://huggingface.co/MiniMaxAI/MiniMax-Text-01/blob/a7351bf2bee0e1253919d349f1ad304e6dac13e9/config.json)。论文、图片和权重未包含在包中。原创数值、训练扩展和预算不能当作作者实测。

可选MR‑NIAH适配采用[固定仓库57cf223b](https://github.com/MiniMax-AI/MiniMax-01/tree/57cf223b177e99636c7711a0f179e9fdc9c38e8a/evaluation/MR-NIAH)的标签组件及字面计分规则；要求读取的score.py SHA256为446bfeee5dfbbbb7a6d7fe098b1d8c39229d95b9bd9522469b68cb1d23ffed40。上游process_log的空响应占位由本项目明确ID关联替代；上游文件未修改、未随包分发，也未执行其CLI。本项目的合成控制响应不是模型输出。

上游代码声明MIT，保留下列版权与许可。模型权重另受其LICENSE-MODEL约束，不能用代码许可替代。数据是否可用于另一用途应核对原来源与相应许可；本包不重新分发上游对话。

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

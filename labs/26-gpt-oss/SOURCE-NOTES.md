# 来源与实现范围

实验Python代码、测试、小数组和文字说明为本教程原创。`model-facts.json`将公开的结构数值转成自己的字段并逐条列出原始出处；没有复制官方模型实现或完整配置文件。本目录未附模型权重，也没有把上游推理代码改名当成本实验代码。

主要依据：

- [gpt-oss模型卡v1](https://arxiv.org/abs/2508.10925v1)，架构与MXFP4见PDF物理第5页，active计数脚注也在该页。
- [官方model.py](https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/torch/model.py)：投影、bias、sink、专家和norm的真实shape。
- [官方weights.py](https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/torch/weights.py)：4bit码、32值块、尺度和解码顺序。
- [官方Triton model.py](https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/triton/model.py)：`Cache`与生成器的整长预分配行为。
- 两款原始配置URL、固定提交和原始字节SHA256见`model-facts.json`。

公开模型仓库的许可声明不用于推断论文许可。本实验没有复制其代码；若后续版本加入上游代码或文件，应同时保留相应原始许可和修改说明。

FP4表和共享尺度是依据上游可核对格式建立的数值表示。教学编码器额外指定的尺度选择和等距规则，并不是上游训练量化器的公开等价实现；不能以本实验MSE反推实际模型量化后的语言能力。

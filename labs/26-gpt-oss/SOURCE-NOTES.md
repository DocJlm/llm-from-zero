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

## 评分补充

2026-12-09 按同一提交 [7b583341](https://github.com/openai/gpt-oss/tree/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/evals)核对 AIME25 的入口、答案抽取与结果均值。对本书原创答句只运行 aime_eval.py 第 20 至 32 行的抽取函数，另取 report.py 第 27 至 79 行的两个统计函数，用本地的结果容器连接。没有运行完整上游程序、下载评测题或连接模型和评分服务。上游 Apache-2.0 代码保存在研究缓存，未随读者包分发。保存的是原创样本与输出。课堂的单框规则是另一项独立约定。

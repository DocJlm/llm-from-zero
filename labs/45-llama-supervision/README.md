# Lab 45：哪些位置在教模型回答

Python 3.10+、PyTorch。验证环境Python3.12.10/Torch2.8.0+cpu，CPU float64；不下载数据或权重，不调用API。数据是代码内的12项原创词符及两段短对话，不是真实Llama分词或回答。

从项目根目录运行（已有PyTorch环境可直接用）：

```sh
python labs/45-llama-supervision/checks.py
python labs/45-llama-supervision/run_lab.py --output labs/45-llama-supervision/results/my-run.json
```

独立新环境可先 `python -m pip install torch==2.8.0`。程序只用CPU。输出路径相对调用时工作目录解释，也可给绝对路径；导入相对脚本位置，无需先cd进Lab。目标文件存在即报错，换新名字运行，避免误盖结果。

`mechanisms.py`实现移位目标、有效token NLL、前缀均值→tanh→线性的小共享网络、奖励margin、固定reference偏好目标、GAtt三个数据阶段；`oracles.py`只用标准库逐元素复算网络与概率，`checks.py`有21项行为/有限差分检查。共享网络是原创因果计算，用于看梯度路径，并非Llama/RNN/Transformer的缩小复制品。

**采用结果 `results/reference-v2.json`**：6个助手目标，NLL2.454347184310537；被mask位置的直接logits梯度0，提示词“说短句”的embedding梯度非零；一步SGD后NLL2.447824781431034。chosen NLL项的正文范围在实验中明定为一个正文token，未宣称论文完整聚合细节已经公开。

GAtt先生成每轮重复指令的材料；SFT只保留首轮指令且只监督最后回答；推理首轮提供一次指令。符号材料手写，没有执行合成生成或证明多轮记忆能力。

结果保存词符输入、mask、主要概率/梯度和更新结果；共享网络E/W由固定初始化公式及源码SHA重建，并未逐项写入JSON。历史 `observed.json`/`reference.json`原样保留：前者没有GAtt字段，且旧oracle展示转为float32有额外舍入；后者把生成材料误叫训练输入，已由v2修正。正文预期只据v2。固定原始来源及范围见[`sources.json`](sources.json)。测试不覆盖完整预训练、PPO、真实Llama tokenizer、GPU或模型能力。

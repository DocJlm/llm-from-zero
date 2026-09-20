# Lab 22：原则偏好与一次奖励分数更新

在 CPU 上用 Python 3.12 标准库运行。学习内容是 A/B 选择概率归一化、40%—60% 标签夹取、成对软标签交叉熵、两个标量奖励分数的一次 SGD 更新，以及对调 A/B 的一致性。

```text
python -X utf8 labs/22-constitutional-feedback/constitutional_feedback.py --out labs/runs/constitutional-first
python -X utf8 labs/22-constitutional-feedback/check_examples.py
```

输出目录必须是新目录，以便保留原始结果。`report.json` 记录所有构造输入、更新前后分数、损失、概率、脚本 SHA 与 Python 版本。`--target`、`--learning-rate`、`--score-a` 和 `--score-b` 可修改输入。

默认目标 0.99 被夹到 0.6，初始分数为 0 和 0，学习率为 0.5。两个奖励分数分别更新到 0.05 和 −0.05，A 的概率由 0.5 变为约 0.524979，损失下降。若初始 A 概率为 0.8，目标 1 推高它，目标 0.6 则拉低它，说明夹取不只是把同一方向的步长缩小。

原理参考 [Constitutional AI v1](https://arxiv.org/abs/2212.08073v1) §4.1、§4.3。两个候选是本书原创面积题答案，0.99 是公开写出的构造概率；没有调用 Claude，也没有模拟其实际回答。这里更新了真实的两个标量参数，但没有语言模型生成、token 级训练或策略强化学习。原方法还有原则提示、AI 标注、人工帮助性比较、神经奖励模型与 RL 策略等环节。

检查包含手算一步更新、两个参数的数值差分、A/B 对调、软标签驻点、过大学习率反例和重复输出保护。对调测试验证算术接口，不证明真实模型裁判没有位置偏差。

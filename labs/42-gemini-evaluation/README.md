# 多试几次，分数为什么变了

Python 3.10或更新版本，全部使用标准库。无依赖安装、模型、API或网络访问。`fixtures.py`是原创学习记录和明确构造的候选答案，供手算与单元检查使用，不是任何厂商的输出或基准。

在仓库根目录运行：

```bash
python labs/42-gemini-evaluation/checks.py
python labs/42-gemini-evaluation/run_lab.py --output labs/42-gemini-evaluation/results/my-run.json
```

输出文件已存在会报错，请换名字。相对输出路径相对于当前终端位置；代码读取固定输入则按脚本目录定位。`results/reference-v3.json`是维护者用当前代码实际计算的构造例子，Python版本与输入SHA写在内部。较早结果按原名保留，当前教程使用v3。

- `latest_records`按明确版本号找最新学习记录，同时保留引用；末尾四条记录的预算会漏掉D并把B退回旧版本。它是规则基线，没有理解自然语言。
- `field_scores`把字段正确性和文本相似度分开。这里仅检查平面的字符串键与有限标量值，值的类型也必须相同，不是完整JSON Schema实现。相似度高不保证事实正确，额外字段也会破坏输出合同。
- `route`先看全部候选的共识，低于阈值再用贪心答案。验证集选阈值，测试集只评价；票数是构造值，所以没有采样质量推论。全部候选的调用成本都须计入。
- `summarize_attempts`分别计算重复单次均值、至少一次完整成功、oracle最大部分分。最后一种预先知道各次得分，是评测聚合，不表示上线时一定能选中最好结果。
- `pass_at_k`与小规模组合枚举核对；零成功上界以独立同分布二项试验为条件，不适用于任意自适应多轮探测。
- `protocol_diff`暴露已记录的条件变化。未记录的隐性差异仍可能存在，空diff不是公平性证明。

方法阅读：Gemini1.0报告v5附录B（共识不足时回退）、Gemini1.5报告v5的长上下文评测、Gemini3系列各自方法（多次均值与max-of-three）。本实现没有声称是其闭源代码复刻，也没有实现模型架构/强化学习。教程页`docs/zh-cn/labs/gemini.md`将逐项解释公式和结果。

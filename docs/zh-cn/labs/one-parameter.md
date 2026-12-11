---
id: lab-one-parameter
title: 用 Python 复算一个参数的训练
description: 只用标准库运行一个可手算的训练循环，比较学习率、训练步数和推理输出。
kind: lab
part: CPU 入门实验
order: 101
prerequisites:
  - id: course-model-parameters-training
    title: 模型、参数、训练
    link: /zh-cn/course/01-understanding-models/model-parameters-training
related:
  - course-model-parameters-training
hardware: CPU；不需要 GPU、外部模型、数据下载或 API 密钥
code: labs/01-one-parameter/train.py
sources:
  - title: Python · 命令行和环境
    url: https://docs.python.org/3.13/using/cmdline.html
    version: Python 3.13，脚本路径和脚本参数的传入方式。
  - title: Python · 在 Windows 上使用 Python
    url: https://docs.python.org/3.13/using/windows.html
    version: Python 3.13，Windows 启动器和解释器版本选择。
  - title: Python · argparse
    url: https://docs.python.org/3.13/library/argparse.html
    version: Python 3.13，命令行选项、类型转换和参数解析。
  - title: Python · 浮点数格式
    url: https://docs.python.org/3.13/library/string.html
    version: Python 3.13，定点格式 f、小数位数和浮点舍入方式。
  - title: Python · round 的舍入规则
    url: https://docs.python.org/3.13/library/functions.html#round
    version: Python 3.13，到两个候选值距离相同时取偶数。
  - title: Python · JSON 编码和解码
    url: https://docs.python.org/3.13/library/json.html
    version: Python 3.13，dumps 与 allow_nan=False。教学数据及更新结果来自本书程序。
  - title: Python · 浮点运算
    url: https://docs.python.org/3.13/tutorial/floatingpoint.html
    version: Python 3.13，二进制分数与十进制显示。
---

# 用 Python 复算一个参数的训练

网页里点“训练一步”，和在终端运行一个训练程序，应该算出相同的结果。这个实验用 Python 复算[上一章](../course/01-understanding-models/model-parameters-training)的两行数据。目标是核对过程，不是训练一个能聊天的模型。

需要 Python 3.10 或更新的 Python 3。程序只用标准库，也就是随 Python 提供的模块；无需安装 PyTorch。数据直接写在代码中，明确是构造的教学数据，没有下载和授权方面的额外步骤。

还没接触终端，可以先看这一页的结果与解释，保留上一章的浏览器练习。终端是输入命令、读取程序输出的窗口；我们会在编程基础中逐步练习它。

## 在项目目录中运行

点这里[下载前四个入门实验](/labs/first-four-labs/first-four-labs.zip)。解压后，打开含有 `labs` 文件夹的那一层目录，在这里打开终端。如果已经取得本书仓库，也可以直接在仓库根目录运行：

```bash
python --version
python labs/01-one-parameter/train.py --steps 4 --rate 0.1 --input 3
```

如果你的系统用 `python3` 启动 Python，把两条命令中的 `python` 换成 `python3`。Windows 上也可尝试 `py -3`。版本命令应输出 Python 3 的版本；不要在显示 `>>>` 的 Python 交互窗口里输入这些终端命令。

各部分的含义是：

| 命令部分 | 含义 |
|---|---|
| `python` | 用 Python 执行后面的文件 |
| `labs/01-one-parameter/train.py` | 本实验的程序路径 |
| `--steps 4` | 更新参数四次 |
| `--rate 0.1` | 每次更新使用学习率 0.1 |
| `--input 3` | 训练后用 3 作为新输入，做一次推理 |

默认参数起点为 0。命令会打印下面这组可由公式精确算出的值，表格中显示到小数点后六位：

```text
step       weight         loss     gradient
   0     0.000000    10.000000   -10.000000
   1     1.000000     2.500000    -5.000000
   2     1.500000     0.625000    -2.500000
   3     1.750000     0.156250    -1.250000
   4     1.875000     0.039062    -0.625000
inference: 1.875000 * 3 = 5.625000
```

这里是一个确定性的小计算，没有随机初始化或随机抽样。第 0 行是更新前的状态。第 4 行表示已经更新四次，此时的梯度是**在第四次更新之后重新计算的梯度**，可用于下一次更新；不要把它误认为刚完成的那次更新所用的梯度。

最后一行只是推理，不会追加第 5 次训练。

### 为什么表格末位是 2，网页上却还跟着一个 5？

第四步时，两行误差分别是 −0.125 和 −0.25。平方后取平均，得到 $5/128=0.0390625$。程序的表格只留六位小数。精确值恰好落在 0.039062 和 0.039063 正中间，Python 在这种距离相同的情形下选末位为偶数的那个，所以显示 0.039062。

这个例子可以算得很准，因为分母 128 是 2 的整数次幂，这个分数能用有限位二进制精确表示。其他小数转成浮点数后，可能已经偏离正中间。要检查程序究竟保留了什么，按下面的 [JSON 记录方法](#first-log)读取第 4 步的 `loss`。程序下一步使用的是内存中的参数，不会把显示出来的六位小数抄回去。

## 核心循环只有几件事

完整程序还包括命令行参数检查和打印。理解训练时，可以先看下面这段等价的核心代码：

```python
data = [(1.0, 2.0), (2.0, 4.0)]
weight = 0.0
rate = 0.1

for step in range(4):
    gradient = 0.0
    for x, y in data:
        prediction = weight * x
        error = prediction - y
        gradient += 2 * x * error
    gradient /= len(data)
    weight = weight - rate * gradient

print(weight * 3.0)
```

`data` 保存两个“输入、答案”组合。外层循环执行四次更新，内层循环把两个样本对梯度的贡献加起来。`len(data)` 是样本数，这里等于 2，除以它得到平均值。

`2 * x * error` 来自平方误差对参数的导数：

$$
\frac{\mathrm d}{\mathrm dw}(wx-y)^2=2x(wx-y)
$$

不要漏掉中间的 $x$。同样的一点参数变化，在输入为 2 时会引起两倍的预测变化，梯度需要反映这件事。

每次更新都使用全部两行数据，因此这是一个全批量梯度下降例子。没有动量、权重衰减、梯度裁剪或学习率调度；这些方法以后会各自加入，并说明解决什么问题。

## 只改一个条件来比较

先保留同样的数据和起点，只改变学习率：

```bash
python labs/01-one-parameter/train.py --steps 4 --rate 0.2
python labs/01-one-parameter/train.py --steps 4 --rate 0.4
python labs/01-one-parameter/train.py --steps 4 --rate 0.5
```

| 条件 | 根据公式应观察到的结果 |
|---|---|
| 0.2 | 第一步到达 2，之后梯度为零，参数保持不变 |
| 0.4 | 参数在 0 与 4 之间往返，损失都是 10 |
| 0.5 | 参数依次为 0、5、−2.5、8.75、−8.125，误差越走越大 |

在[逐步对照](../course/01-understanding-models/choose-learning-route#rate-comparison)里核对 0.1、0.2 和 0.5 的轨迹。表里还多了一种 0.4。它每次都跨过最低点，离最低点的距离却始终是 2。

再固定学习率，比较训练次数：

```bash
python labs/01-one-parameter/train.py --steps 0 --input 3
python labs/01-one-parameter/train.py --steps 4 --input 3
python labs/01-one-parameter/train.py --steps 12 --input 3
```

零步就是未经更新的初始模型；十二步时，参数会更接近 2。这个例子没有随机性，也没有复杂的数据分布，不能据此推出所有模型都应该一直增加训练步数。

如果两次运行都做十步，每一步用的学习率一定相同吗？先在记录旁写出十个实际用到的学习率，再看看[小模型训练中怎样安排步长](/zh-cn/papers/smollm-training#学习率曲线也属于配方)。等你读到[SmolLM 的训练量估算](/zh-cn/models/smollm#从零训练的账-不能由权重大小推出来)时，记得分开记一次更新读了多少文字、总共更新多少次。只看最后那个参数，找不回这两列记录。

## 留下能重新检查的记录 {#first-log}

加上 `--json`，程序会输出结构化记录：

```bash
python labs/01-one-parameter/train.py --steps 4 --rate 0.1 --input 3 --json
```

JSON 是一种保存结构化数据的文本格式。在输出中找到 `history`，再找 `"step": 4`，旁边的 `loss` 应该是 0.0390625。第 0 条记录是起点，因此第 4 步在列表里的第五个位置。最后的 `inference` 另列输入、参数和预测，`data_kind` 说明这是教学构造数据。

只加 `--json` 会把记录打印到终端。想保存成文件，可以在一个**还没有同名文件**的目录里用下面的命令。它会把这次输出写到 `four-steps.json`，再读出第四步的损失和最后的预测。

~~~bash
python labs/01-one-parameter/train.py --steps 4 --rate 0.1 --input 3 --json > four-steps.json
python -c "import json, pathlib; r = json.loads(pathlib.Path('four-steps.json').read_bytes()); print(r['history'][4]['loss'], r['inference']['prediction'])"
~~~

应看到 `0.0390625 5.625`。第二条命令只读文件，没再训练。若想保留两次实验，请给文件换名字，两条命令里的名字要一起换。

这是实验日志，**不是可恢复训练的检查点**。后面的神经网络实验会保存模型、优化器和必要的随机状态，并检查接着训练是否符合预期。本实验每次执行都会从命令指定的初始参数重新开始。

想复现另一位读者的结果，要比较完整配置，不能只比较最后一个损失值。

## 结果不一样时，从哪里查

| 现象 | 先检查 |
|---|---|
| 找不到 `train.py` | 当前目录是否为仓库根目录；路径中有没有漏写文件夹 |
| 命令不认识 `python` | Python 是否安装成功，以及系统使用的是 `python`、`python3` 还是 `py -3` |
| 在 `>>>` 后输入命令报语法错误 | 那是 Python 交互窗口；退出后回到系统终端执行 |
| 开头就提示学习率无效 | 学习率需要大于零且为有限数，不能是 `nan` 或 `inf` |
| 参数来回跳 | 先核对学习率，不要假设训练越久必然越好 |
| 看到 `0.039062`，与精确值差一点 | 精确值为 `0.0390625`，表格只显示六位小数；用 JSON 查看保留的数值 |
| 极大学习率或很多步后报非有限值 | 数值已经溢出；程序会报错，不能把无穷大或 NaN 当正常训练结果 |

本实验不需要显卡。若你在此处遇到 CUDA 报错，多半运行的不是本页指定的程序，先检查文件路径。

## 再做一次有目的的改动

**练习一：** 从参数 4 开始，学习率 0.1，训练四步。先手算，再运行：

```bash
python labs/01-one-parameter/train.py --weight 4 --steps 4 --rate 0.1
```

::: details 参考解答
参数依次为 4、3、2.5、2.25、2.125。每一步与 2 的距离减半。最后对输入 3 的预测为 6.375。它与从 0 开始的情形在最低点两侧对称。
:::

**练习二：** 把代码中的数据改成 `((1.0, 3.0), (2.0, 5.0))`，仍使用只有一个参数的模型。观察损失为什么不会变成零。

::: details 参考解答
新的平均梯度为 $5w-13$，使梯度为零的参数是 $13/5=2.6$。此时预测为 2.6 和 5.2，误差是 −0.4 和 0.2，均方误差为 $(0.16+0.04)/2=0.1$。

要让两行完全正确，需要改变模型结构，例如增加常数项。调大学习率不能让一个不可能同时满足的条件变得可能。完成实验后恢复原始数据，避免后续运行时把不同数据的结果混在一起。
:::

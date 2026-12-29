---
id: course-torch-training-step
title: 一次训练更新：前向、损失、反传与 SGD 各做了什么
description: 用已经手算过的四条练习用时记录，逐项核对 Module、MSELoss、zero_grad、backward 和 SGD.step，再执行可复算的 100 步小循环。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 406
prerequisites:
  - id: course-activations-initialization
    title: 激活与初始化：信号为什么越传越小，或越传越大
    link: ./activations-and-initialization
related:
  - course-linear-regression-gradient-descent
  - course-torch-autograd
  - course-data-splits-generalization
goals:
  - 将手算的平方误差梯度与 Linear 参数梯度逐项对照
  - 区分前向计算、梯度计算和参数更新
  - 检查损失平均口径、标签形状与清零顺序
  - 执行固定步数的小训练，并说明记录对应更新前还是更新后
sources:
  - title: SGD
    url: https://docs.pytorch.org/docs/2.8/generated/torch.optim.SGD.html
    version: PyTorch 2.8，更新公式、参数与默认不求导行为
  - title: MSELoss
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.MSELoss.html
    version: PyTorch 2.8，mean/sum/none 与输入目标形状
  - title: Optimizer.zero_grad
    url: https://docs.pytorch.org/docs/2.8/generated/torch.optim.Optimizer.zero_grad.html
    version: PyTorch 2.8，set_to_none 与未收到梯度的参数
---

# 一次训练更新：前向、损失、反传与 SGD 各做了什么

现在手里有了模块、参数和自动求导。下面这几行代码已经接近许多训练程序的核心：

```text
清掉旧梯度
用当前参数计算预测
计算损失
反向传播，得到梯度
按照梯度更新参数
```

难点不在把五行背下来，而在知道每一行改变了什么。用[309 中的练习用时回归](../03-math-ml/linear-regression-gradient-descent)检查最合适：它的第一步已有手算答案，框架不能把错误藏在复杂模型里。

## 数据和目标保持不变

输入仍是题数，目标是用时，单位为分钟：

<div class="compact-numbers">

| 记录 | 题数 $x$ | 分钟 $y$ |
|---|---:|---:|
| t1 | 1 | 3 |
| t2 | 2 | 5 |
| t3 | 4 | 8 |
| t4 | 5 | 11 |

</div>

这四条是本书构造的训练数据，不是实际用户记录。这里只用它们核对参数更新，不用它们评估真实学习计划，也不将训练误差当泛化结果。309 的两条验证数据不参与本章计算；完整的数据划分原则见已经学过的[训练、验证与测试](../03-math-ml/data-splits-and-generalization)。

模型是：

$$
\hat y_i=wx_i+b.
$$

本次使用 `nn.Linear(1, 1)`，而不是上一章的六层网络。只有一个输入特征、一个连续输出，没有隐藏激活。`weight` 的形状为 `(1, 1)`，`bias` 的形状为 `(1,)`，总共两个参数。

输入和目标都写成 `(4, 1)`：4 条记录，每条一个值。参数及数据全部用 CPU 的 `float64`，从 $w=b=0$ 开始，学习率固定为 0.05。线性回归没有一排重复隐藏单元，因此这个零起点不存在上一章讨论的隐藏单元对称问题。

## 不交给框架之前，先知道答案

平均平方误差为：

$$
\begin{aligned}
r_i&=\hat y_i-y_i,\\
L&=\frac14\sum_{i=1}^{4}r_i^2.
\end{aligned}
$$

起点的预测都是 0，残差为 $[-3,-5,-8,-11]$：

$$
L_0=\frac{9+25+64+121}{4}=54.75.
$$

平方求导给出 $2r_i$，再乘预测对参数的局部导数。共享的参数要累加四条记录的贡献：

$$
\begin{aligned}
g_w&=\frac24\sum_i r_ix_i\\
&=\frac24(-3-10-32-55)=-50,\\
g_b&=\frac24\sum_i r_i\\
&=\frac24(-3-5-8-11)=-13.5.
\end{aligned}
$$

符号 $g_w,g_b$ 分别表示损失对 $w,b$ 的梯度。使用最普通的梯度下降：

$$
\begin{aligned}
w_1&=w_0-0.05g_w=2.5,\\
b_1&=b_0-0.05g_b=0.675.
\end{aligned}
$$

这时四个新预测为 $[3.175,5.675,10.675,13.175]$，重新计算得到 MSE 为 3.093125。注意“重新计算”四个字：起点已经算出的损失 54.75 不会自动变成更新后的值。

## 把一轮运行摊开看

**优化器（optimizer）**是管理更新规则及相关状态的对象。这里使用 `torch.optim.SGD`；名称是随机梯度下降（Stochastic Gradient Descent），但它本身不负责随机抽数据。我们每次把四条训练记录全用上，所以此处实际执行的是全批量梯度下降。

本章显式设 `momentum=0`、`weight_decay=0`，没有动量或额外衰减项，更新就是 $\theta\leftarrow\theta-\eta g$。更复杂的更新规则不混进这次手算。

```python
import torch
from torch import nn

x = torch.tensor([[1.], [2.], [4.], [5.]], dtype=torch.float64)
y = torch.tensor([[3.], [5.], [8.], [11.]], dtype=torch.float64)
model = nn.Linear(1, 1, dtype=torch.float64)
with torch.no_grad():
    model.weight.zero_()
    model.bias.zero_()

loss_function = nn.MSELoss(reduction="mean")
optimizer = torch.optim.SGD(model.parameters(), lr=0.05,
                            momentum=0, weight_decay=0,
                            foreach=False, fused=False)

optimizer.zero_grad(set_to_none=True)
print("清零后：", model.weight.grad, model.bias.grad)
prediction = model(x)
assert prediction.shape == y.shape
loss = loss_function(prediction, y)
print("前向后：", loss.item(), model.weight.item(), model.bias.item())

loss.backward()
print("梯度：", model.weight.grad.item(), model.bias.grad.item())
print("反传后参数：", model.weight.item(), model.bias.item())

optimizer.step()
print("更新后参数：", model.weight.item(), model.bias.item())
print("旧损失对象：", loss.item())
with torch.no_grad():
    new_loss = loss_function(model(x), y)
print("重新计算损失：", round(new_loss.item(), 6))
print("更新后梯度仍在：", model.weight.grad.item(), model.bias.grad.item())
```

应依次观察到：

- 清零后两项梯度为 `None`。
- 前向损失为 54.75，参数仍为 0、0。
- 反传后梯度为 −50、−13.5，参数仍为 0、0。
- `step()` 后参数变成 2.5、0.675。
- 旧损失仍是 54.75，新算的损失是 3.093125。
- 梯度还保留 −50、−13.5；更新并不会替你清掉它们。

`foreach=False, fused=False` 在本实验中用于明确采用逐参数的更新实现，方便固定计算路径；它们没有改变这里的数学更新公式。

## 这五个动作各有职责

`optimizer.zero_grad(set_to_none=True)` 清掉这个优化器所管理参数的旧梯度。它不把权重恢复为零，也不重新初始化网络。设为 `None` 表示当前没有保存梯度；在随后的反传中，没有收到梯度的参数仍会是 `None`。这与一个实际保存的零张量并非所有情况下都等价。[zero_grad 文档](https://docs.pytorch.org/docs/2.8/generated/torch.optim.Optimizer.zero_grad.html)明确说明了区别。

`model(x)` 进行前向，计算预测，并在需要时记录求导关系。本章的 `Linear` 前向不会修改自己的权重。更一般的模块可能在前向维护某些状态，不能据此推断任何模块都绝不改变任何内部数值。

`loss_function(prediction, y)` 根据预测和目标得到标量损失。它既没有求参数梯度，也没有修改参数。

`loss.backward()` 沿计算图反向传播，将梯度累加到相应参数的 `.grad`。它没有决定学习率，也没有执行参数更新。

`optimizer.step()` 读取当前保存的梯度，按照选定规则修改它所管理的参数。本章这种普通 `SGD` 调用不会自动重新前向、不会自动重新求梯度，也不会清零。默认更新发生在不记录该更新过程求导的模式下；我们没有要求“对训练过程本身再求导”。更新公式与参数选项见 [SGD 官方文档](https://docs.pytorch.org/docs/2.8/generated/torch.optim.SGD.html)。

这些动作不是可以任意调换的按钮。若先 `step` 再 `backward`，这次更新拿不到刚计算的梯度；若反传后马上清零再更新，刚得到的梯度又被清掉了。

## 先核对形状，再核对记录顺序

预测为 `(4, 1)`，若目标误写成 `(4,)`，两个张量相减会广播成 `(4, 4)`。这时第一条预测会和多条目标比较，已经不是本章的逐条残差。

用原始 Tensor 相减就能看清，不必等优化结果异常：

```python
import torch

prediction = torch.tensor([[3.175], [5.675], [10.675], [13.175]],
                          dtype=torch.float64)
target = torch.tensor([3., 5., 8., 11.], dtype=torch.float64)
print("错误相减形状：", tuple((prediction - target).shape))
target_column = target.reshape(-1, 1)
residual = prediction - target_column
print("逐条相减形状：", tuple(residual.shape))
print("正确 MSE：", round(residual.square().mean().item(), 6))
```

正确输出形状是 `(4, 1)`。`reshape(-1, 1)` 中的 `-1` 让程序根据元素总数推断第一维，本例推断为 4。训练代码应主动检查预测与目标形状相同；不能看到库发了 warning 却仍有一个数字，就认为损失有效。

形状对齐后，若只交换目标的前两行，程序仍能逐项相减。请把 `target_column` 换成 `target_column[[1, 0, 2, 3]]` 再算一遍，MSE 会从 3.093125 变成 5.593125。检查两边的编号，才能发现第一条预测正在和第二条记录比。也可以回到[第三编的配对表](../03-math-ml/numpy-shapes-axes-broadcasting#match-by-id)动手换一次。

另一个容易漏的细节是 `reduction`，即怎样把逐元素损失合成结果：

| 取值 | 得到什么 |
|---|---|
| `"none"` | 保留每个位置的平方误差，本例为 `(4, 1)` |
| `"sum"` | 将所有位置相加 |
| `"mean"` | 将所有位置相加，再除以元素总数 |

本例一条记录只有一个输出，所以除以元素数 4，也就是除以记录数 4。若以后有 `(4, 3)` 的连续目标，`mean` 默认除以 12，而不是只除以 4。这个口径会直接影响梯度尺度。[MSELoss 文档](https://docs.pytorch.org/docs/2.8/generated/torch.nn.MSELoss.html)定义的是对所有元素取平均。

## 重复一百次，仍然是同一组操作 {#read-regression-log}

同一步里为什么有两个损失？先对照 `weight` 和 `bias` 读 `loss`，再对照 `weight_after` 和 `bias_after` 读 `loss_after`。步号从 0 开始。把 `step` 为 0 的更新后参数和 `step` 为 1 的更新前参数放在一起，看看它们能不能对上。

[下载第四编 CPU 实验包](/labs/neural-networks/neural-networks-v1.zip)，按[第 402 课](./torch-tensors)准备环境。解压后，在能看到 `labs` 文件夹的那一层，用已安装 PyTorch 的 Python 运行下面这条命令。

~~~sh
python -X utf8 labs/13-modules-and-training/modules_training.py
~~~

想把两行并排看，可以在这条命令末尾加上 ` --output-dir step-run`。选一个还不存在的目录名，程序会在其中写出 `report.json` 和 `regression-history.csv`。前一份还含有[六层信号观测](./activations-and-initialization#variance-vs-moment)。打开后一份，先核这两行。

| CSV 的 step | 更新前损失 | 更新后损失 | 更新后斜率 | 更新后偏置 |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 54.75 | 3.093125 | 2.5 | 0.675 |
| 1 | 3.093125 | 0.366266 | 1.9225 | 0.5325 |

同一次更新在下面短程序的 `history` 里记的是**完成次数**。因此 CSV 的第 0 步对应短程序的第 1 次更新，最后一行的第 99 步对应第 100 次更新。

每次更新后，要用新参数再做一次前向，建立这一轮的计算图，得到这一轮的梯度。下面的代码可以独立保存并运行，不需要先运行前面的代码块。

```python
import torch
from torch import nn

torch.set_num_threads(1)
x = torch.tensor([[1.], [2.], [4.], [5.]], dtype=torch.float64)
y = torch.tensor([[3.], [5.], [8.], [11.]], dtype=torch.float64)
model = nn.Linear(1, 1, dtype=torch.float64)
with torch.no_grad():
    model.weight.zero_()
    model.bias.zero_()

criterion = nn.MSELoss(reduction="mean")
optimizer = torch.optim.SGD(model.parameters(), lr=0.05,
                            momentum=0, weight_decay=0,
                            foreach=False, fused=False)
history = []
for step in range(100):
    optimizer.zero_grad(set_to_none=True)
    prediction = model(x)
    assert prediction.shape == y.shape
    loss = criterion(prediction, y)
    loss.backward()
    before = loss.item()
    optimizer.step()
    with torch.no_grad():
        after = criterion(model(x), y).item()
    history.append((step + 1, before, after))

optimizer.zero_grad(set_to_none=True)
with torch.no_grad():
    final_loss = criterion(model(x), y).item()
print("第一次更新：", history[0])
print("完成的更新次数：", len(history))
print("最终 w、b：", round(model.weight.item(), 6), round(model.bias.item(), 6))
print("最终 MSE：", round(final_loss, 6))
```

100 次更新后，结果约为：

$$
\begin{aligned}
w&=1.917348,\\
b&=0.984673,\\
L&=0.163429.
\end{aligned}
$$

两项参数已经接近这四点的最小二乘解 $w=1.9,b=1.05$，但还没有完全到达。那组最小二乘解的 MSE 为 0.1625。这里没有换数据或改变损失，所以可以直接与 309 的线性回归计算对照。

`history` 中的 `before` 是更新前那次前向得到的损失，`after` 是更新后新算的损失。把“更新后的参数”配上“更新前的损失”画成同一个状态，会错开一步。保存实验时应写清索引表示已经完成多少次更新。

这个程序每一步都使用四条记录，执行了 100 次参数更新。100 步是事先固定的演示长度，没有按测试集结果挑选结束位置。这里只有训练损失，不能据此声称学会预测陌生人的用时。

## 三种常见的“代码能跑，训练却不对”

**忘记清零。** 第一轮得到 $[-50,-13.5]$。第二轮即使重新做了前向，`backward` 仍会把新梯度加到旧梯度上，得到的不是第二个参数位置的单独梯度。梯度累积有实际用途，但本例没有要求它，因此每轮开始先清零。

**重复使用旧梯度。** 第一次 `step` 后直接再 `step`，不会神奇地产生新梯度。在本章无动量、无衰减的设置中，它会再沿同一个旧梯度走一次。新位置上的损失和梯度可能已改变。

**把 loss 变成普通数字再求导。** `loss.item()` 适合打印和保存，不再是能用于反传的 Tensor。应对 `loss` 调用 `backward`，而不是对 `loss.item()` 调用。类似地，在训练前向外面套 `no_grad` 会让需要的求导关系不再被记录。

还有一个命名误会：`model.train()` 只是切换模块的训练模式，不会自动执行这一百轮训练；`model.eval()` 也不是自动关闭求导。某些层在两种模式下会改变行为，而本章只有 `Linear`，切换模式不改变它的仿射计算。是否记录梯度仍需按具体计算决定，例如评估时使用 `no_grad`。

如果损失突然很大，先检查学习率、输入尺度和损失的平均口径。将 `mean` 改成 `sum` 却保留学习率，相当于本例把更新幅度放大四倍；这并不是优化器“突然失灵”。

## 六个练习

### 1. 反传后权重变了吗

从零参数开始，已经执行前向和 `loss.backward()`，但还没有 `optimizer.step()`。此时权重、偏置、两项梯度分别是多少？

<details><summary>展开解答</summary>

参数仍是 $w=0,b=0$，梯度是 $-50,-13.5$。反向传播只计算并保存梯度，参数更新属于下一步。

</details>

### 2. 改成求和

第一步把 MSE 的 `reduction` 改为 `"sum"`，其余不变。损失、梯度、更新后的参数是多少？

<details><summary>展开解答</summary>

四条单输出记录使损失和梯度都扩大四倍：损失 219，梯度 $-200,-54$。学习率仍为 0.05，更新后 $w=10,b=2.7$。若希望与原来的首步相同，应把学习率相应除以四；一般任务还要先核清楚到底平均了哪些维度。

</details>

### 3. 手算第二次梯度

第一次更新后的残差为 $[0.175,0.675,2.675,2.175]$。重新计算 MSE 梯度，再以学习率 0.05 更新，得到什么？

<details><summary>展开解答</summary>

$$
\begin{aligned}
g_w&=\tfrac12(0.175+1.35\\
&\qquad+10.7+10.875)\\
&=11.55,\\
g_b&=\tfrac12(0.175+0.675\\
&\qquad+2.675+2.175)\\
&=2.85.
\end{aligned}
$$

所以 $w_2=2.5-0.05(11.55)=1.9225$，$b_2=0.675-0.05(2.85)=0.5325$。第一次两项梯度为负，第二次已为正，这直接说明不能一直复用旧梯度。

</details>

### 4. 第二次忘了清零

如果第二轮前向使用新参数，但没有清掉第一轮梯度，第二次反传后保存的梯度是什么？

<details><summary>展开解答</summary>

新旧贡献相加，得到 $-50+11.55=-38.45$ 和 $-13.5+2.85=-10.65$。它们不是第二个位置的梯度。按这组错误累积值更新，会走到 $w=4.4225,b=1.2075$，与正确第二步明显不同。

</details>

### 5. 一条记录三个输出

预测和目标均为 `(4, 3)`，逐元素平方误差之和为 24。`MSELoss(reduction="mean")` 返回多少？若先对每条的三个误差求和，再对四条记录取平均呢？

<details><summary>展开解答</summary>

默认 `mean` 除以全部 12 个元素，返回 2。第二种口径除以四条记录，返回 6。这是不同的损失定义，梯度也相差三倍，不能把它们都含糊地记作“取平均”。

</details>

### 6. 日志对应哪个状态

某条日志记录更新后 $w=2.5,b=0.675$，却标损失为 54.75。它一定算错了损失吗？怎样修正记录含义？

<details><summary>展开解答</summary>

54.75 可能是更新前正确的损失，只是与更新后的参数放在一起没有标清。可以同时保存 `loss_before`、`loss_after`，或者统一约定“记录本次前向所用的参数及其损失”。若记录更新后状态，应重新前向，得到 3.093125。

</details>

本章的三段代码都可以独立运行。仓库 `labs/13-modules-and-training` 将模块、初始化观察和这 100 次更新放在同一个 CPU 实验里，默认只打印；指定新输出目录时保存原始报告与每一步参数、梯度、损失。它保留的是实际计算记录，不包含尚未发生的训练或评测。

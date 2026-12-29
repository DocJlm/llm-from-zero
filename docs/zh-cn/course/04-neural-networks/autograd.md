---
id: course-torch-autograd
title: 自动求导：让手算的链式法则变成可检查的程序
description: 用 308 的复合函数和分支算例核对 autograd，解释叶张量、grad 累积、清零、detach/no_grad，再复现 309 的第一步参数更新。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 403
prerequisites:
  - id: course-torch-tensors
    title: 从 NumPy 到 Tensor：形状、类型、设备与存储
    link: ./torch-tensors
related:
  - paper-glm130b
  - lab-glm130b-gradient-shrink
  - course-chain-rule-computation-graphs
  - course-linear-regression-gradient-descent
goals:
  - 将自动求导的数值结果与已经手算的链式法则逐项对照
  - 区分叶张量、中间张量以及默认保存梯度的位置
  - 解释多次反传的累积与下一次更新前的清零
  - 区分断开求导关系、独立复制和临时不记录运算
  - 在 no_grad 中完成首步更新并重新计算损失
sources:
  - title: Tensor.backward
    url: https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.backward.html
    version: PyTorch 2.8，API正文、累积与图生命周期参数
  - title: Tensor.is_leaf
    url: https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.is_leaf.html
    version: PyTorch 2.8，定义与示例
  - title: Tensor.detach
    url: https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.detach.html
    version: PyTorch 2.8，断图与共享存储说明
  - title: torch.no_grad
    url: https://docs.pytorch.org/docs/2.8/generated/torch.no_grad.html
    version: PyTorch 2.8，上下文行为及创建函数例外
  - title: torch.clone
    url: https://docs.pytorch.org/docs/2.8/generated/torch.clone.html
    version: PyTorch 2.8，复制与可微关系说明
---

# 自动求导：让手算的链式法则变成可检查的程序

在[链式法则一章](../03-math-ml/chain-rule-computation-graphs)，我们把 $L=(3w+1)^2$ 拆成两个步骤，再手算出 $w=2$ 时的导数 42。两层网络的参数更多，逐个手写反传容易漏掉路径，但求导规则并没有变。

PyTorch 的**自动求导（automatic differentiation）**会记录参与计算的运算，并按照相应求导规则沿计算图反向传递。相关功能通常称为 **autograd**。它不是把输入稍微改一下反复试出的数值差分，也不是把整段程序整理成一份符号推导；我们仍可用手算和数值差分检查它。

## 先对照一个已经知道答案的计算

```python
import torch

w = torch.tensor(2.0, dtype=torch.float64, requires_grad=True)
u = 3 * w + 1
u.retain_grad()
loss = u ** 2

print("前向值：", w.item(), u.item(), loss.item())
print("反传前 w.grad：", w.grad)
loss.backward()
print("loss 对 u 的梯度：", u.grad.item())
print("loss 对 w 的梯度：", w.grad.item())
print("叶张量：", w.is_leaf, u.is_leaf, loss.is_leaf)
```

前向值为 2、7、49；反向值为 14、42。数值与手算一致：

$$
\frac{\mathrm dL}{\mathrm dw}
=\frac{\mathrm dL}{\mathrm du}
\frac{\mathrm du}{\mathrm dw}
=(2\times7)\times3=42.
$$

创建 `w` 时的 `requires_grad=True` 表示需要记录相关运算，以便计算输出对它的梯度。`loss.backward()` 启动一次反向计算，把得到的梯度累加到相应的 `.grad` 中。它不会自动更新 `w`，也不会自动替你选学习率。

这里 `w` 是零维浮点 Tensor，形状为 `()`。反传前 `w.grad` 为 `None`，意思是当前没有保存梯度；它并不表示数学导数为零。反传后才得到包含 42 的张量。

## 叶张量与中间张量：梯度默认存在哪里

对于需要求导的张量，像 `w` 这样直接创建、没有来自另一项被记录运算的结果，称为**叶张量（leaf tensor）**。`u` 和 `loss` 是被记录运算的结果，不是叶张量。

可以检查：

- `tensor.is_leaf`：是否为叶张量。
- `tensor.grad_fn`：非叶结果通常带有其反向计算的相关记录。
- `tensor.grad`：这里保存的是某次或多次反传累积的梯度数值，不是张量本身的值。

默认情况下，需要梯度的叶张量会保存 `.grad`；中间张量的梯度虽然被用于继续反传，却通常不默认保存在它自己的 `.grad` 属性里。上例调用 `u.retain_grad()`，正是为了教学观察时保留中间梯度 14。[叶张量与梯度保存规则](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.is_leaf.html)

不需要梯度的张量按 PyTorch 约定也属于叶张量，但这不表示它们会自动得到梯度。因此“是叶张量”和“需要保存梯度”不是同一句话。

还要留意类型转换：一个需要梯度的浮点张量经过实际发生的 `to(dtype=...)` 转换，可能成为新的非叶结果。初学时直接用目标 dtype/device 创建参数，可以避免“我拿到的参数为什么没有 grad”的混乱：

`torch.tensor(2.0, dtype=torch.float64, device="cpu", requires_grad=True)`。

整数和布尔 Tensor 不能像连续浮点参数一样开启梯度记录。类别标签通常不需要求导，权重则应使用支持求导的数值类型。

## 一个输入走两条路，autograd 也要相加

复用原来的分支例子：

$$
a=x^2,\qquad b=3x,\qquad L=(a+b)^2.
$$

当 $x=2$，$a=4$、$b=6$、$L=100$。经过 $a$ 的贡献为 $20\times4=80$，经过 $b$ 的贡献为 $20\times3=60$，合起来是 140。

```python
import torch

x = torch.tensor(2.0, dtype=torch.float64, requires_grad=True)
a = x ** 2
b = 3 * x
loss = (a + b) ** 2
loss.backward()

manual = 2 * (2.0 ** 2 + 3 * 2.0) * (2 * 2.0 + 3)
print("前向损失：", loss.item())
print("自动梯度、手算梯度：", x.grad.item(), manual)

def f(value):
    return (value ** 2 + 3 * value) ** 2

h = 1e-5
numerical = (f(2.0 + h) - f(2.0 - h)) / (2 * h)
print("中心差分：", round(numerical, 6))
```

三个结果都约为 140，但理由不同：手算和 autograd 使用导数规则，中心差分使用附近函数值作近似。差分有步长误差和浮点误差，所以检查通常使用合理容差，不要求最后一个二进制位都相同。

自动求导也不会把不可导点变成真正可导。例如 ReLU 在 0 的左右导数不同；本实验的 PyTorch 2.8 对 `torch.relu` 在 0 的反向结果采用 0。这是实现采用的约定，并没有推翻数学上的不可导性。数值梯度检查应避开这类拐点，或明确在检查什么。

## 为什么第二次梯度会变成两倍

`backward` 默认**累加**梯度，而不是覆盖已有梯度。这是为了支持多个损失、多个小批次的贡献相加，但也意味着程序必须明确何时清空旧值。

先用 $L=x^2$、$x=2$ 做一个短实验：

```python
import torch

x = torch.tensor(2.0, dtype=torch.float64, requires_grad=True)

(x ** 2).backward()
print("第一次：", x.grad.item())

# 重新进行前向计算，建立一份新的图，但仍使用同一个叶张量。
(x ** 2).backward()
print("未清零的第二次：", x.grad.item())

x.grad.zero_()
(x ** 2).backward()
print("清零后：", x.grad.item())

x.grad = None
(x ** 2).backward()
print("设为 None 后：", x.grad.item())
```

输出为 4、8、4、4。`zero_()` 后缀下划线表示原地修改：把已存在的梯度张量内容清成 0。`x.grad=None` 则移除当前保存的梯度，让后续反传重新写入。对这个简单例子，两种方式都避免叠上之前的 4；它们在是否保留梯度张量、如何表示“没有参与求导”上并不完全相同。

前两次各创建了新的前向结果，不是对同一个已经反传过的结果无限调用。对于需要保存中间值的计算，默认反传后会释放用于再次反传的部分记录；再对同一结果调用 backward 可能报错。通常每次更新后重新前向计算，不要为了消除报错就无条件加 `retain_graph=True`，那会保留额外记录，却不解决梯度累积或参数更新顺序的问题。[backward 的累积与图保留参数](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.backward.html)

## detach、clone 与 no_grad：三个不同问题

先问：是否希望这条运算路径继续向原参数传梯度？

`detach()` 得到一个不再连接当前求导图的结果。它**共享原存储**，并不自动复制数值。`clone()` 复制数值，但它本身是可微操作，梯度仍可传回原张量。若既要断开求导关系，又要独立副本，可以使用 `x.detach().clone()`。[detach](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.detach.html)、[clone](https://docs.pytorch.org/docs/2.8/generated/torch.clone.html)

看一次“值相同，导数不同”的例子：

```python
import torch

x = torch.tensor(2.0, dtype=torch.float64, requires_grad=True)
a = x ** 2
loss_detached = a + a.detach()
loss_detached.backward()
print("一条路径断开：", loss_detached.item(), x.grad.item())

x.grad = None
a = x ** 2
loss_cloned = a + a.clone()
loss_cloned.backward()
print("复制但两条路径都保留：", loss_cloned.item(), x.grad.item())

with torch.no_grad():
    untracked = x * 3
    explicitly_requested = torch.tensor(1.0, requires_grad=True)
print("no_grad 内运算结果：", untracked.requires_grad)
print("原参数仍需要梯度：", x.requires_grad)
print("显式创建的参数例外：", explicitly_requested.requires_grad)
```

两次损失值都是 8，但第一种梯度为 4，第二种为 8。第一种在反向传播时将 detached 分支当作不向 $x$ 回传的值，只有一个 $x^2$ 贡献；它不再等同于对原来的完整函数 $2x^2$ 求导。

`torch.no_grad()` 则是一个上下文：在这个范围内，普通运算不记录反向求导关系。它不会把原参数的 `requires_grad` 永久改成 False，也不会自动清空旧梯度。显式接收 `requires_grad` 参数的创建操作有例外，所以例子中新建的 `explicitly_requested` 仍需要梯度。[no_grad 及创建操作例外](https://docs.pytorch.org/docs/2.8/generated/torch.no_grad.html)

不要把 detach 当成“想改哪里就改哪里”的许可。由于它共享存储，原地修改 detached 结果可能影响原张量，甚至破坏后续反传需要的值。保存日志时可用 `tensor.detach().clone()` 或取出必要的 Python 数值，避免日志快照跟着后续修改变化。

### 为什么差分算出 8，反传却给了 4？ {#hold-one-branch}

上面断开一条路径后，试着再用中心差分检查。先别急着改步长。把 $x$ 从 2 改成 2.01 时，第二个平方项用 $2^2$，还是也要换成 $2.01^2$？

如果每次都重跑前向，两项都会变。即便写了 `detach()`，第二项在新的前向里也会重新算出 4.0401。要单独检查保留下来的那条反传路径，就先在原位置取出第二项的值 4，两边试算都用它。

```python
x0 = 2.0
fixed = x0 ** 2

def difference(f, h=0.01):
    return (f(x0 + h) - f(x0 - h)) / (2 * h)

print(round(difference(lambda x: x ** 2 + x ** 2), 6))
print(round(difference(lambda x: x ** 2 + fixed), 6))
```

第一行给出 8，第二行给出 4。两次试算在 $x=2$ 时的函数值都等于 8。走出这个点，第二项能不能跟着动，决定了我们检查的是哪一个导数。这个例子里即使把步长缩小十倍，两个答案也不会靠拢。

## 把第一步回归更新真正接起来

回到 [309 的四条训练记录](../03-math-ml/linear-regression-gradient-descent)：题数 `[1,2,4,5]`，分钟 `[3,5,8,11]`，起点 $w=b=0$，均方误差为 54.75。

已经手算过：

$$
\frac{\partial L}{\partial w}=-50,
\qquad
\frac{\partial L}{\partial b}=-13.5.
$$

学习率 0.05，应更新到 $w=2.5,b=0.675$，新损失 3.093125。这次让 autograd 提供梯度，我们只负责使用它。

```python
import torch

x = torch.tensor([1, 2, 4, 5], dtype=torch.float64)
y = torch.tensor([3, 5, 8, 11], dtype=torch.float64)
w = torch.tensor(0.0, dtype=torch.float64, requires_grad=True)
b = torch.tensor(0.0, dtype=torch.float64, requires_grad=True)

prediction = w * x + b
assert prediction.shape == y.shape
loss = ((prediction - y) ** 2).mean()
loss.backward()

print("初始损失：", loss.item())
print("梯度：", w.grad.item(), b.grad.item())

# 更新是我们执行的状态改变，不把它加入下一份求导图。
with torch.no_grad():
    w -= 0.05 * w.grad
    b -= 0.05 * b.grad

w.grad = None
b.grad = None
new_loss = ((w * x + b - y) ** 2).mean()

print("更新后的参数：", w.item(), b.item())
print("重新计算的损失：", new_loss.item())
print("参数仍为叶张量：", w.is_leaf, b.is_leaf)
```

这里把原地参数更新放在 `no_grad` 内，保留参数本身的叶张量身份；退出后，新的前向运算仍能正常建立新图。更新结束清掉旧梯度，避免以后再 backward 时混入上一步贡献。

两个梯度来自同一份更新前的 loss。不要先更新一个参数，再计算另一个参数本应属于旧位置的梯度。旧 loss 的数值也不会因为参数更新就自动变成新损失，所以必须重新前向计算。

这段程序只完成一次可手算更新，没有写完整训练器。后面组织模型和训练循环时，仍然是这些明确的动作：前向、损失、反向、更新、清理与检查。

## 多个输出时，要说明从哪里开始反传

前面 loss 都是一个数，可以理解为从 $\mathrm dL/\mathrm dL=1$ 开始反传。如果得到一个含多个元素的输出，不能省略“我们要对这些输出求什么组合”的问题。

例如 $q=[x_1^2,x_2^2]$，输入为 $[1,2]$。若目标是 $q_1+3q_2$，上游对 $q$ 的梯度就是 $[1,3]$：

```python
import torch

x = torch.tensor([1.0, 2.0], dtype=torch.float64, requires_grad=True)
q = x ** 2
q.backward(torch.tensor([1.0, 3.0], dtype=torch.float64))
print("指定上游贡献后的梯度：", x.grad.tolist())
```

结果为 `[2,12]`。第二个元素不是简单的 $2x_2=4$，还要乘上游贡献 3。如果目标是所有元素求和，先写 `q.sum().backward()` 就会传入全 1 的上游贡献。

这不是让 backward 返回完整的“每个输出对每个输入”的导数表，而是将上游贡献沿计算图反向传递，并把汇合路径的贡献相加。这个思路与链式法则中先有 $g_z$、再乘局部导数完全一致。

### 两个预测共用同一对参数 {#shared-predictions}

回到[第 308 课的两个预测](../03-math-ml/chain-rule-computation-graphs#two-predictions)。把上例中分别求平方的两个数换成两组题数的预计用时。参数只有一份，两条记录都要用它。

```python
import torch

params = torch.tensor([2., 1.], dtype=torch.float64, requires_grad=True)
w, b = params
z = torch.stack([2 * w + b, 3 * w + b])
z.backward(torch.tensor([-2., 2.], dtype=z.dtype))
print(z.tolist(), params.grad.tolist())
```

<details><summary>为什么偏置的梯度恰好抵消？</summary>

两组都用 6 分钟作为目标。预计 5 分钟的那组少算 1，预计 7 分钟的那组多算 1。对平方和，给两个输出的上游梯度依次是 −2 和 2。两条路径上的偏置系数都是 1，合起来为 0。斜率的系数不同，算出来是 $2\times (-2)+3\times 2=2$。程序应打印 `[5.0, 7.0] [2.0, 0.0]`。

如果要检查平均平方误差，可以重新运行程序，将上游梯度改成 `[-1., 1.]`。这次得到 `[1.0, 0.0]`。这里被求导的叶张量是 `params`，从中拆出的两个数共用这一份参数。

</details>

## 六个练习

### 1. 自动求导会顺便更新参数吗？

回到开头的 $L=(3w+1)^2$。取 $w=2$，执行一次 `loss.backward()` 后 w 会变成多少？w.grad 是多少？

<details>
<summary>查看解答</summary>

w 仍为 2，w.grad 为 42。backward 只计算并累加梯度，不替我们选学习率或执行更新。若之后指定学习率 $\eta$，才由更新代码计算 $w-\eta\times42$。

</details>

### 2. 为什么中间值没有 grad 也能反传？

没有调用 `u.retain_grad()` 时，中间张量 u 默认不保存自己的 grad，是不是说明经过 u 的路径被跳过了？

<details>
<summary>查看解答</summary>

不是。反传仍会计算并传递这条路径的梯度，只是默认不把中间梯度长期存入 u.grad。需要观察中间梯度时，在反传前调用 retain_grad；参数叶张量的梯度仍按规则保存。

</details>

### 3. 两次反传为什么不是两个独立更新？

$x=2$，先后对两份新计算的 $x^2$ 反传，未清零得到 grad=8。如果本意是每次用当前梯度更新一次，漏了什么？

<details>
<summary>查看解答</summary>

漏了明确的更新步骤与每次更新之间的梯度清理。两次 backward 只是把 4 和 4 加到同一叶张量的 grad 中，没有自动执行两次参数更新。实际循环中要按约定清空旧梯度、重新前向求损失、反传，再更新。

</details>

### 4. 断图与复制怎样组合？

要保存一份不参与反传、之后修改也不会影响原张量的数值快照，用 detach 就够了吗？

<details>
<summary>查看解答</summary>

不够。detach 断开求导关系，但共享存储。可以使用 detach().clone()，同时获得不连接旧图的结果与独立数值副本。仅用 clone 则数值独立，但求导关系仍可保留。

</details>

### 5. 再手算一个首步更新

若第一步梯度仍是 −50、−13.5，但学习率改成 0.01，起点仍为 0，新的 w、b 是多少？能直接断定此后始终下降吗？

<details>
<summary>查看解答</summary>

新参数为 $w=0.5,b=0.135$。不能只从一次梯度与学习率断定所有后续步骤都下降；每一步都要重新计算当前梯度，并检查目标、数值和步长。自动求导只帮忙求导，不自动保证优化过程成功。

</details>

### 6. 多输出的上游梯度

$x=[1,2]$，$q=x^2$。若目标是 $2q_1-q_2$，传入 backward 的上游向量是什么？x 的梯度是多少？

<details>
<summary>查看解答</summary>

上游向量为 $[2,-1]$，按元素乘局部导数 $[2x_1,2x_2]=[2,4]$，得到 $[4,-4]$。负号来自目标对第二个输出的系数，不表示自动求导出现了错误。

</details>

---
id: course-debugging-training-loop
title: 模型为什么不学习：从一小批数据开始排查
description: 固定九条练习请求，观察损失、梯度和参数变化，用零学习率、断开计算图和错绑优化器定位问题，再解释随机标签为何也可能被记住。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 412
prerequisites:
  - id: course-checkpoints-resume
    title: 保存了权重，为什么还接不上：检查点与训练恢复
    link: ./checkpoints-and-resume
related:
  - course-loss-input-contracts
  - course-multiclass-softmax-cross-entropy
goals:
  - 用固定小批次分开排查数据、梯度和优化器
  - 区分梯度为零、梯度缺失与参数没有更新
  - 定位有限损失背后的非有限梯度
  - 说明记住训练数据与泛化的不同，避免误读随机标签对照
sources:
  - title: Autograd debugging and anomaly detection
    url: https://docs.pytorch.org/docs/2.8/autograd.html#debugging-and-anomaly-detection
    version: PyTorch 2.8，对应小节与示例
  - title: Numerical accuracy
    url: https://docs.pytorch.org/docs/2.8/notes/numerical_accuracy.html
    version: PyTorch 2.8，浮点精度、极值与非有限数相关段落
  - title: clip_grad_norm_
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.utils.clip_grad_norm_.html
    version: PyTorch 2.8.0+cpu，本地完整函数及缩放实现
---

# 模型为什么不学习：从一小批数据开始排查

训练脚本能运行，loss 却一直不动。此时先把隐藏层加宽、训练时间翻倍，可能只是让一个错误运行得更久。

我们先缩小问题：固定几条记录，反复训练同一个 batch，关闭 Dropout、随机数据增强和其他不必要变化。先确认数据进得去、梯度传得回来、参数真的在更新，再恢复完整训练流程。

这种做法叫**单批拟合检查**，也常说“先过拟合一小批”。这里主动记住少量训练数据是排错手段，不是最终目标。成功说明当前计算链路至少能拟合这些输入；失败也不必然说明代码有 bug，还可能是标签矛盾、表示丢失信息或模型容量不足。

## 九条请求，先别换数据

沿用[三分类实验](../03-math-ml/multiclass-softmax-cross-entropy)的课程原创请求。每段文字变成三个关键词计数：

- 第 1 列：包含“什么”“解释”“含义”中的几项。
- 第 2 列：包含“计算”“概率”“矩阵”中的几项。
- 第 3 列：包含“代码”“python”“报错”中的几项；先转成小写再检查。

每个关键词只计算是否出现，不统计重复次数。它只是人工特征，不会理解否定和意图。

| 编号 | 文字 | 三列特征 | 标签 |
|---|---|---|---|
| t1 | 解释 token 的含义 | [2,0,0] | 概念 |
| t2 | 什么是训练 | [1,0,0] | 概念 |
| t3 | 解释矩阵的含义 | [2,1,0] | 概念 |
| t4 | 计算两个概率的和 | [0,2,0] | 数学 |
| t5 | 计算矩阵乘积 | [0,2,0] | 数学 |
| t6 | 请计算结果并解释步骤 | [1,1,0] | 数学 |
| t7 | 给我 Python 代码 | [0,0,2] | 代码 |
| t8 | 这段代码报错了 | [0,0,2] | 代码 |
| t9 | 用代码计算概率 | [0,2,1] | 代码 |

类别顺序固定为 `["概念","数学","代码"]`，对应标签 0、1、2。输入 shape 为 `(9,3)`，类别索引 shape 为 `(9,)`，不是 `(9,1)`。先打印这几行，比直接相信数据加载器有用。

用一个 `3 → 8 → 3` 的 ReLU 网络做三分类，总参数数目为：

$$
(3\times8+8)+(8\times3+3)=59.
$$

一次完整的小实验如下。训练中不换 batch，也不把它当验证集：

```python
import torch
from torch import nn
from torch.nn import functional as F

torch.manual_seed(29)
torch.set_num_threads(1)
x = torch.tensor([
    [2,0,0], [1,0,0], [2,1,0],
    [0,2,0], [0,2,0], [1,1,0],
    [0,0,2], [0,0,2], [0,2,1],
], dtype=torch.float64)
y = torch.tensor([0,0,0,1,1,1,2,2,2], dtype=torch.long)
model = nn.Sequential(
    nn.Linear(3, 8, dtype=torch.float64), nn.ReLU(),
    nn.Linear(8, 3, dtype=torch.float64),
)
optimizer = torch.optim.SGD(model.parameters(), lr=0.2)
initial_loss = F.cross_entropy(model(x), y).item()

for _ in range(250):
    optimizer.zero_grad(set_to_none=True)
    logits = model(x)
    loss = F.cross_entropy(logits, y)
    loss.backward()
    optimizer.step()

with torch.no_grad():
    logits = model(x)
    final_loss = F.cross_entropy(logits, y).item()
    accuracy = (logits.argmax(1) == y).double().mean().item()
print("更新前后 loss：", initial_loss, final_loss)
print("这九条的准确率：", accuracy)
assert accuracy == 1.0
assert final_loss < 0.03
```

固定课程环境中，loss 从约 1.250614 降到 0.019608，九条都分对了。这里的检查阈值属于给定数据、初始化、dtype、步数和学习率，不是对任意网络的承诺。

分类全对不要求交叉熵恰好为零。只要正确类别概率最高，argmax 就能选对；概率还没接近 1 时，交叉熵仍能继续下降。

如果这段成功，而完整脚本失败，可以逐一加回打乱、分批、正则化和设备迁移，找出差异从哪一步出现。一次加回所有机制，就又失去定位能力。

## 梯度不为零，参数也可能原地不动 {#which-weight}

先看只有一个参数的情况。输入 $x=2$，预测 $\hat y=wx$，目标为 0，当前 $w=1$：

$$
L=(2w)^2=4w^2,
\qquad \frac{dL}{dw}=8w=8.
$$

但如果学习率为 0，更新仍然是 $w_{\rm new}=w-0\times8=1$。

```python
import torch

w = torch.nn.Parameter(torch.tensor(1., dtype=torch.float64))
optimizer = torch.optim.SGD([w], lr=0.0)
optimizer.zero_grad(set_to_none=True)
loss = (2*w).square()
loss.backward()
before = w.detach().clone()
optimizer.step()
print("梯度：", w.grad.item())
print("参数变化：", (w.detach()-before).item())
assert w.grad.item() == 8.0
assert torch.equal(w.detach(), before)
```

因此日志至少要回答三个不同问题：loss 是否改变、梯度是否存在、参数是否更新。

多个参数可以把梯度摊平成向量，计算二范数：

$$
\|g\|_2=\sqrt{g_1^2+g_2^2+\cdots+g_d^2}.
$$

它把所有参数的梯度大小汇总成一个数。这里 $d$ 是参数元素总数，矩阵的每个元素也算一项。参数变化同样可以计算：

$$
\|\Delta\theta\|_2
=\|\theta_{\rm after}-\theta_{\rm before}\|_2.
$$

普通、无动量、无衰减的 SGD 有 $\Delta\theta=-\eta g$，因此 $\|\Delta\theta\|_2=\eta\|g\|_2$。这是本实验可以逐步核对的关系，不能直接套在 Adam、带动量或裁剪前梯度上。

即使当前 lr 不为零，还可能把优化器绑到了另一个对象。例如重新创建了 `model`，却沿用旧模型的 optimizer。当前模型收到梯度，优化器却只检查另一组参数。下面这个例子中，旧模型根本没有梯度，所以两个模型都不会动。可以比较它们是否指向同一组对象：

```python
import torch
from torch import nn

model = nn.Linear(1, 1, bias=False, dtype=torch.float64)
old_model = nn.Linear(1, 1, bias=False, dtype=torch.float64)
with torch.no_grad():
    model.weight.fill_(1.0)
optimizer = torch.optim.SGD(old_model.parameters(), lr=0.1)

x = torch.tensor([[2.]], dtype=torch.float64)
before = model.weight.detach().clone()
optimizer.zero_grad(set_to_none=True)
model(x).square().mean().backward()
optimizer.step()

model_ids = {id(p) for p in model.parameters()}
optimizer_ids = {id(p) for group in optimizer.param_groups for p in group["params"]}
print("优化器绑定正确：", model_ids == optimizer_ids)
print("当前模型梯度：", model.weight.grad.item())
assert model_ids != optimizer_ids
assert torch.equal(model.weight, before)
```

这是故意写错的例子。修复方式是让优化器绑定当前模型的参数，并明确何时加载它的历史状态，而不是在旁边再调用一次 `backward()`。

<details><summary>把当前模型交给新优化器，怎样确认这次真的改对了？</summary>

重新从头运行上例，只把创建 SGD 那行的 `old_model.parameters()` 换成 `model.parameters()`，并把最后两句断言改成下面三句。

```text
assert model_ids == optimizer_ids
torch.testing.assert_close(model.weight, before - 0.1 * model.weight.grad)
assert old_model.weight.grad is None
```

这次仍得到梯度 8，当前权重从 1 变成约 0.2。前后两次只看梯度检查不出区别。这里恰好打算训练当前模型的全部参数，才要求两个集合相等。若只训练最后一层，应对照那一层计划更新的参数。

</details>

## None 和 0 不是一回事

参数的 `grad is None` 表示目前没有存下该参数梯度。常见原因包括尚未反传、刚用 `set_to_none=True` 清空、参数被冻结、这次分支没有用到它，或计算图被断开。不能只看到 None 就认定某一种原因。

梯度张量存在但数值为 0，则可能是当前导数恰好为零、梯度相互抵消，或 ReLU 处在不传梯度的一侧。

下面故意在中间调用 `detach()`：

```python
import torch

w = torch.tensor(2., dtype=torch.float64, requires_grad=True)
a = torch.tensor(4., dtype=torch.float64, requires_grad=True)
h = (3*w).detach()
loss = (a*h).square()
loss.backward()
print("w 的梯度：", w.grad)
print("a 的梯度：", a.grad.item())
assert w.grad is None
assert a.grad.item() == 288.0
```

此时 $h=6$，下游仍能算出 $dL/da=2a h^2=288$，但没有沿着 $h$ 回到 $w$。网络可能仍靠下游部分降低 loss，所以“loss 在降”也不能证明所有想训练的层都在更新。

若把整个 logits detach 后再算 loss，通常会在 backward 时提示结果不需要梯度。强行给 detached loss 设置 `requires_grad=True`，只会让这个新叶张量有梯度，不会把已经断掉的路径接回来。类似地，过早调用 `.item()` 得到 Python 数字，再用 `torch.tensor` 包回去，也不能恢复原图。

## loss 正常，梯度却已经坏了

NaN 表示“不是一个数”（Not a Number），常出现在未定义运算；inf 表示超出有限范围的无穷值。不要等日志出现 NaN 才开始找原因：输入、前向中间结果、loss、梯度和更新后的参数都可能是第一个出问题的位置。

一个很小的例子：

```python
import torch
from torch.nn import functional as F

x = torch.tensor(0., dtype=torch.float64, requires_grad=True)
loss = torch.sqrt(x).square()
loss.backward()
print("前向 loss：", loss.item())
print("反向梯度：", x.grad.item())
assert torch.isfinite(loss)
assert not torch.isfinite(x.grad)

z = torch.tensor([-1000.], dtype=torch.float64, requires_grad=True)
naive = -torch.log(torch.sigmoid(z))
stable = F.binary_cross_entropy_with_logits(z, torch.ones_like(z))
stable.backward()
print("先 sigmoid 再 log：", naive.item())
print("稳定 loss 与梯度：", stable.item(), z.grad.tolist())
assert stable.item() == 1000.0
assert z.grad.item() == -1.0
```

第一个前向得到 0，但 sqrt 在 0 处的局部导数没有有限值，反向链路出现了 0 与无穷值相乘，产生 NaN。第二个例子中，极小的 sigmoid 结果下溢为 0，再取 log 得到无穷损失；直接从 logits 计算 BCE 则保留正确的有限损失和梯度。

因此排查时可以在关键位置用 `torch.isfinite(tensor).all()` 检查，发现异常就报告具体张量并停止。不要把所有 NaN 替换成 0 再继续训练，那可能只是把坏梯度藏起来。

需要找反向出错对应的前向位置时，可临时使用：

```text
with torch.autograd.detect_anomaly():
    # 把需要排查的前向和 backward 都放在这里
    ...
```

这里是作用域示意，完整的故障注入与捕获在 Lab 17。默认异常检测会对反向生成的 NaN 报错，并给出相关前向调用位置；它不是“所有数值问题都会被发现”的保证，也不能代替检查 inf。检测有额外开销，适合缩小后的排错运行，不应拿开启检测的耗时与普通训练比较。[官方异常检测说明](https://docs.pytorch.org/docs/2.8/autograd.html#debugging-and-anomaly-detection)

## 裁剪能限制步幅，不能修好错误目标

如果梯度有限但范数过大，可以按总范数裁剪。把梯度向量 $[3,4]$ 的范数 5 限制到 2，理想缩放系数为 $2/5$，得到 $[1.2,1.6]$。方向不变，长度缩短；不是把每个元素分别截到区间 $[-2,2]$。

```python
import torch
from torch import nn

p = nn.Parameter(torch.tensor([1., 2.], dtype=torch.float64))
p.grad = torch.tensor([3., 4.], dtype=torch.float64)
before_norm = nn.utils.clip_grad_norm_(
    [p], max_norm=2.0, error_if_nonfinite=True, foreach=False,
)
print("裁剪前总范数：", before_norm.item())
print("裁剪后梯度：", p.grad.tolist())
assert before_norm.item() == 5.0
assert torch.linalg.vector_norm(p.grad).item() <= 2.0
```

PyTorch 2.8 实现的分母还有 $10^{-6}$，所以结果略小于理想的 [1.2,1.6]。函数原地改变梯度，返回的是**裁剪前**的总范数。正常时点是 backward 之后、optimizer.step 之前。

裁剪不能修复标签错位、重复 softmax、detach 或 NaN。也没有“范数超过 1 一定有问题”的通用阈值：参数规模、损失平均分母、输入尺度都会改变范数。先检查发生了什么，再决定是否裁剪、裁多少。

## 打乱标签之后，什么结论才成立

Lab 17 用固定种子把九个标签重新排列。原标签每类三个，排列后仍是每类三个，但对应关系改变了。

在这次实际排列里：

- t4、t5 都是特征 [0,2,0]，却被赋为不同类别。
- t7、t8 都是特征 [0,0,2]，也被赋为不同类别。

对只看这三个特征的确定性模型，相同输入只能给同一预测。每对矛盾样本最多分对一个，所以九条最多分对七条，准确率上限为 $7/9$。这是由**当前表示与标签冲突**决定的，不是“随机标签一定不能学”。

还可以核对交叉熵下限。对于同一输入的一对不同标签，设两类概率为 $p_a,p_b$，两条 loss 之和为 $-\log p_a-\log p_b$。在 $p_a+p_b\le1$ 下，最好把它们各分一半，得到 $2\log2$。两对冲突贡献 $4\log2$，除以九条：

$$
L\ge\frac{4\log2}{9}\approx0.308065.
$$

这是允许每个不同特征自由指定分布时的理论下界；具体网络和有限训练步数未必达到它。

接着，给每条记录一个独立的九维编号特征：t1 为 [1,0,…,0]，t2 为 [0,1,…,0]，依次类推。使用这组输入，连线性分类器都能为每个编号保存各自的答案。Lab 17 在**同一组打乱标签**上训练 150 步，最终九条全部分对，loss 约 0.044557。

| 对照 | 输入/模型 | 实际训练准确率 | 实际 loss |
|---|---|---:|---:|
| 正常标签 | 关键词 / MLP，250 步 | 1 | 0.019608 |
| 学习率为 0 | 相同初始 MLP，10 步 | 0 | 1.250614 |
| 打乱标签 | 关键词 / MLP，250 步 | 7/9 | 0.335675 |
| 同样乱标签 | 独立编号 / 线性分类器，150 步 | 1 | 0.044557 |

各行用于回答不同排错问题，模型、表示或步数并不全相同，不能拿表格给算法排性能名次。编号查表能记住乱标签，却没有学会理解一条新请求。它说明单批全对是计算检查，后面仍要回到合理划分、基线和未参与训练的数据。

## 按哪条顺序查

先找第一处不正常的值，再看后面的错误信息。把你怀疑的环节和实际检查结果分别写下，试着解释为什么只看最后一行可能找错地方。

[下载第四编 CPU 实验包](/labs/neural-networks/neural-networks-v1.zip)，按[第 402 课](./torch-tensors)准备环境。解压后，在能看到 `labs` 文件夹的那一层，用已安装 PyTorch 的 Python 运行下面这条命令。

~~~sh
python -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device cpu
~~~

1. **先读几条原始数据和标签。** 检查类别映射、shape、dtype、重复输入与冲突标签，确认预处理没有把不同请求压成完全相同的输入。
2. **固定一小批，建立简单基线。** 关闭额外随机与正则，给模型足够表达这批数据的容量，使用明确预算。不要一开始同时搜索十个超参数。
3. **看梯度和参数两端。** 在清零后、反传后、更新后分别观察，确认优化器绑定正确。只看一个总范数还不够，必要时查看每层。
4. **定位第一个非有限值。** 先查输入和损失写法，再看学习率与梯度；用小复现和异常检测找到具体运算。
5. **逐项恢复真实流程。** 单批检查通过后，再比较完整数据、验证表现和迁移设备，不把训练集成功当作课程助手已经可用。

完整实验在 `labs/17-training-diagnostics`，CPU 即可运行：

```bash
python -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device cpu
python -X utf8 labs/17-training-diagnostics/check_examples.py
```

第一条默认不写文件；加 `--output labs/runs/lab17-run-a` 才保存到一个新目录。保存的每步参数、梯度和指标可用于复算，不需要根据曲线外观猜测优化器是否工作。

## 练习

### 1. 梯度存在，参数不动

某次梯度范数为 8，使用没有动量或衰减的 SGD，学习率为 0。参数变化范数应是多少？若为 lr=0.1 呢？

<details>
<summary>展开解答</summary>

分别为 0 和 0.8，因为 $\|\Delta\theta\|_2=\eta\|g\|_2$。前提是这里没有梯度裁剪、动量或额外衰减；否则要按实际更新规则计算。非零梯度只能说明有局部变化方向，不保证参数已经更新。

</details>

### 2. 缺失梯度和零梯度

参数 A 的 `grad` 是 None，参数 B 的 `grad` 是全零张量。能否认定两者都被 detach 了？

<details>
<summary>展开解答</summary>

不能。A 可能还未反传、被清空、被冻结、未经过当前分支或断图；B 可能实际参与了运算，只是当前导数为零或贡献相互抵消。应先固定观察时点为 backward 后，再沿前向依赖检查。detach 只是候选原因之一。

</details>

### 3. 两条一样的输入，两个不同答案

两个样本的特征完全相同，标签分别为 0 和 1。确定性模型在这两条上的最大准确率是多少？允许自由选择类别概率时，最小平均 CE 是多少？

<details>
<summary>展开解答</summary>

同一输入给相同 argmax，最多正确一条，准确率为 1/2。概率各为 1/2 时，两条平均 CE 为 $-\log(1/2)=\log2$。增加训练轮数不能让这种固定表示区分两个相同输入；需要检查信息和标签，而不是只调学习率。

</details>

### 4. 随机标签也训练全对

给每个样本独立编号后，随机标签训练达到 100%。这证明代码有数据泄漏吗？证明模型理解文字了吗？

<details>
<summary>展开解答</summary>

都不能直接证明。模型可以合法地记住训练编号与标签的对应关系；这不等于训练/验证划分泄漏，也不等于理解文字。要检查真正目标下未参与训练的输入，以及编号这类特征是否具有合理的使用意义。单批检查只说明这批数据能被拟合。

</details>

### 5. 有限 loss 的下一步

loss 是 0，但某个参数梯度是 NaN。是否可以先执行 optimizer.step，等下一步 loss 出问题再处理？

<details>
<summary>展开解答</summary>

不应继续。NaN 梯度可能马上把有限参数变成 NaN。先停止并保留出错输入、参数快照与运算信息，检查发生问题的反向路径。前向值有限不保证每个局部导数有限；正文的 sqrt 例子就展示了这一点。

</details>

### 6. 裁剪哪一部分

梯度为 [3,4]，总范数上限为 2。忽略数值稳定小量时，裁剪结果是什么？函数返回的数又是什么？

<details>
<summary>展开解答</summary>

总范数是 5，整体乘 $2/5$，得到 [1.2,1.6]。它不是逐元素截断得到 [2,2]。PyTorch 的 `clip_grad_norm_` 返回裁剪前总范数 5，并原地修改梯度；实现分母另加 $10^{-6}$，所以实际结果会略小。

</details>

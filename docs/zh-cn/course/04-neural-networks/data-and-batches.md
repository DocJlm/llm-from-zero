---
id: course-data-and-batches
title: 数据怎样分批：Dataset、DataLoader 与最后一小批
description: 将四条练习记录按三条一批读取，解释 Dataset、collate、shuffle 和 drop_last，并手算为什么评估不能直接平均各批的平均损失。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 407
prerequisites:
  - id: course-torch-training-step
    title: 一次训练更新：前向、损失、反传与 SGD 各做了什么
    link: ./training-step
related:
  - course-data-splits-generalization
  - course-numpy-shapes-axes-broadcasting
goals:
  - 将一条样本和一批样本的形状对应起来
  - 区分取样本、决定顺序与合并样本的职责
  - 正确处理 shuffle、drop_last 和不足一批的数据
  - 用总误差与实际样本数计算整体评估结果
sources:
  - title: torch.utils.data
    url: https://docs.pytorch.org/docs/2.8/data.html
    version: PyTorch 2.8，Dataset、自动分批、collate、进程与 DataLoader 参数
---

# 数据怎样分批：Dataset、DataLoader 与最后一小批

上一章一次把四条记录全部送进模型。若记录多到放不下，就需要每次取一部分；即使放得下，也可能希望每小批更新一次参数。但先别急着修改训练循环，得确认“每次拿到了谁”。

仍用这四条构造的练习用时记录：

<div class="compact-numbers">

| 编号 | 题数 | 分钟 |
|---|---:|---:|
| t1 | 1 | 3 |
| t2 | 2 | 5 |
| t3 | 4 | 8 |
| t4 | 5 | 11 |

</div>

若设置每批最多三条，顺序读取就得到 `[t1,t2,t3]` 和 `[t4]`。第二批只有一条。这一点会影响形状、损失的平均，以及一轮到底进行了几次参数更新。

## 先把“一条记录”定义好

PyTorch 的 **Dataset（数据集对象）**负责回答“第几条样本是什么”。本章采用能按编号索引的数据集：

- `__len__` 返回有多少条。
- `__getitem__` 接收一个位置，返回该位置的样本。

**DataLoader（数据加载器）**再决定按什么顺序取、每次取多少条，以及怎样把这些样本合到一起。

```python
import torch
from torch.utils.data import Dataset, DataLoader

class PracticeDataset(Dataset):
    def __init__(self):
        self.rows = [("t1", 1., 3.), ("t2", 2., 5.),
                     ("t3", 4., 8.), ("t4", 5., 11.)]

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        record_id, questions, minutes = self.rows[index]
        return {
            "id": record_id,
            "x": torch.tensor([questions], dtype=torch.float64),
            "y": torch.tensor([minutes], dtype=torch.float64),
        }

def main():
    dataset = PracticeDataset()
    print("样本数：", len(dataset))
    print("单条形状：", tuple(dataset[0]["x"].shape))
    loader = DataLoader(dataset, batch_size=3, shuffle=False,
                        drop_last=False, num_workers=0)
    print("批数：", len(loader))
    for batch in loader:
        print(batch["id"], tuple(batch["x"].shape), tuple(batch["y"].shape))

if __name__ == "__main__":
    main()
```

单条 `x` 是 `(1,)`，表示一项特征。合成一批后，最外面增加批次维：

$$
(1,)\quad\longrightarrow\quad(B,1).
$$

因此第一批 `x/y` 都是 `(3,1)`，第二批都是 `(1,1)`。字符串编号会组成列表，便于核查数据顺序；它们不传给数值模型。

`len(dataset)` 是 4，`len(loader)` 是 2。这里的数据集能索引且长度固定，所以批数能准确算出。若将来从无限数据流不断读取，不能直接套用这个长度关系；PyTorch 另有面向可迭代数据流的数据集类型，本章不混用两种机制。

## 谁把三条样本装成一个 Tensor

这个步骤叫 **collate（批内整理）**。默认的整理函数看到三条形状相同的 Tensor，就在外面叠一维；看到字典，则按相同键分别整理。它不是把三条记录的数值相加。

本例特意让每条记录中的数值字段返回 Tensor。如果每条 `x` 返回普通列表 `[questions]`，默认整理会按列表结构逐项处理，例如三条题数会整理成一个长度为 1 的列表，里面装着形状为 `(3,)` 的 Tensor。要拿到 `(3,1)`，可以像上面那样在单条记录里就返回 Tensor。遇到形状不对，先打印一条样本，再打印一批，别直接在模型里添加未知的 `reshape`。

数据本来是普通字典时，也可以明确写一个 `collate_fn`：

```python
import torch
from torch.utils.data import DataLoader

def collate_practice(rows):
    return {
        "id": [row["id"] for row in rows],
        "x": torch.tensor([[row["questions"]] for row in rows], dtype=torch.float64),
        "y": torch.tensor([[row["minutes"]] for row in rows], dtype=torch.float64),
    }

def main():
    records = [
        {"id": "t1", "questions": 1., "minutes": 3.},
        {"id": "t2", "questions": 2., "minutes": 5.},
        {"id": "t3", "questions": 4., "minutes": 8.},
        {"id": "t4", "questions": 5., "minutes": 11.},
    ]
    loader = DataLoader(records, batch_size=3, collate_fn=collate_practice,
                        shuffle=False, num_workers=0)
    for batch in loader:
        print(batch["id"], batch["x"].tolist(), batch["y"].tolist())

if __name__ == "__main__":
    main()
```

传给 `collate_practice` 的是“这次选中的样本组成的列表”，长度可能是 3，也可能是 1。函数从实际收到的列表构造结果，不把批大小写死。

这里的 `records` 是可按位置读取且有长度的 Python 列表，也可以直接交给加载器。自定义 Dataset 的价值是将取样、文件读取或转换封装清楚，并不要求把已经简单的数据强行包装成复杂类。

以后句子长短不同，常需在 collate 中整理长度、补齐位置并生成有效位置标记；但整理样本不意味着偷偷从验证集学习均值，也不应该把输入与标签分别打乱。[PyTorch 数据文档](https://docs.pytorch.org/docs/2.8/data.html#working-with-collate-fn)说明了默认和自定义整理的分工。

## shuffle 改顺序，不改数据划分

`shuffle=True` 对本章这种可索引的数据集，在每次完整遍历时重新安排样本顺序。训练时常用它减弱固定顺序的影响，例如数据原本按类别排好，连续更新可能总先遇到一种类别。

但它不会把训练集变成验证集，也不会自动防止相似文档泄漏。训练、验证、测试应先按任务条件分好，各自创建加载器。对时间顺序有要求的任务，也不能未经判断就打乱。

用独立随机数生成器，让一次实验的顺序能够复查：

```python
import torch
from torch.utils.data import DataLoader, TensorDataset

def main():
    ids = torch.arange(4)
    dataset = TensorDataset(ids)
    generator = torch.Generator().manual_seed(20260919)
    loader = DataLoader(dataset, batch_size=3, shuffle=True,
                        generator=generator, num_workers=0)
    for epoch in range(2):
        batches = [batch_ids.tolist() for (batch_ids,) in loader]
        print("遍历轮次：", epoch + 1, "批内编号：", batches)

if __name__ == "__main__":
    main()
```

**epoch（一轮）**通常表示完整遍历一次训练数据。本例每轮有两批，四个编号各出现一次。随机状态在第一轮消耗后继续推进；不要在每轮开头无意中重设同一个种子，否则容易反复得到相同顺序。

两轮可能不同，也可能碰巧相同；“随机”不承诺每次必然变化。固定种子也不是所有环境下逐位复现的万能开关，本章限定当前CPU版本和加载方式。

## drop_last 会真的丢掉记录

对于本章四条样本、每批三条的设置：

| 设置 | 批大小 | 本轮读取条数 |
|---|---|---:|
| `drop_last=False` | 3、1 | 4 |
| `drop_last=True` | 3 | 3 |

有些训练方法需要固定批大小，可以选择丢掉不足一批的数据，但要知道代价。本章的线性层可以处理不同批大小，没有这个必要。

评估时通常应保留最后一批，否则统计范围悄悄变了。若不打乱顺序还总是丢最后一批，同几条记录可能始终没有被使用；若打乱，丢弃位置对应哪些记录会变化，但每轮仍没有覆盖全部样本。

不要为了第二批 `B=1` 报错就打开 `drop_last`。常见根源是代码把 `B=3` 写死，或使用不带参数的 `squeeze()` 将批次维也删掉。只想移除最后的单输出维时，应明确使用 `squeeze(-1)`，并核对后续接口需要什么形状。

<details><summary>一个样本和一个数字，怎样区分？</summary>

沿用开头的加载器，在循环中比较 `batch["x"].squeeze().shape` 和 `batch["x"].squeeze(-1).shape`。前三条合在一起时，这两种写法都给出 `(3,)`。轮到 t4 单独成批时，前者把 `(1,1)` 变成了 `()`，后者保留 `(1,)`。如果下一行要取 `shape[0]` 统计实际条数，第一种写法会在最后一批才报错。

</details>

## 两批平均损失，再平均一次，为什么会错

为了只观察评估，我们固定参数 $w=2,b=0$，不做更新。四条预测为 $[2,4,8,10]$，平方误差为：

$$
[1,1,0,1].
$$

全部记录的平均误差为 $3/4=0.75$。但按三条加一条分批，两个批内均值为 $2/3$ 和 1。如果直接再平均：

$$
\frac{(2/3)+1}{2}=\frac56\approx0.833333.
$$

最后那一条记录单独占了整体权重的一半，前面每条却只占六分之一。

<figure>
  <img src="/images/neural-networks/batch-averages.png" alt="四条记录等权时各占四分之一；将3条和1条两批的均值等权平均，前三条各占六分之一，最后一条却占二分之一。" />
  <figcaption>固定模型、同样四条记录，只改变平均规则。这里的权重指统计时的份额，不是模型的可训练参数；图中没有参数更新。</figcaption>
</figure>

让四条记录各占四分之一，就得到：

$$
\frac{3\times(2/3)+1\times1}{3+1}=0.75.
$$

也就是保留**误差总和**和**实际样本数**，最后只除一次。

```python
import torch
from torch.utils.data import DataLoader, TensorDataset

def main():
    x = torch.tensor([[1.], [2.], [4.], [5.]], dtype=torch.float64)
    y = torch.tensor([[3.], [5.], [8.], [11.]], dtype=torch.float64)
    loader = DataLoader(TensorDataset(x, y), batch_size=3,
                        shuffle=False, drop_last=False, num_workers=0)
    total_squared_error = 0.
    total_samples = 0
    batch_means = []
    with torch.no_grad():
        for batch_x, batch_y in loader:
            prediction = 2 * batch_x
            assert prediction.shape == batch_y.shape
            errors = (prediction - batch_y).square()
            total_squared_error += errors.sum().item()
            total_samples += batch_y.shape[0]
            batch_means.append(errors.mean().item())
    if total_samples == 0:
        raise ValueError("没有可评估的样本")
    print("两批均值：", batch_means)
    print("正确整体均值：", total_squared_error / total_samples)
    print("错误的均值再平均：", sum(batch_means) / len(batch_means))

if __name__ == "__main__":
    main()
```

这里每条只有一个输出，所以“元素数”与“样本数”相同。若一条有多个输出、不同句子有不同数量的有效位置，分母要依据你定义的损失改变，不能永远写 `shape[0]`。下一章会具体拆开这些口径。

还要注意：本例评估期间参数固定。如果训练过程中每批都会更新，那么各批损失来自不同的参数状态；即使按样本加权，它也只是训练过程的一项统计，不能冒充最终模型在整份数据上的损失。要得到后者，应固定最终参数再遍历一次。

### 结果恰好是 0.75，程序就算对了吗？ {#which-three}

给四条记录从零开始编号。第三条 `t3` 的编号是 2，平方误差正好是 0。假设每批三条，丢掉最后不足一批的记录。这次让它排在最后，会发生什么？

| 实际收到的三条 | 没收到的记录 | 误差总和 | 除以实际条数 3 | 误除以原条数 4 |
| --- | --- | ---: | ---: | ---: |
| t1、t2、t3 | t4 | 2 | 2/3 | 0.5 |
| t1、t2、t4 | t3 | 3 | 1 | 0.75 |

第二行的最后一个数看起来完全正确。原因是少加了一个零，误差总和碰巧没变。**拿正确答案核过一次，还要检查哪些编号真的参加了计算。**

把下面的代码保存为 `which_three.py`，在装好 PyTorch 的环境里运行 `python which_three.py`。这里的 `sampler` 直接给出取样顺序，便于重现这两种情况。四个输入输出都是整数，固定预测为题数的两倍。

```python
import torch
from torch.utils.data import DataLoader, TensorDataset

x = torch.tensor([1, 2, 4, 5])
y = torch.tensor([3, 5, 8, 11])
data = TensorDataset(x, y)
for order in ([0, 1, 2, 3], [0, 1, 3, 2]):
    loader = DataLoader(data, batch_size=3, sampler=order,
                        drop_last=True, num_workers=0)
    error_sum = 0
    seen = 0
    for questions, minutes in loader:
        error_sum += (2 * questions - minutes).square().sum().item()
        seen += len(questions)
    print(order[-1], seen, error_sum, error_sum / seen, error_sum / len(data))
```

每行先打印留在最后、没被读到的编号，再打印实际条数、误差总和和两种除法的结果。第一行开头是 `3 3 2`，第二行是 `2 3 3`。把 `drop_last` 改成 `False` 后，最后一条也参加了计算。此时第一列只表示排在末尾的编号，后面四项都应是 `4 3 0.75 0.75`。

<details class="check-question"><summary>把四条记录的 24 种顺序各走一遍，能抵消错用分母的影响吗？</summary>

每条记录都有 6 次排在末尾。丢掉一条以后，有 18 次误差和是 2，有 6 次是 3。按实际读到的三条求均值，再把 24 次结果等权平均，得到 0.75。若次次都除以四，平均就成了 0.5625。

这里用到了每种顺序都恰好出现一次，而且模型没变。训练时参数在更新，不能指望多跑几轮就自动修好这个错误。

</details>

换成 60,000 条记录、每批 256 条。保留尾批时，第 235 批只有 96 条。丢掉这一批，实际只读到 $234\times256=59{,}904$ 条。假设每条损失恰好都是 1，实际读到的样本平均损失仍是 1。要是程序最后除以 60,000，就会报出 0.9984。连模型都没动，报告里的损失却变小了。

同样的问题会延伸到多卡训练。等读到[采样器与加载器分别丢掉了谁](../12-training-systems/data-parallel-training#count-presentations)，再试一次按编号核对。

## 先用 num_workers=0，把错误看清楚

`num_workers` 决定使用多少个额外数据加载进程，0 表示在当前主进程取数据。它不是模型层数，也不是每批的线程数。四条小记录用0足够，错误也容易直接定位。

在使用新进程启动方式的平台上，子进程可能重新导入主脚本。前两个例子把数据集类和整理函数放在文件顶层。若要给刚才的 `which_three.py` 增加工作进程，也要先把创建数据、加载器和循环的部分缩进到 `main()` 里。脚本入口照下面的方式写。

```python
def main():
    print("这里只示范程序入口保护")

if __name__ == "__main__":
    main()
```

这段入口保护本身不改变训练算法。它帮助避免模块被子进程导入时又执行一遍主程序。自定义collate应写成顶层函数，不要为了省一行改成捕获局部变量的lambda，再期待它在所有多进程场景都可用。

本章固定 `num_workers=0`，没有运行多进程性能测试。增加worker可能加快实际文件读取，也可能增加开销和内存；先让数据和形状正确，再按真实瓶颈决定数量。平台差异和主入口要求见 [数据加载进程说明](https://docs.pytorch.org/docs/2.8/data.html#platform-specific-behaviors)。

## 六个练习

### 1. 批大小与批数

10条记录，每批4条，`drop_last=False` 与 `True` 分别产生哪些批大小？

<details><summary>展开解答</summary>

保留最后一批时为4、4、2，共3批；丢弃时为4、4，共2批，本轮只使用8条。这个结论针对有限、可索引的数据集与普通分批方式。

</details>

### 2. 单条形状

每条输入是 `(5,)`，这批有3条，默认按Tensor叠批后是什么形状？最后只剩1条呢？

<details><summary>展开解答</summary>

分别是 `(3,5)` 和 `(1,5)`。第一维是本批实际记录数；只有一条时这维也不应被随意删掉。

</details>

### 3. 评估分母

两批分别含4条和2条，批内平均损失为1和4。整体样本平均损失是多少？

<details><summary>展开解答</summary>

$(4\times1+2\times4)/(4+2)=2$。直接平均两个批均值得2.5，让第二批每条记录拥有更大权重。

</details>

### 4. 每轮同一个种子

为什么在每轮刚开始时创建一个新Generator，并把种子都设为42，可能让shuffle重复？

<details><summary>展开解答</summary>

每次都把随机数状态重置回同一起点。在数据和其他条件一致时，产生的顺序也会重复。需要可复查且逐轮推进的随机顺序时，在循环外创建生成器，并让它持续消耗状态。

</details>

### 5. 最后一条被丢弃

本章固定 $w=2,b=0$，关闭shuffle且设 `drop_last=True`，所得MSE是多少？能称为四条记录的MSE吗？

<details><summary>展开解答</summary>

只剩前三条，平方误差为1、1、0，MSE是2/3。不能称为四条记录的结果，第四条没有被评估；完整四条应为0.75。

</details>

### 6. 哪一处整理输入和标签

Dataset返回单条字典，DataLoader设置batch_size=3。自定义collate收到的是单条样本，还是选中的几条？能否分别打乱x和y？

<details><summary>展开解答</summary>

自动分批时收到选中的样本列表，最后一批长度可能不足3。输入和标签必须保持对应关系，不能各自独立打乱。需要改变顺序时应以整条样本为单位。

</details>

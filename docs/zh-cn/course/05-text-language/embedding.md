---
id: course-token-embeddings
title: 从 token 编号到向量：Embedding 是怎样查表和学习的
description: 用手工小矩阵核对查表、one-hot乘法与重复编号梯度，分清输入嵌入、输出头、padding和权重绑定。
kind: course
part: 第五编 · 文字与语言建模
order: 503
prerequisites:
  - id: course-tokenizers-bpe
    title: 怎样把文字变成编号：自己做一个 BPE 分词器
    link: ./tokenizers-and-bpe
related:
  - course-torch-modules-parameters
  - course-multiclass-softmax-cross-entropy
goals:
  - 把编号序列映射到向量，并逐维解释 batch、time、channel
  - 手算查表与one-hot乘法的等价关系和重复编号的梯度
  - 分清输入Embedding与输出头，理解共享权重实际共享什么
  - 说明padding_idx能控制哪条梯度路径，不能替代哪些mask
sources:
  - title: PyTorch Embedding
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.Embedding.html
    version: PyTorch 2.8，API正文与本地2.8.0源码
  - title: PyTorch Linear
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.Linear.html
    version: PyTorch 2.8，权重形状与forward
  - title: Using the Output Embedding to Improve Language Models
    url: https://aclanthology.org/E17-2025/
    version: Press与Wolf，EACL2017，§1与§3
---

<script setup>
import TiedTables from '../../../.vitepress/theme/components/TiedTables.vue'
</script>

# 从 token 编号到向量：Embedding 是怎样查表和学习的

上一章把 `AI AI` 编码为 `[258,257]`。这两个整数能定位词表中的字节片段，但还不能直接拿来表示“AI 比别的词大多少”。

假设把编号 257 和 17 所指的两个 token 对调，同时更新所有相关映射，它的文字含义不该改变。因此，不能把编号本身当作有大小关系的连续特征，直接认为 258 与 257 很相似、与 65 差得远。

常见做法是为每个编号准备一行可训练的数字。输入哪个编号，就取哪一行。这张表叫**嵌入表（embedding table）**，取出的向量叫**嵌入（embedding）**。先从四行、每行两个数开始。

## 一张能用手核对的表

设词表大小为 $V=4$，每个向量宽度为 $C=2$：

$$
E=
\begin{bmatrix}
0&0\\
1&2\\
-1&1\\
2&0
\end{bmatrix}
\in\mathbb R^{4\times2}.
$$

行编号从 0 开始。编号 1 查到 $[1,2]$，编号 2 查到 $[-1,1]$，再次遇到编号 1，仍然查到同一行 $[1,2]$。

这些数由我们手工指定，只为了计算；它们不是任何模型学到的语义坐标。本节的编号0也是一个普通条目，表中恰好写成零，不代表它天然就是padding。

把两条长度为三的序列放进一个 batch：

$$
I=
\begin{bmatrix}
1&2&1\\
3&0&2
\end{bmatrix}.
$$

查表结果的形状会多出最后一维：

| 对象 | 形状 | 每个轴是什么 |
|---|---|---|
| 编号 $I$ | $(2,3)$ | 两条序列，每条三个位置 |
| 嵌入表 $E$ | $(4,2)$ | 四个编号，每行两个数 |
| 输出 $H$ | $(2,3,2)$ | 序列、位置、向量分量 |

序列数通常记作 **batch，$B$**；序列位置数通常记作 **time，$T$**，这里是离散位置而非秒数；向量宽度记作 **channel，$C$**。有些资料用 $d$ 或 hidden size 表示最后一维，读公式时先确认轴的含义。

下面代码独立可运行。后面没有特别说明的短代码，都可单独保存为 `embedding_demo.py`，在已有 PyTorch 环境中用 `python -X utf8 embedding_demo.py` 执行。

```python
import torch
from torch import nn

ids = torch.tensor([[1,2,1], [3,0,2]], dtype=torch.long)
table = torch.tensor([[0.,0.], [1.,2.], [-1.,1.], [2.,0.]], dtype=torch.float64)
embedding = nn.Embedding(4, 2, dtype=torch.float64)
with torch.no_grad():
    embedding.weight.copy_(table)

h = embedding(ids)
print("输入 / 输出：", ids.shape, h.shape)
print(h.tolist())
print("参数数目：", sum(p.numel() for p in embedding.parameters()))
```

第一条序列得到 `[[1,2],[-1,1],[1,2]]`，第二条得到 `[[2,0],[0,0],[-1,1]]`。整张表有 $4\times2=8$ 个参数，编号张量本身不是可训练参数。

## 查表为什么等价于 one-hot 乘矩阵

**one-hot（独热）向量**只有一个位置为1，其余为0。例如编号1对应：

$$
o_1=[0,1,0,0].
$$

它与嵌入表相乘时，恰好只留下第1行：

$$
\begin{aligned}
o_1E
&=0[0,0]+1[1,2]\\
&\quad+0[-1,1]+0[2,0]\\
&=[1,2].
\end{aligned}
$$

对一般位置 $(b,t)$，设其编号为 $i_{b,t}$。定义 $O_{b,t,k}$：当 $k=i_{b,t}$ 时为1，否则为0，则

$$
H_{b,t,j}
=\sum_{k=0}^{V-1}O_{b,t,k}E_{k,j}
=E_{i_{b,t},j}.
$$

$k$遍历词表行，$j$遍历向量分量。批量 one-hot 张量形状为 $(B,T,V)$，最后两维执行矩阵乘法，得到 $(B,T,C)$。

```python
import torch
from torch.nn import functional as F

ids = torch.tensor([[1,2,1], [3,0,2]], dtype=torch.long)
table = torch.tensor([[0.,0.], [1.,2.], [-1.,1.], [2.,0.]], dtype=torch.float64)
onehot = F.one_hot(ids, num_classes=4).to(torch.float64)
by_multiplication = onehot @ table
by_lookup = F.embedding(ids, table)
print("one-hot形状：", onehot.shape)
print("两种结果相同：", torch.equal(by_multiplication, by_lookup))
```

数学等价不意味着工程上应先造出巨大 one-hot。词表可能有数万乃至更多条目，而每个位置只有一个1；直接查表不必存储这批几乎全零的数据。这里展开 one-hot，是为了看清运算和梯度。

## 同一个编号出现两次，梯度加在哪里

暂时选择一个便于手算的标量：

$$
L=\sum_{b,t,j}H_{b,t,j}.
$$

这只是梯度练习，不是语言模型训练目标。每个输出分量对 $L$ 的贡献都是1。

表中第1行被取了两次，于是 $E_{1,0}$ 和 $E_{1,1}$ 都各贡献两次，梯度为 $[2,2]$。第2行同样两次；第0、3行各一次，所以整张梯度表为：

$$
\frac{\partial L}{\partial E}
=
\begin{bmatrix}
1&1\\
2&2\\
2&2\\
1&1
\end{bmatrix}.
$$

更一般地，如果上游传来的梯度为 $G_{b,t,j}$，

$$
\frac{\partial L}{\partial E_{k,j}}
=\sum_{(b,t):\,i_{b,t}=k}G_{b,t,j}.
$$

不同位置对同一行的贡献要**相加**，不能让最后一次赋值覆盖前面的梯度。上游梯度若不同，也不能只数次数。

```python
import torch
from torch import nn
from torch.nn import functional as F

ids = torch.tensor([[1,2,1], [3,0,2]], dtype=torch.long)
table = torch.tensor([[0.,0.], [1.,2.], [-1.,1.], [2.,0.]], dtype=torch.float64)
a = table.clone().requires_grad_()
b = table.clone().requires_grad_()
F.embedding(ids, a).sum().backward()
(F.one_hot(ids, 4).to(torch.float64) @ b).sum().backward()
print(a.grad.tolist())
print("梯度相同：", torch.equal(a.grad, b.grad))

with torch.no_grad():
    a -= 0.1 * a.grad
print("第1行更新后：", a[1].tolist())
```

最后一行是 `[0.8,1.8]`。我们更新的是表里的数字，编号1仍然是1。默认 Embedding 的 `scale_grad_by_freq=False`，采用上述相加规则；开启按频次缩放或指定 padding 行后，梯度合同会有所不同。[PyTorch 2.8 Embedding](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Embedding.html)

“查表本身没有乘法，所以不能学习”是误解：取出的值来自参数，后续损失仍能通过索引把梯度传回相应行。相反，整数编号只是选择行的离散索引，不能靠把它改成浮点并开启 `requires_grad` 来学习分词。

## 接回上章的真实编号

Lab20 使用0–255基础字节、EOS256、片段257和258。输入嵌入表至少要有259行。若还要加入填充和起始标记，需要另外安排编号，而不是随手借用一个已有字节。

在[第五编实验包](/labs/text-language/text-language.zip)中打开 `labs/21-language-objectives/tokenizer.json`，可以对照两条合并规则。Lab21 给填充与开始标记另外分配了编号。

| 编号 | 本实验的用途 |
|---|---|
| 0–255 | 全部单字节 |
| 256 | 序列结束 EOS |
| 257、258 | Lab20 学到的两个片段 |
| 259 | 填充 PAD |
| 260 | 序列开始 BOS |

因此本实验词表大小为261。PAD和BOS是本实验扩展的协议，不是上章BPE新训练出来的两个片段。

同一个分词器与模型必须对编号含义达成一致。如果把 token 名称保留、编号顺序重新排了一次，却没有相应调整嵌入表，程序可能仍能运行，但每个输入都会查到错误的行。

单独的 Embedding 不知道一个 token 前面是什么。同一编号在“我学AI”和“AI课程”中会查到相同向量。后续处理上下文的网络才可能产生不同的表示。本章不把一张刚初始化的表解释成已经学会语言，也不把某个分量随意命名为“情绪”“难度”。

## 输出头不是反向查字典

假设上下文处理后，一个位置得到宽度为 $C$ 的向量 $h$。要为词表里的每一个候选 token 打分，可以使用**输出头（output head）**：

$$
z=hW^\mathsf T+b,
\qquad W\in\mathbb R^{V\times C}.
$$

$z$包含$V$个原始分数，也就是logits；$b$是可选的长度$V$偏置。输入侧是“一个编号→一个向量”，输出侧是“一个向量→所有候选的分数”。后者通常不是查表操作的逆运算。

取 $h=[1,2]$，假设输出矩阵恰好采用前面那张 $E$，且无偏置，各候选的点积分数为：

$$
z=[0,5,1,2].
$$

候选1得分最高，但输出的不是整数1，而是四个分数；softmax可将它们转换成概率。训练时直接把logits交给交叉熵，别先softmax再当作logits输入。

`nn.Linear(C,V)` 内部权重布局是 $(V,C)$，支持把 $(B,T,C)$ 的最后一维映射成 $(B,T,V)$。它不会把batch与位置轴混进候选类别轴。

## 权重绑定到底省了哪一份参数

输入表 $E$ 与输出矩阵 $W$ 可以分别训练，也可以约束为同一个参数：

$$
W=E.
$$

这叫**权重绑定（weight tying）**。当输入/输出词表编号一致，且上下文向量宽度匹配时，无偏置版本中这两部分从 $2VC$ 个参数变成 $VC$ 个。不是整个模型一定缩小一半：中间网络仍有自己的参数。宽度不同还需要相应映射，不能硬把形状不符的矩阵赋过去。

```python
import torch
from torch import nn

embedding = nn.Embedding(4, 2, dtype=torch.float64)
head = nn.Linear(2, 4, bias=False, dtype=torch.float64)
head.weight = embedding.weight
model = nn.ModuleDict({"embedding": embedding, "head": head})
print("同一个参数：", head.weight is embedding.weight)
print("去重后的参数数目：", sum(p.numel() for p in model.parameters()))
print("输出形状：", head(embedding(torch.tensor([[1,2]], dtype=torch.long))).shape)
```

参数数目为8，输出形状为$(1,2,4)$。应在建立优化器之前完成绑定，并用整个模型的 `parameters()` 管理共享参数，不要手工把同一个参数重复塞进更新列表。

`head.weight.copy_(embedding.weight)` 只复制当时的数值，不等于绑定。之后两份参数可能收到不同梯度并逐渐分开。真正绑定时，两条计算路径的梯度会汇入同一张表。[Press与Wolf，权重绑定分析](https://aclanthology.org/E17-2025.pdf)

共享可以减少参数，也限制了两张表独立变化的自由度。这里没有比较任务质量，不据这个八参数例子宣称绑定一定改善所有模型。

### 两个名字，为什么只算一张表？ {#count-tied-tables}

把刚才的小表做成两份，起初每个格子的值都一样。现在只改输入表的第二行第一格，输出头对应的格子会跟着变吗？先切换两种接法，再把四行小表换成真实模型的尺寸。两根条使用同一刻度，上面按名字累加，下面遇到同一个参数对象只算一次。

<TiedTables />

下面的程序重新建两次模型。每次都先给两张表填入相同的数。要分辨它们有没有绑定，应该看哪一项？

```python
import torch
from torch import nn

for tied in (True, False):
    embedding = nn.Embedding(4, 2)
    head = nn.Linear(2, 4, bias=False)
    if tied:
        head.weight = embedding.weight
    else:
        with torch.no_grad():
            head.weight.copy_(embedding.weight)
    model = nn.ModuleDict({"embedding": embedding, "head": head})
    print(head.weight is embedding.weight,
          sum(t.numel() for t in model.state_dict().values()),
          sum(p.numel() for p in model.parameters()))
```

绑定时得到 `True 16 8`，只复制数值时得到 `False 16 16`。第一项直接检查身份。第二项遍历保存状态时的名字，输入和输出各占一个名字。第三项遍历模型参数，默认去掉重复对象。一般模型的状态字典还可能有不参与训练的缓冲区，不能一律把两个总数之差都归到绑定上。

[Qwen1.5-0.5B 的配置](https://huggingface.co/Qwen/Qwen1.5-0.5B/blob/8f445e3628f3500ee69f24e1303c9f10f5342a39/config.json)给出一个大得多的例子。词表有 151,936 行，每行 1,024 个数。把[这版文件](https://huggingface.co/Qwen/Qwen1.5-0.5B/tree/8f445e3628f3500ee69f24e1303c9f10f5342a39)头部列出的 291 个张量按形状加起来，得到 619,570,176 个数。用 Transformers 4.57.3 按配置建出模型结构，逐个核对名字和形状，再按参数对象计数，只剩 463,987,712 个。差的 155,582,464 正好等于一张表。练习中的第二种接法是特意关掉绑定的对照。

::: details 文件大小和所有张量形状都一样，能认出是哪一版吗？
还不能。[同系列聊天版](https://huggingface.co/Qwen/Qwen1.5-0.5B-Chat/tree/4d14e384a4b037942bb3f3016665157c8bcb70ea)和上面的底座版文件都长 1,239,173,352 字节，连列出形状和位置的文件头都逐字节相同。分别取第零层 Q 投影开头的 4,096 字节，两段内容却不同。核对版本要追到来源和文件摘要。
:::

### 两张表从哪一步开始不同？ {#copy-update}

如果输入表和输出表是两份，刚复制完时每格都相同。给它们不同的梯度，执行完 `backward()` 就能从权重里看出差别吗？

先做一个只有一个编号的例子。输入和输出各只有一个数，初值都是 2。我们用两者乘积再加上输入值作为求导练习，暂时不做分类。

```python
import torch
from torch import nn

for tied in (False, True):
    a = nn.Parameter(torch.tensor(2., dtype=torch.float64))
    b = a if tied else nn.Parameter(a.detach().clone())
    params = [a] if tied else [a, b]
    opt = torch.optim.SGD(params, lr=0.1)
    loss = a * b + a
    loss.backward()
    print(a is b, a.item(), b.item(), a.grad.item(), b.grad.item())
    opt.step()
    print(round(a.item(), 1), round(b.item(), 1))
```

<details><summary>两次都从 2 出发，为什么有一个数走到了 1.5？</summary>

分开时，对输入一侧求导得到 $b+1=3$，对输出一侧得到 $a=2$。反传结束，两份参数还都是 2。等到执行更新，它们才分别走到 1.7 和 1.8。

绑定时，实际算的是 $a^2+a$，导数为 $2a+1=5$。两个名字都能读到 5，因为它们指向同一份梯度。更新列表只放一次这个参数，所以它只走一步，得到 1.5。对照[第四编的更新顺序](../04-neural-networks/training-step#read-regression-log)，就能分清该在哪个时点查梯度，在哪个时点查权重。

</details>

## padding 行与“永远不更新”之间的距离

为了把不同长度序列放在同一个矩形张量里，常用PAD补齐。`nn.Embedding(..., padding_idx=...)` 会让**查表路径**不向指定行累积梯度；新建模块时该行默认为零。

它不会自动删除对应位置，也不会自动屏蔽交叉熵或其他位置对它的访问。若手动把该行改成非零，查表就返回那个非零值。

还有一个权重绑定后的细节：同一行若也被用于输出头，输出头仍可能给它梯度。下面先验证只有查表时的行为，再加入输出头：

```python
import torch
from torch import nn
from torch.nn import functional as F

embedding = nn.Embedding(4, 2, padding_idx=0, dtype=torch.float64)
with torch.no_grad():
    embedding.weight.copy_(torch.tensor(
        [[0.,0.], [1.,2.], [-1.,1.], [2.,0.]], dtype=torch.float64))

embedding(torch.tensor([0,1])).sum().backward()
print("仅查表时第0行梯度：", embedding.weight.grad[0].tolist())
embedding.zero_grad(set_to_none=True)

h = embedding(torch.tensor([1]))
logits = h @ embedding.weight.T
F.cross_entropy(logits, torch.tensor([2])).backward()
print("绑定输出头后第0行有梯度：", bool((embedding.weight.grad[0] != 0).any()))
```

第二次，输入编号只有1，但候选0参与softmax分母，因此第0行从输出头收到梯度。对于不是目标的候选0，无偏置输出头给它的梯度是 $p_0h$；只要 $p_0$和$h$不为零，它就可能变化。优化器的衰减或历史状态也应另行考虑，不能把 `padding_idx` 当作整张共享参数的冻结开关。

因此，前面“查表与one-hot乘法连梯度也一致”的推导明确使用**不启用padding特殊梯度、不做max_norm或频次缩放**的普通情形。前向取值可以相同，特殊参数配置下的反向规则未必完全相同。

## 常见错误先从轴和编号检查

- `IndexError`：最大ID是否小于嵌入表行数，是否把特殊编号忘了计入？
- 编号类型错误：本课程统一使用 `torch.long`；不要把归一化后的浮点特征当作索引。
- 输出形状不对：Embedding是在输入形状后面追加$C$，Linear才把最后一维映射成$V$。
- “padding向量非零”：检查是否手工载入过值，是否由共享输出头或优化器更新过。
- 相同token在不同句中还是同向量：纯查表本来如此，不能把它误认为已经计算了上下文。

## 练习

### 1. 数清形状与参数

词表有261个编号，向量宽度为3，输入shape为$(2,5)$。Embedding输出shape和参数数目分别是多少？

<details>
<summary>展开解答</summary>

输出为$(2,5,3)$，参数为$261\times3=783$。输入的十个整数不是新的可训练参数。batch或长度变了，并不会随之增加嵌入表行数。

</details>

### 2. 不同上游梯度怎样相加

编号序列是$[1,1,2]$，三个位置收到的二维上游梯度依次为$[1,0]$、$[2,3]$、$[-1,4]$。普通查表中第1、2行梯度是什么？

<details>
<summary>展开解答</summary>

第1行加上前两份贡献，得到$[3,3]$；第2行为$[-1,4]$。不能把第1行写成最后出现的$[2,3]$，也不能仅因为它出现两次，就对任意上游梯度直接填$[2,2]$。

</details>

### 3. 为什么ID不能当作大小关系

若把两个token的ID互换，要怎样保持模型原来的输入行为？

<details>
<summary>展开解答</summary>

同时修改分词器映射，并交换嵌入表相应行，才能让每段文字仍查到原来的向量。若还要保持输出语义，输出头相应候选行及有关标签/特殊编号约定也要一致改变。整数大小不是语义，映射合同才决定它指什么。

</details>

### 4. 复制为什么不是绑定

输入表与输出头最初数值完全相同，但它们是两个独立参数。本课的普通反传结束时和执行一次 SGD 以后，哪一步可能让权重开始不同？

<details>
<summary>展开解答</summary>

普通反传结束时，两份权重仍然相等。输入表收到查表路径的梯度，输出头收到为候选打分的梯度，两者可能不同。用这些梯度更新以后，权重才可能分开。绑定时两条路径引用同一个参数，合起来只更新一次。

</details>

### 5. 为候选算分

使用本章四行表作为无偏置输出矩阵，$h=[1,2]$。请手算候选2和候选3的logit。哪一个更高？

<details>
<summary>展开解答</summary>

候选2为$1(-1)+2(1)=1$，候选3为$1(2)+2(0)=2$，候选3较高。这是两个候选的原始分数比较，不是说整体最高候选为3：候选1的分数是5。

</details>

### 6. padding_idx屏蔽了什么

设置padding_idx=0后，能否直接断言“编号0相关的所有损失和梯度都不存在”？

<details>
<summary>展开解答</summary>

不能。它只控制Embedding查表的特定行梯度，不自动忽略标签、移除输出类别或限制上下文访问。权重绑定后，行0还可能接收输出头梯度。应该分别检查输入填充、损失忽略、上下文可见性，以及共享参数的其他计算路径。

</details>

下一章会明确每个位置的预测目标。先把输入与标签逐项对齐，再接损失函数，才能知道这张可训练表正在为何种任务更新。

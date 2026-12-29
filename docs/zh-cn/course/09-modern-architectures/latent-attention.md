---
id: course-latent-attention
title: 把历史存成一份小表示：逐步拆开 MLA
description: 从三维向量手算展开与吸收，保留归一化和位置分支，再以全参数梯度、分块缓存和独立复算检查等价条件。
kind: course
part: 第九编 · 现代架构与规模规律
order: 905
prerequisites:
  - id: course-shared-key-values
    title: 查询头不必各存一份历史：MHA、MQA与GQA
    link: ./shared-key-values
  - id: course-rotary-long-context
    title: 旋转位置与长上下文：公式能延伸到哪里
    link: ./rotary-and-long-context
related:
  - course-hybrid-attention
  - course-torch-autograd
  - model-deepseek-v3
  - paper-deepseek-v3
goals:
  - 手算从共享潜向量展开各头键和值的过程
  - 推导查询侧吸收与输出侧吸收，并说明参数梯度如何保留
  - 解释归一化、位置旋转和缓存更新给矩阵重排加了哪些条件
  - 分开核算缓存、投影和注意力核心运算，不用单一压缩倍数代替全部资源
code: labs/44-latent-hybrid/run.py
sources:
  - title: DeepSeek-V3 Technical Report
    url: https://arxiv.org/abs/2412.19437v2
    version: v2；第2.1.1节、图2与式1至11
  - title: DeepSeek-V3 reference inference implementation
    url: https://github.com/deepseek-ai/DeepSeek-V3/blob/9b4e9788e4a3a731f7567338ed15d3ec549ce03b/inference/model.py
    version: 9b4e9788；RMSNorm、MLA的naive与absorb路径
---

# 把历史存成一份小表示：逐步拆开 MLA

中文学习助手读到第七个位置时，缓存已经装着前六个位置的键和值。GQA 让几个查询头共用一套 K、V，减少了重复保存。现在换一个问题：**能否先把每个位置保存成一份共享表示，需要各头的键和值时，再从它变出来？**

这就是多头潜在注意力（Multi-head Latent Attention，MLA）的一条主要思路。“潜在”指模型内部学出来的表示，不是隐藏的文字，也不是把完整历史文本无损压缩到几个数字。

我们先给定这样的结构，再比较几种计算顺序。等价的是同一组结构和参数的不同算法；不能据此说，把任意已经训练好的普通注意力改成 MLA 都会保持原来的输出。

## 一份三维表示，怎样变成各头的键和值

先只看一个位置、一个头。假设保存的向量为

$$
c=\begin{bmatrix}1\\2\\3\end{bmatrix},\qquad
U_K=\begin{bmatrix}1&0&1\\0&2&0\end{bmatrix}.
$$

矩阵 $U_K$ 把三维输入映射到二维，所以展开后的内容键是

$$
k^C=U_Kc=\begin{bmatrix}4\\4\end{bmatrix}.
$$

上标 $C$ 表示内容分支，后面还有处理位置的分支。值也从同一份 $c$ 产生，但使用另一组参数。例如

$$
U_V=\begin{bmatrix}1&0&0\\0&1&1\end{bmatrix},\qquad
v=U_Vc=\begin{bmatrix}1\\5\end{bmatrix}.
$$

多个头分别有自己的 $U_{K,h}$、$U_{V,h}$，其中 $h$ 是头编号。它们共享 $c$，却可以读出不同的 K、V。因此这也不等于让所有头直接使用同一个展开键和值。

留意维度：这里的共享表示有 3 个数，单个键却只有 2 个数。“压缩”比较的是全部头原本要保存的状态；共享表示不必小于每一个单独的头。

### 第二个头能从同一份记录里读到什么？ {#two-latent-heads}

把上面那组矩阵交给头 0，头 1 仍拿到同一个 $c$。这次让头 1 按另一条规则读数。用 $c=[a,b,u]^\top$ 暂记三个分量，它把 $[b,a+u]^\top$ 当作内容键，把 $[u,a+b]^\top$ 当作值。取回原来的 $[1,2,3]^\top$，可以得到下表。

| 头 | 内容键 | 值 | 用同一查询 $[2,-1]^\top$ 算的内容点积 |
| --- | --- | --- | ---: |
| 0 | $[4,4]$ | $[1,5]$ | 4 |
| 1 | $[2,4]$ | $[3,3]$ | 0 |

同一份记录，甚至同一个查询，能读出不同结果。试着把头 1 的内容点积直接写成三个分量的式子，得到 $2b-a-u$。只要先把查询换成 $[-1,2,-1]^\top$，就可以对原来的三个数直接点乘。后面讲的查询侧吸收，做的正是这一步。

## 共享表示从哪里来

令当前位置的隐藏向量 $x_t\in\mathbb R^d$，$t$ 是位置编号。先下投影到 $r$ 维，再做均方根归一化：

$$
a_t=Dx_t,\qquad D\in\mathbb R^{r\times d}.
$$

$$
c_{t,i}=g_i\frac{a_{t,i}}{\sqrt{\frac1r\sum_{j=1}^{r}a_{t,j}^2+\varepsilon}}.
$$

这里 $g_i$ 是第 $i$ 个通道的可学习缩放参数，$\varepsilon>0$ 避免分母为零。分母由当前向量决定，归一化不是一块固定的线性矩阵。DeepSeek-V3 报告用投影式讲解潜表示，固定参考实现还在这里使用了 RMSNorm；核对实现时需要把这一步保留下来。[报告第2.1.1节](https://arxiv.org/abs/2412.19437v2)、[固定实现中的RMSNorm与MLA](https://github.com/deepseek-ai/DeepSeek-V3/blob/9b4e9788e4a3a731f7567338ed15d3ec549ce03b/inference/model.py)

每头的内容键和值为

$$
k^C_{t,h}=U_{K,h}c_t,\qquad
v_{t,h}=U_{V,h}c_t.
$$

其中 $U_{K,h}\in\mathbb R^{d_c\times r}$，$U_{V,h}\in\mathbb R^{d_v\times r}$。$d_c$ 是内容键维度，$d_v$ 是值维度。

本章实验用 $d=6,r=3,H=2,d_c=d_v=2$。先不用真实模型的大矩阵，把每一步的输入和梯度查清。

## 不展开键，也能算出相同分数

当前位置给出内容查询 $q^C_h$。如果先展开历史位置 $j$ 的键，点积分数是

$$
(q^C_h)^\top k^C_{j,h}
=(q^C_h)^\top U_{K,h}c_j.
$$

矩阵乘法满足结合律，可以先计算

$$
\widetilde q_h=U_{K,h}^\top q^C_h\in\mathbb R^r,
$$

再用 $\widetilde q_h^\top c_j$ 读取缓存。这种把投影挪到另一侧的做法通常叫**吸收**。它没有删掉 $U_K$ 的作用，而是改变了乘法顺序。

用刚才的数字，取 $q^C=[2,-1]^\top$。原顺序得到 $2\times4-1\times4=4$。新顺序先得

$$
U_K^\top q^C=\begin{bmatrix}2\\-2\\2\end{bmatrix},
$$

再算 $2\times1-2\times2+2\times3=4$。历史位置很多时，每个查询只需变换一次，然后逐个读取共享的 $c_j$。

下面这个独立例子同时检查键的吸收和稍后要讲的值的重排。代码中向量按行存放，所以公式里的 $U_Kc$ 对应 `c @ U_K.T`。

```python
import torch

dtype = torch.float64
c = torch.tensor([[1., 2., 3.], [0., 1., 2.]], dtype=dtype)
uk = torch.tensor([[1., 0., 1.], [0., 2., 0.]], dtype=dtype)
uv = torch.tensor([[1., 0., 0.], [0., 1., 1.]], dtype=dtype)
q = torch.tensor([2., -1.], dtype=dtype)

expanded_scores = (c @ uk.T) @ q
absorbed_scores = c @ (q @ uk)
print(expanded_scores.tolist())  # [4.0, 2.0]
assert torch.allclose(expanded_scores, absorbed_scores)

# 为单独检查加权值，明确指定这组概率；它不是上面分数的 softmax。
p = torch.tensor([0.25, 0.75], dtype=dtype)
first = p @ (c @ uv.T)
second = (p @ c) @ uv.T
print(second.tolist())  # [0.25, 3.5]
assert torch.allclose(first, second)
```

`c` 的形状是 `[历史长度=2, 潜维=3]`，`p` 有两个数。第二个断言表达的是：先展开每个历史值再加权，与先加权潜向量再展开，结果相同。

拿相同的一组输入，先展开每个头的键，再试一次把投影挪到查询一侧。[DeepSeek 的两条计算路线](/zh-cn/labs/deepseek-mechanisms#第一件事-同一个-attention-换两种计算顺序)和[Kimi K3 的展开实验](/zh-cn/labs/kimi-k3#实验一-mla展开和压缩的两条路径)都可以用来查中间量。对照时固定同一模型的权重，比较各自两条路径的输出。

## 位置分支为什么单独保留

上一章的 RoPE 会按位置旋转查询和键。如果直接旋转刚才展开的全部内容键，历史位置 $j$ 的分数会出现

$$
q_t^\top R_jU_Kc_j
=\left(U_K^\top R_j^\top q_t\right)^\top c_j.
$$

这里先把查询位置自身的旋转包含在 $q_t$ 里。问题在于：括号中的查询变换依赖历史位置 $j$。通常不能只算一个与 $j$ 无关的潜查询，拿它同时读取所有历史键。仍然可以逐个算，只是失去了我们刚才希望利用的计算顺序。

MLA 的解耦位置分支把两部分分开：内容分支使用上面的吸收；位置分支另算共享键 $k^R_j$ 和各头查询 $q^R_{t,h}$，再分别按位置旋转：

$$
\widehat q^R_{t,h}=R_tq^R_{t,h},\qquad
\widehat k^R_j=R_jk^R_j.
$$

两部分分数相加：

$$
s_{t,j,h}=\frac{
\widetilde q_{t,h}^{\top}c_j+
(\widehat q^R_{t,h})^\top\widehat k^R_j
}{\sqrt{d_c+d_r}}.
$$

$d_r$ 是位置分支维度。分母仍根据原内容与位置拼接后的键维度计算，不能因为中间乘到了 $r$ 维，就私自改成 $\sqrt{r+d_r}$。经过因果掩码和 softmax，得到每头概率 $p_{t,j,h}$。

在这个小实验里，$d_c=d_r=2$，正确分母是 2。只把它换成 $\sqrt{5}$，保持投影、位置、掩码和输入不变，所有头和位置中，注意力概率的最大绝对变化约为 0.008029。打分矩阵的形状完全一样，概率却已经变了。对照[参考实现的缩放与两条路径](https://github.com/deepseek-ai/DeepSeek-V3/blob/9b4e9788e4a3a731f7567338ed15d3ec549ce03b/inference/model.py#L430-L496)，可以看见两条路径都使用同一个缩放量。真实实现还可能按长上下文配置进一步调整它。

缓存因此保存两项：归一化后的 $c_j$，以及已经按绝对位置旋转过的共享 $\widehat k^R_j$。它们的最后一维分别为 $r,d_r$。新块接进来时沿历史长度拼接；旧位置键不再重新旋转。

这个推导针对一般的投影和旋转矩阵。特殊矩阵结构可能允许别的化简，不能从这个例子推断所有位置方案都无法与潜表示组合。

换到[Kimi K3 的全局注意力](/zh-cn/models/kimi-k3#全局mla-不旋转位置-也保留共享支路)时，先在纸上重画哪些量带了位置信息，再沿[报告与参考前向](/zh-cn/papers/kimi-k3#第5页与参考前向-用代数检查mla)逐项核对。若有一项在这份实现里不存在，缓存表也应少一行，不能直接沿用上一张图的总数。

## 值和输出投影也能换顺序

某一头的注意力结果是

$$
o_{t,h}=\sum_jp_{t,j,h}U_{V,h}c_j.
$$

由于 $U_{V,h}$ 对所有历史位置相同，可以移出求和：

$$
z_{t,h}=\sum_jp_{t,j,h}c_j,\qquad
o_{t,h}=U_{V,h}z_{t,h}.
$$

先得到 $r$ 维加权潜向量，再生成 $d_v$ 维的头输出。最后，把所有头拼接后乘输出矩阵 $O\in\mathbb R^{d\times Hd_v}$。把 $O$ 按头拆成 $O_h\in\mathbb R^{d\times d_v}$，则

$$
y_t=\sum_hO_hU_{V,h}z_{t,h}.
$$

还可以先形成 $A_h=O_hU_{V,h}\in\mathbb R^{d\times r}$，再计算 $\sum_hA_hz_{t,h}$。这是第三条路径。

有两个容易遗漏的条件。第一，$A_h$ 是原参数的乘积，不是额外新增的一套独立参数。第二，训练时每次都应让这个乘积保留在计算图里；写成 `A = (O @ U_V).detach()`，前向数值可以相同，却切断了 $O,U_V$ 的梯度。推理时若预先合成矩阵，原权重更新后也要重新合成。

这个例子用自动求导检查重排后两组原始参数的梯度：

```python
import torch

torch.set_num_threads(1)
dtype = torch.float64
c = torch.tensor([[1., 2., 3.], [0., 1., 2.]], dtype=dtype)
p = torch.tensor([0.25, 0.75], dtype=dtype)
uv0 = torch.tensor([[1., 0., 0.], [0., 1., 1.]], dtype=dtype)
o0 = torch.tensor([[1., 0.], [0., 1.], [1., 1.]], dtype=dtype)

def calculate(absorb):
    uv = uv0.clone().requires_grad_(True)
    o = o0.clone().requires_grad_(True)
    if absorb:
        y = (p @ c) @ (o @ uv).T
    else:
        y = (p @ (c @ uv.T)) @ o.T
    y.square().sum().backward()
    return y.detach(), uv.grad, o.grad

first, second = calculate(False), calculate(True)
for a, b in zip(first, second):
    assert torch.allclose(a, b, atol=1e-12, rtol=1e-12)
print(second[0].tolist())  # [0.25, 3.5, 3.75]
```

这里没有优化器，也没有训练成绩；平方和只是一项明确的标量目标，用于检查梯度是否仍然连接到原参数。

## 不能把归一化一起“吸收”掉

现在回到 $c=\operatorname{RMSNorm}(Dx)$。我们移动的是 **$c$ 后面的线性运算**。下面两式通常不同：

$$
U\operatorname{RMSNorm}(a),\qquad
\operatorname{RMSNorm}(Ua).
$$

取 $a=[3,4]^\top$、$U=\operatorname{diag}(2,1)$，缩放参数都为 1。忽略很小的 $\varepsilon$ 看手算：第一式先除以 $\sqrt{(9+16)/2}$，再把第一个通道乘 2；第二式先得到 $[6,4]$，再除以 $\sqrt{(36+16)/2}$。两个分母已经不同。

```python
import torch

a = torch.tensor([3., 4.], dtype=torch.float64)
u = torch.diag(torch.tensor([2., 1.], dtype=torch.float64))

def rms(x):
    return x / torch.sqrt(x.square().mean() + 1e-6)

first, second = u @ rms(a), rms(u @ a)
print([round(v, 6) for v in first.tolist()])   # [1.697056, 1.131371]
print([round(v, 6) for v in second.tolist()])  # [1.176697, 0.784465]
assert not torch.allclose(first, second)
```

它们对输入的梯度也不同。不能看到几块矩阵相邻，就把中间的输入相关归一化当成不存在。本章完整实验使用非单位 gain `[1.1, 0.8, 1.2]`，并在三条路径中保留同一个归一化结果。

## 把公式对应到实际张量

Lab44 的固定输入为 `B=2,T=7,d=6`。`B` 是两条独立序列，`T` 是每条的七个位置；中文位置标签只用于阅读数组，没有训练成文本表示。

| 张量 | 形状 | 用途 |
|---|---|---|
| 输入 `x` | `[2,7,6]` | 每个位置的隐藏向量 |
| 潜缓存 `c` | `[2,7,3]` | 所有头共享 |
| 内容查询 | `[2,2,7,2]` | batch、头、查询位置、内容通道 |
| 吸收后的查询 | `[2,2,7,3]` | 与潜缓存点积 |
| 共享旋转键 | `[2,7,2]` | 每个历史位置只存一份 |
| 概率 | `[2,2,7,7]` | 最后两维是查询位置、键位置 |
| 最终输出 | `[2,7,6]` | 已合并全部头 |

Python 采用 `out_features, in_features` 的权重布局。所有独立参数合计 129 个：下投影 18、归一化 gain 3、键上投影 12、值上投影 12、内容查询 24、位置查询 24、共享位置键 12、输出投影 24。

本例不包含真实 DeepSeek-V3 的查询低秩投影、YaRN 缩放、低精度核和完整 Transformer 层。真实模型的查询压缩与 K/V 压缩有各自的维度和用途；不要把这里的 129 个参数当成真实层的缩小比例。[具体模型与实现条件](/zh-cn/models/deepseek-v3)

从[第九编 CPU 实验包](/labs/architecture-experiments/architecture-experiments.zip)解压后包含 `labs` 的目录运行：

```bash
python -X utf8 labs/44-latent-hybrid/check_examples.py
python -X utf8 labs/44-latent-hybrid/run.py --output labs/44-latent-hybrid/runs/my-check
python -X utf8 labs/44-latent-hybrid/verify_saved.py labs/44-latent-hybrid/runs/my-check/report.json
```

实验固定为 CPU、float64、一个计算线程，依赖和完整字段说明在 Lab44 README。省略 `--output` 时只打印结果；目录已经存在会拒绝写入。

正式输出比较了整段计算、`3+2+1+1` 分块和逐 token 计算。三种算法的前向最大差约为 $1.1\times10^{-16}$；全部输入和全部参数的梯度差约在 $1.8\times10^{-15}$ 以内。独立的列表／标量实现还复算了前向和选定的中心差分梯度。这些是浮点误差范围内的机制检查，不是语言能力评测。

缓存检查保留了计算图，目的是核对反向传播；推理的缓存存储另在不记录梯度的条件下检查。真正训练时保留的中间激活、优化器状态不能计入“只存这些缓存数字”的简表。

## 缓存小了，所有计算都会更少吗

本例每个位置可以采用三种布局：

| 布局 | 每位置的数目 | 两条序列、七位置、float64 |
|---|---:|---:|
| 展开各头 K/V，位置键也逐头复制 | $H(d_c+d_r+d_v)=12$ | 1344 字节 |
| 展开各头内容 K/V，位置键共享 | $H(d_c+d_v)+d_r=10$ | 1120 字节 |
| 共享潜表示与位置键 | $r+d_r=5$ | 560 字节 |

前两行是可比较布局的条件预算；Lab44 实际缓存实现保存的是第三行，记录了张量底层存储的 560 字节。它没有实际分配一个大模型的前两种缓存。

只看全长 $T\times T$ 的内容／位置分数和加权值运算，按一次乘加算 2 FLOPs：

$$
C_{\rm expanded}=2BHT^2(d_c+d_r+d_v),
$$

$$
C_{\rm latent}=2BHT^2(2r+d_r).
$$

代入本例分别为 2352 和 3136 FLOPs，潜表示路径这一项反而更多，因为它在 3 维上完成内容点积和加权，而原来的单头内容键、值各为 2 维。

这两个式子只数注意力核心里的矩阵乘法，按完整方形计算；没有数投影、归一化、RoPE、softmax、掩码、输出合成和反向传播，也没有利用因果三角区域省算。输出吸收还引入矩阵合成及映射宽度的取舍。逐 token 解码又有不同的历史长度和带宽压力。因此，真实效率需要结合形状、缓存读写、所用算子和硬件判断，不能只把 1344 除以 560 就宣布整体加速多少倍。

### 读完同样七个位置，为什么分块后顺序反过来了？ {#mla-chunk-cost}

先看代码里的一个选择。Lab44 的三条路径都只把潜向量和旋转键交给下一块。即使选了 `expanded`，展开后的各头 K、V 用完也不会存进这份缓存。下一块到来时，它要再把以前的位置展开一遍。

取一次调用，令 $n$ 为这次新来的位置数，$s$ 为追加后的总长度。处理两条序列时，按[第 901 课的乘加约定](./architecture-budgets#trace-dense-products)，一次前向的主要矩阵运算可以逐项复算。

| 运算 | 展开 | 吸收 | 再合成输出矩阵 |
| --- | ---: | ---: | ---: |
| 下投影、两种查询、共享位置键 | $312n$ | $312n$ | $312n$ |
| 展开所有内容键和值 | $96s$ | 0 | 0 |
| 分数及加权求和 | $48ns$ | $64ns$ | $64ns$ |
| 变换查询、恢复值和输出映射，按各自路径合计 | $96n$ | $192n$ | $192n$ |
| 当次合成两块输出矩阵 | 0 | 0 | 144 |

第一行来自 $2\times2\times n\times(18+24+24+12)$。第四行也能拆开。展开路径只剩输出映射，吸收路径还要变换查询和恢复值。最后一列用 $48n$ 变换查询，用 $144n$ 把两头各 3 维的加权潜向量直接映射到 6 维输出。这一列还要为每次调用新合成的两个矩阵付出 $2\times2\times6\times2\times3=144$ FLOPs。

试算 `3+2+1+1`。四次调用的 $s$ 依次为 3、5、6、7。总共只有 7 个新位置，展开路径却按 $3+5+6+7=21$ 个位置展开。算分数用到的矩形格数为 $3\times3+2\times5+1\times6+1\times7=32$，少于整段的 49 格。

```python
def count(chunks):
    end = 0
    expanded = absorbed = composed = 0
    for n in chunks:
        end += n
        expanded += 408 * n + 96 * end + 48 * n * end
        absorbed += 504 * n + 64 * n * end
        composed += 504 * n + 64 * n * end + 144
    assert end == 7
    return expanded, absorbed, composed

for chunks in ([7], [3, 2, 1, 1], [1] * 7):
    print(count(chunks))
```

| 切法 | 展开 | 吸收 | 再合成输出矩阵 |
| --- | ---: | ---: | ---: |
| 整段 | 5,880 | 6,664 | 6,808 |
| 3+2+1+1 | 6,408 | 5,576 | 6,152 |
| 逐位置 | 6,888 | 5,320 | 6,328 |

整段时，展开路径的注意力核心更省。逐位置时，不断重新展开旧位置的代价超过了这部分节省。如果推理程序保留展开后的历史，第二行就只需按新来的位置计算，缓存占用也会跟着变。比较两份程序时，先看它们向下一次调用传了什么。

<details>
<summary>为什么只统计矩阵乘法，会把 5,320 算成 5,296？</summary>

逐位置处理的第一步只有一个键。两条序列、两个头、三个潜通道，总计 12 个输出，每个输出只要把一项概率乘一个数。统一按乘加记账给这一步分配了 $2\times12=24$ FLOPs。实际检查 PyTorch 2.8 的 CPU 执行时，这一步用的是逐元素相乘，所以只数 `mm` 和 `bmm` 会少掉整项。若只想补上这一步实际需要的算术，就是 12 次乘法，无须累加。其余项仍按乘加估算，表里也未计 softmax、旋转、归一化或访存。表中数字不能直接换算成运行时间。

</details>

## 结果对不上，先查哪几处

- 分数已经不同：检查 `sqrt(d_c+d_r)`、RoPE 配对方式、绝对位置、归一化 gain，以及查询／键位置两个轴。
- 只有输出不同：检查每头 `U_V` 与 `O` 的切块；拼接头的顺序变了，矩阵尺寸仍可能合法。
- 前向相同、梯度不同：检查组合矩阵和缓存是否被 `detach`，或是否把重新计算的乘积写成了独立 `Parameter`。
- 整段正确、分块错误：检查历史位置是否重复、跳号，旧位置键是否再次旋转，以及缓存有没有来自另一组权重。

程序检查连续追加的位置和维度；调用者仍需保证同一缓存来自同一模型参数与同一序列。改变模型权重后继续使用旧 K/V，一般已经不是同一个前向过程。

[Hy4专题](/zh-cn/models/hunyuan-hy4)把压缩KV和稀疏选址分别计数：S层沿用位置清单，但仍保留自己的主KV；[Lab149](/zh-cn/labs/index-reuse)可检查这个区别。

## 练习

### 1. 把第一份潜向量换成 `[2,1,0]`，内容分数是多少

沿用 $U_K$ 和 $q^C=[2,-1]^\top$，分别按展开和吸收计算。

<details><summary>查看解答</summary>

展开键为 $[2,2]^\top$，点积为 $4-2=2$。吸收查询仍为 $[2,-2,2]^\top$，对新潜向量的点积为 $4-2+0=2$。查询变换只依赖查询与投影参数，不因读到不同历史潜向量而重新改变。

</details>

### 2. 共享潜维为 3，为什么仍可能省缓存

本例每头内容键和值各为 2，头数为 2，位置键有 2 个通道。请与“位置键共享的展开布局”比较。

<details><summary>查看解答</summary>

展开内容 K/V 共需要 $2(2+2)=8$ 个数，加共享位置键 2 个，共 10 个。潜缓存存 3 个潜数加 2 个位置数，共 5 个。比较对象是全部头的状态，不是单个头的 2 维键。换成别的 $r,H,d_c,d_v$ 要重新计算，不能直接沿用一半的比例。

</details>

### 3. 能否把 `RMSNorm(D @ x)` 改成 `D @ RMSNorm(x)`

只要求输出维度合法，这样改是否保持相同函数？

<details><summary>查看解答</summary>

通常不能。两次归一化分别统计下投影后和下投影前向量的均方，统计维度与数值都可能不同；gain 也属于不同通道。正文的二维对角矩阵反例已经足以否定“只要维度合法就等价”。允许的重排在同一个归一化结果 $c$ 之后进行。

</details>

### 4. 把所有内容键做 RoPE 后，直接保留一个潜查询，少了什么

从 $q_t^\top R_jU_Kc_j$ 推导。

<details><summary>查看解答</summary>

移到查询侧得到 $U_K^\top R_j^\top q_t$，它含历史键位置 $j$。若代码只形成一个与 $j$ 无关的潜查询，就通常丢掉了不同历史位置的旋转影响。单独保存共享位置键的解耦分支，使内容项仍能按一个潜查询读取所有 $c_j$，位置项则独立处理。

</details>

### 5. 组合矩阵不增加参数，为何还需要求它的梯度

设 $A=OU_V$，使用 `A.detach()` 后，输出仍相同。训练出了什么问题？

<details><summary>查看解答</summary>

$A$ 不是独立参数，但输出通过它依赖 $O,U_V$。反向传播应沿乘法把梯度分给这两组原参数。`detach()` 切断这条依赖；若没有别的路径，它们收不到该输出带来的梯度。把 $A$ 另建成可训练参数也改变了原来的参数化与更新关系，不是相同模型的一种计算顺序。

</details>

### 6. batch 从 2 改成 1，长度从 7 改成 14，缓存与核心计算怎样变

维度和 float64 不变，使用上文方形运算口径。

<details><summary>查看解答</summary>

缓存与 $BT$ 成正比，两者都是 14，所以潜缓存仍为 $14\times5\times8=560$ 字节。方形注意力核心与 $BT^2$ 成正比：原来为 $2\times49=98$，现在为 $1\times196=196$，因此两条路径的核心 FLOPs 都翻倍，分别为 4704、6272。这说明相同总 token 数也不保证相同注意力计算量。实际执行要同步修改固定输入与分块配置，不能只改一张资源表。

</details>

MLA 改变了历史的保存形式。历史很长时，还可以先挑出要读取的记录。试试 [V3.2 第一行的两个候选槽](../../papers/deepseek-v32#first-slot)，观察预填和逐词解码怎样得到相同的权重。

[下一章](./hybrid-attention)继续问每层允许读取哪些历史位置，以及这些范围叠起来后信息能够传到哪里。

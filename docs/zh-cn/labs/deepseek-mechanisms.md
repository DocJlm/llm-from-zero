---
id: lab-deepseek-mechanisms
title: 用小矩阵跑通 MLA、MoE 与 MTP 的关键步骤
description: 在 CPU 上核对 Attention 的两种计算顺序、因果缓存、专家名单和混合系数，再检查 MTP 目标与缓存预算。
kind: lab
part: 现代架构的缩小实验
order: 105
hardware: CPU；Python 3.12；NumPy 2.5.3；不下载模型权重
code: labs/14-deepseek-mechanisms/mechanisms.py
sourceChecked: 2026-09-19
prerequisites:
  - id: model-deepseek-v3
    title: DeepSeek-V3 的 MLA、MoE 与 MTP
    link: /zh-cn/models/deepseek-v3
  - id: course-numpy-shapes-axes-broadcasting
    title: NumPy 数组、形状与轴
    link: /zh-cn/course/03-math-ml/numpy-shapes-axes-broadcasting
related:
  - paper-deepseek-v3
  - resource-memory-ledger
sources:
  - title: DeepSeek-V3 Technical Report
    url: https://arxiv.org/abs/2412.19437v2
    version: v2，式 1–25；原配置与实验设置
  - title: DeepSeek-V3 参考推理代码
    url: https://github.com/deepseek-ai/DeepSeek-V3/tree/9b4e9788e4a3a731f7567338ed15d3ec549ce03b/inference
    version: 9b4e9788e4a3a731f7567338ed15d3ec549ce03b
---

# 用小矩阵跑通 MLA、MoE 与 MTP 的关键步骤

读完公式，最有用的一步往往是给它几个具体数字。本实验不用大模型权重：7 个位置、每个位置 6 个数，足够检查缓存和乘法顺序；4 个专家，足够看清“挑选”和“加权”的区别。

你会得到三种结果：由随机小矩阵真实算出的输出，由人工构造分数算出的路由，以及按固定条件计算的缓存字节数。它们各有用途，不是模型训练日志，也不能回答真实模型能答对多少题。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/14-deepseek-mechanisms`。

## 准备环境，先跑默认例子

在本书仓库根目录打开终端。Windows PowerShell 中创建一个独立环境：

```powershell
py -3.12 -m venv .venv-mechanisms
.\.venv-mechanisms\Scripts\python.exe -m pip install -r labs/14-deepseek-mechanisms/requirements.txt
.\.venv-mechanisms\Scripts\python.exe -X utf8 labs/14-deepseek-mechanisms/mechanisms.py
.\.venv-mechanisms\Scripts\python.exe -X utf8 labs/14-deepseek-mechanisms/check_examples.py
```

macOS 或 Linux 使用下面这组命令：

```bash
python3.12 -m venv .venv-mechanisms
.venv-mechanisms/bin/python -m pip install -r labs/14-deepseek-mechanisms/requirements.txt
.venv-mechanisms/bin/python labs/14-deepseek-mechanisms/mechanisms.py
.venv-mechanisms/bin/python labs/14-deepseek-mechanisms/check_examples.py
```

安装需要取得固定版本的 NumPy；之后这些实验不访问网络。程序默认只打印，不保存文件。检查脚本有 18 组检查，结束时应报告通过。需要保存输入和输出时，指定一个尚不存在的目录：

```powershell
.\.venv-mechanisms\Scripts\python.exe -X utf8 labs/14-deepseek-mechanisms/mechanisms.py --output-dir labs/runs/mla-first
```

其中的 `report.json` 保存维度、输入、种子、三种 Attention 输出、路由与位置表，还有 Python/NumPy 版本及程序文件的 SHA256。再次使用同一个目录会报错；换一个名字保存新对照，避免覆盖第一次结果。

本页后面的 Python 块可以分别保存为仓库根目录的临时 `.py` 文件，用上面的环境解释器运行。每块都自行导入需要的内容；不要把终端安装命令放进 Python 文件。

## 第一件事：同一个 Attention，换两种计算顺序

默认维度是：

| 量 | 形状 | 每个轴的意思 |
|---|---|---|
| 输入 `x` | `(7, 6)` | 7 个位置，每个位置 6 个数 |
| KV 潜变量 `c` | `(7, 3)` | 每个历史位置缓存 3 个潜数 |
| 内容查询 `qc` | `(7, 2, 2)` | 位置、2 个头、每头 2 个内容通道 |
| 旋转位置键 `kr` | `(7, 2)` | 位置、2 个位置通道，头之间共享 |
| 展开的内容键和值 | 各为 `(7, 2, 2)` | 位置、头、每头通道 |
| 注意力权重 `a` | `(7, 2, 7)` | 查询位置、头、被查询位置 |

这些数经过缩小，目的是让轴能数清楚。单个头的 2 维键甚至比 3 维潜变量短；节省比较要看所有头合起来保留什么，不能仅凭“潜变量”这个名字断言维度一定更小。

`TinyMLA.expanded` 先把 K/V 展开，`absorbed` 则把内容上投影挪到查询和加权结果一侧。两者保持权重、输入、归一化、位置、因果 mask 与 softmax 尺度相同。

```python
import sys
import numpy as np

sys.path.insert(0, "labs/14-deepseek-mechanisms")
from mechanisms import TinyMLA

x = np.random.default_rng(42).normal(size=(7, 6))
model = TinyMLA(seed=20260919)
expanded, a = model.expanded(x)
absorbed, _ = model.absorbed(x)
chunked = model.cached_blocks(x, [3, 2, 1, 1])

print(expanded.shape, a.shape)
print(np.max(np.abs(expanded - absorbed)))
print(np.max(np.abs(absorbed - chunked)))
np.testing.assert_allclose(expanded, absorbed, rtol=1e-12, atol=1e-12)
np.testing.assert_allclose(absorbed, chunked, rtol=1e-12, atol=1e-12)
```

输出形状应为 `(7, 6)` 和 `(7, 2, 7)`。保留的默认运行中，两个最大绝对差分别约为 `5.55e-17`、`6.25e-17`。不同数值库的最后几位可能略有变化，检查使用明确容限，不要求浮点数逐比特相同。

`e-17` 表示乘以 $10^{-17}$。这里的差很小，是这组 float64 运算的舍入差异；它不是任务准确率，也不是将真实大模型量化后的误差。

### 从一行 einsum 读出哪些轴保留

程序中的：

```text
# 以下是实现摘录；latent、key_up 来自 TinyMLA 内部。
keys = np.einsum("tc,hck->thk", latent, key_up)
```

字母只是轴的名字：`t` 是历史位置，`h` 是头，`c` 是潜通道，`k` 是内容键通道。`c` 出现在两个输入中，却不在输出中，表示对它求和；`t,h,k` 保留。

数学上是：

$$
K_{t,h,k}=\sum_c C_{t,c}(U_K)_{h,c,k}.
$$

吸收路径的 `"shk,hck->shc"` 则把同一个上投影用在内容查询上，把 `k` 求和，保留查询位置 `s`、头 `h` 和潜通道 `c`。随后与所有历史潜变量做点积，得到同形状的注意力分数。值部分同理：先混合 `c`，再展开为值通道。

验证不只让这两条实现互相比。`check_examples.py` 还从权重与输入出发，用普通 Python 标量循环独立算一次，减少两条向量化路径共享错误的可能。它又更换了维度与种子，检查关系是否仍成立。

## 第二件事：分块读输入时，未来信息仍然看不见

一次读入 7 个位置，因果 mask 很直观：位置 0 只能看 0，位置 1 能看 0、1，依此类推。分成 `[3,2,1,1]` 以后，第二块里有位置 3 和 4。**块内编号重新从 0 开始，文本里的位置不会重新从 0 开始。**

第二块第一个查询是绝对位置 3。此时缓存含位置 0–4，但它只允许看 0–3。如果把这个块当成一个全新的两 token 序列来做 mask，就可能屏蔽该看的历史，或者看见不该看的未来。

用全零分数检查尤其清楚：相同可见分数经过 softmax 后应均分概率。

```python
import sys
import numpy as np

sys.path.insert(0, "labs/14-deepseek-mechanisms")
from mechanisms import causal_softmax

# 当前块有两个查询、一个头；缓存有五个键。
p = causal_softmax(np.zeros((2, 1, 5)), query_start=3)
print(p[:, 0, :])
np.testing.assert_allclose(p[0, 0], [.25, .25, .25, .25, 0])
np.testing.assert_allclose(p[1, 0], [.20, .20, .20, .20, .20])
```

这个例子没有真实语言内容，只检验可见范围。检查脚本还会改动输入的后几个位置，确认前面位置的输出不变。如果前面输出跟着变了，先查 mask、位置与缓存索引，不要先怀疑模型“学会了预测未来”。

本实现的缓存用数组拼接，清楚但不高效；也省略了 query 低秩压缩、可学习的 norm gain、YaRN、FP8、残差和完整 Transformer。它保留普通 RoPE 与 KV 的 RMSNorm，是为了检查关键代数关系，而不是比较服务吞吐。

想再加一步位置筛选，可以运行 [V3.2 的预填和解码对照](../papers/deepseek-v32#reader-run)。让第一行返回两个候选槽，再检查它究竟给未来位置分了多少权重。

## 第三件事：把专家名单与输出系数分开打印

下面的输入已经是 sigmoid 后的亲和分数。不要再对整行做 softmax：那样改变了路由方法。

```python
import sys
import numpy as np

sys.path.insert(0, "labs/14-deepseek-mechanisms")
from mechanisms import route

s = np.array([[.80, .65, .55, .15]])
b = np.array([-.30, -.10, .30, .10])
ids, weights = route(s, b, top_k=2, route_scale=2.5)
print(ids.tolist())
print(weights.round(6).tolist())
assert ids.tolist() == [[2, 1]]
np.testing.assert_allclose(weights, [[2.5*.55/1.2, 2.5*.65/1.2]])
```

名单是 `[[2, 1]]`，输出系数约为 `[[1.145833, 1.354167]]`。名单按 $s+b$ 选择，系数按选中的原始 $s$ 归一化，再乘 2.5。

<figure>
  <img src="/images/deepseek-v3/routing-example.png" alt="四个专家的原始与修正分数对照；专家2和1被选中，混合系数来自原始0.55和0.65并乘2.5。" />
  <figcaption>由本实验保存的人工构造输入计算。上图决定名单，下图表示选中后各自的输出系数；不是训练所得的专家负载或能力分数。</figcaption>
</figure>

`bias_feedback` 是另一个独立的小演示：如果两个 token 的调用计数为 `[2,2,0,0]`，平均负载是 1，从零偏置出发，对过载项减 0.1、欠载项加 0.1，得到 `[-.1,-.1,.1,.1]`。这一步与上面手工指定的偏置不是连续的训练轨迹，也不保证一次更新就达到均衡。

分组路由另外检查两件事：组分数使用组内最高两个修正分数之和；允许访问若干组后，再从允许范围里选专家。允许两组并不强制每组正好一位专家。同分时，本实验按较小编号优先，方便复核；真实 GPU `topk` 的并列规则不一定相同。

## 第四件事：把 MTP 的输入和目标摆成一行

使用人为编号 `[101,102,103,104,105,106,107]`。这些只是方便看的整数，没有调用任何分词器。

```python
import sys

sys.path.insert(0, "labs/14-deepseek-mechanisms")
from mechanisms import mtp_positions

r = mtp_positions([101, 102, 103, 104, 105, 106, 107], depth=1)
print(r["teacher_tokens"])
print(r["mtp_targets"])
print(r["valid_count"], r["report_equation_denominator"])
assert r["teacher_tokens"] == [102, 103, 104, 105, 106]
assert r["mtp_targets"] == [103, 104, 105, 106, 107]
assert (r["valid_count"], r["report_equation_denominator"]) == (5, 6)
```

主模型输入为前 6 个编号，预测后 6 个编号。第一层 MTP 则有 5 个可用位置：拿主表示与再后一个真实 token 组合，预测又往后一位的目标。

| 主表示位置 | 给 MTP 的真实编号 | MTP 目标 |
|---:|---:|---:|
| 0 | 102 | 103 |
| 1 | 103 | 104 |
| 2 | 104 | 105 |
| 3 | 105 | 106 |
| 4 | 106 | 107 |

报告式 24 以主长度 6 为分母；如果代码对 5 个有效目标直接取 mean，就会得到另一种尺度。假设每个目标损失都是 $\log4$：

$$
\begin{aligned}
\mathcal L_{\text{report}}&=\frac56\log4,\\
\mathcal L_{\text{valid mean}}&=\log4.
\end{aligned}
$$

本实验只生成位置对应，不训练 MTP 网络。把 `depth` 改成 2 时可以检查报告的一般形式，但 V3 实际使用深度 1。真实生成不会提前知道这些正确编号；推测解码还需要候选生成和验证过程。

## 最后一笔：核算的是哪一块缓存

按 V3 配置，单 token 单层的潜缓存为 512+64 个数。假设 batch 1、61 层、长度 131,072、每数 2 字节：

```python
import sys

sys.path.insert(0, "labs/14-deepseek-mechanisms")
from mechanisms import cache_budget

r = cache_budget(1, 61, 131072, 512, 64, 2)
print(r["bytes"], r["GiB"])
assert r["bytes"] == 9_210_691_584
assert r["GiB"] == 8.578125
```

batch 翻倍，这一项也翻倍；每数从 2 字节改为 4 字节，这一项也翻倍。长度增加不改变权重数量，却改变历史缓存大小。

不要把这笔账改名为“运行 V3 总共只需 8.58 GiB”。参数、工作区、其他激活、内存管理、通信与副本都还没加进去。若某框架做了缓存量化或张量并行复制，还要按其实际布局重新核算。[完整资源口径](../resources/memory-ledger)

## 出错时按哪个顺序查

| 现象 | 先检查什么 |
|---|---|
| `No module named numpy` | 安装与运行是否使用同一个环境解释器 |
| 无法导入 `mechanisms` | 当前目录是否为仓库根目录，是否误在 `labs` 内运行本页的临时脚本 |
| 输入形状报错 | 最后一维是否等于 `Dimensions.model`，输入是否含 NaN/Inf |
| RoPE 报错 | 位置通道数是否为正偶数，每个 token 是否对应一个位置 |
| 分块输出不一致 | 块长度是否覆盖全序列，绝对位置、旋转角度和 mask 是否一致 |
| 门权不是自己算的数 | 分别打印原始分数、修正分数、名单、分母与 `route_scale` |
| 保存时目录已存在 | 换新输出目录；不要删旧报告来掩盖不同条件的结果 |

想研究速度时，另开一项实验：固定设备、dtype、长度、batch、并行和内核，分别测 prefill 与 decode；做预热，并按设备规则同步计时。这里几个小数组的耗时，不能用于推算大模型的加速比。

## 练习与对照

### 1. 把分块改成七个 1，应与哪一个结果比较？

<details><summary>展开答案</summary>

与同样输入和权重下一次处理全部 7 个位置的结果比较。逐 token 与整段的因果可见范围应一致，每一步的位置编码也应使用绝对位置。检查脚本已覆盖这种分块；改种子后仍应在容限内一致。

</details>

### 2. 第二块首个查询的五个概率全是 0.2，问题在哪里？

<details><summary>展开答案</summary>

该查询位于绝对位置 3，只能看 0–3；位置 4 是未来。如果五项均为 0.2，说明未来位置也进入了 softmax。正确的全零分数结果是 `[.25,.25,.25,.25,0]`。

</details>

### 3. 将 `route_scale` 改成 1，会改变名单吗？

<details><summary>展开答案</summary>

不会。名单来自修正分数，与该缩放无关。例中仍选 2、1，系数变为 $0.55/1.2$ 与 $0.65/1.2$，和为 1。若名单变了，应检查实现是否误把输出缩放放进了选择过程。

</details>

### 4. 用修正分数计算混合系数，会得到相同输出吗？

<details><summary>展开答案</summary>

通常不会。该错误会把系数变成 $2.5\times0.85/1.4$ 与 $2.5\times0.55/1.4$，约 1.517857 和 0.982143。它们虽然仍然和为 2.5，比例却与正确实现不同。只检查系数总和，抓不住这个错误。

</details>

### 5. 主长度为 6，深度为 2，为什么只剩四个目标？

<details><summary>展开答案</summary>

相对主模型的下一 token 目标，需要额外向后两位：位置 $i$ 预测 $i+3$。序列末尾没有更多真实 token，因此有效数是 $T-k=4$，目标为 `[104,105,106,107]`，报告约定的分母仍是 6。这是一般形式的索引检查，不能据此把 V3 实际深度说成 2。

</details>

### 6. batch 2、每数 4 字节时，默认缓存预算怎样变？

<details><summary>展开答案</summary>

序列数翻倍、单个数的字节数也翻倍，合计变成原来的四倍，即 34.3125 GiB。仍然只是相同长度与层数下的潜变量和位置键缓存，不含权重与其他内存。

</details>

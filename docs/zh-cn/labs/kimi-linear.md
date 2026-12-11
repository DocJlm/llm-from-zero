---
id: lab-kimi-linear
title: 用两行记忆表检查 KDA：纠错、分块与缓存
description: 在CPU上完成关联改写、真实状态梯度、递推与UT对照、前缀和续算检查，再按明确配置核算定长状态与历史缓存。
kind: lab
part: 线性注意力实验
order: 112
hardware: CPU；Python与PyTorch；无模型权重或API
code: labs/31-kimi-linear/run_lab.py
sourceChecked: 2026-09-20
prerequisites:
  - id: model-kimi-linear
    title: Kimi Linear：会遗忘、会纠错的记忆表
    link: /zh-cn/models/kimi-linear
  - id: course-torch-autograd
    title: 自动求导
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - paper-kimi-linear
  - course-causal-attention
  - resource-memory-ledger
sources:
  - title: Kimi Linear技术报告
    url: https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf
    version: 第4—5页递推与分块；第15页核心FLOPs；附录C
  - title: 固定FLA KDA朴素实现
    url: https://github.com/fla-org/flash-linear-attention/blob/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/ops/kda/naive.py
    version: 仅作公式/接口参考，不导入执行
---

# 用两行记忆表检查 KDA：纠错、分块与缓存

一张表先记住A对应2，后来知道A应该对应5。如果每次都把5加上去，表里的数字会越来越大；如果先读出旧值，再补差额，就有机会把关联改正确。

这次实验直接指定小矩阵，观察KDA怎样完成这种更新。所有键、值和门都由程序明确给出，没有训练语言模型，也不会用一段随机文本冒充模型回答。你会看到真实的状态求导和数值计算，并检查两种计算组织能否得到同样结果。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/31-kimi-linear`。

## 运行代码

在仓库根目录使用已有Python环境。实验依赖PyTorch，参考版本为2.8.0；计算采用CPU、float64和单线程。

```text
python -m pip install -r labs/31-kimi-linear/requirements.txt
python labs/31-kimi-linear/run_lab.py
python labs/31-kimi-linear/check_examples.py
```

第一条仅在环境缺少兼容依赖时需要。若解释器名为`python3`或`py -3.12`，使用对应命令。运行部分不访问网络、不加载模型权重。

默认只打印JSON。要保留结果，选择一个尚不存在的目录：

```text
python labs/31-kimi-linear/run_lab.py --out labs/31-kimi-linear/runs/first
```

程序会新建目录并写入`report.json`，已有目录会报错，避免把上一次实验覆盖。仓库中的`validation/default/report.json`是实际参考运行；它包含全部输入、输出、环境和代码SHA。文中数值保留少量小数，比较时使用文件中的完整精度和误差容限。

三个代码文件分别承担不同任务：

| 文件 | 内容 |
|---|---|
| `kda_memory.py` | 逐步递推、UT分块、状态梯度和条件资源算术 |
| `run_lab.py` | 给定输入，组织实验，打印或保存结果 |
| `check_examples.py` | 独立标量循环、手算、有限差分和输入干预检查 |

## 实验一：把一个关联改正确

初始状态为：

$$
S_0=\begin{bmatrix}2&1\\4&2\end{bmatrix}.
$$

键$k=[1,0]^\top$当前读到第一行，希望它改成$v=[5,0]^\top$。取遗忘系数全1，写入率$\beta=1$。更新式为：

$$
S_1=S_0+k(v-S_0^\top k)^\top.
$$

先算误差$[5,0]-[2,1]=[3,-1]$；外积只改第一行，所以：

$$
S_1=\begin{bmatrix}5&0\\4&2\end{bmatrix}.
$$

程序的`association.write_once`应是这个矩阵。`write_twice`重复同一写入，仍然得到它。`naive_add_twice`则展示连续加两次$kv^\top$的结果，第一行变为$[12,1]$。

这个场景中的查询直接取键，方便看关联是否改正确。后面的六位置序列实验，为对照参考算子，另将归一化查询乘$1/\sqrt{d_k}$；键和值没有额外乘这个尺度。

再看`colliding_keys_after_third_write`。它先让两个正交键分别对应1和2，再让两者之和构成的新单位键对应10。第三个关联被写成10，旧的两个关联却变为约6.571068和7.571068。这是在展示有限线性状态的干扰，不是在测语言模型遗忘了多少知识。

## 实验二：对状态做一次真实梯度更新

程序取：

$$
\begin{gathered}
S_0=\begin{bmatrix}1&2\\3&4\end{bmatrix},\quad
\alpha=\begin{bmatrix}0.5\\0.8\end{bmatrix},\\
k=\frac1{\sqrt2}\begin{bmatrix}1\\1\end{bmatrix},\quad
v=\begin{bmatrix}2\\-1\end{bmatrix},\quad \beta=0.6.
\end{gathered}
$$

先按行衰减$\bar S=\operatorname{diag}(\alpha)S_0$，然后定义：

$$
\ell(\bar S)=\frac12\|\bar S^\top k-v\|_2^2.
$$

`reconstruction_step`把$\bar S$设为可求导张量，实际调用`torch.autograd.grad`，再做$S_{\mathrm{new}}=\bar S-\beta\nabla\ell$。参考结果为：

| 量 | 结果 |
|---|---:|
| 更新前重构损失 | 7.881129150 |
| 更新后重构损失 | 1.260980664 |
| 损失比值 | 0.16 |

比值0.16还能手算。单位键下，更新后同键残差变成原来的$1-\beta=0.4$倍，平方损失因而变成$0.4^2=0.16$倍。

这里的优化变量只有这张状态表。没有QKV投影参数、训练语料或训练循环。代码里的`detach()`就是为了把“当前状态的一次局部更新”与更长的训练计算图区分开。

## 实验三：先遗忘与先纠错，结果一样吗

同一组输入，正确的状态转移为：

$$
\begin{aligned}
S_{\mathrm{new}}={}&(I-\beta kk^\top)
\operatorname{diag}(\alpha)S_0\\
&+\beta kv^\top.
\end{aligned}
$$

实验还计算把前两个矩阵交换的结果。两个新状态的最大元素差约0.36。这不是浮点舍入，而是两个不同运算顺序造成的差异。

检查程序另设一个控制：将遗忘改为$\alpha=[0.7,0.7]$，对角矩阵变成$0.7I$，便可以与纠错矩阵交换。这能帮助判断测试是否真的抓住“逐通道遗忘”带来的问题，而不是只碰巧找到了两个不同数字。

在阅读论文的等价表达时，先把运算对应回具体动作。先减半状态再预测，和先预测再减半，并不总在优化同一个当前误差。

## 实验四：六个位置，逐步与分块计算

主序列形状为：

| 张量 | 形状 |
|---|---|
| Q、K、逐通道遗忘系数 | `[6,2]` |
| V | `[6,3]` |
| 写入率beta | `[6]` |
| 初态和末态 | `[2,3]` |
| 输出 | `[6,3]` |

状态不是零，键的方向、遗忘系数和写入率也随位置变化，避免只在特别容易的情形下比较。逐步版本的核心只有几行：

```python
decayed = alpha[t, :, None] * state
error = v[t] - k[t] @ decayed
state = decayed + beta[t] * torch.outer(k[t], error)
output = q[t] @ state
```

代码将值向量按行保存，所以`k[t] @ decayed`与公式中的$\bar S_t^\top k_t$装着同样的数。这个写法在每一步使用当前更新后的状态生成输出。

分块版本在块内构造累计遗忘、严格下三角依赖矩阵，调用`solve_triangular`；块之间仍携带末态。完整推导见[论文带读](../papers/kimi-linear)。默认块长4，先处理4个位置，再处理最后2个。

参考运行中，逐步与分块输出的最大绝对差为$4.44\times10^{-16}$，末态差为$2.22\times10^{-16}$。首个输出约为：

```text
[0.539412114, -0.433232039, 0.559795601]
```

检查程序还把块长改成1、2、3、6、10，与独立的纯Python标量循环比较。改变块长改变了计算分组，温和输入下应在舍入误差范围内得到相同答案。

你可以试：

```text
python labs/31-kimi-linear/run_lab.py --chunk-size 3
```

重点看输出差异，而不是命令执行时间。这些矩阵很小、使用CPU float64，无法代表论文的GPU内核性能。

## 实验五：状态续算与因果性

程序把六步分成前三步、后三步。前半段的末态传给后半段，再把输出拼起来。它与连续六步的输出、末态都一致。这说明接口真正保存了继续计算所需的状态。

下一项干预把后半段的值改大，观察前三个输出。参考差异仍在$4.44\times10^{-16}$的舍入量级，而后三个输出确实变化，最大差约6.002757。测试因此同时满足两个条件：改动没有影响过去，也没有被程序无意忽略。

`check_examples.py`进一步同时改变未来的Q、K、V、alpha和beta。因为块输出使用因果下三角，这些未来输入仍不该影响较早输出。测试也会反转写入顺序，确认最终状态真的具有顺序依赖。

这种实验检查的是计算图的信息范围。若将来把模块接进语言模型，标签仍应遵守[下一token目标](../course/05-text-language/next-token-objective)的错位约定；当前位置读取自己的输入，并不意味着可以提前读取下一位置的标签。

## 实验六：给缓存数字写上条件

资源部分设定一个假想四层网络，用来复算，不把它当作发布48B模型的完整配置：

- 三层KDA，每层16头；每头状态$128\times128$，每个数4字节。
- 一层MLA，每个token保存512个数，每个数2字节。
- batch为1；卷积缓存、权重、临时缓冲等另算。

三层KDA的固定状态共$3\times16\times128\times128\times4=3145728$字节，即3MiB。这里按假设的float32状态记账，和上面使用float64核公式的算术演示分开。余下一层MLA每个token再增加1024字节。将它与四层全MLA的历史缓存比较：

| 长度 | 四层MLA缓存 | 三层KDA加一层MLA | 所列缓存变化 |
|---:|---:|---:|---:|
| 128 | 0.5MiB | 3.125MiB | 变大 |
| 4096 | 16MiB | 7MiB | 减少56.25% |
| 1,048,576 | 4GiB | 1GiB加3MiB | 减少约74.927% |

KDA固定状态不随长度增加，混合网络总缓存仍会增加。短序列时，固定状态的3MiB可能超过节省掉的历史缓存。若batch翻倍，每条序列都有自己的记忆，总量也随之翻倍。

另一个输出把报告第15页两种注意力核心的FLOPs公式代入$d_h=128,C=64$，得到代数交点$T=496$。它只回答“这两个近似式何时相等”，并没有测出GPU何时更快。

## 遇到错误，先查输入和数值范围

`q/k/alpha`必须同为`[T,dk]`，`v`为`[T,dv]`，初态为`[dk,dv]`。本实验统一使用CPU float64，并明确要求alpha和beta在0到1之间；函数不会暗中替你归一化键。

逐步版本支持alpha为0，这相当于完全清除对应旧状态行。显式累计比值的UT教学版本要求alpha严格为正，累计值变成0或倒数溢出时会给出错误说明。即使单个alpha大于0，长串连乘仍可能下溢。

程序另展示$\exp(-1001)/\exp(-1000)$的0/0问题，以及先作差再取指数得到约0.367879。真实长序列需要更仔细的对数域与分块处理，不能把这个温和小例子的函数直接替代生产kernel。

24项检查包含独立标量循环、手算状态、梯度有限差分、因果干预、续算、空序列、非法形状、短尾块、下溢边界和资源单位。它们验证的是公式与接口；模型训练质量和GPU吞吐各需要另外的实验。

## 练习

### 1. 将实验一的beta改成0.5，写入一次后第一行是什么？

<details><summary>展开解答</summary>

旧值为$[2,1]$，目标为$[5,0]$，差额为$[3,-1]$。更新加一半差额，得到$[3.5,0.5]$。再写一次会变成$[4.25,0.25]$，逐渐靠近目标，不会第二次就完全不变。

</details>

### 2. 把归一化键[1,0]改成[2,0]，beta仍为1，还能保证当前损失下降吗？

<details><summary>展开解答</summary>

不能。单位键推导中的$\|k\|^2$此时为4。取零状态和标量目标1，一步更新得到第一行2，再用键查询会读到4；平方损失从0.5升到4.5。键范数会改变有效步幅，这也是规范化与写入率需要一起考虑的原因。

</details>

### 3. 只把所有q乘2，状态、输出各怎样变化？

<details><summary>展开解答</summary>

状态更新只用K、V、alpha和beta，因此末态不变。读取$o=q^\top S$对q是线性的，所有输出乘2。可以据此检查查询尺度是否被错误地同时乘进了键或状态写入。

</details>

### 4. 逐步与UT最大差为1e-16，应该要求逐位相等吗？

<details><summary>展开解答</summary>

浮点加乘的分组顺序改变后，舍入可能不同。这里使用float64和温和的小矩阵，测试采用绝对误差容限$2\times10^{-12}$，同时用独立标量循环和手算覆盖关键行为。容限需要与精度、规模和问题条件匹配，不能把一个固定容限无条件搬到长序列bf16计算。

</details>

### 5. batch从1改为2、长度仍为4096，假想混合缓存是多少？

<details><summary>展开解答</summary>

每条序列的固定KDA状态与MLA历史缓存都要单独保存，因此从7MiB变成14MiB。这仍只包括实验列出的缓存项，未计两条序列可能共用的模型权重或额外临时内存。

</details>

### 6. 将六步分两次调用时，第二次误用全零初态，最直接该看哪项检查？

<details><summary>展开解答</summary>

看续算输出与连续输出的比较。前三步已经建立的状态被丢掉，后半段一般会改变，即使每次单独调用都满足形状要求和因果性。正确续算必须传第一段末态；真实完整层还需要同时保存短卷积等其他缓存，本实验只覆盖核心矩阵状态。

</details>

---
id: lab-gemma-3n
title: 用几十个数拆开 Gemma 3n：切片、预测校正与缓存
description: 在CPU上验证FFN前缀、PLE门控、两种AltUp、低秩残差与共享KV，保存真实数值并区分代数、梯度、逻辑容量和底层存储。
kind: lab
part: 小模型结构实验
order: 116
hardware: CPU；PyTorch；无需模型权重或API
code: labs/38-gemma3n/run_lab.py
sourceChecked: 2026-09-20
prerequisites:
  - id: model-gemma-3n
    title: Gemma 3n结构
    link: /zh-cn/models/gemma-3n
  - id: course-torch-autograd
    title: 自动求导
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - paper-gemma-3n
  - resource-memory-ledger
sources:
  - title: MatFormer
    url: https://arxiv.org/pdf/2310.07707v2
    version: 第4—5、15—16页，切片与抽样训练
  - title: AltUp
    url: https://arxiv.org/pdf/2301.13310v2
    version: 第4—6页，Algorithm1与变体
  - title: LAuReL
    url: https://arxiv.org/pdf/2411.07501v4
    version: 第2—3、6—7页，低秩路径与初始化
  - title: Gemma 3n固定实现
    url: https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py
    version: PLE、AltUp、Laurel与共享KV的实际连接
---

# 用几十个数拆开 Gemma 3n：切片、预测校正与缓存

本实验不需要先把几十亿参数放进内存。我们用两个三维向量代表两个位置的表示，用几张小矩阵做计算，观察一次切片、一次门控、一次校正到底改了什么。

这些数由实验明确构造，没有来自已训练模型的输出。程序验证公式和实现行为，不评测中文理解、图像能力、手机速度或完整训练效果。原论文方法与Gemma3n修改版分别实现，方便逐项比较。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/38-gemma3n`。

## 1. 运行并保留自己的结果

代码在仓库 `labs/38-gemma3n/`：

| 文件 | 用途 |
|---|---|
| `mechanisms.py` | 小尺寸算子与维度检查 |
| `run_lab.py` | 构造明确输入、保存结果 |
| `checks.py` | 手算、独立循环、梯度与行为检查 |
| `results/reference.json` | 随仓库保存的一次真实CPU运行 |

在仓库根目录、已有PyTorch环境中运行：

```bash
python labs/38-gemma3n/checks.py
python labs/38-gemma3n/run_lab.py --output labs/38-gemma3n/results/my-run.json
```

独立新环境可先按PyTorch官方方式安装CPU版，或使用：

```bash
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```

参考结果使用Python3.12.10、PyTorch2.8.0+cpu、float64、单线程和确定性算法。没有随机采样，所有输入写在代码里。不同版本的末位浮点数可能略有差异，比较时使用容差。

`--output` 必须给一个不存在的文件。程序拒绝覆盖已有结果，方便把不同修改作为独立实验保留下来。JSON记录输入尺寸、结果、软件版本和三个Python文件的SHA256；SHA用于判断拿到的结果对应哪版代码。

## 2. 先确认切掉的究竟是哪部分

取输入 $X$ 的形状为 $[2,3]$：两个位置，主干宽度3。FFN中间宽度为4，gate/up矩阵为 $[4,3]$，down为 $[3,4]$。完整FFN共有 $3\times3\times4=36$ 个矩阵参数。

现在只保留前两个中间神经元：

```python
g = torch.nn.functional.gelu(
    x @ gate[:2].T, approximate="tanh"
)
u = x @ up[:2].T
y = (g * u) @ down[:, :2].T
```

主干宽度仍是3，输出仍为 $[2,3]$。矩阵参数变为18。程序用两种方式计算：真正切成小矩阵；保留完整矩阵但把down的后两列设为零。参考运行二者最大误差为 **0.0**。

注意完整FFN的结果不同。参考运行最大差约 **0.0681268**。这不是模型能力退化分数，只表示被删去的神经元原本确实贡献了非零结果。

然后让gate矩阵需要梯度，只运行宽度2的分支。后两行没有参与计算，梯度最大绝对值为 **0.0**。前两行有梯度。MatFormer训练时随机选不同粒度，才能让各个部分在相应步骤被训练；切片代数本身不会替尾部训练参数。[MatFormer固定v2](https://arxiv.org/pdf/2310.07707v2)

可以修改 `width` 为1、2、3、4，保存四份结果。观察三个数量：保留参数、相对完整结果的差异、哪些行获得梯度。无需把向量输出误差解释成语言模型损失。

## 3. 同一个 token 的固定信息与上下文信息

PLE小表形状为 $[V,L,P]=[3,2,2]$：三个词符、两层，每层两个数。实验的两个位置都使用编号1，入口embedding也相同。

准备阶段先查表、乘 $\sqrt P$，再加入口embedding投影的归一化结果，除以 $\sqrt2$。因此JSON中

```text
lookup_equal: true
prepared_equal: true
```

接下来让两个位置的当前活动hidden不同：第一处为 $(1,-2,0.5)$，第二处为 $(-0.5,1,2)$。这是人为构造的上下文差异，并未假装通过一个完整模型产生它们。

层内门控先把当前hidden从3维投影到2维，经过GELU，与已准备PLE逐元素相乘，再投影回3维并归一化。参考得到：

$$
\Delta_1\approx(-1.68427,-0.14474,0.37202),
$$

$$
\Delta_2\approx(0.37796,1.51185,-0.75592).
$$

差异最大约 **2.06223**。同一个表项被不同上下文门控使用，结果就不同。这个例子能解释为什么lookup部分适合缓存，却不能把整条层内支路输出按token编号缓存。

代码还检查只向非活动路添加增量：Gemma3n默认活动路为0，PLE加到其余路，活动路这一步保持不变。实验用两路代替真实四路，保留相同轴的含义；增量一样不代表原来各路表示一样。

排错时先打印轴名。`[词符,层,PLE宽度]`、`[路线,位置,主干宽度]`不是同一组维度。如果把层维和路线维混起来，某些巧合相等的尺寸可能让代码仍然运行，却已经在算另一件事。

## 4. 真算一次“预测—计算—校正”

经典AltUp使用两路输入：

$$
\begin{aligned}
X&=\begin{pmatrix}1&2\\3&-1\end{pmatrix},\\
P&=\begin{pmatrix}1&0.5\\-0.25&1\end{pmatrix}.
\end{aligned}
$$

每行是一条路，先算 $\hat X=PX$：

$$
\hat X=
\begin{pmatrix}2.5&1.5\\2.75&-1.5\end{pmatrix}.
$$

为了能手算，把昂贵函数临时设为 $L(x)=2x$，活动路为0。原论文Algorithm1把旧活动路送进去，得到 $z=(2,4)$，误差 $\delta=(-0.5,2.5)$。用系数 $(0.5,2)$ 校正两路，得到

$$
X'=\begin{pmatrix}2.25&2.75\\1.75&3.5\end{pmatrix}.
$$

这四个数在测试里直接写作独立答案。特别检查活动路不等于 $z$：校正系数0.5只走了一半误差。改成1才会精确到达 $z$。[原论文Algorithm1](https://arxiv.org/pdf/2301.13310v2)

### Gemma修改版再多做什么

第二个实验使用输入相关系数，router依次做RMSNorm、除以主干宽度、线性投影、tanh。再投影出 $K\times K$ 混合矩阵，混合后加原路。昂贵函数改为 $z+\tanh(z)$，作用于**预测后的活动路**。

校正仍看真实计算与预测的差，系数由真实计算输出生成。JSON列出两个位置各自的预测矩阵和校正系数；其中有负混合系数和大于1的校正系数。它们不是注意力softmax概率。

测试用Python标量循环、独立的 `math.tanh` 和手写RMS逐项重算，并用有限差分检查输入梯度。另一个计数测试确认昂贵函数只被调用一次。这里“昂贵”指它在真实结构中代表Attention/FFN；小实验的函数本身很简单，没有测得算力优势。

## 5. 低秩变换的两个因子怎样学习

取主干维度 $D=3$、低秩 $r=1$：下投影 $U$ 为 $[1,3]$，上投影 $V$ 为 $[3,1]$。两矩阵共6参数，完整 $3\times3$ 矩阵有9参数。

实验分别计算

$$
\Delta=V(Ux),
\qquad
\Delta_{\mathrm{oracle}}=(VU)x.
$$

程序中输入按行存放，因此代码使用转置，但两式含义相同。参考最大误差约 **$5.55\times10^{-17}$**，属于float64舍入量级。

接着比较两种初始条件，损失都为输出平方和：

| 初始条件 | 下投影梯度范数 | 上投影梯度范数 |
|---|---:|---:|
| 下投影非零，上投影为零 | 0 | 约2.65942 |
| 两矩阵都为零 | 0 | 0 |

一侧为零能让初始增量为零，同时允许另一侧开始学习；两侧全零会把这条双线性路径的初始梯度都堵住。这个结论只针对本次给定输入和损失，不能把“范数2.65942”推广为训练常数。

Gemma式支路还对低秩结果做RMSNorm。实验计算

$$
R(x)=x+\operatorname{RMSNorm}(V(Ux)).
$$

然后比较 $R(x_1+x_2)$ 和 $R(x_1)+R(x_2)$。参考最大差约 **1.51177**，说明增加归一化后不再是固定线性变换。代码也对带归一化版本做梯度检查，零向量由 $\epsilon=10^{-6}$ 保护。

这里没有宣称重现Gemma3n的初始化训练。原论文的裸低秩安排、实现中的RMSNorm、真实权重初始化，是需要分别查证的三个层面。[LAuReL](https://arxiv.org/pdf/2411.07501v4)

## 6. 缓存到底少了多少：先定条件，再看存储

实验先构造35层的四局部一全局排列，前20层独立生成K/V，后15层共享。源层编号最后15项为

```text
18,18,18,18,19, 18,18,18,18,19, 18,18,18,18,19
```

这只是读取来源映射，不代表层的输出相同。另一个小实验固定一组K/V，用两组相反query读取；输出最大差约 **1.84847**。

资源核算采用明确条件：batch1、总长度32768、局部窗口512、两个KV头、每头256维、每元素2字节，同时存K和V。每个保留位置跨头需要

$$
2\times1\times2\times256\times2
=2048\text{ 字节}.
$$

共享时有16个独立局部缓存和4个独立全局缓存：

$$
\begin{aligned}
M&=2048(16\times512+4\times32768)\\
 &=285212672\text{ 字节}.
\end{aligned}
$$

换算后为272 MiB，即0.265625 GiB。若35层全都各自保存、仍用四局部一全局和同样局部窗口，则为476 MiB。两个值都是**指定布局的逻辑KV量**，没有包括权重和prefill临时张量。真实后端也可能在持久局部缓存只留511个旧位置，再和当前token合并。

### 6.1 为何最后一个窗口不能服务整段提示

一段六位置的提示，局部窗口为2。最后一个query只需位置4、5，单独给它尾部K/V，结果与完整计算一致，误差为0。

但位置0的query需要位置0的K/V。若所有六个query都只能读取位置4、5的K/V，前面的query根本没有可见键。代码直接拒绝这个错误输入，避免全负无穷softmax产生NaN。Gemma3n固定实现另外保留本次forward完整源层K/V，就是为了让共享层处理整段prefill时仍有正确的历史片段。

### 6.2 64字节视图，为什么仍占着256字节

我们创建形状 $[2,8,2]$ 的float64张量，然后只取最后两个位置：

```python
base = torch.zeros(2, 8, 2, dtype=torch.float64)
tail = base[:, -2:, :]
print(tail.numel() * tail.element_size())
print(tail.untyped_storage().nbytes())
print(tail.clone().untyped_storage().nbytes())
```

输出分别是64、256、64。`tail` 只有8个可见元素，却引用原来的32元素存储；`clone()` 才分配一块较小的新存储。如果旧张量仍被其他对象引用，原存储也不会立刻消失，且复制过程可能暂时同时占两份。

因此，想验证某个部署“滑动窗口省内存”，需要看缓存实现与实测峰值，不能只观察张量shape变小。[固定实现的共享KV处理](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py#L1230)

## 7. 继续做哪些有用的对照

先只改一个因素，再保存新JSON：FFN前缀宽度；AltUp校正系数；PLE的当前hidden；低秩rank与初始化；KV窗口、batch或精度。不要同时改五处后把输出差全部归因于其中一项。

常见错误可以按结果定位：FFN形状报错先查down切的是列；PLE相同token输出意外不同先区分入口embedding与当前hidden；AltUp输出不等于昂贵结果先看校正系数；缓存变NaN先检查query是否至少有一个可见键；内存不降先检查view是否仍引用大存储。

进一步训练小模型验证质量，需要另外准备数据、训练预算和对照。当前实验完成的是可复算机制，不给出假训练曲线。原研究的证据和局限见[带读](/zh-cn/papers/gemma-3n)，架构全景见[模型专题](/zh-cn/models/gemma-3n)。

## 练习

### 1. 输入宽度3、中间宽度4的门控FFN，保留3个中间神经元有多少矩阵参数？

<details><summary>展开解答</summary>

gate/up各 $3\times3=9$，down也是9，总计27。这里不含bias，因为本实验无bias。保留3个不是只删除down一列后仍计算其余全部投影；真正较小计算要同时切gate/up行和down列。

</details>

### 2. 两个位置PLE准备值相同，为什么层内增量还能不同？

<details><summary>展开解答</summary>

当前hidden产生GELU门控，改变每个PLE分量的使用方式。相同查表值和相同入口投影只保证准备阶段一样，不能保证读过不同上下文后的hidden相同。本实验人为给定两种hidden，用数值显示这一区别。

</details>

### 3. 将经典AltUp的两个校正系数都设为0，会发生什么？

<details><summary>展开解答</summary>

输出就是预测值，昂贵结果的误差不再传入任何路。函数仍可能被执行而浪费计算，但它对这一步输出不起作用。若要比较计算图梯度，还要检查损失是否有其他路径连接到昂贵结果。

</details>

### 4. 低秩rank从1变成2，D仍为3，参数是否仍比完整矩阵少？

<details><summary>展开解答</summary>

两矩阵参数 $2Dr=12$，超过完整 $D^2=9$。低秩只有在rank足够小时才节省参数，这里需 $r<D/2$。实际模型D2048、r64符合这一条件。小张量实验不能因为名字叫低秩就默认总参数更少。

</details>

### 5. 272 MiB的逻辑缓存在batch从1升到3、其余条件不变时是多少？

<details><summary>展开解答</summary>

在每条序列等长、独立保存K/V的假设下乘3，得到816 MiB，即0.796875 GiB。若实现共享前缀、不同序列长度或量化，则应改用真实保留位置与存储格式重新核算。

</details>

### 6. 对tail执行clone后，能否立刻认定程序内存只剩64字节？

<details><summary>展开解答</summary>

只能认定新clone张量自己的底层存储是64字节。旧base或旧view仍有引用时，256字节还在；复制期间也同时需要新旧存储。Python对象、分配器缓存和其他张量另算，所以这段程序说明存储引用关系，不测整个进程峰值。

</details>

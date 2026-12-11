---
id: lab-kimi-k3
title: 用小张量检查 K3：压缩MLA与深度来源加权
description: 在CPU上比较MLA两种计算与梯度，亲手检查AttnRes的轴、分块和在线softmax，再核验KDA门的范围、顺序及条件缓存量。
kind: lab
part: 混合注意力与深度连接实验
order: 114
hardware: CPU；PyTorch；无权重或API
code: labs/35-kimi-k3/run_lab.py
sourceChecked: 2026-09-20
prerequisites:
  - id: model-kimi-k3
    title: Kimi K3：序列、深度与专家
    link: /zh-cn/models/kimi-k3
  - id: course-torch-autograd
    title: 自动求导
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - paper-kimi-k3
  - lab-kimi-linear
  - resource-memory-ledger
sources:
  - title: K3固定报告
    url: https://github.com/MoonshotAI/Kimi-K3/blob/3cb39dfd32e51c3328e2e4b4af21341247d06c43/k3_tech_report.pdf
    version: 第4—7页结构公式及固定配置
  - title: K3固定前向实现
    url: https://huggingface.co/moonshotai/Kimi-K3/blob/f831ab66814297da540d832a5235f8e904f29d06/modeling_kimi_linear.py
    version: MLA展开路径、KDA内核参数与AttnRes来源接口
  - title: Attention Residuals
    url: https://github.com/MoonshotAI/Attention-Residuals/blob/85e22310fe5ee860b4a023de312d791de8a5a5e6/Attention_Residuals.pdf
    version: 深度选择与在线softmax合并
---

# 用小张量检查 K3：压缩MLA与深度来源加权

这次只用三个token、两个头和二维向量，检查K3里几件容易混淆的事：MLA改变存储表示后是否还得到同样输出，AttnRes究竟混合哪一个轴，有界门又限制了哪一部分数值。

输入都是程序里明确写出的原创小数组。实验不下载模型权重，不执行上游模型代码，也没有语言生成成绩。结果用于验证公式和数据流。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/35-kimi-k3`。

## 运行

在仓库根目录使用Python和PyTorch。参考运行使用Python3.12.10、PyTorch2.8.0+cpu、float64、单线程。已有兼容依赖时省略安装。

```text
python -m pip install -r labs/35-kimi-k3/requirements.txt
python labs/35-kimi-k3/run_lab.py
python labs/35-kimi-k3/check_examples.py
```

默认只打印JSON。保存时使用新目录，程序拒绝覆盖已有目录：

```text
python labs/35-kimi-k3/run_lab.py --out labs/35-kimi-k3/runs/first
```

核心函数位于`k3_arithmetic.py`。`run_lab.py`固定输入、执行计算并输出环境与代码SHA，`check_examples.py`提供独立手算、标量循环和反例。参考输出保存在`validation/default/report.json`，测试记录在`validation/checks.json`。

## 实验一：MLA展开和压缩的两条路径

先认清数组，省略batch轴：

| 量 | 形状 | 含义 |
|---|---|---|
| C | `[3,2]` | 三个位置的压缩向量，位于latent归一化之后的接口 |
| B | `[3,1]` | 每位置一个共享K通道，不旋转 |
| Q_C / Q_S | `[2,3,2]` / `[2,3,1]` | 两头的内容/共享查询支路 |
| W_K / W_V | `[2,2,2]` / `[2,2,2]` | 每头从压缩空间升到key/value空间 |
| 门logits | `[2,3,2]` | 每个query位置的输出门 |

压缩输入为：

$$
C=\begin{bmatrix}
1&0.5\\-0.5&1\\0.25&-1
\end{bmatrix},\qquad
B=\begin{bmatrix}0.2\\-0.3\\0.4\end{bmatrix}.
$$

完整的查询、投影和门数组都保存于JSON。第一条路径先形成$K=CW_K$、$V=CW_V$，做普通因果注意力；第二条先算$Q_CW_K^\top$，直接与C打分，再把$PC$乘$W_V$。两者都加入共享支路分数、除以$\sqrt{2+1}$、保留相同因果mask，并在值聚合之后乘同一个sigmoid门。

第0头、第0位置只能读自己。它的值可直接手算：

$$
[1,0.5]
\begin{bmatrix}1&0.1\\0.2&0.8\end{bmatrix}
=[1.1,0.5].
$$

该位置门logits为$[0,0.3]$，因此输出为$[0.55,0.5\sigma(0.3)]$。检查程序用这个例子确认没有把门放错位置。

参考运行的最大绝对误差为：

| 比较项 | 误差 |
|---|---:|
| softmax前完整分数 | $1.67\times10^{-16}$ |
| 因果注意力概率 | $5.55\times10^{-17}$ |
| 乘门后的输出 | $1.11\times10^{-16}$ |

这些差异来自浮点结合次序。代码还用纯Python标量循环构造每个真实K/V、逐项内积和稳定softmax，分别对照两条路径；不是只让两个相似函数互相证明。

这里没有Q的低秩输入投影、完整输出投影或生产缓存分配器。C直接作为这个代数接口的输入，未把非线性RMSNorm吸收到投影中。

## 实验二：因果性、梯度和前缀一致性

等价关系不只看一次输出。实验还检查三个条件。

先把最后一个token的C与共享B放大，前两个位置的输出应保持不变，因为它们看不到未来。然后分别只给长度1、2、3的前缀，取各自最后位置输出，与整段因果结果对应位置比较；本次最大误差为0。

前缀检查每次重新计算前缀，是对逐token读取结果的核对，没有实现生产增量缓存，也没有测量解码速度。它能发现mask或位置截取错误，不能证明缓存管理系统完整。

最后令这些输入与投影都可求导，以输出平方和作为小目标，对比两条路径的各项梯度。所有梯度在所设容限内一致，说明这个重排也保留了本例反向计算，而非只凑巧得到同一组前向数字。

另一个对照把所有位置一起置换：关闭因果mask的纯NoPE注意力输出会相应置换；保持固定下三角mask时，这个关系一般不再成立。K3还有上游KDA与短卷积提供顺序信息，因此本例不支持“整个K3对词序不敏感”的推断。

## 实验三：沿深度做注意力

现在离开序列注意力，固定每个token的位置。我们准备三个深度来源，数组形状是`[来源S,位置T,通道D]=[3,2,2]`：

| 深度来源 | 位置0 | 位置1 |
|---|---|---|
| b₀ | [2,0] | [0,2] |
| b₁ | [0,2] | [2,0] |
| b₂ | [1,1] | [-1,1] |

查询参数为$[1,-0.25]$，RMSNorm的可学习缩放在这个例子里设为全1，eps为$10^{-5}$。每个来源先归一化用于打分，softmax沿来源S，value保留原数组。

实际权重为：

| 来源权重 | 位置0 | 位置1 |
|---|---:|---:|
| a₀ | 0.593334 | 0.137632 |
| a₁ | 0.101291 | 0.806211 |
| a₂ | 0.305376 | 0.056156 |

同一个查询参数，对两个位置给出不同权重，因为它们的来源内容不同。输出分别约为$[1.492043,0.507957]$与$[1.556266,0.331421]$。

把查询改为零，权重都变成1/3。位置0输出[1,1]，普通残差求和则是[3,3]。再单独改变位置1的来源，位置0输出不变，明确这一步没有跨token混合。

如果调试时发现两个位置互相影响，应先检查softmax轴和张量布局。`softmax(dim=0)`在本实验里代表来源轴；换成另一种布局时不能机械照抄这个数字。

## 实验四：当前块的部分和怎样加入

为了只看来源管理，接下来使用预先写好的“子层输出”，不让读者同时追踪真实attention/MLP。一个token的embedding为[2,0]，两个完整decoder层的四次输出依次为：

$$
[1,0],\quad[0,2],\quad[-1,1],\quad[2,-1].
$$

每个完整decoder层算一个块，查询先设为零。第一次attention只见embedding；第一次MLP见embedding和当前attention输出。到下一个块时，前块的两个输出相加为[1,2]，成为完成来源，当前部分和重新开始。

| 即将计算的子层 | 可见来源数 | 平均后的输入 |
|---|---:|---|
| 第0层attention | 1 | [2,0] |
| 第0层MLP | 2 | [1.5,0] |
| 第1层attention | 2 | [1.5,1] |
| 第1层MLP | 3 | [2/3,1] |

最终来源为embedding[2,0]、第一块[1,2]、第二块[1,0]，平均得到$[4/3,2/3]$。没有重复加入embedding，也没有让空partial贡献一个零来源。

测试另给三层、每两层一块的例子，确认末尾不满块仍被保存。K3对应的计数是93个完整层、每12层一块，最终8个计算块加embedding，共9来源。

在线softmax检查把已完成来源和新partial分开求摘要，再合并最大值、指数和、未归一化加权和。普通例子的误差约$1.11\times10^{-16}$；带1000和−1000的分数也通过独立直接softmax对照。它验证合并公式，不代表已经实现跨设备调度。

## 实验五：有界衰减与顺序仍然存在

先让$A=0$，把几个z同时送入Linear旧门与K3门：

| z | Linear保持率 | K3保持率 |
|---:|---:|---:|
| 0 | 0.5 | 0.082085 |
| 8 | 约0.000335 | 约0.006749 |

同样16步、z为8时，逆累计保持率的自然对数分别约128.005和79.973；BF16最大有限值的log约88.719。K3把这个特定倒数因子控制在范围内。这里计算的是float64的范围账，没有运行BF16内核，也没有宣称所有中间量安全。

再看一个key宽2、value宽1的递归状态。从零开始，两个键依次为$[1,0]$与$[0,1]$，值分别2和1。每步保持率$[0.8,0.5]$，写强度0.5。

第一步写出状态$[1,0]^\top$。第二步先衰减为$[0.8,0]^\top$，再写入第二个键，得到$[0.8,0.5]^\top$。若交换两条键值数据，结果为$[1,0.25]^\top$。顺序改变，最终记忆也变了。

检查程序还用完整转移矩阵$(I-\beta kk^\top)\operatorname{Diag}(\alpha)$对照逐步“衰减—误差—写入”实现。这里的键已给定且归一化，没有重做Q/K卷积、输出门或UT训练内核，完整Linear推导见[Lab31](./kimi-linear)。

同一节另计算SiTU。两个分支输入100时，中间激活约99.93293，满足100的坐标界；后接一维权重500，输出约49966.465。这个反例明确：限制激活坐标，不会自动限制后续FFN输出。

## 实验六：用同一组条件算缓存

固定K3配置为24个MLA层、96头、内容K128、共享K64、V128、压缩latent512。令batch1、长度1048576、MLA元素每个2字节：

$$
\begin{aligned}
B_{\mathrm{expanded}}
&=T\times24\times96\\
&\quad\times(128+64+128)\times2,\\
B_{\mathrm{compressed}}
&=T\times24\times(512+64)\times2.
\end{aligned}
$$

除以$2^{30}$后分别是1440GiB与27GiB。前者对应所读HF展开K/V表示，后者对应保留latent与共享支路的条件表示。本例3token、2头的tiny输入则分别为30与9个缓存元素。

KDA单请求、单份递归矩阵若明确假设float32，可另算：

$$
\begin{aligned}
&69\times96\times128\times128\times4\\
&=434110464\ \text{字节},
\end{aligned}
$$

即414MiB。这项不随序列长度增加，但仍随batch增加；保存多个可复用前缀快照时也会重复占用。它没有包括短卷积状态，也不是对生产系统实际状态dtype或分配量的测量。

两项账都不包括权重、临时空间、分配器、padding、量化metadata及AttnRes历史来源。若把长度翻倍，MLA payload翻倍，单份KDA状态不变；若batch翻倍，两者都翻倍。测试直接检查这些尺度关系。

## 验证与排错

24个unittest方法覆盖标量MLA、手算首token输出、未来隔离、前缀一致性、各输入/投影梯度、NoPE共享支路、置换条件、AttnRes手算、零查询、raw value、来源轴隔离、在线合并、块边界、门范围、delta顺序、SiTU边界及资源单位。

主要入口要求有限、非空的CPU float64张量。shape错误或非法计数会报错；有明确用途的在线摘要函数由实验内部传入对应形状。此处的容限针对小规模float64算术，不要求低精度、不同核或完整模型也逐位相同。

若输出大小不对，先打印张量轴；若前缀结果不同，先检查mask和当前位置；若深度权重对不上，检查归一化是否误改value、softmax是否放错轴。遇到完整模型训练需求，则要另准备可训练实现、数据、参数组与硬件系统，不能把这个小实验扩名为K3训练器。

## 练习

### 1. 第0头第0位置V为[1.1,0.5]、门logits为[0,0.3]，第一输出坐标是多少？

<details><summary>展开解答</summary>

第0位置因果权重只有自身，聚合值仍为[1.1,0.5]。sigmoid(0)=0.5，所以第一坐标为0.55；第二坐标为$0.5\sigma(0.3)$。无需先猜其他位置分数。

</details>

### 2. 为什么tiny缓存是30对9，而不是把生产模型27GiB按参数量比例缩小？

<details><summary>展开解答</summary>

tiny形状直接给出$3\times2\times(2+1+2)=30$与$3\times(2+1)=9$。缓存由层数、头数、序列、通道和dtype决定，不能只按总参数比例换算。

</details>

### 3. AttnRes来源[2,0]与[20,0]、查询0，为什么输出不是归一化后的向量平均？

<details><summary>展开解答</summary>

归一化只用于key打分，value仍保留原幅度。零查询使权重各0.5，输出[11,0]。把value也归一化会实现另一种方法。

</details>

### 4. 新块开始时，加入一个全零partial会造成什么变化？

<details><summary>展开解答</summary>

它会成为额外softmax来源，分走概率质量。零查询时尤其清楚：原来两来源各0.5，会变成三来源各1/3，输出被无意缩小。应将空partial表示为不存在，而不是一个零向量。

</details>

### 5. 改变最后token后前两个输出不变，能否证明所有增量缓存操作都正确？

<details><summary>展开解答</summary>

这里只检查因果隔离。前缀重算还验证逐位置结果，但没有测试真实缓存分配、复用、逐出、跨组快照或复制。生产缓存需要自己的状态合同与检查。

</details>

### 6. 将上下文从1M翻到2M、batch仍为1，条件MLA和单份KDA状态分别怎样变化？

<details><summary>展开解答</summary>

MLA每token保留历史，展开与压缩两种payload都翻倍；单份固定形状KDA递归矩阵仍为414MiB这一假设值。若同时保存更多前缀快照或增加batch，KDA占用也会增长，不能把“单状态固定”当成整个服务缓存恒定。

</details>

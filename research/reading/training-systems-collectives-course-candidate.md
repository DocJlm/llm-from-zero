---
id: course-distributed-collectives
title: 多个进程怎样交换结果
description: 从四份手定数组看清六种集合通信的结果归属，推导环形通信的字节账，并理解进程组、有效目标分母、变长派发和异步等待的条件。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1209
prerequisites:
  - id: course-training-step-execution
    title: 一次参数更新，程序到底做了什么
    link: /zh-cn/course/12-training-systems/training-step-execution
  - id: course-compute-and-bandwidth
    title: 算得少，为什么不一定更快
    link: /zh-cn/course/12-training-systems/compute-and-bandwidth
  - id: course-training-profiling
    title: 怎样知道时间花在哪里
    link: /zh-cn/course/12-training-systems/training-profiling
related:
  - course-training-memory-lifecycle
  - course-moving-training-to-gpu
goals:
  - 根据输入与接收者区分六种集合通信
  - 分清全局rank、组内rank、本地设备和根的编号
  - 判断求和、按rank平均与按有效目标平均是否对应同一目标
  - 按发送者和接收者核对变长all-to-all的每一条边
  - 推导环形算法的单rank发送量及带宽换算口径
  - 区分调用返回、通信完成和另一条流能够安全使用结果
sources:
  - title: PyTorch distributed communication API
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/distributed_c10d.py
    version: v2.8.0；rank与group映射、六原语、root和splits、new_group的固定选段
  - title: PyTorch distributed synchronization semantics
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/distributed.md#L452
    version: v2.8.0；同步与异步操作说明，结合固定后端实现解释
  - title: PyTorch Gloo implementation
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/ProcessGroupGloo.cpp#L1377
    version: v2.8.0；all-gather形状、SUM reduce-scatter与all-to-all的采用范围
  - title: PyTorch NCCL Work and stream dependencies
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/ProcessGroupNCCL.cpp#L744
    version: v2.8.0；Work等待、当前流依赖、输入输出生存期的固定选段
  - title: NCCL Collective Operations
    url: https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/usage/collectives.html
    version: NCCL 2.27.3档案；五种基本原语正文与图，all-to-all另接P2P组合
  - title: NCCL Point-to-point communication
    url: https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/usage/p2p.html
    version: NCCL 2.27.3；配对send/recv及all-to-all组合
  - title: NCCL ring and tree device implementation
    url: https://github.com/NVIDIA/nccl/blob/72d2432094d6ae36abd6e511c3a16a2d052dbf94/src/device/all_reduce.h#L12
    version: v2.27.3-1；runRing与runTreeUpDown，未把整库调优当作已读
  - title: Massively Scale Your Deep Learning Training with NCCL 2.4
    url: https://developer.nvidia.com/blog/massively-scale-deep-learning-training-nccl-2-4/
    version: Sylvain Jeaugey，2019-02-04；双树工程解释及各图的独立测量条件
  - title: NCCL-tests Performance
    url: https://github.com/NVIDIA/nccl-tests/blob/b4d5beebca8a76cf01335f724d154b9b9d394d96/doc/PERFORMANCE.md
    version: 固定提交b4d5beeb；algbw与busbw定义，未执行工具
---

# 多个进程怎样交换结果

学习助手开始同时读几份材料。一个进程读数学笔记，另一个读语文笔记；它们各有一份模型，各自算出了梯度。

接下来不能只说“把结果同步一下”。我们得先回答：要把谁的数据交给谁？是逐位置相加，还是把原数据排在一起？每个人都需要完整结果，还是各自只需要一段？

这些问题决定了该用哪一种通信。至于它能多快、能不能与反向计算重叠，要在结果和依赖关系清楚以后再谈。

这一章先用手定整数代替真实梯度。全部数字都能在纸上核对；后面的CPU模拟、两进程Gloo和GPU方案均是实验设计，当前没有相应通信实测结果。

## 1. 先认清“谁在和谁说话”

把参与交换的四个进程编号为0、1、2、3。这个编号叫 **rank**。rank描述进程在某个**进程组（process group）**中的位置，不是显卡的定义。

常见训练方式是一进程绑定一张GPU，于是两者经常一起出现。但四个CPU进程也有四个rank；两台机器各两张GPU时，全局编号和本机设备编号更不会处处相同。

| 机器 | 全局rank | 本机local rank | 一种常用的本机设备映射 |
| --- | ---: | ---: | --- |
| A | 0 | 0 | A的cuda:0 |
| A | 1 | 1 | A的cuda:1 |
| B | 2 | 0 | B的cuda:0 |
| B | 3 | 1 | B的cuda:1 |

例如全局rank2在机器B上通常使用本机设备0，不能因为全局编号是2，就直接访问B上的`cuda:2`。这张表是一个映射例子，实际启动程序必须明确建立映射。

默认全体组成的组通常叫 **world**。我们还可以让全局rank1和3组成子组：在这个两人小组中，它们的组内rank分别为0和1。对子组做平均，除数应是2，而不是world的4。

后文用 $P$ 表示**本次操作所属组的成员数**，用 $r$ 表示该组内的rank。除非另有说明，四人例子的组就是world，所以 $P=4$，组内编号与全局编号相同。不能把某一次操作的组大小当成整个训练程序唯一的并行度。

### 根的编号，要看你正在调用哪一层接口

广播和根归约会指定一个**根（root）**：前者由它提供数据，后者把最终结果交给它。根不必是0，也不是某台机器的“主GPU”这一硬件角色。

固定PyTorch2.8接口中，`broadcast(..., src=3, group=subgroup)`的`src`仍是全局rank；`group_src=1`才表示子组内rank1，两种参数只选一种。若子组是全局成员`[1,3]`，这两个写法指向同一个进程。`reduce`的`dst`与`group_dst`也要作同样区分。NCCL原生C接口的root则使用其communicator内部rank，不应把一层接口的编号规则直接搬到另一层。[固定PyTorch原语接口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/distributed_c10d.py#L2785)

另一个容易被忽略的细节是组内顺序：本章采用的2.8 `new_group`路径会排序输入rank列表。把`[1,3]`写成`[3,1]`，不能当作反转收集顺序的方法。程序应查询实际成员和映射。

## 2. 同样四份数组，六种操作会产生什么

假设每个rank手中有四个位置。真实训练里，它们可以对应相同四个参数的梯度；现在只使用下表的整数：

| rank | 输入数组 |
| ---: | --- |
| 0 | [1, 2, 3, 4] |
| 1 | [10, 20, 30, 40] |
| 2 | [-1, -2, -3, -4] |
| 3 | [5, 6, 7, 8] |

把rank $r$ 的输入记为 $x^{(r)}$，其中第 $j$ 个元素是 $x^{(r)}_j$。上标括号标识数据来自谁，下标标识数组里的位置。这些是无单位的手定数，不是秒或字节。

### 2.1 broadcast：每个人得到根的那一份

指定rank2为根，四个rank都得到：

```text
[-1, -2, -3, -4]
```

没有把其他三份相加。若把根记为 $q$，结果就是：

$$
y^{(r)}=x^{(q)},\qquad r=0,\ldots,P-1.
$$

$y^{(r)}$ 是rank $r$ 操作后的结果，所有结果都来自同一个根 $q$。广播可用于让多份模型从同一套初值出发。

**根和其他成员都必须调用这次broadcast。** 这不是“根把值改好，接收方自行发现”；它是一项由整组共同参加的操作。

### 2.2 reduce：一起算，只让根拿最终结果

仍选rank2为根，对每个位置求和：

$$
s_j=\sum_{r=0}^{P-1}x^{(r)}_j.
$$

$s_j$ 表示同一位置的全组和。四个位置分别为：

$$
\begin{aligned}
s_0&=1+10-1+5=15,\\
s_1&=2+20-2+6=26,\\
s_2&=3+30-3+7=37,\\
s_3&=4+40-4+8=48.
\end{aligned}
$$

rank2拿到`[15,26,37,48]`。其余rank也参加，但接口不保证它们的缓冲区包含全组和。因此不要把非根画成“输出0”，也不要依赖它们的输入必然保持原样。程序只在根上解释这个归约结果。

### 2.3 all-reduce：一起算，每个人都拿最终结果

all-reduce也按位置求和，但把相同的和交给每个rank：

$$
y^{(r)}=s,\qquad r=0,\ldots,P-1.
$$

四个人最后各有`[15,26,37,48]`，每份仍长4。默认PyTorch `all_reduce`采用SUM，并原地改写传入张量；它不会因为名字里有“all”，就把长度变成16，也不会自动理解你想按多少token求平均。

如果本次确实要对四份数组作算术平均，显式SUM后再在合适的浮点类型中除以4，得到`[3.75,6.5,9.25,12]`。整数求和缓冲区与浮点平均结果应分开考虑，不能假设整数张量原地除法会按需要保留小数。

### 2.4 all-gather：全部保留，按来源排在一起

对最初四份数组做all-gather，每个人拿到全部原数据：

```text
来源0：[ 1,  2,  3,  4]
来源1：[10, 20, 30, 40]
来源2：[-1, -2, -3, -4]
来源3：[ 5,  6,  7,  8]
```

它们可以表示为四份输出张量，也可以在适用接口中拼成一份16元素数组。关键是来源顺序和所有原值都保留，**没有相加**。

用 $\Vert$ 表示按组内rank顺序拼接：

$$
y^{(r)}=x^{(0)}\Vert x^{(1)}\Vert\cdots\Vert x^{(P-1)}.
$$

本例每人输入4元素，输出16元素。all-reduce与all-gather都让所有人拿到结果，但内容和所需接收空间完全不同。

### 2.5 reduce-scatter：先归约，每个人只拿其中一段

对四份输入按位置求和，再把完整和按rank分成四段：

| rank | 分到的归约结果 |
| ---: | --- |
| 0 | [15] |
| 1 | [26] |
| 2 | [37] |
| 3 | [48] |

每个人输入4元素，输出1元素。对于一般的等分情形，设完整和含 $PL$ 个元素，每rank输出 $L$ 个，则：

$$
y^{(r)}=s[rL:(r+1)L].
$$

$L$ 是元素个数，切片左端包含、右端不包含。若某段参数的状态只由某个rank负责，它可能只需要该段归约梯度；后面的状态分片章节会沿这个接口继续讲，而不是要求所有人长期保存全量梯度。

现在对**这四个归约后的小段**做all-gather，每个人又能得到`[15,26,37,48]`。因此在布局和归约一致时：

$$
\text{all-reduce}
\equiv
\text{reduce-scatter后接all-gather}.
$$

这是数学结果的等价，不是声明库一定分成两个公开调用，也不是保证浮点加法的最低几位处处相同。尤其别把这里的小段与上一小节的四份原数组混淆；后者拼出来是16元素。

### 2.6 all-to-all：每人分别给每个目的地一包

把原数组的第0、1、2、3个元素分别寄给rank0、1、2、3。每个接收者再按发送者编号排列：

| 接收rank | 按来源0、1、2、3排列的结果 |
| ---: | --- |
| 0 | [1, 10, -1, 5] |
| 1 | [2, 20, -2, 6] |
| 2 | [3, 30, -3, 7] |
| 3 | [4, 40, -4, 8] |

这里没有求和。这份四行四列的等长例子看起来像矩阵转置，但all-to-all的定义是按目的地交换包；包可以有不同长度，不能把它限定成方阵转置。

当学习助手使用分散在不同设备上的专家时，token表示可以依照router已选好的目的地派发。通信不会替你选择专家，也不会保存token原位置和合并权重；它只把约定的数据交给约定的接收者。稍后我们会单独检查变长包。

以上输入输出对应[NCCL固定版原语说明](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/usage/collectives.html)与[all-to-all的点对点组合](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/usage/p2p.html)。算法定义相同，不表示所有后端、所有接口都接受同一种张量布局。

## 3. 数组能对上，还要让参与者、顺序和含义对上

假设rank0第一次调用all-reduce，rank1第一次却调用broadcast。两个操作不会因为都属于通信，就自动配成一对。

更隐蔽的情况是：所有人都调用两次all-reduce，形状也完全相同，但有些rank先发参数A的梯度，有些先发参数B。程序可能把不同含义的元素相加。张量长度相同，不能证明它们代表同一组参数。

一次操作需要约定：

- 谁属于这个组，谁参加当前操作；
- 当前是第几次操作、哪一种操作；
- 根、归约方式、dtype和对应缓冲区大小；
- 元素的语义顺序，或每个目的地/来源的切片长度。

这些约定不要求所有CPU在同一个纳秒调用函数，但要求匹配的操作最终能够一起完成。barrier可以协调进度，也不是精确同时起跑的计时器。all-reduce完成则不能被解释成“其他rank的任意CPU代码一定走到了与我相同的一行”。

创建子组也有顺序要求。固定PyTorch2.8默认`new_group`合同要求world中的所有进程进入，包括不属于新组的进程，并按一致顺序创建组。另一种局部同步选项有不同合同，首次使用没有必要在同一份例子里混入它。[固定new_group说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/distributed_c10d.py#L5177)

### 接口文档和后端限制，要一起读

一张简单的采用表，比“任何张量都能通信”更可靠：

| 接口情形 | 本章明确采用的条件 |
| --- | --- |
| SUM all-reduce | 相同参数/元素顺序、匹配shape和dtype；结果原地写回 |
| 原生NCCL all-gather | 每rank相同发送元素数；完整输出按组内rank排列 |
| 等分reduce-scatter | 每rank相同输出元素数；完整输入是该数乘组大小 |
| PyTorch列表all-gather | 高层文档有不等长描述，但不能据此保证每个后端路径均支持；本章真实CPU设计固定等长 |
| PyTorch all-to-all-single | splits按第0维的行数填写，配对双方的每行形状和dtype仍须匹配 |

固定2.8 Gloo源码中已有SUM reduce-scatter路径，但它可以通过全输入all-reduce再取块得到结果。数学上得到分片，不表示底层流量就是后面理想环的reduce-scatter流量。该版本已读选段对非默认op的传递还有静态疑点，所以本章CPU设计只采用SUM，不将未执行的源码疑点写成已经复现的运行故障。[固定Gloo采用范围](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/ProcessGroupGloo.cpp#L1377)

同样，NCCL的group calls是把一批调用组织起来的API，PyTorch的process group是成员集合，两者不是同一个“组”。前者用于组织互相收发或多设备调用，也仍需要正确的通信配对与流依赖。初学时先把这两层职责分开，不急着增加多个并发组。

## 4. 求和成功了，为什么训练目标仍可能算错

回到学习助手。不同材料长度不同，有的进程本轮有两个有效目标，有的一个也没有。各进程应该贡献多少，不能仅由“我们有四个rank”决定。

设rank $r$ 有 $n_r$ 个有效目标，第 $i$ 个目标的损失为 $\ell_{r,i}(\theta)$。所有rank使用同一组参数 $\theta$，mask和计数不依赖参数。若目标是对全部有效token平均：

$$
\begin{aligned}
N&=\sum_{r=0}^{P-1}n_r,\qquad N>0,\\
L(\theta)&=\frac1N\sum_{r=0}^{P-1}
\sum_{i=1}^{n_r}\ell_{r,i}(\theta).
\end{aligned}
$$

$N$ 是整个组的有效目标数，不含PAD位置。$L$ 是每有效目标的平均损失。记本地梯度**总和**为 $G_r=\sum_i\nabla_\theta\ell_{r,i}$，则全局梯度为：

$$
g=\frac{\sum_r G_r}{\sum_r n_r}.
$$

$G_r$ 可以是一整个参数向量；为了手算，只取一个参数的分量。假设四个rank的计数和该分量梯度和分别为：

```text
有效目标数：[1, 2, 0,  1]
梯度总和：  [2, 8, 0, -2]
```

正确结果是：

$$
g=\frac{2+8+0-2}{1+2+0+1}=2.
$$

若先算局部均值，第三个rank的均值根本没有定义。即使擅自把它补成0，再按rank平均，也得到：

$$
\frac{2+4+0-2}{4}=1.
$$

把空rank排除后，剩下三个局部均值的平均是 $4/3$，仍然不是2。原因是两个目标的rank与一个目标的rank被赋予了相同权重。

空rank可以贡献**和的恒等元0**，这不表示它有一个“均值为0的样本”。它也不能因为没有有效目标，就自行退出其他rank正在参加的集合通信。若全组都没有有效目标，分母为0，程序应事先约定共同跳过等行为，不能直接相除。

因此，all-reduce默认SUM、某个训练封装对梯度求平均、语言模型按有效token平均，是三个相互关联但不同的约定。下一章数据并行会把本地loss怎样缩放、怎样累积多个微批推完整；这里只需记住：传输正确不会替你纠正目标权重。

## 5. 变长all-to-all：收包表为什么是发包表的转置

现在让每个rank寄不同长度的包。把行数表记为 $S$，其中 $S_{r,s}$ 表示发送者 $r$ 要交给接收者 $s$ 多少行。固定四rank例子为：

$$
S=
\begin{bmatrix}
1&0&2&0\\
0&1&0&1\\
1&1&0&0\\
0&0&1&0
\end{bmatrix}.
$$

例如第一行`[1,0,2,0]`表示rank0给自己1行、给rank2两行，其余目的地0行。本例每行只有一个整数标识；它表示可追踪的数据行，不是假造的专家输出。

每个发送者先按目的rank从小到大排列输入：

| 发送者 | 按目的地分包后的输入 |
| ---: | --- |
| 0 | [100]，空，[120,121]，空 |
| 1 | 空，[210]，空，[230] |
| 2 | [300]，[310]，空，空 |
| 3 | 空，空，[420]，空 |

接收者也必须知道自己将从每个来源收多少。如果 $R_{s,r}$ 表示接收者 $s$ 期待从发送者 $r$ 收到的行数，配对条件是：

$$
R_{s,r}=S_{r,s},\qquad R=S^{\mathsf T}.
$$

这里转置的是**通信长度表**，不意味着所有负载都能排成方阵。对应接收结果为：

| 接收者 | 按来源0、1、2、3的接收行数 | 按来源顺序得到的数据 |
| ---: | --- | --- |
| 0 | [1,0,1,0] | [100,300] |
| 1 | [0,1,1,0] | [210,310] |
| 2 | [2,0,0,1] | [120,121,420] |
| 3 | [0,1,0,0] | [230] |

rank2必须期望从rank0接收2行。如果它填写1行，即使全组其他计数正确，这条边也不匹配。也不能从split列表中删掉0；删去后，后续位置代表的目的地或来源会错位。

更一般地，每行有 $w$ 个元素，每元素占 $b$ 字节，则边 $r\to s$ 的应用载荷是：

$$
V_{r\to s}=S_{r,s}\,w\,b.
$$

$S_{r,s}$ 的单位是行，$w$ 是元素/行，$b$ 是字节/元素，乘积单位才是字节。PyTorch `all_to_all_single`的split填写的是第0维行数，不能把这个字节数填进去。两边每行的尾部形状与dtype也要相容。[固定split接口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/distributed_c10d.py#L4490)

上表共8行，其中100和210留在各自rank，是本地自包；6行需要交给其他rank。按int64每行8字节计，远程应用载荷为48字节，分在5个非空远程包里。行数、包数、字节数是三种计数，不可互换。

若之后把这些行换成token向量，路由程序仍须保存原token位置、专家选择、可能的重复副本与合并权重。收回来的数据按通信来源排序，不会自动恢复句子顺序。本章的8个标识只解释搬运关系，不证明一个专家模型已经正确训练。

## 6. 环形all-reduce的六轮，怎样变成字节账

六种原语说的是结果，环形算法说的是一种完成结果的路径。先限定一个易于手算的模型：$P$ 个rank排成单个逻辑环，每人持有 $M$ 字节，等分为 $P$ 个片段，每片 $M/P$ 字节；每轮同时向右发送、从左接收。这里的 $M$ 是一个rank的完整输入载荷，不是全组内存。

四rank环为：

```text
0 → 1 → 2 → 3 → 0
```

每轮发送内容都取自**轮开始时**的状态，然后统一接收。如果模拟器按rank顺序一边修改、一边让后面的rank读取刚修改的值，一轮就可能偷偷走过好几条边，不再是这份算法。

### 6.1 前三轮：把每片的贡献加齐

我们采用一套在归约结束后让rank $r$ 持有完整片段 $r$ 的编号方式。令轮号 $j=0,\ldots,P-2$，下式所有片段编号按 $P$ 取模：

$$
\begin{aligned}
\text{rank }r\text{发送片段}&=(r-j-1)\bmod P,\\
\text{rank }r\text{接收片段}&=(r-j-2)\bmod P.
\end{aligned}
$$

发送者把部分和交给右邻居；接收者加入自己保存的同一片段。对于本章每片一个数的输入，只跟踪rank0就能看清三轮：

| 归约轮 | rank0接收的片段 | 从左邻居收到的部分和 | 加自己的对应值后 |
| ---: | ---: | ---: | ---: |
| 1 | 2 | 7 | 7+3=10 |
| 2 | 1 | -2+6=4 | 4+2=6 |
| 3 | 0 | 10-1+5=14 | 14+1=15 |

这些行在跟踪不同片段，不是同一个数连续改三次。最后rank0拥有片段0的完整和15；其他rank按同样规则分别拥有26、37、48。前三轮完成的正是reduce-scatter。

检查中应追踪每片来自哪些rank：接收并合并后，贡献数从2到3再到4，同一来源不能重复。只看数值还不够；本例rank0与rank2的原值正好抵消，遗漏一对贡献可能掩盖错误。

### 6.2 后三轮：完整结果只转发，不再相加

每rank先拥有自己的完整片段，再向右转发。第 $j$ 轮发送片段 $(r-j)\bmod P$，接收片段 $(r-j-1)\bmod P$。rank0依次收到片段3、2、1，即48、37、26；加上原有片段0，完整结果恢复为`[15,26,37,48]`。

这里“加上原有片段”指把片段放回数组位置，不是做数值相加。all-gather阶段只能复制完整和，再归约一次会重复计入贡献。

### 6.3 每个人到底发送多少

前后各 $P-1$ 轮，每轮发送 $M/P$ 字节，所以：

$$
\begin{aligned}
V_{\mathrm{send}}&=2(P-1)\frac{M}{P},\\
V_{\mathrm{recv}}&=V_{\mathrm{send}}.
\end{aligned}
$$

这两个量分别是**一个rank的单向发送量和单向接收量**。如果要算一个rank收发合计，再乘2；若算全组发送总量，则乘 $P$。这两种乘法回答不同问题。

本章 $P=4$，每rank4个int64元素，$M=4\times8=32$ 字节。于是：

$$
\begin{aligned}
V_{\mathrm{send}}&=6\times8=48\ \text{字节/rank},\\
V_{\mathrm{group,send}}&=4\times48=192\ \text{字节}.
\end{aligned}
$$

一个rank接收也为48字节，收发合计96字节。只有前三轮时，reduce-scatter每rank发送24字节。全环六轮各有四条远程消息，共24条，每条8字节。

这些数字只计应用载荷，不含包头、对齐、协议、额外拷贝、物理多跳或重传，也不把Python对象内存当通信字节。固定[NCCL ring源码](https://github.com/NVIDIA/nccl/blob/72d2432094d6ae36abd6e511c3a16a2d052dbf94/src/device/all_reduce.h#L12)还能看到通道划分、分块与归约/转发边界融合；源码primitive调用行数不能直接当作这张纸面图的轮数。

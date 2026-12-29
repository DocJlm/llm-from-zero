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
    title: 一次更新慢在哪里，怎样把时间量清楚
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
    version: v2.27.3-1；runRing与runTreeUpDown的固定实现
  - title: Massively Scale Your Deep Learning Training with NCCL 2.4
    url: https://developer.nvidia.com/blog/massively-scale-deep-learning-training-nccl-2-4/
    version: Sylvain Jeaugey，2019-02-04；双树工程解释及各图的独立测量条件
  - title: NCCL-tests Performance
    url: https://github.com/NVIDIA/nccl-tests/blob/b4d5beebca8a76cf01335f724d154b9b9d394d96/doc/PERFORMANCE.md
    version: 固定提交b4d5beeb；algbw与busbw定义，未执行工具
---

<script setup>
import RingChunk from '../../../.vitepress/theme/components/RingChunk.vue'
</script>

# 多个进程怎样交换结果

学习助手开始同时读几份材料。一个进程读数学笔记，另一个读语文笔记；它们各有一份模型，各自算出了梯度。

接下来不能只说“把结果同步一下”。我们得先回答：要把谁的数据交给谁？是逐位置相加，还是把原数据排在一起？每个人都需要完整结果，还是各自只需要一段？

这些问题决定了该用哪一种通信。至于它能多快、能不能与反向计算重叠，要在结果和依赖关系清楚以后再谈。

这一章先用手定整数代替真实梯度。全部数字都能在纸上核对，也有配套的单进程消息模拟可逐条查看。两进程Gloo与GPU部分另给出复现条件；它们的运行结果不能由模拟代替。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab71 给每条消息保存来源和去向，可以跟着一个分片走完整轮环形归约。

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
\begin{gathered}
\text{all-reduce}\\
\equiv\text{reduce-scatter 后接 all-gather}.
\end{gathered}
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

固定2.8 Gloo源码中已有SUM reduce-scatter路径，但它可以通过全输入all-reduce再取块得到结果。数学上得到分片，不表示底层流量就是后面理想环的reduce-scatter流量。本章CPU设计固定采用SUM；其他归约操作应另核后端与版本，不能从这一条SUM路径推出。[固定Gloo采用范围](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/ProcessGroupGloo.cpp#L1377)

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

#### 跟着同一个片段走，谁的数已经加进去了？ {#follow-chunk}

前面的表固定看 rank 0。现在换个看法，固定看**片段 0**。它对应原数组的第一列，四个初值依次为 $1,10,-1,5$。先猜一猜，哪个 rank 最先拿到完整的 15？

<RingChunk />

依次点“归约 1、2、3”。第一轮，rank 1 发出 10，rank 2 把自己的 $-1$ 加进去，得到 9。第二轮，rank 2 把 9 交给 rank 3，后者再加 5 得到 14。第三轮，rank 0 收下 14，加上自己的 1，第一次出现四个来源齐全的 15。

现在点“转发 1”。rank 1 原来有 10，收到 15 后为什么不写成 25？看来源一栏，15 里已经包含 rank 1 的贡献。继续点到“转发 3”，四处的来源才都齐全。

试试把片段改为 2，再回到“归约 3”。这次最先拿到完整和的是 rank 2。再选一次“转发 1”，看看谁会把自己的旧值换掉。需要和实验文件对照时，在 `messages` 中选 `phase` 为 `ring`、`chunk` 为 2 的六条记录。文件中的 `round` 从 0 数到 5，页面按阶段分别从 1 数到 3。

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

## 7. 字节相同，为什么小消息和大消息表现不同

发一个包通常既有固定开销，也有随数据量增长的搬运时间。为刚才的理想环再加一组假设：每轮固定启动延迟为 $\alpha$ 秒，可持续的单rank单向带宽为 $B$ 字节/秒；各轮等长、收发可以重叠、没有链路争用，先忽略局部相加的计算成本。则：

$$
T_{\mathrm{ring}}
\approx
2(P-1)\alpha+
\frac{2(P-1)M}{PB}.
$$

第一项是轮数乘启动延迟，单位为秒；第二项是单rank发送字节除以每秒字节，同样为秒。这是附带条件的简化时间模型，不是已经测出的时长，也不是对任何真实库都成立的精确公式。

当 $M$ 很小时，即使数据几乎瞬间传完，多轮启动仍要时间。把许多小梯度打成一个较大的包，可能减少启动次数，但也可能等到更晚才凑齐包里的梯度。这正是下一章梯度bucket要处理的取舍。

当 $M$ 较大，传输项可能更重要；但跨节点网卡共享、GPU计算争用、多通道和分块流水都会改变可达到的带宽。不能把设备宣传页上的HBM带宽放进网络通信的 $B$，也不能把PCIe、GPU互连和跨机器网络写成同一层接口。[计算与带宽一章](/zh-cn/course/12-training-systems/compute-and-bandwidth)要求先声明搬运边界，这里仍然适用。

### 树减少依赖层数，不等于所有数据都传得更快

环让数据一步步经过相邻rank。平衡树可以先逐层汇总，再逐层向下广播，依赖深度随 $\log P$ 的量级增长。可是朴素“完整数组上树、再下树”可能让内部节点承担更多流量；减少层数并没有自动保证每个人负载均衡。

NCCL2.4的[官方工程介绍](https://developer.nvidia.com/blog/massively-scale-deep-learning-training-nccl-2-4/)采用互补双树：让一棵树的内部节点尽量在另一棵树中成为叶子，两棵树各处理部分数据，兼顾依赖深度与流量。原文的8字节延迟图、64MB带宽图和ResNet训练吞吐图使用不同负载，不能拼成“树对任何大小都更快”的一句结论；它也说明会在ring带宽更好时选择ring。

因此应先问某个算法为当前消息付出了哪些启动与传输，再看实际后端选择了什么。仅从“all-reduce”这个函数名，看不出本次一定走环、树、多少通道或哪条物理路径。

### algbw和busbw为什么不是同一列

[固定NCCL-tests带宽定义](https://github.com/NVIDIA/nccl-tests/blob/b4d5beebca8a76cf01335f724d154b9b9d394d96/doc/PERFORMANCE.md)给出两个常见报告列。对all-reduce，设每rank完整输入 $M$ 字节，操作耗时 $t$ 秒，则算法带宽为：

$$
B_{\mathrm{alg}}=\frac{M}{t}.
$$

它回答“每秒完成多少完整输入数据的这项操作”。采用该文档的all-reduce校正系数，得到：

$$
B_{\mathrm{bus}}
=\frac{2(P-1)}{P}B_{\mathrm{alg}}.
$$

两者单位都是字节/秒，但分子口径不同。busbw是按collective模型换算的指标，**不是硬件计数器直接量出某根线缆的流量**。比较物理带宽时，还须明确单向/双向、每端口/每设备/整机、同节点/跨节点与实际拓扑。

all-gather和reduce-scatter还容易用错输入尺寸。该定义中，先用下表的完整尺寸计算算法带宽，再乘校正系数：

| 操作 | 用于算法带宽的完整尺寸 | 校正系数 |
| --- | --- | --- |
| all-reduce | 每rank的完整输入字节 | $2(P-1)/P$ |
| all-gather | 每rank小输入字节乘 $P$，即完整输出字节 | $(P-1)/P$ |
| reduce-scatter | 每rank小输出字节乘 $P$，即完整输入字节 | $(P-1)/P$ |

例如对本章四份**原数组**做all-gather，每rank原来32字节，完整输出是128字节；不能拿32字节算完后又照搬“完整尺寸”的系数。对ring中间每人一个8字节分片做all-gather时，完整尺寸才是32字节。两次操作的名称相同，处理的数据不同。

再做一道纯假设：若四rank、每rank32字节的all-reduce用了1微秒，则算法带宽为32 MB/s，校正值为48 MB/s，这里的MB使用十进制 $10^6$ 字节。**1微秒是题设，不是本项目测量。** 极小数组尤其不能用来评估链路能持续达到的吞吐。

## 8. 函数返回以后，张量就能随便改了吗

设CPU进程发起异步all-reduce，拿到一个代表这次工作的`Work`对象。拿到句柄不表示后台已经读完输入、写好输出。合理的先后关系是：

```text
准备输入 → 发起通信并保留Work/张量
              ↓
          做不依赖它的工作
              ↓
         wait完成 → 使用结果或复用缓冲区
```

在CPU异步路径中，应在成功等待完成后读取最终结果或覆写相关缓冲区。等待期间不能修改同一storage的别名。比如`x.detach()`不会复制数据，改它仍可能改到通信正在使用的`x`。这一点与[内存生命周期一章](/zh-cn/course/12-training-systems/training-memory-lifecycle)的共享存储完全相连。

### GPU上的“等”，先要问是哪条流在等

GPU通常把工作排进CUDA流。一条流中的后续计算可以依赖前面的工作；不同流之间需要建立关系。API返回通常不能单独说明GPU工作已经完成。

固定PyTorch2.8 NCCL的普通非blocking等待路径中，`work.wait()`在**调用时的当前CUDA流**上建立对通信完成事件的依赖。之后排在这条流上的算子可以按依赖使用结果；CPU不一定要等GPU全部做完才从`wait()`返回。

如果马上改到另一条流读取结果，要么在那条消费流上建立对应等待，要么明确让它等待已经建立依赖的流。不能只因为程序文本中“前面出现过wait”，就推导任意流都已经准备好。

需要CPU知道结果确实完成，或要测设备工作耗时，则使用相应的设备/流同步或正确CUDA事件协议。[怎样知道时间花在哪里](/zh-cn/course/12-training-systems/training-profiling)讲过的计时边界在这里同样重要：只计CPU发射请求，得到的不是GPU通信执行时长。

这也不能简化成“NCCL wait永远不阻塞CPU”。固定实现中blocking wait、显式超时等待和barrier等有不同路径；应按实际配置解释。[固定WorkNCCL实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/ProcessGroupNCCL.cpp#L744)

### 保持引用，不等于允许原地修改

通信库可以持有输入输出、记录流，让内存分配器不提前回收存储。这保护的是生存期，不是给用户一个“随时改数也没事”的许可。程序若在另一条未建立依赖的路径上覆写相同storage，仍可能改变正在传输的内容。

可以把两种责任分别记住：引用保活防回收，执行依赖保证先后顺序；在数据尚被使用时，二者都不允许任意改写它。也不要只靠轮询`is_completed()`就省略错误处理；固定后端的完成查询可能同时涉及异常状态，不能把返回True当成无错误结果的充分证明。

本章不安排“边传边改试看会不会错”的竞态实验。一次碰巧得到正确值，无法证明这样的程序具有正确的依赖关系。

## 9. 把机制做成实验，要分清三层证据

通信实验可以从很小的固定数据开始，但三种层次回答的问题不同。第一层已有可运行的消息模拟和保存结果；第二、三层给出真实后端的复现设计。前面表中的原语输出也可以直接用纸笔核对。

### 第一层：一个进程里的消息模拟

标准库程序可以把四rank看成四份独立状态，按轮生成消息，再统一交付。每条消息保存发送者、接收者、片段编号、值、贡献来源、元素数和应用载荷字节；每轮使用不可变快照，独立参照则直接按原语定义求结果，不复用ring索引。

固定设计只含本章数据：六种原语、一次ring、`[1,3]`子组和一次变长all-to-all。ring的归约中点供reduce-scatter检查，终点供all-reduce检查，不为两个名字重复执行一整条ring。

| 消息路径 | 设计中的远程消息数 |
| --- | ---: |
| 根向其余成员broadcast | 3 |
| 其余成员向根reduce | 3 |
| ring六轮，兼作reduce-scatter/all-reduce | 24 |
| 原数组直接互发的all-gather | 12 |
| 等长all-to-all，不计本地自包 | 12 |
| 变长all-to-all的非空远程包 | 5 |
| 两成员子组先归约再返回 | 2 |
| 合计 | 61 |

这是选择了具体教学路径后的消息账。真实库可以采用别的算法，不能拿61当某个后端的真实网络包数。

模拟设计保留初始加六轮末尾共7个ring快照，以16项固定检查覆盖输出、贡献来源、组映射、split与字节账。其中四个负例只检查元数据：长度不匹配、操作顺序不同、收发split不匹配、相同shape却贴着不同参数语义标签。最后一种是教学程序主动添加的检查，不能声称底层库天然知道每个数组代表哪个参数。

这一层可以检查布局和逻辑载荷，不能证明真实进程、后台调度、CUDA流或网络性能。它不输出延迟、GB/s或GPU峰值，也不用`sleep`把轮次伪装成通信时长。

### 打开一份消息记录，看数到底从哪里来

仓库的 `labs/71-distributed-collectives` 提供完整代码，只需要Python 3.12标准库。从仓库根目录运行：

```powershell
python labs/71-distributed-collectives/run_lab.py --output labs/71-distributed-collectives/results/my-run
```

输出目录必须是新目录。先读 `config.json` 中的输入，再看 `mechanisms.py` 的 `ring`：每一轮都从同一份旧状态产生四条消息，最后统一更新。`run_lab.py` 按原语定义直接求参照结果，并检查保存的贡献来源；它没有再调用一次ring来给自己出答案。

仓库已保留一份 `results/reference-v1/report.json`。第一次固定运行中，七个算法阶段各完成一次；共记录72条消息，其中61条远程传递、11条本地副本。16项检查均通过。可以按下面几个位置读这份JSON：

| 位置 | 保存结果 | 读它时核对什么 |
| --- | --- | --- |
| `phases.ring.reduce_scatter` | `[15]`、`[26]`、`[37]`、`[48]` | 每人只拿一个完整归约片；每片有四个不同rank的贡献 |
| `phases.ring.all_reduce` | 四人均为`[15,26,37,48]` | 收集阶段复制完整片，没有把和重复加一遍 |
| `ring_snapshots` | 初态加六轮末态，共7份 | 第三轮后片段归谁，第六轮后怎样拼齐 |
| `messages`中ring消息 | 24条；每人发送48字节，全组发送192字节 | 只算选定的int64应用载荷，不当成网络抓包 |
| `phases.variable_all_to_all.outputs` | `[100,300]`、`[210,310]`、`[120,121,420]`、`[230]` | 输出按来源排列，零split保留配对位置 |
| `checks`中的两个均值检查 | world除4，子组除2；按有效目标平均为2，错误rank平均为1 | 相同SUM不证明组或分母正确 |

每个输出元素同时有 `value` 和 `origins`。例如和15的来源应是`(0,0)、(1,0)、(2,0)、(3,0)`；子组也得到15，却只有`(1,0)、(3,0)`。先看来源，再看数值，就能发现仅比较答案会漏掉的错误。

只想核对这份保存包时，运行：

```powershell
python labs/71-distributed-collectives/run_lab.py --verify labs/71-distributed-collectives/results/reference-v1
```

这个入口只读文件身份和已存的整数关系，不重新产生消息。shape、顺序、split、语义标签四个错误例也只在元数据层拒绝，没有让真实进程故意挂起。由此能确认的是这份教学路径的结果与记录；带宽、进程故障和GPU流依赖，要留给对应后端的实验回答。

### 第二层：两个真实CPU进程

实际CPU方案固定PyTorch2.8.0 CPU构建和Gloo，先确认平台与后端可用，再从可导入脚本启动两个worker。只使用原表的rank0、1两行，每项操作都重新准备原输入，防止前一次原地写回污染下一次。

| 顺序 | 操作 | 纸面应得到的结果 |
| ---: | --- | --- |
| 1 | broadcast，根为全局1 | 两rank均为[10,20,30,40] |
| 2 | reduce SUM，根为全局1 | 只在rank1查[11,22,33,44] |
| 3 | all-reduce SUM，async后wait | 两rank均为[11,22,33,44] |
| 4 | 等长列表all-gather | 每rank按来源收到两份原数组 |
| 5 | reduce-scatter-tensor SUM | rank0为[11,22]，rank1为[33,44] |
| 6 | 等分all-to-all-single，每包2元素；两侧显式传`[2,2]` splits | rank0为[1,2,10,20]；rank1为[3,4,30,40] |

每rank发起6个应用层collective，共12个发起调用。底层可能把一个接口拆成更多动作，所以12仍不是网络包数。无需为了汇总日志再增加object collective：每个worker写自己的结果，由父进程收集。

工作进程采用明确超时，父进程设置总等待上限，只清理自己创建的进程。输出目录拒绝覆盖，已完成阶段及时保存；某个调用失败时保留已完成操作与实际失败位置，不把缺失结果写0，也不静默换成单进程模拟后继续标“真实通信成功”。这些是未来实现必须落实的合同，不表示已经经过故障测试。

这份方案不加入真实子组、零长度包或故意错配通信；前面模拟的零包逻辑不能替代后端对具体布局的实际验证。Windows在固定版本文档中的分布式支持也有prototype边界，导入成功不意味着所有后端功能可用。第一次真实复现优先核这六个固定操作，不把小数组正确性实验变成带宽测试。

### 第三层：GPU正确性与性能再分开

GPU正确性方案可以沿用两rank、六操作和同一输入，要求两张可通信CUDA设备、一进程明确绑定一张卡、NCCL后端及匹配的软件环境。记录实际Torch、CUDA、NCCL、驱动、设备与拓扑；本章选定的NCCL文档版本不自动等于将来某个Torch安装包捆绑的版本。

第三项异步操作要按第8节在消费流上建立依赖；若把结果复制到CPU检查，记录这个等待范围。正确性层不增加warmup、随机压力扫描或吞吐结论。

若另做性能研究，还须单独固定消息尺寸、算法/协议配置、warmup与重复次数、同步和计时边界、每rank原始时长及慢rank口径。单rank不发生跨rank传输，两次极小消息也不能说明集群扩展性。只有这些条件和真实测量一起提供，才有意义讨论带宽或与计算重叠的收益。

学到这里，再看后续并行方式会更具体：数据并行要合并不同材料的梯度；状态分片要让各rank及时拿到所需参数、留下负责的梯度段；专家并行要派发和收回token。通信原语提供数据交换，目标权重、状态生命周期和token映射仍由训练程序负责。

## 10. 六道题，把输出、权重和通信账分开

### 1. 根拿到和，是否表示每个人都拿到和

使用第2节四份输入，根为rank2。分别写出broadcast、reduce、all-reduce后rank0与rank2可依赖的结果。然后说明：对原数组all-gather，以及对reduce-scatter输出再all-gather，每rank分别得到多少个元素？能否只有非根调用broadcast？

<details>
<summary>展开详解</summary>

broadcast后，rank0和rank2都得到根原来的`[-1,-2,-3,-4]`。没有求和。

reduce SUM后，rank2得到`[15,26,37,48]`。rank0参加了操作，但不能依赖自己的缓冲区包含全组和，也不能预设它必为0或保持原样。all-reduce SUM后，两者以及另外两个rank都得到这份和。

对原数组all-gather，每rank收到四份各4元素的原数组，共16元素。reduce-scatter则先得到四个一元素分片：`[15]`、`[26]`、`[37]`、`[48]`；收集它们只得到4元素的完整和。两次all-gather的输入不是同一批数据。

根也必须参加broadcast。所有成员调用匹配的操作，根提供发送内容；只让接收方调用不满足协议，不能据此推断“它们迟早会拿到根的变量”。

</details>

### 2. 子组算出了相同的和，组是不是就一定选对了

两台机器的rank/device映射采用第1节表。创建由全局rank1和3组成的子组，并以全局rank3为广播根。它在子组和本机的编号各是多少？PyTorch2.8的`src`与`group_src`分别应填什么？

再用第2节数组算子组SUM及平均，比较world的SUM及平均。为什么只比SUM数值不足以证明参与者正确？默认创建子组时，非成员是否可以完全不进入`new_group`？

<details>
<summary>展开详解</summary>

全局rank3在子组`[1,3]`中的组内rank是1；在机器B上的local rank也是1，本例映射到B的cuda:1。两个“1”恰好相同，但来自不同的编号关系。

指定全局根时填`src=3`；指定组内根时填`group_src=1`，不要同时填两种来源。直接把`src`填1会选中另一个全局进程。

子组只有rank1和3，它们相加为：

$$
\begin{gathered}
[10,20,30,40]+[5,6,7,8]\\
=[15,26,37,48].
\end{gathered}
$$

恰好与world的和相同，因为world另外两份互为相反数。不过子组平均应除2，得到`[7.5,13,18.5,24]`；world平均除4，得到`[3.75,6.5,9.25,12]`。

这个巧合说明，应同时核成员、贡献来源与除数，不能凭一组SUM输出相同就说组一定正确。默认`new_group`要求world进程按一致顺序进入创建调用，包括非成员；成为成员后是否参加该组数据操作，是另一层问题。

</details>

### 3. 空rank补个0，为什么还不能平均局部均值

四rank有效目标数为`[1,2,0,1]`，某个参数的局部梯度总和为`[2,8,0,-2]`。求全局有效目标平均梯度。再分别计算“空rank局部均值补0后平均所有rank”与“只平均非空rank”的结果，解释差别。空rank能否自行跳过本次all-reduce？

<details>
<summary>展开详解</summary>

全局梯度总和为8，有效目标数为4，所以结果是 $8/4=2$。

非空rank局部均值分别为2、4、−2。空rank的均值没有定义。补0后平均四rank得：

$$
\frac{2+4+0-2}{4}=1.
$$

仅平均三个非空rank得：

$$
\frac{2+4-2}{3}=\frac43.
$$

按有效目标计权，三个局部均值的权重应分别是 $1/4,2/4,1/4$：

$$
\frac14\times2+\frac24\times4
+\frac14\times(-2)=2.
$$

第二个rank有两个有效目标，应占双倍权重。空rank可以为求和提供0，并参加匹配的通信；不能自行缺席。这里的0是空集合求和的恒等元，不是一个额外的有效目标。若所有rank都为空，先共同处理零分母，不能继续套上述平均。

</details>

### 4. 行数、包数、字节数，哪一个填进split

使用第5节变长发送表。rank2的接收split和输出标识分别是什么？如果它声称只从rank0接收1行，会违反哪条等式？

现在把每个标识代表的数据行改成3个FP32元素，每元素4字节，路由关系不变。求远程行数、非空远程包数、远程应用载荷字节，以及本地自包字节。能否把字节数直接填进`all_to_all_single`的split？

<details>
<summary>展开详解</summary>

rank2按来源0、1、2、3的接收split为`[2,0,0,1]`，得到`[120,121,420]`。rank0声明向2发送2行，所以必须有 $R_{2,0}=S_{0,2}=2$；改成1就破坏了这条边的收发配对。

全表8行中，100和210对应两条本地自包，余下6行远程传输。非空远程边为0→2、1→3、2→0、2→1、3→2，共5包；0→2一个包里有2行。

每行字节数为 $3\times4=12$，所以远程载荷是 $6\times12=72$ 字节，本地自包是 $2\times12=24$ 字节。合计96字节的数据布局中，不能把本地24字节也计作远程发送。

split仍填行数，比如rank0向rank2是2，不是24。通信双方每行的形状及dtype还必须匹配。零split保留它所对应的rank位置；有零包不允许整个进程跳过集合通信。

</details>

### 5. 一份“64MiB用了4ms”的报告，该怎样算带宽

纯假设：8个rank执行理想等分单环all-reduce，每rank完整输入64MiB，操作时长假定为4ms。求每rank发送量、接收量、全组发送量；再按本章NCCL-tests口径求algbw和busbw，单位都换成GiB/s。

这能否证明某根物理链路达到了该busbw？如果报告把单rank收发合计放进分子，会发生什么变化？

<details>
<summary>展开详解</summary>

这里 $P=8$，两阶段合计14轮，每轮传 $64/8=8$ MiB，所以每rank单向发送：

$$
V_{\mathrm{send}}
=\frac{2\times7}{8}\times64
=112\ \mathrm{MiB}.
$$

接收也为112MiB，全组发送 $8\times112=896$ MiB。单rank收发合计则为224MiB，它是另一种口径。

因 $1\ \mathrm{GiB}=1024\ \mathrm{MiB}$、4ms=0.004s，算法带宽为：

$$
B_{\mathrm{alg}}
=\frac{64/1024}{0.004}
=15.625\ \mathrm{GiB/s}.
$$

all-reduce的校正系数为 $14/8=1.75$，因此：

$$
\begin{aligned}
B_{\mathrm{bus}}&=1.75\times15.625\\
&=27.34375\ \mathrm{GiB/s}.
\end{aligned}
$$

若用单rank收发合计224MiB除时长，会得到54.6875GiB/s，是上述单向载荷换算的两倍。它不能继续使用相同标签、拿去和单向物理链路指标直接比较。

题设4ms是假定值，不是实测。即使以后真的量到4ms，busbw仍是按collective模型换算的指标；协议、拓扑、多跳、网络内操作及计时范围都影响它与物理链路计数的关系。只凭这几个数不能证明某根线缆的实际流量。

</details>

### 6. wait写在前面，为什么另一条流仍可能读早了

两段程序的想法如下，都不实际运行：

```text
CPU：发起异步all-reduce(x)
     经x.detach()得到别名，把别名清零
     wait，再查看x

GPU：在流s0调用Work.wait()
     转到另一条流s1，立即使用结果
     用通信调用返回前后的CPU时间算GB/s
```

各自缺了什么条件？保留了`x`与Work引用，是否足以修好？GPU上的wait是否一定阻塞CPU直到设备完成？

<details>
<summary>展开详解</summary>

CPU段在通信完成前修改了输入storage。`detach()`切断自动求导关系，不复制数据；对别名清零仍然改到x。应成功等待通信完成，再读取最终结果或复用这份存储。保留引用只防止对象/存储过早失去生存期，不能阻止程序主动改值。

GPU段没有交代s1与通信结果之间的依赖。固定NCCL普通非blocking路径的wait是在调用时当前流s0上建立等待；可以在实际消费流s1上建立对应等待，或让s1明确等待已经建立依赖的s0，然后再排入消费算子。不能把不同流在Python文本中出现的顺序当作设备依赖。

CPU调用返回前后的时间可能只覆盖提交/入队，不能直接当GPU通信执行时长。要么定义包含设备完成的端到端边界，要么用合适的CUDA事件和流依赖测约定区间，再结合消息规模与重复条件解释带宽。

普通NCCL非blocking路径的wait不一定阻塞CPU直到完成，但blocking wait、超时和barrier等路径可以不同。因此“它总会阻塞”与“它绝不会阻塞”都过于绝对。正确做法是同时明确后端、配置、消费流与错误处理，而不是靠一次碰巧正确的输出证明程序安全。

</details>

---
id: course-expert-parallel-training
title: 专家分开存，token 怎样送去又收回
description: 从四个token的八条派工记录讲清专家归属、两层重排、all-to-all、门权与反向SUM，再核容量、空专家、通信载荷和EP折叠的版本条件。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1214
prerequisites:
  - id: course-mixture-of-experts
    title: 一个 token 找几位专家：MoE 的路由、容量与参数账
    link: /zh-cn/course/09-modern-architectures/mixture-of-experts
  - id: course-sharded-training-state
    title: 把训练状态分开存，怎样完成同一次更新
    link: /zh-cn/course/12-training-systems/sharded-training-state
  - id: course-tensor-sequence-context-parallel
    title: 一层太宽，怎样拆开算同一个结果
    link: /zh-cn/course/12-training-systems/tensor-sequence-context-parallel
related:
  - course-pipeline-parallel-training
  - course-distributed-collectives
  - course-data-parallel-training
  - course-training-profiling
goals:
  - 保留token、expert、owner、route_id与缓冲位置之间的对应
  - 根据固定路由写出发送split、接收split、两层排列及返回顺序
  - 区分普通逆置换与重复token的SUM回填，说明门权为什么不能再乘一次
  - 按W[out,in]推导固定路由线性专家的输入与参数梯度
  - 分清空专家、空owner、容量丢弃与两类padding
  - 在固定版本组表中区分EP和expert-DP，核对一个有界实验的资源与证据范围
sources:
  - title: Megatron Core MoE
    url: https://docs.nvidia.com/megatron-core/developer-guide/0.15.0/api-guide/moe.html
    version: 0.15.0页面的2026-09-21研究快照；页面后续字段与固定源码分开核对
  - title: Megatron Core token dispatcher
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/token_dispatcher.py
    version: core_v0.15.0固定提交；AlltoAll派发、split、两层重排与combine采用范围
  - title: Megatron Core MoE utilities
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/moe_utils.py
    version: 固定提交；permute/unpermute、capacity与drop/pad采用范围
  - title: Megatron Core expert and MLP implementation
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/experts.py
    version: 固定提交；SequentialMLP、GroupedMLP空输入分支及关联MLP.forward采用范围
  - title: Megatron Core parallel state
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py
    version: 固定提交；dense/expert双generator与专家组采用范围，不代表所有版本组网
  - title: Megatron Core all-to-all autograd mapping
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/mappings.py
    version: 固定提交；_AllToAll反向交换split的实现
---

<script setup>
import ExpertRoute from '../../../.vitepress/theme/components/ExpertRoute.vue'
</script>

# 专家分开存，token 怎样送去又收回

学习助手处理到一个 token，路由器决定让专家 0 和专家 2 各算一次。专家 0 的参数在当前位置，专家 2 却在另一处。

把这个 token 的向量送过去，还只是第一步。等两份输出回来，要知道它们属于哪一个原 token、各占多大权重；反向时，两条路径又都对同一个输入产生梯度。

如果只记“缓冲区第 3 行”，一经排序，这个名字就不可靠了。形状仍然可能对，计算也能完成，结果却回到了别人的位置。

[MoE 一章](/zh-cn/course/09-modern-architectures/mixture-of-experts)已经解释为什么选择少量专家。这里从选择完成之后开始，追踪数据怎样去、怎样回。专家分散到不同位置的安排叫**专家并行**，Expert Parallelism，简称 EP。本章先把位置称作 owner，表示谁负责这些参数和数据；实验里的 owner 是逻辑分区，不是已经启动的进程。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab76 保存了 token 派出、专家计算和返回合并时的行号，可以逐项对照输入梯度。

## 1. 四个 token，八张派工单

先固定一个很小的分工：

| owner | 原先持有的 token | 负责的专家 |
| --- | --- | --- |
| 0 | token 0、1 | expert 0、1 |
| 1 | token 2、3 | expert 2、3 |

owner 同时负责相应专家的参数保存和计算。跨 owner 的路由会把输入送到负责这些权重的位置。

每个 token 选择两位不同专家，也就是 top-2。选择结果和门权已经给好：

| token | 第一条路径 | 第二条路径 |
| ---: | --- | --- |
| 0 | expert 0，权重 1/4 | expert 2，权重 3/4 |
| 1 | expert 1，权重 1/2 | expert 2，权重 1/2 |
| 2 | expert 0，权重 3/4 | expert 1，权重 1/4 |
| 3 | expert 0，权重 1/2 | expert 2，权重 1/2 |

这张表已经能回答“去哪里”：token 0 的一条路径留在 owner 0，另一条发往 owner 1；token 2 的两条路径都去 owner 0，但分别交给两个专家。

四个原 token 产生八条路径，原序列没有因此变成八个 token，损失目标也没有翻倍。将每条路径想成一张派工单比较合适：同一个输入可以有两张单，但每张单都要写清原位置与接收者。这个说法只帮助记身份，不暗示专家真的拥有某个固定专业能力。

### 给每条路径一个不会随排序改变的名字

原 token 记为 $t$，它选中的两个位置记为 slot 0、1。定义：

$$
\operatorname{route\_id}=2t+\operatorname{slot}.
$$

于是得到以下静态记录：

| route_id | token | expert | source owner | destination owner | 权重 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 0 | 1/4 |
| 1 | 0 | 2 | 0 | 1 | 3/4 |
| 2 | 1 | 1 | 0 | 0 | 1/2 |
| 3 | 1 | 2 | 0 | 1 | 1/2 |
| 4 | 2 | 0 | 1 | 0 | 3/4 |
| 5 | 2 | 1 | 1 | 0 | 1/4 |
| 6 | 3 | 0 | 1 | 0 | 1/2 |
| 7 | 3 | 2 | 1 | 1 | 1/2 |

八个 `(token,expert)` 都不同。同一 token 出现两次是设计要求；同一条 `(token,expert)` 意外出现两次，则会重复贡献。route_id 记录的是路径身份，缓冲区位置只是它此刻暂放在哪里。

## 2. 专家究竟算什么，门权放在哪里

一般地，专家 $e$ 是一个带参数的函数 $E_e$，token $t$ 的输入为 $x_t$，选中的专家集合为 $R_t$。本层 routed-expert 输出为：

$$
y_t=\sum_{e\in R_t}w_{te}E_e(x_t).
$$

$w_{te}$ 是这条路径的固定门权，$y_t$ 与 $x_t$ 是向量。公式说明先获得各位专家的输出，再按相应权重相加。

本例每个 token 的两权重和为 1，这是特意写下的条件，并非所有 MoE 的通用规则。保留原概率、只对选中项重新归一化、再乘缩放系数，会定义不同函数；不要在派发程序里顺手把别的模型门权改成和为 1。路由器的选择与训练仍见前面的 MoE 课程，这里不重新做 softmax 或 TopK。

### 为了只看派发，先用单层线性专家

本章实验的每位专家只有一个无 bias 矩阵：

$$
z_{te}=W_e x_t.
$$

数学里采用列向量。$x_t$ 有两个输入坐标，$z_{te}$ 有两个输出坐标，$W_e$ 的形状是 `[out,in]=[2,2]`。四份矩阵在代码中按 `W[expert][out][in]` 保存。

输入文件将多个 token 写成一行一个的列表，只是保存方式。若把它们叠成行批 $X$，同一运算应写成：

$$
Z_e=XW_e^T.
$$

不要因为两个维度碰巧都等于 2，就把 $W_e$ 与 $W_e^T$ 混用；shape 能对上不代表计算相同。

四个专家共 $4\times2\times2=16$ 个独立参数。一个 token 只选其中两个专家，不表示另外两份权重可以永久删掉。这个 batch 里 expert 3 没有任务，它的参数仍属于模型。总参数、每条路径的计算、整批触及的专家，以及设备上的保存量，是不同的账。

### 为什么不能把输入先乘门权

对本例无 bias 线性函数，有 $W(wx)=w(Wx)$。但不能据此教成一般规律：

$$
E(wx)\ne wE(x)\quad\text{一般成立}.
$$

例如只从符号看 $E(x)=x^2$，左边是 $w^2x^2$，右边是 $wx^2$。带 bias 的仿射函数也会让 bias 的缩放不同。因此本例明确采用“专家输出后乘一次”的规则，便于与一般非线性专家衔接，不利用线性可交换性偷换位置。

固定 Megatron MLP 在非线性之后、第二线性层之前使用 `per_token_scale`，并给第二层 bias 配上相应门权。其 alltoall 返回路径已拿到带权结果，最终 `unpermute` 没有再传 probs。通用工具支持乘 probs，不表示每个调用点都应再乘一遍。[MLP.forward](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/mlp.py#L140-L234)、[combine_postprocess](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/token_dispatcher.py#L775-L811)

## 3. 第一次排列：把发往同一处的行放在一起

source owner 0 最初持有 token 0、1，对应 route_id `[0,1,2,3]`。若照这个次序发送，目的 owner 是 0、1、0、1，交错在一起。

先按 `(destination,expert,token,slot)` 排好，owner 0 的发送顺序变为：

```text
发给 owner 0: [0, 2]
发给 owner 1: [1, 3]
连续发送缓冲: [0, 2, 1, 3]
```

owner 1 同样把自己的 `[4,5,6,7]` 整理为：

```text
发给 owner 0: [4, 6, 5]
发给 owner 1: [7]
连续发送缓冲: [4, 6, 5, 7]
```

这里移动的是整条记录对应的向量与门权，不能只排序 token 向量，却把权重留在旧位置。真实实现可能用索引张量而非一组 Python 记录，但身份关系必须一致。

### split 是“每份有多长”，不是新的 token 数

按 source 为行、destination 为列，路径数表为：

| source \ destination | owner 0 | owner 1 |
| --- | ---: | ---: |
| owner 0 | 2 | 2 |
| owner 1 | 3 | 1 |

owner 0 的 `input_splits` 是 `[2,2]`，owner 1 是 `[3,1]`：分别告诉发送端，连续缓冲的每个目的分块有多少行。

接收端的视角要按列看：owner 0 从 source 0/1 收到 `[2,3]` 行，owner 1 收到 `[2,1]` 行。这是 `output_splits` 的含义。发送行与接收行不是同一个数组，简单复制会把边界放错。

这种每个成员向每个成员发送相应分块、各接收不同来源分块的通信，称为 **all-to-all**。这里允许各分块行数不同。自发自收的本地块也占逻辑布局中的位置，但核远端网络发送时不把它算进去。[通信原语](/zh-cn/course/12-training-systems/distributed-collectives)解释过它和 all-reduce 的不同；本次派发不需要把不同专家的输入值求和。

固定 dispatcher 明确区分 input/output splits，分别为 hidden 和 probs 调用 EP all-to-all。它还要取得长度 metadata、安排设备到主机拷贝与同步。纸面知道长度，不表示真实 GPU 查询这些长度没有代价。[preprocess 与 dispatch](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/token_dispatcher.py#L429-L633)

## 4. 第二次排列：到达同一个 owner，不等于已经按专家排好

约定目的端依 source 0、source 1 顺序拼接收到的分块。owner 0 收到：

```text
来自 source 0: [0, 2]
来自 source 1: [4, 6, 5]
拼接后:        [0, 2, 4, 6, 5]
对应 expert:   [0, 1, 0, 0, 1]
```

expert 0 的三条任务仍然不连续。为了按专家计算，再按 `(expert,source,token,slot)` 整理：

```text
expert 0: [0, 4, 6]
expert 1: [2, 5]
专家计算缓冲: [0, 4, 6, 2, 5]
```

owner 1 收到 `[1,3,7]`，都属于 expert 2，顺序无需改变；expert 3 留一个长度为 0 的分组。

因此两次排列解决两个不同问题：第一次让发往同一目的地的行连续；第二次让目的地内同一个专家的行连续。只保存第一次排列，再假定专家计算完可以直接原样发回，会把 owner 0 的返回行弄错。[dispatch_postprocess](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/token_dispatcher.py#L635-L706)

### 用明确的定义保存逆映射

假设用数组 $p$ 表示 `new[i] = old[p[i]]`。owner 0 第二次排列取的是旧位置：

```text
p       = [0, 2, 3, 1, 4]
inverse = [0, 3, 1, 2, 4]
```

因为 `inverse[p[i]] = i`，恢复时有 `old[j] = new[inverse[j]]`。p 的第三项是3，不能因为某个简单例子交换两行恰好自逆，就一直用 p 代替 inverse。

返回时先逆转这次专家排列，恢复 `[0,2,4,6,5]` 的来源分块；再按相反方向送回原 owner。源端由 route_id 找到原 token 和这条路径的身份，最后才能归并。

## 5. 八行回来以后，怎样变回四行

专家 owner 已为每条路由得到带权输出：

$$
\widetilde z_{te}=w_{te}z_{te}.
$$

它们回到 source 后，同一 token 的两条贡献应当相加。例如 token 0 的结果由 route 0 与 route 1 共同贡献。不是取最后到达的一行，也不是简单按到达顺序拼接成两个新 token。

可以把最后一步的结构写成下面这样。它只展示回填含义，不是完整派发实现：

```python
def combine_weighted_routes(returned_rows, num_tokens, hidden_out):
    output = [[0.0] * hidden_out for _ in range(num_tokens)]
    for row in returned_rows:
        token = row["token"]
        for j in range(hidden_out):
            output[token][j] += row["weighted_output"][j]
    return output
```

使用前必须已经核对每条 route 恰好回来一次、身份和 shape 正确。这个片段没有再乘门权，因为输入已经是 `weighted_output`。若在这里又乘一次，原来的 $w$ 就变成 $w^2$，计算的函数随之改变。

固定非融合 `unpermute` 先建立原 shape 的零输出，再使用 `index_add` 或 `scatter_add`，正是为了保留重复 token 的多个贡献。它在有 probs 时还支持带权，但本章所选 alltoall 路径已经完成带权，所以不再次传入。[permute/unpermute](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/moe_utils.py#L219-L393)

<details>
<summary>深入：为什么“恢复原顺序”有时用逆排列，有时必须用加法</summary>

先只看每个向量的一列。普通排列用一个方阵 $Q$ 表示，不丢行、不复制行：

$$
v=Qu,\qquad u=Q^Tv.
$$

这种排列有 $Q^{-1}=Q^T$。两层缓冲重排都属于这类操作，因为它们只在八条唯一 route 之间换位置。

但从四个 token 展开成八条路径，用的是一个八行四列的选择矩阵 $R$：每行只选择一个原 token，同一原 token 可以被两行选中。写成：

$$
u=Rx.
$$

它是复制，不是四行之间的普通排列。返回贡献 $v$ 沿原位置累加，对应：

$$
y=R^Tv.
$$

同一原 token 的各条 route 都在 $R^T$ 对应位置贡献一次加法。若 v 只是直接复制出去的原数值，$R^TRx$ 在本例会得到两份相加，而不会自动等于 x；所以 $R^T$ 不是复制操作的普通逆函数。

反向也有同样关系：对复制 $u=Rx$，输入梯度是 $R^T$ 乘路由行的上游梯度，即将重复输入收到的贡献相加。对前向回填 $y=R^Tv$，反向则把同一 token 的梯度分给相应路径。

真实向量只是每个 hidden 坐标都遵守这一关系。这里没有创建或执行这些矩阵；这个写法用来说明为什么普通 inverse 不能替代最后的 SUM，也解释了后面 dX 的归并。

</details>

## 6. 反向沿同一张派工单回来

前向相同，还不足以说明训练相同。top-2 让同一输入走两条路径；两条路径都要对这个输入贡献梯度。

把损失对 token 输出的上游梯度记为：

$$
g_t=\frac{\partial L}{\partial y_t}.
$$

由于 $y_t$ 是各条带权输出之和，每条路径都收到对应的 $g_t$。若门权固定，带权节点对专家原输出的梯度是：

$$
\frac{\partial L}{\partial z_{te}}=w_{te}g_t.
$$

### 输入梯度在原 token 处合并

对列向量线性专家 $z_{te}=W_ex_t$，这一条路径给输入的贡献为：

$$
\Delta x_{te}=w_{te}W_e^Tg_t.
$$

$W_e^T$ 把输出维的梯度变回输入维。两位专家对应不同计算路径，按链式法则相加：

$$
\frac{\partial L}{\partial x_t}
=\sum_{e\in R_t}\Delta x_{te}.
$$

这里没有除以 top-k。取平均会把原函数的梯度减少一半；是否有损失均值分母，应由原目标定义，而不是由派了几张单决定。

### 专家参数梯度在专家 owner 处累积

一条路径的矩阵梯度是：

$$
\Delta W_{te}=w_{te}g_tx_t^T.
$$

$g_t$ 的轴是 out，$x_t$ 的轴是 in，所以外积正好形成 `[out,in]`。同一专家可以收到来自不同 token、不同 source owner 的路径，它的总梯度是：

$$
\frac{\partial L}{\partial W_e}
=\sum_{t:e\in R_t}\Delta W_{te}.
$$

这仍是求和，不是按专家本次任务数平均。专家负载三条、两条、三条、零条，不能因此给四个专家使用不同的隐式 loss 分母。

### 本例的反向通信约定

source 将未乘门权的 $g_t$ 按同一 route_id 发给专家 owner；后者使用前向已收到并保留的门权，计算 dW 的路径贡献与 $\Delta x_{te}$，再将输入贡献返回 source。

“前向乘门权，反向也出现门权”是正确的链式法则。错误是前向已带权结果又被乘一次，或反向已经带权的上游又被无意乘一次。必须说明传的是原 $g_t$ 还是已缩放的梯度。

固定 `_AllToAll.backward` 对调发送/接收 split，说明反向也要对应地搬运数据。它不是凭空免费返回梯度，更不负责替原 token 做最后的多路径 SUM。[固定 _AllToAll](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/mappings.py#L420-L461)

本章门权不求导，不训练 router；上式不声称验证了离散选择、门权学习、负载辅助损失或共享专家分支。

## 7. 一位专家没事做，另一个 owner 可能仍很忙

从路由表直接数，本例各专家的任务量为 `[3,2,3,0]`。owner 0 负责前两位，共5条；owner 1 负责后两位，共3条。

这能说明任务分布，却不能直接写成 owner 0 一定比 owner 1 慢 5/3 倍。不同 GEMM 大小的利用率、打包与返回、消息启动、内存访问和重叠都会影响时间。和[流水线的不均衡](/zh-cn/course/12-training-systems/pipeline-parallel-training)类似，别处忙着不保证本地可以继续：依赖仍可能等最晚返回的贡献。

### 空专家不等于空 owner

expert 3 没收到任务，但 owner 1 的 expert 2 有三条。因此本例只包含**空专家**，没有测试整个 owner 没有 token 的情况。两个 owner 之间的四个逻辑 source→destination 分块也都非零，不能据此声称已经验证零长度通信 split。

空专家仍有参数。对本次没有经过它的固定目标，参数梯度是空和，应保留正确的 `[2,2]` 形状。零梯度、缺失梯度 `None`、参数不在模型里，是三种不同状态。未来若真的进行优化，历史动量和权重衰减还会影响“零梯度是否意味着参数不动”，不能一概跳过。

固定 `SequentialMLP` 按各专家长度分块，包含长度为零的块；`GroupedMLP` 还专门处理整个 owner 没有 token 的分支，让专家参数保持在计算图里。这是实现意图的证据，不是本章已经在所有后端验证空输入。[SequentialMLP](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/experts.py#L1014-L1125)、[GroupedMLP.forward](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/experts.py#L247-L306)

整个 owner 为空时，也不能随意不参加其他成员已经约定好的集合操作。实际后端需要支持匹配的零长度分块或相应处理方式；本次唯一实验没有为此另造输入。

## 8. 超过容量时，丢掉的是哪条路径

有些训练方法限制每个专家接收的任务数，避免热门专家积压过多。先分清三件事：

- **自然为空：** 路由没有选中这位专家。
- **容量丢弃：** 路由选中了，但超出规则允许的容量，某条贡献被取消。
- **补齐槽位：** 为固定布局或内核对齐补一些位置，它们不一定代表真实任务。

固定 Core 的相关 helper 使用容量形式：

$$
C=\left\lceil\frac{n_{\mathrm{local}}k}{E}c\right\rceil.
$$

$n_{\mathrm{local}}$ 是这次本地 routing map 的 token 行数，$k$ 是每 token 选中的专家数，$E$ 是 routed 专家总数，$c$ 是容量因子，向上取整得到整数槽数。

关键是 **local 的范围**。所选函数在源侧按专家列限制路由，再进入跨 EP 交换；不能把它描述成所有来源先汇总，再从全局专家负载统一保留 C 条。[get_capacity](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/moe_utils.py#L147-L163)、[apply_router_token_dropping](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/moe_utils.py#L656-L712)

在各来源容量相同、采用该 padding 分支和对应 expert-TP/EP 布局时，每个本地专家最后计划接收的槽数还会包含来源份数：

$$
C\times\text{expert-TP}\times\text{EP}.
$$

所以本地的 C 不等于目的设备上全部专家的最终总容量。[dispatcher 容量分支](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/token_dispatcher.py#L445-L471)

丢掉一条专家路径，通常改变该 token 的 MoE 分支结果；不表示从语言模型序列中删除这个 token，也不自动删除它的损失目标。剩余门权要不要重新归一化属于模型定义。所选 helper 在此处用 mask 保留/遮掉 probs，没有替你做一次新的归一化。

### 名称叫 position，也不等于稳定保留最前面

所选源码的 `drop_policy="position"` 对 0/1 routing map 使用 `topk(..., sorted=False)`，没有显式给出按原 token 次序稳定保留的保证。因此教材不能仅凭名称写成“严格保留最前 C 个 token”。如果任务真的依赖某个顺序，应核所用版本和函数，而非用猜测补上保证。

### 有些 padding 行不是零向量

容量 padding 可以保留固定槽，再搬入某条原 token 的内容，以零门权使它在结果中不贡献。输入内容本身未必为零。

另一处 `SequentialMLP._pad_tensor_for_fp8` 为对齐实际追加零 hidden 行和零 probs。这与容量丢弃、容量补齐是不同操作，不能把它们都解释成同一种“补零”。[固定 FP8 对齐 helper](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/experts.py#L1050-L1067)

零权重也不是非有限值清洗器：若专家输出已经出现 NaN，乘零不能保证得到合法的零。本章固定实验的输入与所有保存结果都要求有限，而且采用 dropless、无 padding；容量只在这里解释，不增加第二条丢弃或补齐实验。

## 9. EP 与 expert-DP 为什么可能不是同一组

[状态分片](/zh-cn/course/12-training-systems/sharded-training-state)讨论谁存状态，[TP/SP/CP](/zh-cn/course/12-training-systems/tensor-sequence-context-parallel)讨论怎样拆层内张量和上下文。加入专家以后，还要分清：

- **EP 组：** 不同成员负责不同专家，交换派工与返回结果。
- **expert-DP 组：** 不同成员持有同一专家参数的副本，需要合并其不同数据贡献。

不能在 EP 组里把不同专家的参数梯度直接相加，好像它们是同一个模型参数。也不能照搬 dense 部分的 DP 名单而不看 expert 的布局。

### 同一批八个 rank，可以有两套坐标

固定 Core 版本分别建立 dense 与 expert 两个 rank generator。dense 使用 TP、CP、DP、PP，EP 固定为1；expert 使用 expert-TP、EP、expert-DP、PP，CP 固定为1。它们描述同一批 rank，不是各自额外要一批设备。[两个 generator](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L732-L784)

取 world size 为8、PP=1，按该版本默认 order。dense 侧设置 TP=2、CP=2，于是 DP=2；expert 侧设置 expert-TP=1、EP=2，于是 expert-DP=4。

两个坐标式是：

$$
\begin{aligned}
r&=t+2c+4d,\\
r&=e+2d_e.
\end{aligned}
$$

$r$ 是同一个全局 rank。第一式中 $t,c,d$ 各取0或1；第二式中 $e$ 为0或1，$d_e$ 为0、1、2、3。前者解释 dense 布局，后者解释专家布局。

| 组 | 成员 |
| --- | --- |
| dense TP | `[0,1]`、`[2,3]`、`[4,5]`、`[6,7]` |
| dense CP | `[0,2]`、`[1,3]`、`[4,6]`、`[5,7]` |
| dense DP | `[0,4]`、`[1,5]`、`[2,6]`、`[3,7]` |
| dense DP+CP | `[0,2,4,6]`、`[1,3,5,7]` |
| EP | `[0,1]`、`[2,3]`、`[4,5]`、`[6,7]` |
| expert-TP | 每个 rank 自己构成一组 |
| expert-DP | `[0,2,4,6]`、`[1,3,5,7]` |

例如 rank 0/1 在 dense 侧持有不同 TP 参数片，在 expert 侧却负责不同专家；rank 0/2 在 dense 侧处理不同 CP 位置，在 expert 侧是相同专家 owner 位置的副本。

这张表直接反驳了“把 dense TP×CP×DP 再乘 EP，就应有16张卡”的算法。两个坐标式都使用8个 rank。这里的 EP 组也不是 dense DP 组的子集。[RankGenerator](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L413-L488)、[默认 rank 顺序](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L514-L533)、[expert 组建立](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L1119-L1212)

这叫 EP folding 时，应把所选版本的两套布局说清楚。shared expert 通常走 dense 侧布局，不该直接塞进本章 routed-expert owner 表；实际 SUM/AVG 和 loss 分母仍取决于完整训练路径，可接[全局目标归一化](/zh-cn/course/12-training-systems/data-parallel-training)。组名不会替你决定除以几。

本表只是纸面坐标，没有启动八个进程。本章唯一实验的两个 owner 只代表一个 EP 组的两个位置，不模拟其他 expert-DP 副本或 attention TP/CP 到专家布局的实际转换。

## 10. 为什么只算前向“送去、送回”会漏账

现在沿本章固定设计核远端发送。八条路径中，本地有 route 0、2、7，远端有1、3、4、5、6，共五条。

每条向量宽2，float64 每元素8 B，因此一个向量方向的远端发送载荷是：

$$
5\times2\times8=80\ \text{B}.
$$

为了和前后向对应，完整列出四个向量方向：

| 方向 | 本例的远端发送 |
| --- | ---: |
| 前向 X 送到专家 owner | 80 B |
| 前向带权专家输出返回 source | 80 B |
| 反向未带权 G 送到专家 owner | 80 B |
| 反向输入贡献 dx_route 返回 source | 80 B |

向量共320 B。约定门权随 X 第一次发送，每条远端路径一个 float64，增加 $5\times8=40$ B，并保留到反向，不再次发送。总计：

$$
320+40=360\ \text{B}.
$$

这是**全体 owner 的远端发送载荷**。接收端又读到同一份数据，不再把接收量加一遍；本地路径也不计入这个网络口径。

360 B 没有包括 route_id、索引、split 长度交换、协议报头、buffer复制、路由器梯度或 expert-DP 同步，不能叫完整训练通信量。它还假设每条路由分别发送向量；真实系统若合并重复 token 的传输，账目可能改变。

同样，80 B 和320 B没有测出多少微秒。专家计算块大小、排序、消息启动、链路共享和重叠都可能改变时间。CPU 列表模拟可以说明身份与函数关系，不能拿其耗时预测 NCCL、DeepEP 或 GPU 吞吐。[性能分析一章](/zh-cn/course/12-training-systems/training-profiling)

## 11. 实验 76：只用一份输入，把前后向都对上

实验76用下面这一份固定输入对照完整参照与专家派发，两条路径的实际结果在第11.5节。它没有为了展示空owner、容量或真实后端另外增加输入；未覆盖的条件仍需分开。

### 11.1 全部输入

```python
expert_input = {
    "X": [[1, 2], [-1, 3], [2, -2], [3, 1]],
    "W": [
        [[1, 2], [-1, 1]],
        [[2, -1], [1, 3]],
        [[-2, 1], [2, 1]],
        [[3, 2], [1, -2]],
    ],
    "upstream_G": [[1, -1], [2, 1], [-1, 2], [1, 3]],
    "token_owner": [0, 0, 1, 1],
    "expert_owner": [0, 0, 1, 1],
    "expert_ids": [[0, 2], [1, 2], [0, 1], [0, 2]],
    "route_weights": [[0.25, 0.75], [0.5, 0.5], [0.75, 0.25], [0.5, 0.5]],
    "independent_reference_P": [
        [0.25, 0, 0.75, 0],
        [0, 0.5, 0.5, 0],
        [0.75, 0.25, 0, 0],
        [0.5, 0, 0.5, 0],
    ],
}
```

W 的四个2×2矩阵按 expert/out/in 保存。所有输入有限，以 float64 做对照。没有 bias、激活函数、残差、shared expert、容量丢弃、padding 或 router logits。

设 Y 为最后回到原 token 顺序的输出，定义一个固定的上游探针：

$$
L=\sum_{t=0}^{3}\sum_{j=0}^{1}G_{tj}Y_{tj}.
$$

G 是输入中已给的上游梯度，L 没有 mean 分母，也不用于评价学习能力。求导对象只有 X 和四份 W，不求门权梯度，不更新参数。

### 11.2 完整参照与派发候选

**完整参照**用 PyTorch float64，在完整 X 和四份 W 上计算所有16个 token-expert 行输出，保存 `[token,expert,out]`。随后只依独立字面 P 带权归并，形成 Y/L，做一次 autograd 得到 dX/dW。

P 不是从候选派发表生成，而是上面单独给出的4×4矩阵。静态配置检查核它和固定 routes 对应，但参照不借候选的 owner 排序、寻址、专家计算或反向 helper。

P 中对应 expert 3 的那一列全为零，专家自己的 W3 并不为零。参照仍让它的完整输出出现在图中，再乘零门权。这样 dW3 应是形状正确的零 tensor，而不是一个根本没有连到目标的未使用叶子。要求有限值，不能靠零门权掩盖非有限计算。

**派发候选**只用标准库和固定 routes，按前面的八条派工单、两层排列、专家计算、带权返回、token SUM 完成一次前向。再按第6节解析式完成一次反向。每条 route 的输入、原输出、带权贡献与梯度贡献都保存，dW 在专家 owner 累积，dX 在原 token owner 累积。

空 expert 3 保留空任务列表与完整零梯度 accumulator，不为了它虚构一次空矩阵调用。参照16行、候选8行是不同工作量；它们用于正确性比较，不做吞吐排行。

### 11.3 不只看 loss 接近

比较对象完整列为：

| 对象 | 标量对数 | 能发现的一类问题 |
| --- | ---: | --- |
| Y | 8 | 返回位置、门权、漏加或覆盖 |
| L | 1 | 上游探针和目标定义 |
| dX | 8 | 重复输入的梯度未 SUM、方向错误 |
| dW | 16 | out/in 轴、来源累积、空专家表示 |
| 合计 | 33 | 当前固定函数前后向的逐坐标对照 |

先检查全部有限，再使用：

$$
|a-b|\le10^{-12}+10^{-12}|b|.
$$

a 是候选，b 是参照。shape、route_id、token/expert/owner、split、顺逆映射与计数则要求精确对应。一个较小的最大误差不能替代这些结构检查，33对也不证明任意shape、任意输入或整个框架都正确。

纸面可提前确定的 metadata 是负载 `[3,2,3,0]`、owner `[5,3]`、两种 split、已有排列、本地3/远端5和通信口径。这些不是运行日志。不得用它们代替候选实际形成的记录，也不预填 Y、L 或导数数值。

### 11.4 运行、失败与只读检查的边界

实现只有两条完整路径各一次 F/B，总计 **2F+2B、一次 autograd、一次解析反向、0 optimizer update**。不做随机数、router/TopK 求值、有限差分、特殊函数、真实通信或 benchmark。前向标签按完整路径计，并不把参照的16行工作和候选8行隐藏起来。

运行前拒绝覆盖已有结果目录，保存输入原字节、源码/设计身份和版本。两条路径分别记录 forward/backward 的 attempted 与 completed，阶段完成后及时保留中间数组。若后续失败，写出最后阶段与已有结果，不能把未执行内容填零，也不自动重跑。

实现应在可运行入口最前检查所需运行模式，再导入 Torch或创建结果；根路径由脚本位置确定，不依赖启动目录。说明文件中的结果文字可随后更新，不能把 README 当作必须永远等于旧报告的生成源码。

报告保留完整输入、P/routes、两层顺逆映射、split、工作量、两条结果、33对比较和实际计数。只读 verify 仅用标准库核保存包的来源、身份、shape、ID、计数和已有比较关系；不导入 Torch、不重新派发、不重做矩阵或反向。它说明保存记录是否自洽，不能替代独立参照。

实际多进程/GPU 验证需要另固定后端、版本、设备、零长度 split 能力、超时与清理。不能把含 CUDA stream 的 Megatron dispatcher 直接当作本章 CPU 逻辑模拟，也不能从这份设计自动追加真实通信实验。

### 11.5 完整输出与梯度怎样查看

先准备Python与PyTorch 2.8.0，参照显式使用CPU float64；候选用标准库。完整输入与步骤见[实验76](https://github.com/DocJlm/llm-from-zero/tree/main/labs/76-expert-dispatch)。在仓库根目录用一个新结果目录执行：

```powershell
python -B labs/76-expert-dispatch/run_lab.py run --output labs/76-expert-dispatch/results/my-first-run
python -B labs/76-expert-dispatch/run_lab.py verify --result labs/76-expert-dispatch/results/my-first-run
```

保存的参考包中，两条路径得到相同的Y和dX：

| 原token | Y的两个坐标 | dX的两个坐标 |
|---|---|---|
| 0 | [1.25, 3.25] | [-2.5, 0.25] |
| 1 | [0, 4.5] | [1.5, 2] |
| 2 | [0, -4] | [-2.25, 1.75] |
| 3 | [0, 2.5] | [1, 4.5] |

L=2。Y、L、dX和全部四个专家dW的33对标量都通过既定容差，本次保存的最大绝对差为0。expert3的dW是完整2×2零梯度；owner1仍有expert2的任务。四个方向各8条逻辑消息中，每向有5条远端路径，记录加总得到第10节的320+40 B。真实网络调用为0。

这些结果支持当前固定函数的前后向与身份关系。它们不证明router训练、空owner、任意非线性专家或GPU后端正确，也不说明33对完全相等时所有输入都不会有浮点误差。

打开[原始报告](https://github.com/DocJlm/llm-from-zero/blob/main/labs/76-expert-dispatch/results/reference-v1/report.json)，先找`candidate.forward.destination_received`和`expert_ordered`。owner0从 `[0,2,4,6,5]` 变为 `[0,4,6,2,5]`，再由`destination_restored`恢复来源分块。沿同一route_id查看weighted_z与返回行，就能检查门权和原token有没有跟丢。

然后看`backward.expert_outputs`里的dW_contribution与dx_route，以及`backward.combine_contributions`。前者属于专家参数，后者最终回到原token；不要把两种“累加到哪里”混成一步。报告保留每条路径，便于逐项追踪，无需为了看中间值再训练一次模型。

### 11.6 同一个编号，为什么先在第 1 行，又到了第 3 行？ {#route-journey}

选路径 2。沿用从零开始的行号，owner 0 收到它时，它在第 1 行。按专家重排后，第 1 行换成了路径 4。原来的路径 2 到了第 3 行。

<ExpertRoute />

路径 2 把 token 1 交给 expert 1，得到 $[-5,8]$。门权是 $1/2$，送回 $[-2.5,4]$。再选路径 3，这一条把同一个 token 交给了另一端的 expert 2，带回 $[2.5,0.5]$。第一项正好抵消，合并后的输出是 $[0,4.5]$。如果只看这一个零，就看不到前面的两次计算。

现在选路径 4 和 5。两张单都从 owner 1 送到 owner 0，但它们的专家和门权不同。核对最后两行，两次选中看到的合并结果应该一样，因为两条路径最后都归到 token 2。

## 12. 排错时，保留身份比盯住 shape 更有用

| 现象 | 优先核对 | 原因 |
| --- | --- | --- |
| 结果 shape 正确但值不对 | W[out,in] 与行批转置 | 方阵把方向错误藏住了 |
| 一条路径正常，合并后偏小 | 门权是否在返回时又乘一次 | 同一方向可能出现平方权重 |
| 某个 token 只剩一位专家贡献 | 回填是否用了覆盖赋值 | 重复 token 需要 SUM |
| 只有 owner 0 输出错位 | 第二层专家排列有没有逆转 | 多本地专家的接收顺序与计算顺序不同 |
| 接收行数或返回分块不对 | input_splits 与 output_splits | 源行与目的列不能直接照抄 |
| Y 接近，dX 却不同 | 两条输入梯度是否都归回原 token | 前向正确不保证反向归并完整 |
| dW 差一个固定倍数 | 门权和额外 mean | 负载数、top-k和owner数不自动定义损失分母 |
| 空专家梯度缺失 | 空 accumulator、参照图连接与参数身份 | 零梯度不等于 None 或无此参数 |
| 切 EP 后副本渐渐不同 | expert-DP 组与同步对象 | 不同专家组不能替代同一专家的副本组 |
| CPU 搬运很快就被说成GPU更快 | 工作量、链路、内核与计时范围 | 布局演示没有真实后端性能证据 |

## 13. 练习

### 练习 1：两根轴都长2，为什么仍要写转置

W 保存为 `[out,in]`，四条输入 X 按行组成 `[4,2]`。完整参照该写 `X @ W` 还是 `X @ W.T`？单条路径的参数梯度为什么是 $g x^T$ 而不是 $x g^T$？四个专家共有多少独立参数，求 dX 后这个参数数会不会增加？

<details>
<summary>展开详解</summary>

列向量定义是 $z=Wx$。转成一行一个输入后，应使用 `X @ W.T`，得到一行一个输出。两个维度恰好相等只是让错误表达也能通过 shape 检查。

W 的第一个轴表示输出坐标，所以其梯度第一个轴来自上游 g；第二个轴表示输入坐标，所以来自 x。外积 $g x^T$ 保持 out/in 顺序，$x g^T$ 则交换了轴。实际路径还应乘对应的固定门权。

四个2×2矩阵共16个独立参数。dX 的8个坐标是输入导数，计算它们不增加模型参数。门权在本实验固定，也不计入可训练参数。

</details>

### 练习 2：owner 0 的五行，怎样排又怎样还原

owner 0 收到 `[0,2,4,6,5]`，专家计算要求 `[0,4,6,2,5]`。按 `new[i]=old[p[i]]` 写 p 和 inverse。返回时为什么不能直接把计算顺序的前两行发给 source 0？

<details>
<summary>展开详解</summary>

依次找新列表元素在旧列表的位置，得到 `p=[0,2,3,1,4]`。对应 `inverse=[0,3,1,2,4]`，满足 `inverse[p[i]]=i`。

计算顺序的前两条是 route 0、4，其中 route 4 来自 source 1。直接按前两行切包，会把它发到 source 0，并漏掉该返回的 route 2。

应先用 inverse 恢复 `[0,2,4,6,5]`，再按 `[2,3]` 的原来源块返回：source 0 得 `[0,2]`，source 1 得 `[4,6,5]`。到源端后，还要根据 route 的原 token 做 SUM。普通逆置换只恢复派工行，最后8条路径变4个 token 是另一步归并。

</details>

### 练习 3：门权什么时候出现两次才算错

专家 owner 已返回 $wE(x)$，source 又乘 w，会得到什么？为什么一般不能用 $E(wx)$ 替代？反向里 dW 与 dx_route 都使用 w，是否也算重复加权？

<details>
<summary>展开详解</summary>

source 再乘一次得到 $w^2E(x)$，已经改变前向函数。回填只应加收到的带权结果。

对 $E(x)=x^2$，$E(wx)=w^2x^2$，而 $wE(x)=wx^2$；这是符号反例，不是执行另一份专家 fixture。即使 E 是带 bias 的仿射函数，两边 bias 的缩放也不同。本例无 bias 线性专家的可交换性不能推广。

反向中出现 w 是乘法节点的导数：若发来的是未缩放 g，则专家输出的梯度是 wg，进而分别产生带 w 的 dW 和 dx_route。它们是两个不同求导对象，不是把同一条梯度又多乘了一次。实现要明确通信中传的是 g 还是 wg，避免在同一条反向路径重复缩放。

</details>

### 练习 4：一条原 token 的两份梯度应该留在哪

token 2 从 owner 1 发给 owner 0 的 expert 0 和1。两位专家给出不同的输入梯度贡献后，应该分别保留为两个新 token，还是合成 token 2 的一个 dX？各专家的 dW 又该去哪里？expert 3 没任务，能否据此说 owner 1 没有计算或通信？

<details>
<summary>展开详解</summary>

两份输入梯度都对应同一个 x2，应返回原 source owner 1，按 token 2 求和，形成一个输入梯度向量。它们来自两条不同函数路径，不能取平均，也不能扩成两个新的序列位置。

expert 0/1 的参数梯度在 owner 0 各自累积；它们属于不同参数，不能混在一起。若将来还有相同专家副本，再通过其 expert-DP 组处理副本间贡献，而不是在 EP 组把不同专家相加。

expert 3 为空，但 owner 1 还负责 expert 2 的三条任务，同时持有原 token 2、3 的输入与回填职责。因此本例不含空 owner，不能作为整个 rank 无 token 或零通信 split 已验证的证据。

</details>

### 练习 5：320、360、720，哪一个符合本章口径

五条远端路径，每条 hidden 宽2、float64，固定门权随前向 X 发送并保留到反向。为什么只写320 B会漏一项，写720 B又改变了口径？如果以后增加 expert-DP 梯度同步，能否仍说360 B就是全部训练通信量？

<details>
<summary>展开详解</summary>

每个向量方向的远端发送为 $5\times2\times8=80$ B。前向送入/返回、反向送入/返回共四个方向，得到320 B。

门权还有五个 float64，第一次随 X 发送，共40 B，因此本章指定载荷为360 B。已经在专家 owner 保留门权，反向不再加一次发送。

720 B把相同传输在发送与接收两端又各算了一次，不符合本章“全体owner远端发送总量”的口径；本地三条路径也不计入。

360 B还没有索引、split metadata、协议、buffer复制、router梯度或expert-DP同步。增加后者必须另列正确对象和载荷，不能继续称360 B为完整训练通信量。以上是输入条件的纸面账，没有得出实际网络时间。

</details>

### 练习 6：rank 2 的 dense DP 与 expert-DP 为什么不同

使用本章 world=8 的两套坐标，找出 rank 2 的 dense TP、CP、DP、EP 和 expert-DP 组。为什么不能把 TP=2、CP=2、dense DP=2 再乘 EP=2，得到16个rank？哪些结论仍不能由这张表推出？

<details>
<summary>展开详解</summary>

在 dense 坐标中，rank 2 是 $(t,c,d)=(0,1,0)$。因此 dense TP 为 `[2,3]`，CP 为 `[0,2]`，DP 为 `[2,6]`。

在 expert 坐标中，它是 $(e,d_e)=(0,1)$。EP 为 `[2,3]`，expert-DP 为 `[0,2,4,6]`。EP 中是不同专家 owner，expert-DP 中才是相同专家 owner 位置的副本。

两套 generator 共用8个rank，expert侧把expert-TP设为1、CP固定为1、expert-DP改为4；不是在dense的三个轴之外又添一根完全独立EP轴，所以不能直接乘成16。

这张表只说明固定版本、默认order和给定大小的成员关系。它没有证明真实布局转换、通信后端、梯度SUM/AVG、loss分母或优化器实现已经正确，更没有测吞吐。唯一实验也只包含一个EP组的两个逻辑owner，没有把整张八rank表当第二个fixture运行。

</details>

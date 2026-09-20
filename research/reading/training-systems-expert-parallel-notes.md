# 1214：同一个 token 发给两个专家，结果怎样回到原位

采用 Megatron Core `core_v0.15.0` 对应固定提交 `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`。本文件是中文研究笔记，不是完成的课程；原论文阅读继承、源码实际范围及未覆盖项在 reading，字节身份在 sources。当前没有实验结果。

## 1. 先分清一条 token 和它的两张派工单

一段中文里某个位置已有向量 x。router 已决定让专家 0 和专家 2 各处理它一次，同时给出两条路径的权重。系统接下来的问题是把 x 送到两个专家所在位置，再把两份回答合在原 token 的位置。不会因为派发两次就把语言模型序列长度或损失目标数翻倍。

至少需要区分原 token ID、原 owner、选中专家 ID、专家 owner、此条路由权重、派发缓冲中的位置、回填位置。只保存“缓冲里第 5 行”，离开当前排列就失去语义。top-k 产生的是不同 `(token, expert)` 路径；同一 token 多次出现是正常复制，同一 `(token, expert)` 被意外重发则是错误。

采用列向量表达一般专家 E_e、给定路由集合 R_t 和固定门权 w_te：

\[
y_t=\sum_{e\in R_t}w_{te}E_e(x_t).
\]

这里 t 是原 token，e 是专家；x_t 与 y_t 是 hidden 向量，w 是标量。此式不规定权重必须和为 1，更不规定所有框架都把 softmax 放在 top-k 之前。Switch 的 top-1 保留原概率；已读 DeepSeek V3 推理代码还乘 route_scale。新手例子可以约定权重和为 1，但必须说这是本例合同。

## 2. 把 all-to-all 前后两次重排拆开

固定 [MoEAlltoAllTokenDispatcher](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/token_dispatcher.py#L333) 的主线：

1. 源 owner 按专家/目的 owner 收集派工单。`permute` 把 `[token, expert]` 布尔图转为 expert-major 原 token 索引；`index_select` 可以重复取同一原行。
2. `input_splits` 告诉每个源要给每个目的地多少行，`output_splits` 是当前目的从每个源收到多少行。hidden 和门权各有一次 EP all-to-all；这些 metadata 不是 loss。
3. 到达后数据可能仍按来源分块，故多本地专家时还要按专家整理。expert-TP >1 时还会有 AG，不能把整条路径缩成一次裸 all-to-all。
4. 专家完成计算后，逆转本地专家排序；expert-TP >1 时还有 RS；反向 split 的 EP all-to-all 送回源 owner。
5. `unpermute` 创建原 shape 的零结果，再 `index_add`/`scatter_add`。重复 token 的多行必须**相加**，不能最后一行覆盖前一行。

这些是布局与算法关系，不是对 NCCL/后端时序的测量。metadata 可能来自 GPU，源码另安排 DtoH 和 event 同步；逻辑上“我知道长度”不意味着设备端长度查询没有代价。

## 3. 权重只能按合同乘一次

[moe_utils.py 522–620](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/moe/moe_utils.py#L522) 的非融合路径区分：pre-softmax 时对全部专家算 softmax 后选中；默认另一分支先选 logits，再在选中的 k 项上 softmax。sigmoid 分支加 bias 的分数只用于选专家，再取原始分数；k>1 时归一化，再按配置 scaling_factor 缩放。fixture 不复制这些选路机制，只采用已经给好的权重。

固定 alltoall 路径把 probs 送入专家，最后 `combine_postprocess` 调 `unpermute` **没有传 probs**。原因不是忘乘权重：[MLP.forward 140–234](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/mlp.py#L140) 在非线性之后、第二线性层之前缩放中间值；有 fc2 bias 时也带权加入。不能看到独立 `unpermute(probs=...)` 工具支持乘权，就在已带权专家输出上再乘一次。

对一般非线性专家，`w E(x)` 不等于 `E(w x)`。实现另有仅 topk=1 可选的 `moe_apply_probs_on_input`，本例不采用。我们的单层无 bias 线性专家虽然能把权重移进矩阵乘法，仍固定“专家输出后乘一次”的合同，避免把特殊可交换性误教成一般规律。

## 4. 空专家、丢弃和补齐是三件事

某专家得到零条派工单，不代表参数不存在。一个 owner 上可能有空专家、另一个专家有工作；也可能这个 owner 的所有专家全空，但这个 rank 自己的 token 已发到别处。它仍有既定通信和后续同步义务，不能因为本地负载为零就任意跳过大家共同参与的集合操作。

`SequentialMLP.forward` 按 tokens_per_expert 分割并依次调用本地专家，包含零长度块。另读到 `GroupedMLP.forward` 288–304 专设整个 owner 没有 token 的支路，仍把专家参数纳入空 tensor 计算图以保留梯度。这证明代码有意处理这一情形；本轮没有验证各 backend 的空输入实现，也不把“零数值梯度”与优化器可以完全省略该参数混同。

容量约束则主动改变哪些路径被计算。源码 `get_capacity` 用

\[
C=\left\lceil\frac{n_{\mathrm{local}}k}{E}\,c\right\rceil.
\]

n_local 是这次本地 routing_map 的原 token 行数，k 是选路数，E 是全部 routed 专家数，c 是容量因子。固定 `apply_router_token_dropping` 在源侧按列限制，再进入跨 EP 交换；不是在全局汇总后按所有 rank 的总负载统一挑 C 条。padding 分支中，每个本地专家最终计划接收 `C × expert-TP × EP` 行（相应假设与实现分支下）。不能把本地 C 直接说成整张设备最终总容量。

`pad_to_capacity=False` 将容量掩码与真实 routing_map 相交；`True` 保留容量槽，未路由的槽门权为零。`permute` 可以拿原 token 行填这些槽，输入内容未必是零；零门权令有限专家输出不贡献结果。不要把它与 `SequentialMLP._pad_tensor_for_fp8` 真正追加零行的做法混为一谈；FP8 对齐 padding 又与容量丢弃不同。`0 × NaN` 也不会自动消去非有限值。

继承的容量图给出 3/6/5/2 → 3/4/4/2 → 4/4/4/4，分别说明负载、丢弃、空槽。图是概念示意，不能从柱高推断真实 GPU 时间。我们的唯一 fixture 采用 dropless/no padding；容量只讲来源合同，不加第二套 drop/pad 数值路径。

## 5. EP 与 DP 不是永远独立相乘的五根轴

固定 [parallel_state.py 732–774](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L732) 创建两个 generator：dense 用 TP、CP、DP、PP 且 EP=1；expert 用 expert-TP、EP、expert-DP、PP 且 CP=1。专家参数的副本组是 expt_dp；跨专家派工组是 ep。它们的职责不同。

下面是**纸面组映射，不是启动 8 进程或另一个计算 fixture**。world=8、PP=1、默认 order；dense TP=2、CP=2，于是 dense DP=2；expert-TP=1、EP=2，于是 expert-DP=4。

| 对象 | rank 关系/成员 |
| --- | --- |
| dense 坐标 | r=t+2c+4d，t/c/d 都取 0 或 1 |
| dense TP | [0,1]、[2,3]、[4,5]、[6,7] |
| dense CP | [0,2]、[1,3]、[4,6]、[5,7] |
| dense DP | [0,4]、[1,5]、[2,6]、[3,7] |
| dense DP+CP | [0,2,4,6]、[1,3,5,7] |
| expert 坐标 | r=e+2d_e，e∈{0,1}，d_e∈{0,1,2,3} |
| EP | [0,1]、[2,3]、[4,5]、[6,7] |
| expert-TP | 8 个单成员组 |
| expert-DP | [0,2,4,6]、[1,3,5,7] |

在该映射中 rank0/rank1 的 dense 权重是 TP 不同片，expert 权重却是不同专家；rank0/rank2 是 dense CP 不同上下文，但持有同一专家 owner 位置的专家副本。专家副本梯度不能跨 EP 把不同专家权重加在一起。实际 loss 分母、SUM/AVG 和 optimizer 缩放仍须看完整训练路径，本轮不凭 group 名称推定。

可见 EP 组不必是此配置 dense DP 的子集；也不能算 2×2×2×2 得到 16 卡。两个 generator 描述同一批 8 rank，不是额外申请一批设备。MoE 文档的“各 worker 不同数据”在折叠进 TP/CP 后要说清哪些 token 片，而不能一概叫独立样本。shared expert 使用 dense 侧布局，不并入这张 routed-expert owner 表。

## 6. 为什么本例值得保留一次反向

固定路由、列向量线性专家 `E_e(x)=W_e x`，设上游梯度 g_t=∂L/∂y_t，则

\[
\frac{\partial L}{\partial x_t}
=\sum_{e\in R_t}w_{te}W_e^{\mathsf T}g_t,
\qquad
\frac{\partial L}{\partial W_e}
=\sum_{t:e\in R_t}w_{te}g_tx_t^{\mathsf T}.
\]

第一式检验同一 token 的多个专家梯度送回并相加；第二式检验专家在自己的归属处累积所有来源 token。空专家对应空和，得到形状正确的全零参数梯度。给定门权不求导；不声称已验证 top-k 的离散选择、router loss、shared expert 或真实分布式 reducer。

固定 `_AllToAll.backward` 会交换 split 参数返回输入梯度，因此一次完整派发的反向有相应反向搬运；只数前向“发去、送回”不足以计算训练通信账。候选计划标准库解析梯度，全量参照可以用一次 Torch float64/autograd，保持算法独立；当前两者都未执行。

## 7. 负载数和字节数能解释什么

四个专家里有三个处理了 token，不等于四个 owner 都均衡。记录每专家有效派工数、每 owner 合计、源→目的 count 表以及 local/remote 分开。重复 token 分别送往两个远端专家，激活 payload 可能按两条路径计；真实系统还可能合并传输/重用数据，必须指明采用哪一种逻辑事件模型。

通信字节需要元素数、dtype 字节、方向和统计对象。只算 hidden 向量不等于连同门权、索引、length metadata、协议、临时 buffer 的总传输；SUM 所有 rank 的发送量也不等于再加接收量后的同一个口径。负载最多的 owner 往往限制阶段进度，但字节不是时间：消息启动、链路共享、局部排序、GEMM 形状、重叠均有影响。不用 CPU 列表搬运计时推测 NCCL 或 GPU 吞吐。

## 8. 已发现的文档/注释边界，避免变成教材断言

| 位置 | 固定证据与采用决定 |
| --- | --- |
| 官网容量公式/图 | 页面省略 ceil；图的 flag 是旧拼写。教材公式写整数取整与 local 范围，命令只取实际采用版本字段。 |
| 官网 group-limited 参数说明 / `group_limited_topk` 442、467–468 | 文字说组内 top-2，代码实际取 `topk // group_topk` 个；只有该商为 2 的配置才等于 top-2。本例不模拟分组选路。 |
| 官网 drop-policy=position 说明 / `apply_router_token_dropping` 697–699 | 实际对 0/1 map 做 `torch.topk(...,sorted=False)`，并无按原 token 顺序稳定保留的显式保证；不能仅凭名称教授“严格留下前 C 个”。本例不采用。 |
| `MoEAlltoAllTokenDispatcher.token_combine` 753 注释 | 写 DeepEP/fused，函数体 770–772 实际普通 all_to_all；按函数体解释，不扩读 DeepEP。 |
| 官网部分新 flag 与固定源码 | 页面写 quantization/HybridEP，固定类读到 `moe_router_padding_for_fp8`，不把版本 URL 的全部后续编辑当该 commit 实现。网页 snapshot 与源码各自留 SHA。 |
| 官网训练示例 | 注释 GPU 总数、NNODES 默认及 PP/EP 不构成开箱可运行合同；本书不让零基础读者执行这段大模型命令。 |

以上是为采用范围所作核查，不是对该框架所有组合正确性或产品功能的审计。本章需要的实验只检验给定路由下派发和归并的函数/梯度关系。

# 1212 张量、序列与上下文并行：一手研究笔记

状态：本轮有界研究完成，2026-09-21。原始 Megatron-LM v4 共15页，正文、全部图表、参考文献及附录A–E均已逐页读TXT并核PNG。现代部分选定 Megatron Core `core_v0.15.0`，commit `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`；只读台账列明的必要源码范围和两份完整官方文档。没有导入上游代码、Torch、运行模型或通信。本文件不是课程正文，也不是实测报告。

## 1. 一层左右分开以后，究竟还少什么

先用一个两层网络说明问题。输入有 n 行，每行 h 个数；中间层宽 k，输出宽 o。采用论文右乘约定：

\[
U=XA+\mathbf1a^T,\quad H=\phi(U),\quad Z=HB+\mathbf1c^T.
\]

X是`[n,h]`，A是`[h,k]`，a是`[k]`；H是`[n,k]`，B是`[k,o]`，c是`[o]`。逐元素函数φ在原论文中为GeLU。把A沿输出列切成A₀/A₁，a按同样中间坐标切开，各rank拿到同一个逻辑X，分别算H₀/H₁。两片H是完整中间激活的不同列，需要时拼接，不能相加。

下一层把B沿输入行切成B₀/B₁，让Hᵣ的列对应Bᵣ的行。各片先算Zᵣ=HᵣBᵣ，完整输出是Z₀+Z₁+c。这次Zᵣ是同一输出坐标的不同贡献，应该相加。c在求和后只加一次；每片先加完整c再求和会多算。

如果第一层改按输入维切A，X也按列切，各片只持XA的部分和，必须在GeLU前求和。一般φ(u+v)≠φ(u)+φ(v)。差别决定了通信应该放在哪里，不能靠“行/列并行”名字背答案。

依据：原论文物理p4，§3、Eq1–3、Figure3a。固定源码[layers.py L743–1065](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L743)、[L1068–1303](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L1068)。源码Linear权重实际存`[out,in]`，所以ColumnParallelLinear切物理weight轴0，RowParallelLinear切轴1，与论文A的列/行说法不矛盾。

## 2. 反向缺的是哪些贡献

设一份明确逻辑标量损失L，上游G=∂L/∂Z为`[n,o]`。对第r片：

\[
\begin{aligned}
\nabla B_r&=H_r^TG,&\nabla H_r&=GB_r^T,\\
\nabla U_r&=(GB_r^T)\odot\phi'(U_r),&\nabla A_r&=X^T\nabla U_r,\\
\nabla a_r&=\sum_i(\nabla U_r)_i,&\nabla X&=\sum_r(\nabla U_r)A_r^T.
\end{aligned}
\]

∇X要求和，因为完整输入通过所有中间维影响损失。Aᵣ/Bᵣ是不同参数，不把梯度彼此平均。c的梯度是ΣᵢGᵢ。如果输出在每rank复制，而每rank携带同一个逻辑目标的G，不应把这些副本再相加成P倍目标。

论文f前向恒等/反向求和，g前向求和/反向恒等；固定[mappings.py L197–233](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/mappings.py#L197)仍有此边界。这是一个逻辑张量在复制/分片布局之间传递梯度的合同，不能推成任何多输出all-reduce的数学Jacobian都恒等。若把各rank相同完整损失真的相加，目标已被倍增。

[layers.py L435–618](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L435)把输入梯度通信放进自定义线性反向，尝试与wgrad计算重叠：先启动异步all-reduce，计算wgrad，再wait。异步调用不保证实际有效重叠。L649–656将`CUDA_DEVICE_MAX_CONNECTIONS=1`说明为调度/提速条件，而非代数正确性条件。本轮没有测调度。

## 3. 注意力按头分，与截掉上下文不同

原论文Figure3b把完整头分给rank。每个头仍要让query看到合法的全部KV；头输出经过按输入维分片的输出投影，再求和。头是特征维分工，token是上下文维分工，不能混用图示。

固定[attention.py L147–203](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/attention.py#L147)按TP组切heads/query groups，向core attention传tp/cp组，输出线性层置`input_is_parallel=True`。本轮只采用满足整除条件的普通头布局，不外推成任意MQA/GQA配置均无补充限制。

原论文p4–5/Figure4每层四次通信，是attention+MLP合计前向两次/反向两次；不含DP、embedding、初始化等整个训练程序通信。

## 4. 初始化：同一个模型的不同片

完整模型与分片模型比较，教学上先固定完整参数，再按全局坐标切片最清楚。复制参数取同一值，分片参数取不同的正确坐标。名字、全局shape、轴、offset、rank映射与数值一样重要。

原论文p11–12/B.2讲随机状态：复制的残差dropout区域用相同状态，头内dropout有各TP rank独立随机流。它没有给出证明所有权重初始化跨TP度逐位不变的完整算法。

现代实现有两条明确路径：

- [layers.py L143–185](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L143)：CPU初始化在各进程创建完整FP32 master矩阵、调用初始化函数，再转换/按rank和stride取片。各进程进入此处的随机状态及调用顺序仍须一致；此函数没有广播修复不同初值。这里master是初始化的临时完整矩阵，不是1205持续使用的FP32优化器主权重。
- L128–140：GPU初始化在局部分片上进入model-parallel RNG tracker。[random.py L326–377](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/random.py#L326)根据传入seed和TP rank建立分片随机流。[ModelParallelConfig L69–77](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/model_parallel_config.py#L69)也说明CPU初始化不随TP度改变、GPU初始化不保证这一点。

本轮未读整个tracker/CUDA graph/TE RNG/恢复栈。将来不同TP度实跑，应从同一逻辑权重转换开始，不能只用同seed宣布相同初态。

## 5. 此版本SP：沿TP组改变激活布局

SP在本笔记专指Megatron的sequence parallelism，不代表所有同名算法。它把LayerNorm/dropout等逐token区域激活沿序列分布，减少TP中的重复保存。SP沿现有TP组工作，不是额外设备轴，不再乘一个SP因子。

以TP2、4token为例。列并行MLP前，每rank只持`[2,h]`本地token；先AG到完整`[4,h]`，各片中间激活为`[4,k/2]`。行并行产生对`[4,o]`的部分贡献，再RS：按输出坐标求和，并只保留本rank两行`[2,o]`。

反向先AG各token独有的输出梯度行G，再算分片参数梯度；输入端将各特征片对X的贡献求和，再按token分给owner（RS）。固定证据：

- [layers.py L470–482、L507–549](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L470)：列并行SP前向AG、反向RS，SP与allreduce_dgrad互斥。
- [L1265–1280](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L1265)：行并行SP输出RS后再加本地行的复制bias。
- [mappings.py L296–377](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/mappings.py#L296)：AG的反向随之后是不同TP贡献还是重复计算，选择RS或仅split；RS反向AG。不能脱离逻辑损失和复制语义机械背反向通信名。

SP下复制的LayerNorm参数和输出bias收到不同token贡献，须再求和得到完整目标参数梯度。[finalize_model_grads.py L310–378](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/distributed/finalize_model_grads.py#L310)对带sequence_parallel标记的参数梯度用SUM，另一个average_gradients_across_tp_domain标记才用AVG，不能混同。

最小fixture只用复制输出bias显示这个必要归约，不另造LayerNorm/dropout实验。逐tokenLayerNorm可分开的前提是沿各token的hidden维归一化，不支持把跨token统计算子直接切开。

## 6. 此版本CP：query分开，依赖仍然跨片

CP把网络输入及激活按上下文token分配。逐token线性/LayerNorm可以本地运行；attention需要跨token信息。对query owner r：

\[
S_r=Q_rK^T/\sqrt d+M_r,\quad P_r=\operatorname{softmax}(S_r),\quad O_r=P_rV.
\]

公式里的K/V包含query允许访问的所有key，不只本地chunk。Mᵣ使用全局位置、文档身份和可见规则；因果条件是global key≤global query，不能把局部下标从0重置后当全句因果关系。

给定本地输出上游Gᵣ：

\[
\begin{aligned}
D_r&=G_rV^T,\\
E_r&=P_r\odot\{D_r-\operatorname{rowsum}(P_r\odot D_r)\},\\
\nabla Q_r&=E_rK/\sqrt d,\\
\nabla K&=\sum_r E_r^TQ_r/\sqrt d,\quad
\nabla V=\sum_r P_r^TG_r.
\end{aligned}
\]

rowsum按行广播；mask位置的P/E为0。各query owner只负责本地dQ；同一个KV会被多个query owner使用，所以dK/dV要汇总再归还KV owner，不能直接拼partial梯度或无条件取平均。

[0.15.0官方CP文档](https://docs.nvidia.com/megatron-core/developer-guide/0.15.0/user-guide/features/context_parallel.html)全文和两个图已读。它用KV前向AG/反向RS解释依赖，说明只保留本地KV、反向重新交换，并介绍底层p2p ring减少长期驻留全量KV。图1蓝色是CP通信，黄色是TP/SP边界，不把所有AG/RS都记为CP。

固定实现的证据到Megatron wrapper为止：[TEDotProductAttention L831–1081](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/extensions/transformer_engine.py#L831)取得CP组、global ranks、stream，将cp_comm_type、mask、layout传给外部TE DotProductAttention。本轮未固定/审读TE CUDA或ring内核，不能声称验证了消息次数、重叠、负载均衡和精度。文档最低TE写≥1.1，wrapper基本CP断言≥1.0，显式comm类型还受≥1.10门槛；不据此给出已验收安装组合。

教学fixture显式拼远端KV、算本地Q行，反向汇总到owner；用于解释函数与梯度，不能充当真实ring性能实现。不重做Lab70在线softmax、空行和差分套件。

## 7. 同一rank的组身份

先限定dense、EP=1、PP=1。TP=2、CP=2、DP=2共8个逻辑rank；按固定默认order有效顺序tp-cp-dp：r=t+2c+4d，t/c/d均为0或1。

| 组 | 成员 | 对象 |
| --- | --- | --- |
| TP | [0,1]、[2,3]、[4,5]、[6,7] | 同上下文chunk的不同参数片；SP也沿本组改变token布局 |
| CP | [0,2]、[1,3]、[4,6]、[5,7] | 同TP参数片、同序列不同上下文chunk，交换KV/其梯度 |
| DP，不含CP | [0,4]、[1,5]、[2,6]、[3,7] | 不同样本副本、相同TP/CP位置 |
| DP+CP | [0,2,4,6]、[1,3,5,7] | 相同TP参数坐标来自不同样本/上下文位置的权重梯度 |

这是根据固定映射纸面推导的组表，未启动8进程。证据：[parallel_state.py L242–348](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L242)、[L413–488](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L413)、[L884–961](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L884)。order/PP/rank映射改变，组成员也变，不能把GPU编号当普遍规律。

CP不直接切参数；同CP组对应TP参数片仍复制，因此不同上下文的参数梯度须归约。[L572–594](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L572)说明把CP成员并入DP梯度同步组。分母仍按真实有效token/样本定义；各chunk长度不等时，各自mean再等权平均会改目标。SUM/AVG与提前缩放须看整个优化路径，不能仅凭group名字推定。

官方[parallelism guide](https://docs.nvidia.com/megatron-core/developer-guide/0.15.0/user-guide/parallelism-guide.html)笼统写TP×PP×CP×EP×DP；本章不照搬。源码L695–700以TP×PP×CP定义dense model_size，L732–740的dense generator置EP=1，专家另建坐标生成器。1212只限定EP=1；专家折叠留1214，不在此扩读专家调度。

## 8. 资源和历史实测能支持什么

TP分配参数及对应优化器状态，但输入/输出、bias、归一化参数等可能复制。SP减少某些区域的激活重复，AG却仍暂存完整输入及buffer。CP降低本地query/网络激活范围，但同TP参数片在CP方向复制，并需远端KV/partial梯度/通信缓冲。这些项不能统一除以卡数当峰值。

CP文档图2以175B、TP8CP1 full recompute为基准，分16K/32K、BF16+MHA和FP8+GQA比较组合；已实际查看整图。页面未给足本轮可复现的硬件、global batch和精确软件组合，故不把图的倍数写成普遍性能结论，也不把正文“不再OOM/没有重叠顾虑”当保证。

| 原论文原处 | 条件与观察 | 不应外推 |
| --- | --- | --- |
| p6表1、图5 | V100/DGX-2H，弱扩展TP1/2/4/8对应1.2/2.5/4.2/8.3B；head维96；TP-only batch8、混合global batch512/DP64 | 同一个模型8卡就快8倍 |
| p7表2 | 真正8.3B训练为24头/head维128，与表1的32头不同 | 从不同表拼最优配置 |
| p15表7 | 8.3B、TP8，16/24/32头效率82/80/77% | head越少对所有任务都更好 |
| p15表8 | 固定1.2B/batch8，TP1/2/4/8加速1/1.64/2.34/2.98 | 强扩展忽略小GEMM和通信 |

摘要76%与正文/图5最大混合配置74%分别保留原出处。附录未给足唯一重算差异的明细，不强行消解，也不将课程写成历史数字纠错清单。论文评测/语料/生成样本已读，但不会因为读过就纳入1212课程内容。

## 9. 教学与实验使用

从学习助手一层投影太宽开始，画完整X/A/B及切片坐标，先问哪里拼接、哪里相加。反向只补同一输入的多条贡献。由重复激活引SP，由长上下文引CP，最后回到组表。六类练习可检查物理weight轴、bias只加一次、dX求和、初始化/坐标、SP复制bias梯度、CP可见性/组映射。

同一固定MLP比较完整/TP/TP+SP，同一固定attention比较完整/跨owner KV及梯度汇总。设计另存design；全部为计划，没有成功误差、峰值、吞吐和训练成绩。它们只占TS-F四fixture中的矩阵与上下文两份，不占状态分片/专家fixture，不新增模型训练。

## 10. 明确未读、未测

- Megatron-LM v4全部15页已读；其引用2205.05198、2104.04473、GPipe等未在本轮通读。
- 8源码仅读reading列出的范围；词表CE、专家、PP、optimizer、checkpoint及未读行不冒称审计完成。
- TE仅读Megatron wrapper，外部CUDA/ring后端未固定/未读；版本门槛不等于已验收GPU环境。
- 两官方文档全文和CP两图已读，不采用其全部产品/性能建议。
- 只获取/提取/阅读/核身份；没有Torch、模型、训练、通信、benchmark、安装或付费。

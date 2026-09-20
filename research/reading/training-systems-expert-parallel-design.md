# 1214 / TS-F：唯一专家派发 fixture 预设计

状态：只完成设计，**未执行任何数值、派发、矩阵、Torch、模型或通信**。与同名 JSON 共同约定后续实现；本轮不创建 Lab。来源及版本继承本前缀 notes/reading，固定 Core 0.15.0 commit `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`。这是自定义教学算法，不是运行 Megatron MoE。

## 1. 先决定是否需要反向

需要，但只做一次：top-2 把一个输入复制到两条专家路径，前向回填是加法，其反向也必须把两份输入梯度加回来；专家参数梯度还须乘给定门权。只比较前向不能验证这些关系。选线性专家足以说明这些问题，不重新加入激活函数、softmax 或 router 训练。

预算在实现前固定为：**一个 fixture，全量参照 1F+1B，派发候选 1F+1B，总 2F+2B；其中一次 Torch autograd 和一次原创解析反向。0 optimizer update、0 RNG、0 router/TopK 求值、0 FD、0 特殊函数、0 真实通信、0 benchmark。** 不重放为保存核验，不为了空 owner/丢弃/padding 另造输入。当前研究中的全部上述调用仍是 0。

## 2. 输入、输出及不变合同

- 4 个原 token，hidden 输入/输出维度均 2；4 个无 bias 线性专家，参数 `W[e][out][in]` 共 16 个独立标量。
- owner0 持原 token0/1 和专家0/1；owner1 持 token2/3 和专家2/3。owner 是逻辑分区，不是启动的进程。
- 每个 token 固定选两个不同专家；每条门权为正，且本例两门权和为 1。不给 router logits、不执行排序选路，不求门权梯度。
- dropless、不做容量限制、不 padding、无 shared expert、无残差、无 TP/CP/DP 同步。它们在笔记中解释，但不是本 fixture 的额外变体。
- 所有输入有限，采用 float64；禁止静默 NaN/Inf，保存 JSON `allow_nan=False`。不把零门权当一般非有限值清洗器。

行列表保存 token；数学采用列向量：`z_te=W_e x_t`、`y_t=Σ_e w_te z_te`。损失仅作固定 VJP 探针，`L=Σ_t Σ_j G[t,j]Y[t,j]`，无均值分母、没有学习质量含义。G 是已给上游梯度，求 dX 和全部 dW。

```
X = [[1,2], [-1,3], [2,-2], [3,1]]
W0 = [[1,2], [-1,1]]
W1 = [[2,-1], [1,3]]
W2 = [[-2,1], [2,1]]
W3 = [[3,2], [1,-2]]
G = [[1,-1], [2,1], [-1,2], [1,3]]
```

| token | source owner | 两条给定路由 `(expert,weight)` |
| --- | --- | --- |
| 0 | 0 | (0,1/4)、(2,3/4) |
| 1 | 0 | (1,1/2)、(2,1/2) |
| 2 | 1 | (0,3/4)、(1,1/4) |
| 3 | 1 | (0,1/2)、(2,1/2) |

这张表中专家3为空，但 owner1 仍有专家2的工作；**没有测试整个 owner 为空**。每 token 两条路径，所有 8 个 `(token,expert)` 不重复。

## 3. 全量参照与候选独立到哪里

全量参照用一次 Torch float64 前向，在完整 X、完整四份 W 上计算全部 16 个 token-expert 输出；由 JSON 中另列的完整 `P[4,4]` 权重矩阵乘权归并，然后一次 autograd 对 X/W 求导。即使 P 的专家3列全零，仍让其完整输出出现在图中，保证 dW3 是形状正确的零 tensor，而不是未使用叶子的 None。不得导入 Megatron 或借用候选寻址、置换、专家计算/反向 helper。

P 是独立写出的字面值，不从候选的派发表动态构造；唯一静态配置检查核其与给定路由表一致。参照不做 owner 排序。完整中间值保存为 `[token,expert,out]`，包括零权重专家的结果，以便读者分清计算了但未贡献与没有派发。

候选只用标准库、给定 routes 和两个 owner，按下面固定步骤做 8 次 token-expert 行计算：

1. 构建 8 个 route_id=`2*token+slot` 的派工记录，字段保存 token/source/expert/destination/weight。
2. 每 source 按 `(destination,expert,token,slot)` 稳定打包，记录 route_id 与各 destination 的 split。
3. 每 destination 依 source0、source1 的顺序拼接对应包，随后按 `(expert,source,token,slot)` 重排供专家计算。保存两层排列与逆映射。空专家3保留空列表及明确计数0。
4. 在专家 owner 对每条路径计算 z，乘门权一次得到 weighted_z。逆转本地专家排列，按原 source 返回，源侧按 token **累加** weighted_z。不能直接复制参照 Y，不能最后一条覆盖前一条。
5. 反向按相同 route_id 把固定 G[t] 派给专家 owner；逐路径算 `dW += w*g*x^T`、`dx_route=w*W^T*g`。dW 在专家 owner 累加；dx_route 送回 source，再按 token 相加。W3 的零梯度由初始零 accumulator 保留，不做虚假的空 GEMM 调用。

前向与反向都保留每条路径的输入、输出/贡献、梯度贡献；每次结构检查核原 token/expert/owner/weight 的对应，而不只核“索引没有越界”。所用矩阵全是小整数和二进制可精确表示的权重，不允许借结构相同但读错行的巧合通过。

## 4. 纸面预期 metadata，不预填数值结果

以下是依据路由表直接列出的预期关系，不是程序运行日志：

- 专家负载 `[3,2,3,0]`，owner 负载 `[5,3]`；原 token 数仍为 4，路径数 8。
- source→destination count 表 `[[2,2],[3,1]]`；按 destination 的 receive splits 是 `[[2,3],[2,1]]`。它们是转置关系，不能复制发送行当接收行。
- source0 的打包 route_id `[0,2,1,3]`；source1 `[4,6,5,7]`。
- owner0 接收原次序 `[0,2,4,6,5]`，按专家整理为 `[0,4,6,2,5]`；owner1 接收与专家次序均 `[1,3,7]`。
- 本地路径 3、跨 owner 路径 5；空专家3的输出列表空，dW3 的 2×2 全零。不是“空专家的权重值全零”。

**不预填 Y、L、dX、dW 数值**，首次实际运行由根任务另行安排后如实保存。比较对象是 Y 的8标量、L的1标量、dX的8标量、dW的16标量，合计 **33 对标量**；每对 `abs(candidate-reference) ≤ 1e-12 + 1e-12*abs(reference)`，同时必须有限。结构、ID、shape、split 与计数做精确相等。

检查建议保持为七项有意义合同：配置/独立P对应；完整路由/两层排列/逆映射；负载/splits/空专家；前向Y+L；反向dX+dW；显式工作与通信载荷账；保存身份与只读核验。共享 checks 列表逐项追加，不在局部函数失败时丢掉此前通过项。无需为了凑检查数量添加随机负例或故障矩阵。

## 5. 成本口径

F/B 计数指两条完整函数路径，不代表等量计算：全量参照算 16 个 token-expert 行，候选只算 8 个；全量参照用于正确性，不作吞吐比较。两路径的输入目标相同，不是 8 个新的训练目标。0 更新意味着不会改变任何专家参数。

通信只是**逻辑发送事件模型**，真实网络调用始终为 0：每条跨 owner 路径的向量 2 个 float64、每元素8B，单方向 hidden 类载荷 `5×2×8=80B`。定义门权随 X 一起送到专家 owner 并保留到反向：

| 方向 | 计入的远端发送载荷 |
| --- | --- |
| 前向 X → 专家 | 80B hidden + 40B 门权（5×8） |
| 前向已带权专家输出 → 原 token | 80B |
| 反向 G → 专家 | 80B；这里发送未乘门权的 G，专家本地乘已保存门权 |
| 反向 dx_route → 原 token | 80B |
| 合计 | 360B，其中 hidden/gradient 向量320B、固定门权40B |

本地3条路径不算网络发送；不另加同一传输的接收字节。metadata、route_id、分组长度交换、协议报头、buffer复制、路由器参数梯度、expert-DP梯度同步均未纳入360B，不能叫“完整训练通信量”。不同实现合并重复 token 时账目可不同。本例不输出耗时/带宽/GPU峰值字段。

## 6. 保存、失败与零机制核验

后续实现应在任何可运行模式最前加普通条件的优化模式 guard，再导入 Torch/创建输出；排他创建新结果目录，不覆盖。源码/配置与本设计 md/json/notes 三合同留路径、字节、SHA；README 的结果文字属于说明，不作为旧报告强制生成身份。根路径由脚本位置解析，不依赖当前 cwd，不从结果目录动态加载 Python。

预先创建共享 progress：两路径分别有 forward/backward `attempted/completed`，阶段名、已完成中间值和未完成标记。开始尝试前加 attempted；只有该阶段结果实际完成后才加 completed。候选的逐 route 列表与汇总数组及参照已拿到的 tensor-list 逐步挂入共享对象，异常保留已完成内容。若 Python/机器在无法写盘处硬中断，不能保证这之后状态；普通异常必须写失败类型与最后阶段。保存动作不是额外 F/B。

报告需列全输入、形状/参数归属、P与routes、顺逆排列、split、每专家/owner工作、两条完整结果、33对比较和实际计数；保存输出有限性，错误不能写成0。只读 verify 使用标准库检查来源/文件 SHA、JSON shape/ID/保存计数及记录的比较关系，**0 Torch import、0 F/B、0重新派发、0矩阵**。它检验保存包身份与已存关系，不重新证明计算正确性；异地cwd核验仍只读同一包。检查文件I/O与模型计算次数分别记录。

## 7. 实际进程和 GPU 仅条件化说明

本设计只运行同进程 owner 模拟。若未来要验证真实 EP，应另行选定一次实现计划，仍复用此路由与数值 fixture，不直接导入这个含 CUDA stream 的 Megatron dispatcher 当 CPU 模拟；先明确两 rank 后端、零长度 split 能力、超时/清理、软件/硬件、通信计数与公平区间。真实 GPU/NCCL/DeepEP/TE 正确性或性能不由当前逻辑设计推出，也不自动追加到这次 2F2B 预算。

notes 的 8-rank EP folding 表只展示固定源码的组坐标，不创建第二 fixture或通信运行。唯一候选 owner0/1 可看作某一 EP 组的两个位置；没有模拟其它 expert-DP 副本和 attention-TP/CP 布局转换。

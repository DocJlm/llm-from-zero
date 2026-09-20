# 1209 通信原语：从四份数组到通信合同

本轮是一手研究与教学设计，不是正式章节，也没有通信实测。PyTorch 固定在 2.8.0、commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`；NCCL 接口采用 2.27.3 档案，设备算法源码固定 `72d2432094d6ae36abd6e511c3a16a2d052dbf94`（`v2.27.3-1`）。NCCL-tests 的带宽定义固定 `b4d5beebca8a76cf01335f724d154b9b9d394d96`。这些版本的关系是本次选定的文献范围，不表示当前 CPU 环境带有 NCCL，亦不替所有 PyTorch GPU wheel 声明捆绑版本。

## 1. 先让每个参与者拿到一份具体数据

可以让读者想象学习助手的一步反向传播：四个进程各读了不同笔记，算出了同一组四个参数的局部梯度。为了看清通信，先把真实梯度换成以下手定整数。它们不是训练日志。

| 进程在组内的编号 | 手里的数组 |
| --- | --- |
| rank 0 | `[1, 2, 3, 4]` |
| rank 1 | `[10, 20, 30, 40]` |
| rank 2 | `[-1, -2, -3, -4]` |
| rank 3 | `[5, 6, 7, 8]` |

四个位置相加分别得到 `[15, 26, 37, 48]`。通信原语要回答两件事：怎样组合数据，以及把结果交给谁。

这里的 rank 是**进程组中的编号**。在常见一进程一张 GPU 的训练里，进程会绑定一张卡，但这只是映射，不是两个词的定义相同。CPU 进程也有 rank。两台机器各两个进程，可以有全局 rank 0、1、2、3，而每台的 local rank 都是 0、1；第二台的全局 rank 2 通常映射它自己的本地 device 0。不能把全局 rank 直接写成跨节点 `cuda:rank`。

world 是默认组；子组 `[1, 3]` 中，全局 rank 1、3 分别对应组内 rank 0、1。对这个子组求平均应除以2。PyTorch2.8 `new_group` 的这一条路径会排序输入 ranks，因此 `new_group([3,1])` 不能用来反转数据顺序：应查询实际组成员和组内顺序，而非猜测列表传入顺序。创建组也有全体参与/创建顺序合同，见下文。

精确来源：`distributed_c10d.py` 1011–1088、1142–1165、2322–2365、5177–5263、5282–5363；[固定源码](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/distributed_c10d.py#L1011)。本轮没有新读 launch/torchrun 全实现；local rank 示例是进程映射说明，不是实际启动记录。

## 2. 六种操作不只是六个名字

### broadcast：一份数据交给所有人

选 rank 2 为根，广播后每个 rank 得到 `[-1,-2,-3,-4]`。其余 rank 原来是什么不参与求和。根也必须调用同一操作，不能只让接收方调用。

PyTorch2.8 `broadcast(tensor, src=2)` 的 `src` 指**全局 rank**，即使传了子组也是如此；新增的 `group_src` 才表示组内编号，而且两者只能选一个。NCCL C API 的 root 则是该 communicator 的 rank。这是框架接口层与底层接口层的区别，不宜一句“root 就是组内编号”带过。

### reduce：都参与求和，只给一个人最终结果

同样选 rank 2 为根，它拿到 `[15,26,37,48]`。其他 rank 的缓冲区**不具有全局归约结果的承诺**；不能把“非根不返回结果”画成输出为零，也不能要求其输入必然保持不变。教学模拟可以用 `undefined`/`null` 标注其输出语义。

### all-reduce：都参与求和，都拿到和

四个 rank 都拿到 `[15,26,37,48]`。数组仍长4，而不是长16。PyTorch 的 `all_reduce` 默认 `ReduceOp.SUM`，原地改写传入张量。若要平均，需明确采用支持的 AVG，或先 SUM 再以浮点方式除以组大小。本次可运行设计选择后一条，避免把后端对 AVG 的支持当作无条件保证。

在这份手算例里，平均为 `[15/4, 13/2, 37/4, 12]`。整数缓冲区不能随意原地做浮点平均；整数之和与用于梯度的浮点数组应分清。

### all-gather：保留每份数据，按编号排在一起

对上表**完整四元素数组**做 all-gather，每个 rank 收到相同的16元素序列：

`[1,2,3,4, 10,20,30,40, -1,-2,-3,-4, 5,6,7,8]`。

这里没有相加。同样叫“所有人都拿到结果”，all-reduce 保留4个归约值，all-gather 保留16个原值，接收空间不同。

### reduce-scatter：先按位置求和，再各拿一段

完整和为 `[15,26,37,48]`。等分成四段后，rank 0、1、2、3 分别拿 `[15]`、`[26]`、`[37]`、`[48]`。每个 rank 的输入都有4个元素，输出只有1个。

现在对这四份**归约后的小段**做 all-gather，每人会拿到完整和，结果等价于 all-reduce。这不是对最初四份原数组做 all-gather。等价描述的是相同数学运算与布局；框架可能融合实现，浮点加法顺序不同也可能影响最低几位，不能无条件推广成各算法逐位相同。

### all-to-all：我给每个人一包，每个人也给我一包

把上表每行的四个元素依次发给目标 rank 0、1、2、3。rank 2 收到的是 `[3,30,-3,7]`；其他 rank 依次得到 `[1,10,-1,5]`、`[2,20,-2,6]`、`[4,40,-4,8]`。每份接收数组按**发送者编号**排列，没有求和。方形小例像矩阵转置，但一般包长不等，不应把 all-to-all 定义成矩阵转置。

专家并行会用到这个动作：一个 rank 把不同 token 发往不同专家所在的 rank。通信只负责移交数据；token 的原位置、选择了哪个专家、合并权重与回填规则仍需程序保存，all-to-all 不会自动做路由或恢复原顺序。本章只铺垫，不提前重写1214。

原始证据：[NCCL2.27.3五种 collective 图文](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/usage/collectives.html)、[C API签名](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/api/colls.html)、[2.27.3点对点组合中的all-to-all](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/usage/p2p.html)；PyTorch `broadcast` 2785–2831、`all_reduce` 2835–2932、`reduce` 3005–3054、`all_gather` 3791–3887、`all_gather_into_tensor` 3891–3994、`reduce_scatter` 4318–4357、`reduce_scatter_tensor` 4361–4458、`all_to_all_single` 4490–4635、`all_to_all` 4639–4756。

## 3. 数学结果一样，不代表每个接口都接受同一种输入

| 路径 | 本次采用的条件与已核边界 |
| --- | --- |
| NCCL原生 broadcast/reduce/all-reduce | 组中调用匹配，count、dtype与root/op一致；不要把根当设备号。原始接口处理连续缓冲区，不知道 Python 多维 shape 的语义 |
| NCCL原生 all-gather | 每个 rank 同 sendcount；输出至少 `p*sendcount`，按 communicator rank 排列 |
| NCCL原生 reduce-scatter | 每个 rank 同 recvcount；输入至少 `p*recvcount`，等分输出 |
| PyTorch列表 `all_gather` | Python文档写支持不等长；本次固定NCCL后端确有不等长输出的多次broadcast路径。Gloo源码则检查本地全部输入/输出shape一致，因此不能据Python总说明承诺Gloo变长能力 |
| PyTorch `all_gather_into_tensor` | 文档明确每rank输入同size；可声明拼接/stack布局，但后端对具体形状仍需核。初次复现只用一维拼接，避免未核stack后端差异 |
| PyTorch `reduce_scatter_tensor` | 输出各rank同size，输入是输出乘组大小。Gloo2.8通过clone全输入、all-reduce、chunk/copy实现，得到数学结果不意味着真实使用理想环形reduce-scatter流量 |
| PyTorch `all_to_all_single` | splits按dim0计，非字节数；rank r发往s的行数须等于s期望从r接收的行数。尾部每行形状/dtype也须配对。等分模式要求dim0能整除p，不等分模式显式传两组splits |

仅“元素个数一样”仍不足以保证应用正确：若一方按参数A、B顺序展平，另一方按B、A，即使形状不报错，归约也合错位置。教学中额外固定相同 shape、dtype、参数/元素顺序，是应用合同，不应说所有底层接口天然检查所有语义。

all-to-all 的零包也应显式保留 split 项，不能把收发列表压缩后丢了目标编号。真正后端能否处理选定零长度/布局，须到实际运行阶段确认；本轮只有静态代码与模拟设计。

具体源码：Gloo `allgather` 1434–1485，NCCL `allgather` 4639–4730；Gloo `_reduce_scatter_base` / `reduce_scatter_tensor_coalesced` 1377–1421，列表版本2059–2101，`alltoall_base` 2239–2288。[Gloo固定源](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/ProcessGroupGloo.cpp#L1377)。

本次额外发现但不扩成故障测试的源码疑点：Gloo这两条reduce-scatter实现设置了`arOpts.reduceOp = opts.reduceOp`，随后调用`allreduce(inp)`时未传`arOpts`。`ProcessGroupGloo.hpp` 301–303给省略参数绑定默认`AllreduceOptions()`，`Types.hpp` 122–127的默认reduceOp为SUM；静态调用显示非默认op的传递缺失。本轮没有运行验证。原创真实复现只用默认SUM，不把该发现写成“所有版本reduce-scatter都错误”。此外，不照抄官方示例中的两处笔误：NCCL inplace页给all-gather多传了`op`，而正式API签名没有；PyTorch all-to-all复数示例却创建int64输出。主线采用单一整数/浮点类型，不引入无关复数故障。

## 4. 求和、平均和“平均的平均”

假设四个 rank 上有效 token 数为 `[1,2,0,1]`，梯度**总和**为 `[2,8,0,-2]`。全局目标的梯度为 `(2+8+0-2)/(1+2+0+1)=2`。通信可以把分子与分母各求和，数学目标决定最后如何除。

若先各自求均值，空 rank 的均值本来没有定义。即使擅自补0，再平均四个rank均值，也得到 `(2+4+0-2)/4=1`，不是2。只排除空rank再平均得到`4/3`，仍不对。这里的0是空rank的**求和恒等元**，不是它拥有一个均值为0的有效样本。

因此“all-reduce默认求和”和“DDP通常平均梯度”应分两层讲。1210再把目标的分子分母、DDP默认行为与本地loss归一化推完整。本章只让读者知道，交换正确不等于目标权重正确。

## 5. 调用返回、计算结束、可以覆盖输入，是三件事

CPU异步调用返回一个Work后，后台可能仍在读输入/写输出。应保存张量及Work引用，不在完成前读取未就绪输出，也不修改输入或共享storage的别名。CPU `wait()` 完成后再使用结果；正常同步调用则由接口等待。创建了view或`detach()`并没有复制数据，前面的内存章节在这里仍然适用。

NCCL是另一层：通信工作放在CUDA流中。正常API返回可能只表示工作已经入队；与通信结果有依赖的计算必须排在它之后。

- PyTorch NCCL `work.wait()` 的正常非blocking路径在**调用它时的当前CUDA流**上插入等待，通常不会让CPU等到设备完成。
- 在这条已建立依赖的流中，后续算子可以正确使用结果。另换一条流则需要建立相应依赖；不应以“我调用过wait”推导任意流都安全。
- 需要CPU知道设备已完成来计墙钟时间，应使用明确的设备/流同步或正确CUDA事件协议，接1204的计时合同。
- 固定2.8实现有例外：`blockingWait_`、显式Work timeout和barrier路径会有CPU等待。不能写成“NCCL wait从来不阻塞CPU”。

源码证据：`ProcessGroupNCCL.cpp` 766–854，199–218说明生产输入的流与通信流依赖，3645–3660和4698–4705持有异步输入/输出用于allocator安全，775–781在建立等待后释放stash。这种存储生存期保护**不是防止用户原地修改**；程序同时改写同一storage仍然破坏数据依赖。可保留句子“引用保活防回收，流依赖防先后错位；两者都不允许随意覆盖在途内容”。

文档与实现的细节差异也须保留：`distributed.md` 471–473对CUDA `is_completed()`使用了“已入队/默认流可用”的概括；固定NCCL源码580–584实际检查异常或`finishedGPUExecutionInternal()`，649–659查询结束事件。不能把该文档概括教成2.8所有后端的内部实现，更不能把`is_completed()==True`当作无错误的充分条件。本章建议用明确等待/错误处理路径，不设计忙轮询竞态实验。

[固定PyTorch同步/异步说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/distributed.md#L452)、[WorkNCCL等待实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/ProcessGroupNCCL.cpp#L775)、[NCCL2.27.3流语义](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/usage/streams.html)。

## 6. 参与者与先后顺序也是数据合同

同一个组的进程必须匹配操作顺序、类型及对应缓冲区合同。如果rank0第一次做all-reduce，rank1第一次做broadcast，程序不会因为两者都叫“通信”就自动匹配。即使两次都all-reduce且shape相同，交换A/B调用顺序也可能静默把不同意义的数组相加。

默认`new_group`要求world内进程都进入，包括非成员，并在各进程以相同顺序创建组。`use_local_synchronization=True`另有非成员不参与的语义及重叠组死锁风险；本书首个复现保持默认，不引入这条优化。多NCCL组/多线程另须保持全局一致的发起顺序，不能只检查每个局部列表。

通信不等于所有进程在同一个纳秒起跑。barrier是同步协议，不是精密同时起跑器。all-reduce的数学合同也不是向读者保证“其它rank的任意CPU代码已经跑到同一行”。世界只有一个rank时，数组结果可能正确，却没有跨rank传输，不能拿`bytes/极短耗时`当网络带宽。

NCCL group calls 是把一批调用组织在一起的接口，不等于PyTorch process group的成员集合。原生NCCL一线程管理多GPU时，group calls可避免第一张卡的调用等待其它参与者而卡住；P2P all-to-all中的互相收发也需能同时推进。`ncclGroupEnd`之前某次调用甚至尚未入队；非blocking communicator又有`ncclInProgress`阶段。此处点明分层即可，不让新手把“异步”当作忽略顺序的许可。

来源：PyTorch `new_group` 5189–5252；[NCCL Group Calls全文](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2273/user-guide/docs/usage/groups.html)。本轮不调用异常通信、不故意制造挂起。

## 7. 环形all-reduce到底传了多少

先说一个**理想、单逻辑环、等分、点对点传输**的算法，不说NCCL对任何消息都采用它。设p个rank，每人原数组M字节，分成p份，每份M/p字节。每轮同时发给右邻居、接收左邻居；轮次中的发送内容来自该轮开始时的状态，不能让Python循环刚更新的rank给后面的rank抄近路。

reduce-scatter阶段需要p−1轮，每次把一份部分和送往下一站，接收者加上自己的对应片段。最后每个rank恰好拥有某一片的完整和。all-gather阶段再做p−1轮，只转发完整片段而不继续求和，让所有人拥有全部结果。

于是每rank发送字节数为：

`V_send = 2(p−1)M/p`。

接收量同样多。如果把发送和接收都计入，单rank合计要再乘2；全组发送总量是`p*V_send`。不能一段用单rank单向，下一段用全组双向，却都标作“通信量”。这些是应用载荷，不含包头、协议、对齐、额外拷贝、链路多跳和重传。

本例p=4，每元素按int64的8字节计，M=4×8=32字节。两阶段各3轮，各rank共发6个8字节片段，发送48字节、接收48字节；全组发送192字节。reduce-scatter单阶段每rank发24字节。数据很小只是为手算，绝不拿这份消息来推实际带宽。

可从固定NCCL `src/device/all_reduce.h` 的`runRing`看见同一结构：先send，随后reduce-and-send，在最终归约处存下结果并开始向后送，再copy-and-send，最后recv；中间边界融合，所以不能把源码的primitive调用行数直接说成教材画的两阶段轮数。实现还有channel划分、尾部chunk对齐和协议，原始rank编号也不必等于每条ring的内部顺序。本轮读1–146行中的runRing与runTreeUpDown；没有读全部device primitives、自动调优、NVLS/CollNet与拓扑构造。

[NCCL固定ring/tree设备实现](https://github.com/NVIDIA/nccl/blob/72d2432094d6ae36abd6e511c3a16a2d052dbf94/src/device/all_reduce.h#L12)。

## 8. 字节账怎样接到时间，什么时候不能接

若额外假设每轮固定启动延迟α秒，单rank可持续单向带宽B字节/秒，各轮负载相同、收发可重叠、没有链路争用、局部归约成本忽略，则一个简化式是：

`T_ring ≈ 2(p−1)α + 2(p−1)M/(pB)`。

这是带条件的模型。小消息时启动项可能占主导；大消息时传输项更重要。它不能仅凭纸面M、p预测真实系统秒数：多channel、分块流水、连接拓扑、跨节点NIC共享、GPU计算占用、协议、同步和拥塞均改变有效α与B。不会在本研究生成假时钟、sleep曲线或假吞吐。

树让信息通过层级汇总，再向下广播，平衡树的依赖深度可随`log p`增长。一个简单的“整数组上树、再下树”并不自动拥有环形算法相同的单rank字节平衡；内部节点会处理更多包。NCCL2.4官方博客用互补双二叉树，让一棵树的内部节点尽量成为另一棵树的叶子，并让两棵树分别处理一半数据。其目标是降低大规模时的启动深度并分摊流量，不能把“树”这个词直接当作所有消息都更快的结论。

2019-02-04 Sylvain Jeaugey官方博客实际读完正文、错误处理代码、参考目录与5图。图3是Summit上的**8字节all-reduce**、96到24576 GPU的延迟；图4是**64MB all-reduce**的带宽；图5是ResNet-50吞吐，对照NCCL2.3默认环/分层环与2.4默认树，节点/GPU标为32/256、64/512、128/1024。这不是同一横轴同一负载的三张速度证据，图5单凭该页不能补齐完整硬件、batch和训练协议，也不能把它叫本项目结果。博客还明确说在ring带宽更好时会切回ring。

本研究采用官方工程解释和已读源码，**不采用博客引用的2009双树论文证明**；该论文与Baidu/Horovod等外链未读，不写成已全文研究。1209无需为了“ring/tree都有论文名”新增一套无关历史论文审计。

[NCCL2.4官方原文](https://developer.nvidia.com/blog/massively-scale-deep-learning-training-nccl-2-4/)。原网页现加有AI摘要，本研究不用摘要代替作者正文。

## 9. NCCL-tests两个带宽列怎么读

固定`doc/PERFORMANCE.md`全文已读。它用`algbw = S/t`表示算法带宽，再按collective乘校正系数得到`busbw`。对all-reduce，S是每rank完整输入数组字节数，系数`2(p−1)/p`。对reduce-scatter与all-gather，S按**完整数组**计，系数`(p−1)/p`；all-gather的S是每rank小输入的p倍，reduce-scatter的S是每rank小输出的p倍。不要拿小段大小套同一系数。

这个定义可把算法速度换成便于与通信瓶颈比较的指标，**不是硬件计数器测到某根线缆真的经过了多少字节**。物理比较还需知道单/双向、每端口/每GPU/整机、同节点/跨节点和拓扑。NCCL-tests的文档模型按点对点传输推导；网络内归约/多路径等机制更不能不加条件地套成物理普遍下界。

示范题可以给定“假设32字节操作用了1微秒”，让学生分别算`32MB/s`算法带宽和`48MB/s`校正值（SI单位）；必须把1微秒标为假设，不生成看似实测的结果表。本轮设计不执行这道计时程序。

固定文档还有两处不宜照搬的文字：其all-gather的来源rank写`K=offset*sendsize`，按分段布局应是除法/整除；“bandwidth multiplied by size”一句和实际`size/bandwidth`量纲不符。正文直接解释正确单位与布局，不扩审NCCL-tests全部性能内核。

[固定NCCL-tests定义](https://github.com/NVIDIA/nccl-tests/blob/b4d5beebca8a76cf01335f724d154b9b9d394d96/doc/PERFORMANCE.md)。本轮未执行该工具，也未读取其所有计时C++实现；不额外承诺原始工具所有版本的默认聚合/预热口径。

## 10. 后续章节怎样接，而不重复

- 1210：all-reduce只是原语，再讨论为什么要同步梯度、有效目标加权、bucket与通信和反向重叠。继承本章sum/mean与在途缓冲区合同。
- 1211：all-gather与reduce-scatter改变“谁拿全量、谁只保留一段”；再加参数/梯度/optimizer生命周期和临时全量缓冲区。不能只画状态除以rank数。
- 1214：all-to-all只提供派发/回收的通信，再补token/expert/权重/原位置映射、零包和不均衡。通信数组转置不等于已验证MoE训练。

可用的一句教学主线是：“先算对每个人最终应该拿什么，再检查接口怎样保证它，最后才问搬这些数据要多久。”这句话对应三层证据：标准库逻辑模拟、真实CPU/GPU通信正确性、真实设备性能。后两层本轮均未运行。

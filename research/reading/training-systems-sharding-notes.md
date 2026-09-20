# 1211：少存几份训练状态，怎样仍完成同一次更新

2026-09-20。一手研究结论，尚非教材正文，也没有训练、通信、计时或内存实测。实际阅读范围见 `training-systems-sharding-reading.md`；CPU offload/checkpoint 的协作阅读另有完整记录。本笔记中的式子是状态和通信模型，不是运行日志。

## 1. 从 DDP 的重复副本开始

1210 已解释：不同 rank 看不同数据，但每个 rank 保留完整参数，平均后得到相同梯度，再各自执行同一次更新。如果四个 rank 的 Adam 一阶、二阶统计完全相同，为什么还要保存四套？可以规定每个参数坐标只有一个 owner 保存优化器状态和完成更新，其余 rank 在需要时拿回更新后的参数。

这先改变**状态保存在哪里**，并没有把一个 token 的线性层按列拆开计算。ZeRO/FSDP 的数据并行组仍处理各自的数据；参数临时聚齐后做本地计算。它与下一编排中的 TP、PP 不可混称。

| 名称 | 本轮采用意义 | 不附带的结论 |
|---|---|---|
| ZeRO | 原论文的三阶段模型状态分片算法，以及另列的 ZeRO-R residual-memory 优化 | 不等于今天 DeepSpeed 所有配置选项 |
| DeepSpeed | 实现 ZeRO 等方法的产品/库；论文当时实现名为 ZeRO-100B | 本轮未审其当前源码/配置/性能 |
| FSDP1 | 教程迁移表中的旧接口，常用 FlatParameter 等表示 | 本轮未读其实现，不把旧限制直接套给FSDP2 |
| FSDP2 | PyTorch 2.8 固定实现的 `fully_shard`、逐参数DTensor及按组钩子 | 不是对ZeRO论文所有优化一一照搬；也不等于其后所有版本 |

原论文v3中 ZeRO-DP 分析包括三阶段；当时 **ZeRO-100B 的大模型实测实现采用 optimizer+gradient 分片（stage 2）并结合 ZeRO-R**。参数分片/1T的完整落地是当时后续计划。论文的标题和容量分析不能写成“已经训练了一个1T模型”。证据为论文p4–5、§5、§10，逐页图表范围已登记。[ZeRO v3](https://arxiv.org/pdf/1910.02054v3)

## 2. 三阶段公式先固定 dtype 和对象

设唯一参数标量数为 \(\Psi\)，数据并行组有 \(P\) 个rank。原论文混合精度Adam账为：FP16参数 \(2\Psi\) B、FP16梯度 \(2\Psi\) B、FP32主副本 \(4\Psi\) B、FP32一阶/二阶统计各 \(4\Psi\) B。后面三项合称 \(K\Psi=12\Psi\) B。不分片时共 \(16\Psi\) B。

忽略尾片、元数据和暂存，且各rank均分时，每rank模型状态为：

| 保存方式 | 参数 | 梯度 | 主副本与两份统计 | 总计，B/rank |
|---|---:|---:|---:|---:|
| 普通DP | \(2\Psi\) | \(2\Psi\) | \(12\Psi\) | \(16\Psi\) |
| ZeRO1 | \(2\Psi\) | \(2\Psi\) | \(12\Psi/P\) | \(4\Psi+12\Psi/P\) |
| ZeRO2 | \(2\Psi\) | \(2\Psi/P\) | \(12\Psi/P\) | \(2\Psi+14\Psi/P\) |
| ZeRO3 | \(2\Psi/P\) | \(2\Psi/P\) | \(12\Psi/P\) | \(16\Psi/P\) |

这里的4倍/8倍节省是stage1/2在大 \(P\) 下的极限，有限 \(P\) 要代入上式。字节不是GiB；论文图1的7.5B/64例和表1的容量表不包含实际全部内存。小矩阵不等长分片时也不能把13个标量硬写成每rank6.5个实际元素。

这些公式不能照搬到“原参数FP32，前向按需BF16，梯度归约FP32”的FSDP2策略：原dtype分片参数本身可能已是优化器使用的主值，不应又无条件额外加一份FP32 master。本书1202已有状态分类，1211的新问题是**哪个rank在什么阶段持有哪一份**，不再复述所有dtype位宽。[论文§3–5](https://arxiv.org/pdf/1910.02054v3)、[固定教程精度段](https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/intermediate_source/FSDP_tutorial.rst#L166-L211)

还需另列：激活/保存张量、通信输入输出、padding、预取、allocator缓存、CPU pinned memory等。ZeRO-R的激活分片、重计算、卸载、融合buffer/碎片处理是另一些机制；stage3或`fully_shard`不会自动将所有激活均分。表中“总计”只总计指定模型状态。

## 3. 谁持有完整参数：单位是通信组，而非自动等于一层

固定`fully_shard`先处理子层，再处理root。已被子调用管理的参数不会再加入root组；root管理剩余参数。每次调用定义一个通信组，组内参数可打包一次聚集、一次梯度归约。因此“对整个模型只调用一次”通常仍有分片的静态状态，但计算前会聚齐一个很大的组，失去逐层释放的主要优势。反过来切得极碎会增加小消息/调度开销，没有不依赖机器的最佳粒度。

固定2.8主函数和lazy初始化的默认行为：`reshard_after_forward=None`使非root组在前向后重分片，**root组前向后默认保持unsharded**，因为它接下来就进入反向。显式True/False改变驻留时间；整型选项是在较小子mesh中保留较少副本的另一个折中，本轮不设计该多维路径。不可把“每一层前向后都释放”写成所有默认调用的无条件事实。[主合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fully_shard.py#L80-L250)、[root设置](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_state.py#L153-L201)

一个默认重分片的子组，其逻辑顺序为：本地参数片→前向前all-gather→本地前向→释放全量参数→反向前all-gather→计算梯度→参数回分片、梯度reduce-scatter→owner更新。这里的参数释放与梯度归约不是同一动作，源码中可先reshard参数，再用保存的梯度引用完成RS。

FSDP2默认保留逐参数DTensor的global shape/placements；dim0尾片按通信需要padding，有效本地值又是较小视图。非零轴分片的当前合同要求整除。注册参数的`numel`、有效local numel、底层padding存储和AG缓冲区不能混成一个数。[初始化](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L258-L393)

聚集实现还有copy-in/flat output/各参数copy-out和事件持有期：隐式前向预取可保留上次all-gather结果，等下一次copy-out后才回收。仅把“当前层完整参数大小”加上静态分片，并非精确PyTorch内存峰值公式。CPU排队足够快、stream依赖合适时才可能重叠；预取更远能增加同时活跃的参数组。1203的带宽下界和1204的实测方法可解释取舍，本轮不制造时间曲线。[聚集与copy-out](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py#L164-L372)、[生命周期](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L243-L510)

## 4. 通信账：元素、字节和时间分开

承接1209环形模型：若全量载荷有 \(M\) 个同dtype元素，一个rank的**发送**元素数，RS或AG各为 \((P-1)M/P\)，all-reduce为 \(2(P-1)M/P\)。接收另有同样多；若定义收发总和要再乘2。组内全体发送量还要乘 \(P\)。不把这些口径混称“通信量”。

论文的stage1/2约 \(2\Psi\)、stage3约 \(3\Psi\)，是同一通信模型下的近似：前者RS梯度+AG更新参数，后者参数前向AG+参数反向AG+梯度RS。若全部组使用同样的reshard策略、参数和梯度dtype字节宽分别为 \(b_p,b_g\)，更明确的每rank发送字节为：

\[
C_{1/2}=\frac{P-1}{P}\Psi(b_g+b_p),\qquad
C_3=\frac{P-1}{P}\Psi(b_g+2b_p).
\]

只有 \(b_p=b_g\) 且上述调用次数成立，比值才是1.5。root保留、梯度累积、其它调度会改变次数；延迟、拓扑和重叠决定时间，1.5倍字节不是1.5倍训练时间。论文§8讨论增batch减少通信，需按固定训练token量理解，并非每step参数载荷随batch变小。[论文§7–8](https://arxiv.org/pdf/1910.02054v3)

梯度数学语义仍继承1210：普通平均是 \(P^{-1}\sum_r g_r\)，全局有效token均值的分母要由任务定义。FSDP2源码默认除数为数据并行组大小；具体实现可用AVG，或SUM加前后除法，FP16分支还拆分除数减小中间溢出风险。公共自定义除数/通信钩子能改变合同。因此教材可以说“默认数学平均”，不能把每条路径都说成“必然调用SUM再最后除P”，更不能因为状态分片就忘记不等token数的 \(P/N\) 缩放。[除数实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py#L605-L661)

`set_requires_gradient_sync(False)`停止梯度同步，并不自动停止参数聚集；已有完整梯度可能暂存以累积，内存增加。参数是否反向后保留另有开关。这里无需再展开1210的完整no_sync教程，但要防止读者以为“不同步梯度等于本轮没有通信”。

## 5. 初值与共享参数不能只靠名字猜

FSDP2不提供DDP同样的初始化广播承诺。各rank的逻辑完整初值必须由应用保证一致，例如确定性构造或匹配的分布式加载；不能让各rank分别随机初始化，然后只保留自己的片，便称已与一份预定全量模型等价。优化器在分片后创建，以引用实际被管理的参数。教程FSDP1迁移表明确将`sync_module_states`责任移到其它接口，不是新参数名称。[固定教程迁移](https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/intermediate_source/FSDP_tutorial.rst#L329-L411)

词嵌入与输出头若共享同一个 \(E\)，参数标量只计一次，优化器也只更新一次；两条使用路径产生的梯度贡献相加。FSDP2按Parameter身份收集共享位置，切换分片/完整表示时向这些位置放同一个Parameter。固定实验仅把两个别名留在同一个root管理组，不推广到任意跨组共享。值相同的两份列表/两个Parameter不代表tied关系；checkpoint须记下别名并在新对象里重建/核身份。[共享收集](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L712-L740)、[共享替换](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L591-L598)

## 6. Offload 节省设备驻留，但增加别的账

本节继承协作记录中完整API/方法阅读，主研究只补读reading表内的交叉选段。CPUOffloadPolicy使分片参数、分片梯度及optimizer状态位于CPU，并在CPU执行step；完整计算参数仍需在设备上聚集。先搬本地片H2D，再做rank间AG，这两段不是同一种链路。梯度归约后D2H也要等到可供CPU step使用。

固定实现默认pin参数/梯度；新梯度且启用pin时可用异步D2H，已有CPU梯度需要累加时该分支选择阻塞复制，finalize还会等记录的offload event。pinning占CPU资源，异步不等于数据已经可读；不能把FSDP1旧限制直接当FSDP2当前行为。容量可以改善，吞吐可能下降，也可能因允许更合适的batch而改善；本轮没有数据可定量判断。[策略](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_api.py#L58-L75)、[归约/搬运](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py#L375-L568)

原ZeRO论文的CPU卸载实验主要是ZeRO-R激活checkpoint卸载，不用它给当前CPUOffloadPolicy背书。论文图3的“超线性”也伴随local/global batch变化；图6–8和AE表的配置不同，不能制作一张控制所有变量不变的自测式对照曲线。论文表4/表5部分hidden size与附录图号不一致已在台账保留，本轮不引用这些矛盾配置重建实验。

## 7. 保存的三件事：表示、聚齐、落盘

`model.state_dict()`是对象状态表示，不是自动完整普通Tensor，也不是不可变快照，更不代表文件已经落盘。FSDP2正常参数是DTensor；其state dict hooks先回到分片状态。默认分片字典保留布局；`full_state_dict=True`把placements转换为Replicate，需要所有相关rank参加聚集；加`cpu_offload=True`可以只让rank0最终持有全量CPU字典，但不能推导其它rank没有参与或没有设备暂存。[状态选项](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L92-L137)

固定教程273–281及315–323两段代码的`torch.save`位于rank判断之外；若所有rank照抄写同一路径，非root空字典和root全量字典可能竞争。教材应将**所有rank参加收集**和**一个指定writer写普通全量文件**明确分开。本研究不执行该竞争来证明某一种失败结果。

同步DCP按每rank本地分片存取，读取时可按目标布局重分片，但目标对象/存储要先准备，key集合和后续加载步骤要匹配。普通全量加载、分片DCP加载是两条不同流程，不是把一个普通tensor塞进任意DTensor即可。版本兼容、异步保存、磁盘故障一致性都不能从此推得。`StateDictOptions.cpu_offload`仅是保存/加载表示选项，不是训练offload开关。[2.8同步DCP合同](https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html)

两个应留给实现者的窄边界，详见协作笔记及固定行号：

- `get_optimizer_state_dict/get_state_dict`遇到尚未初始化的optimizer状态，可能经helper临时零lr执行step来建立状态；它不是所有情况下纯只读的观测接口。本设计预置非零step/moments并且不调用该API。
- `set_state_dict`组合入口用空模型字典推导`optim_only`；不能无条件推荐“rank0给全量，其余rank给空模型字典，直接调用组合入口”。模型全量恢复可说明独立`set_model_state_dict`合同；组合入口需要具体目标模板验证。本轮静态指出路径，不虚构报错或hang实测。

一次可恢复训练边界至少要覆盖模型、优化器、计步/调度、数据位置与随机性；若在累积中间保存，还要处理梯度与窗口位置。1211的最小模拟只在一次owner更新完成后保存，并核相同2片布局/别名的状态往返；它不证明改变world size、DCP实测、下一训练轨迹一致或故障后自动恢复。

## 8. 给后续写作的取舍

新手问题顺序宜为：为什么不保存重复统计→三个阶段分别少存什么→临时聚齐仍会形成峰值→一份共享参数不能数两遍→搬CPU的代价→保存时谁参加、谁写。先用13个唯一标量的逻辑fixture看所有坐标，再回到真实GPU条件。1202已经讲对象状态、1203已讲带宽、1209/1210已讲原语和全局均值，这里只连接它们，不重演定义。

采用的真实原文性能只可标为历史论文结果及其条件，不放入本项目实测表。最小实验和GPU验证边界在design文件；本包没有Lab、实际更新、通信或checkpoint结果。未读边界包括完整DeepSpeed/FSDP1、HSDP、TP/PP/EP、编译/量化扩展、底层DTensor、DCP planner/存储格式/async。不得从“调用了某个helper”扩写成已审该整套系统。

# 1210：两份数据怎样合成一次正确的模型更新

2026-09-20。一手资料研究笔记，非正式章节、实验结果或多卡性能复现。2020 DDP论文14页及所有图表已读；实现依据PyTorch2.8固定提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7` 的限定选段，精确范围见reading。1209的原语/异步合同已继承，不重复讲六原语。

## 1. 两个学习助手副本，先站在同一个起点

一个进程处理“春天到了”，另一个处理“今天下雨”。它们各有完整词表、参数和优化器，读不同数据，分别求梯度，再合成同一份梯度，各自更新。DDP负责梯度同步，不替读者分数据，也不替他们统一学习率、优化器状态或是否执行step。

设两个副本原参数相同为θ，拿到相同梯度g，使用相同SGD学习率η，则都到θ−ηg。换成Adam，还要有相同的一阶/二阶矩、step计数及其他超参数；仅把参数广播一样，不能修复两个不一样的优化器历史。随机优化器或不一致的溢出/跳步决策也会破坏同步假设。参数更新后的相等是这些条件的结果，不是DDP每步重新广播参数把错误抹掉。

固定2.8默认 `init_sync=True` 会验证形状并同步参数、按 `broadcast_buffers` 决定同步buffer。常规训练再平均梯度，而非每步广播所有参数。类文档的“parameters are never broadcast”应放在常规迭代语境，不能拿来否认初始化；`join`结束也有特别的最终模型同步。buffer广播不是梯度归约，更不是把各rank BatchNorm局部统计合成全局batch统计。

证据：论文p2–7；[DDP类文档/参数](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/parallel/distributed.py#L326)、构造842–854；[同步辅助](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/utils.py#L284)。`init_sync=False`把一致初值责任交给调用者，不是免除这个条件。

## 2. 通信平均的是rank，训练目标可能平均的是token

把本次更新窗口内rank r的有效目标数记为n_r，逐token损失之和记为S_r(θ)，参与rank数为P，总目标数N=Σ_r n_r。我们要优化的是：

\[
L(\theta)=\frac{\sum_r S_r(\theta)}{N},\qquad N>0.
\]

这里mask/计数来自固定数据，不依赖θ。目标是按有效token平均；按句子平均或带权任务另有分母，不应混成默认正确答案。DDP默认路径对各rank传来的梯度作平均，故各rank应反向传播：

\[
L_r^{\mathrm{backward}}=\frac{P}{N}S_r,
\qquad
\frac1P\sum_r\nabla L_r^{\mathrm{backward}}
=\nabla L.
\]

若现成loss给局部均值S_r/n_r，且n_r>0，应乘P n_r/N。只有每rank的n_r相等时，直接平均局部均值才得到全局token均值。DDP不会从梯度形状推断有效token数；两个rank的梯度张量形状必须匹配，其局部样本数却可以不同。

纸面假设例：两个rank有效数为1、3，某一参数的梯度总和为2、12。全局token梯度是14/4=3.5；局部均值再平均是(2+4)/2=3。使用P/N=1/2把局部梯度和先变成1、6，再由DDP平均得到3.5。这些数字是解析示例，不是模型日志。

如果优化的是全局**损失总和**而非均值，各rank可反向P S_r，使DDP平均后得到Σ∇S_r。直接对局部总和反向则得到全局和的1/P。额外正则项也要分别推导：若目标是全局token均值加λR(θ)，可令本地loss为P S_r/N+λR；不要把正则也无意乘进token归一系数。

固定2.8常规C++ Reducer在写入bucket时先除group size，再走SUM all-reduce，数学上是平均；浮点“先除后加”与“先加后除”不要求逐位相同。[reducer.cpp355–442、545–560、940–995](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/reducer.cpp#L355)，[默认SUM hook](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/default_comm_hooks.cpp#L46)。这个公式明确限定无自定义通信hook、固定组、未使用改变除数的join。自定义hook负责自己的归约与除数，DDP不会替它再预除P（Python源1969–1971）。

## 3. 零有效目标也不能让一个rank消失

若n_r=0，局部均值未定义，但局部损失**总和**是0。该rank仍参与分母SUM与匹配的DDP前向/反向。可用固定dummy输入通过模型，让有限逐token损失乘全零mask再求和，得到与模型计算图相连的零损失。不能用脱离模型的独立0张量或直接跳过backward来假装贡献0；那不会产生同样的DDP hook协议。所有参数图都参与的固定小模型可得到真实的零局部梯度。

如果全组N=0，各rank应在同一次分母归约后作相同决策，停止本次更新，不除0、不step。零梯度的step也未必等于不更新：权重衰减或优化器状态仍可能变化。空rank不等于数据已经耗尽并退出循环；前者仍执行相同次数，后者可能需要 `join` 等另一协议。

固定2.8 `join`文档1747–1851说明默认可按初始world size除，也可按仍活跃rank数除。这仍不是自动按有效token数加权。自定义分母all-reduce属于DDP以外的collective；join不会自动替已退出rank补上它。官方因此要求存在额外collective时启用早停报错策略。初次实验保持两个rank均参与，不使用join。另不能把join最后参数相同推广成每rank优化器历史都已自动一致。

## 4. no_sync先积累，再做一次共同更新

一次全局更新分成K个微批时，N应覆盖整个更新窗口的全部rank/微批，而不是每轮各算一个不同分母。每个局部微批都反向P S_{r,k}/N，前K−1个微批的**forward及backward**置于 `no_sync()` 内，最后一个在外面同步。窗口开始清梯度，窗口中不step也不清掉前面贡献，最后才更新一次。

只有每rank每微批有效数都相等时，“每个微批均值除K”才是这套公式的简写。不等token或含空微批时应保留损失总和与窗口分母。比较全批更新还要排除会依赖微批划分的BatchNorm、随机dropout等差别；数学加法可交换，不表示随机前向轨迹自动相同。梯度裁剪是非线性的，应在完整同步/反缩放后按目标做，不能先各rank裁剪就称等价。

源码 `distributed.py:1423–1450` 是完整no_sync上下文，明确forward必须在里面。它设置 `require_backward_grad_sync`；`1503–1640`根据此状态准备Reducer并控制后续buffer同步。[固定no_sync](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/parallel/distributed.py#L1423)。因此它不是“任何通信都禁止”的上下文：构造同步、进入时可能的buffer同步、自写计数all-reduce等另有来源。

2020论文p6的no_sync示例在窗口末才step；p9–10的少同步实验改变了累积窗口和优化行为，且大batch/lr案例出现loss恶化，不能摘成“跳过同步免费且总不影响收敛”。

## 5. 梯度桶是打包与时机的折中

把每个小梯度立即单独发送，容易让启动成本占主导；等所有梯度合成一个巨包，又让通信错过与反向计算重叠的机会。bucket把多个梯度放在相同device/dtype的连续通信缓冲区。一桶所有内容准备好后才有资格发出，但还必须等待前序桶，确保不同rank归约的是同一组参数。

论文图3正好展示了“ready顺序不同”会错配。固定2.8的 `mark_bucket_ready`1046–1069仍按 `next_bucket_` 顺序推进；finalize_backward1658–1720等待future并写回。所谓异步不取消更新前的依赖；CUDA等待语义继承1209，不把CPU返回当设备全部空闲。

2.8默认桶上限是25 **MiB**（Python554–559、810–817），不是按参数张量数等分。更关键的是，普通 `find_unused_parameters=False` 或static_graph路径第一轮先用很大的上限（1168–1198），随后可按实际梯度就绪顺序重建并从rank0同步映射（Reducer1866–1942）。所以“一次更新的小模型”不提供成熟多桶重叠的证据；不能要求第一步就展示25MiB最优或拿它测试bucket调优性能。

`gradient_as_bucket_view=True`改变梯度与桶的别名/复制关系，文档说明第一轮之后再看节省；不等于分片参数/优化器。首个等价实验关闭它，避免把1202的内存别名实验再演一遍。DDP仍复制完整模型、梯度和本地优化器状态，主要分开的是数据与对应激活负载。

编译、动态未用参数、通信压缩会改变路径。`skip_all_reduce_unused_params`要求未用集合各rank一致且全程不变；首个实验不采用这些分支，不为涵盖它们扩大DDP源码审计。

## 6. sampler补的是索引，不是“无效PAD样本”

`DistributedSampler`不会改模型，它决定某个rank读哪些数据项。固定版本假设dataset长度与顺序稳定，各rank同seed/epoch产生同一全局排列，再按rank跨步取索引。`drop_last=False`为了整除rank数，会复制排列前缀；这复制的是有效训练样本，不自动附带loss mask=0。

纸面取5条数据、P=2、shuffle=False：补齐后为 `[0,1,2,3,4,0]`，rank0拿 `[0,2,4]`，rank1拿 `[1,3,0]`；数据0重复。sampler的drop_last=True先截成 `[0,1,2,3]`，各拿2条，数据4本轮不出现。这是equal-step折中，不能同时宣称每条恰用一次。

DataLoader的drop_last是下一层：以本rank采样序列组成batch，再丢不满的最后一批；与sampler为world size整除而截尾的含义不同。训练目标或评测若要求原数据每条只计一次，需显式处理重复权重/全局ID去重/数据分配，不能直接把每rank平均loss再平均。

`set_epoch(e)`应在创建该epoch的iterator之前调用。相同seed而不变epoch会重用相同shuffle次序；不同rank随意用不同seed反而破坏共同排列的切片关系。它也不会替DataLoader预取队列、dataset随机变换或已消费游标做检查点。

证据：[DistributedSampler全150行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/data/distributed.py)、[BatchSampler285–348](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/data/sampler.py#L285)、DataLoader类文档135–228。

## 7. 保存一个模型与恢复分布式训练不是同一份信息

正常同步更新边界，若模型/优化器状态确实一致，可由一个rank保存公共参数与优化器状态；恢复时所有rank需加载同一版本，设备映射明确，DDP wrapper的`module.`前缀也须处理。推荐保存底层module的state_dict以免前缀混淆。DDP构造广播参数不会广播你另外建立的优化器历史。

还需要保存全局更新号、scheduler/scaler、dataset与采样身份、sampler seed/epoch、各rank已消费游标，以及影响之后行为的各rank RNG状态。DataLoader预取使“已经请求多少”不一定等于“训练已经消费多少”；首个设计不用worker预取。若在no_sync窗口中间保存，已积累grad、窗口分母、哪些微批完成及各rank局部状态都不同，不能只从rank0权重恢复；本章只设计完整更新边界保存，不新开半窗口恢复实验。

动态buffer可能不等，rank0模型检查点是约定来源，不代表所有rank buffer/数据状态都天然一致。采样补齐/丢弃与world size改变也会改变恢复后的数据流；本设计固定world size=2，不承诺弹性恢复。

## 8. 论文与现实结果之间保留什么边界

2020论文用V100、ResNet50/BERT、独占32卡与共享最多256卡，桶大小、后端、硬件/拥塞条件都影响结果；图2另用双Quadro GP100，其CPU/GPU路径也不同。每步更慢与总体吞吐更高可同时发生，弱扩展/global batch变化不能冒称固定训练目标更快收敛。论文NIC单位和相关工作引文疑点留阅读维护，不在教材搬成未经核实的参数。

初次真实2rank CPU实验只验证通信参与、梯度/参数等价、目标分母和no_sync累积。无计时，无CPU“GPU带宽”，不宣称证明backward与通信真实重叠。GPU性能若未来开展，须另用固定较大decoder、稳定轮次、真实trace/多rank最慢步与完整调用预算；本轮不把研究变成自动调优或训练项目。

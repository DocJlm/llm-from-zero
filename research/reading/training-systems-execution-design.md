# 1201—1202共享观察实验：沿一次更新看计算与存储

2026-09-20，root预先设计。尚未运行此实验，没有新的训练结果或显存测量。拟使用Lab66；先完成PyTorch来源和静态设计审查，再实现。课程章节顺序等待本编详细设计交接，本文不登记成成稿。

## 这个观察解决什么问题

前文已经会算loss、梯度和参数字节，也会累积microbatch。此处跟着同一decoder走过建模、前向、反向、更新、清梯度和第二轮，观察哪些对象出现、哪些还在，以及多个Tensor是否其实共用同一份数据。

不再用两次训练步证明模型能力进步；不比较CPU/GPU速度。CPU可以检查张量形状、状态和别名，CUDA内存曲线属于另列的设备实验设计，不能从CPU的这些数字虚构出来。

## 固定复用与输入

只导入已有 `labs/28-transformer-block/decoder.py` 的定义，不调用其run/main或修改旧Lab。root本次完整读文件271行，固定SHA256 `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。

使用其默认Config：词表7、位置容量8、宽8、两头、每头4维、FFN32、两层、pre-LayerNorm、GELU、带bias投影、输入输出表不绑定、没有dropout；CPU float64，PyTorch2.8.0+cpu/Python3.12，单线程、确定性算法。两臂各自在构造前固定默认dtype=torch.float32、初始化seed20261201；原构造器先以默认FP32建层/初始化，再转FP64，不把它说成原生FP64随机初始化。

直接复用它公开写出的两条符号例子：`[0,1,3,4,6]`、`[0,2,3,4,6]`。输入各前四项，目标各后四项，B=2、T=4、8个有效目标，没有PAD/筛选/采样。这是已经用过的教学数据，不命名为新的留出评测。每臂两步都用同一批，累计16个目标呈现，两臂共32个呈现；仍是同一批8个目标位置，不等于32条新数据。

两次AdamW更新，lr0.001、betas(0.9,0.95)、eps1e-8、weight_decay0、foreach=False、fused=False、amsgrad=False、capturable=False；无裁剪、scheduler、混合精度或累积。正常分支与加观察hook分支各两步，从逐值相同的初始化开始。总预算4次前向、4次backward、4次optimizer.step，没有额外验证生成。只比较观察是否改变计算结果，不挑seed或训练步数。

## 手算期待与待观察量

参数按原实现：输入表56，位置表64，每层attention288、FFN552、两份LayerNorm共32，因此每层872，两层1744；最后LayerNorm16、独立输出表56。合计1936个参数、29个Parameter对象。不得把每个参数对象的Adam step标量当成1936个step。

FP64权重载荷15488字节。全部有grad后另15488字节；两个FP64矩状态合30976字节。因此权重+梯度+两矩的已知数组合61952字节，29份step标量依实际官方初始化dtype单列。该总数不含输入/标签、布尔mask缓冲、激活、Python对象、分配器或运算临时存储，不称进程峰值。

两个因果mask缓冲各8×8个bool，合128字节。它们虽不随persistent state_dict保存，运行中仍存在。输入和目标各2×4个int64，实际clone分别持有存储，各64字节。位置索引[T]和位置embedding[T,C]在前向产生；与[B,T,C]的token embedding相加使用广播，没有显式expand位置索引。按实际存储别名记录，不先假设每种形状都分配一份新数据。

主要形状：输入/目标[2,4]、embedding与残差流[2,4,8]、融合QKV投影[2,4,24]、每份Q/K/V视图[2,2,4,4]、每头分数[2,2,4,4]、FFN中间[2,4,32]、logits[2,4,7]。模块边界形状用forward hook观察；Q/K/V视图、scores等functional中间形状从当前源码推导，明确标注，不能声称普通module hook逐一观测了它们。这些逐步形状能解释工作量；它们的字节之和不是总显存峰值。

只给确定能由定义推出的断言；saved tensor槽数、唯一存储容量、具体loss/梯度等由一次固定执行记录，不为贴合预想值而改实现。没有准确率、困惑度泛化或tokens/s目标。

## 观察方法与干扰边界

1. 在每个阶段边界记录参数/梯度/优化器张量的dtype、shape、numel、storage容量和稳定的本轮对象编号。整数地址只作当前进程同一时刻别名判定，不作跨进程身份或跨时刻复用证明。
2. forward hooks仅保存标量元信息，不把输出Tensor追加到外部长列表，避免为了观察反而延长激活生命周期。
3. saved_tensors_hooks包住model前向和language_loss构图，退出context后才执行backward。pack返回`t.detach()`，外部仅保存元信息及对此返回对象的weakref；unpack返回autograd持有的packed对象。不把原Tensor放进闭包/报告收集器，不从Python对象id推断独立storage。
4. 区分本次构图历史中每个保存槽的逻辑载荷，与某一检查点仍能经这些packed弱引用访问到的存储集合。后者只在同一检查点临时解引用、按(device,storage.data_ptr,nbytes)去重并立即释放局部引用；可能包括权重和输入，不能再机械加权重，也不叫全部活跃量或纯激活占用。weakref失效只说明这个包装对象不可达，不能证明所有storage别名已经释放；不跨时刻用旧地址去重。统计函数不返回Tensor或storage对象，最后循环变量也不得泄漏到下一阶段。
5. 常规backward的默认retain_graph=False可能释放所保存的资源，但logits、loss、模型参数及其他仍有引用的对象不会全部消失。此实验不承诺用hook事件追踪所有内部释放或完整瞬时峰值，不使用__del__时序作数学结果。
6. 记录第一轮前向时optimizer.state为空，第一轮step后状态出现，清grad以后矩状态仍在；第二轮前向有旧矩状态同时驻留。观察state使用`state.get(p)`，不通过defaultdict下标偷偷插入空状态。默认FP32下29份step应按官方初始化单列116字节，不由参数FP64推导step类型。
7. 两臂初始化及每次更新前使用`zero_grad(set_to_none=True)`；阶段为initialized、forward_and_loss、backward、optimizer_step、zero_grad、drop_outputs。logits/loss在zero_grad检查点仍保留，然后明确del后再记录drop_outputs。对照用的值快照转为普通Python数值，不让额外Tensor副本混入被观察模型对象集合。只对选定对象记账，绝不称整个进程内存。
8. 与无hook分支比较两步loss、梯度、参数和optimizer状态，只证明这个输入及这两次更新的数值行为没有改变；不能由此证明hook不改变对象生命周期、内存峰值或耗时。本轮没有性能计时，也不触发CUDA上下文。

以上3—8为执行前静态审读后确定的合同。旧初稿已在Git `b2870d1`保存，没有模型执行后更换口径。官方依据和独立设计审查各自另记；最终采集器实现仍要核对是否符合这些约定。

## 检查与保存

必要检查为：源版本/输入与初值一致；独立参数/缓冲字节手算；模块形状；保存槽和底层storage别名解释；首步状态延迟出现；清grad与状态保留；两步有/无hook计算一致；日志只含可JSON化元信息；保存结果身份与已有目录拒绝覆盖。方法本身存在差异时保留失败，修复和额外执行次数单列，不假称一次成功。

输出包括固定配置/数据、源码SHA、运行环境、两分支逐阶段元信息、每步完整loss/梯度/参数比较和必要CPU状态快照、检查结果及执行成本。输出目录新建；实际异常记录已经完成的阶段和调用计数，不承诺进程被强杀时仍能保存所有内存数组。标准库校验保存字节不重跑训练；是否需要独立数学比较由审读发现决定，不把每份报告重复跑成“更多验证”。

后续CUDA设计另给：相同模型/输入语义、fresh process、预热与计量范围、同步点、allocated/reserved各自峰值、原始trace、PyTorch/CUDA/硬件条件。若没有GPU实测就只交设计与命令，不填示意曲线假装测量。本轮未安装或运行GPU依赖。

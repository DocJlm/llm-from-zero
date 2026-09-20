# 1205/1206 接口依据：精度、更新状态与重计算

研究完成；不是已运行实验。固定 PyTorch 2.8 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`，采用范围见 `training-systems-amp-checkpoint-reading.md`，完整文件身份见 acquisition/freeze。没有执行 Torch、GPU、模型、上游测试或 benchmark。以下引用固定源码，不把稳定网页未来更新混入本版。

## 1. 开 autocast 后，究竟什么变了

假设一个线性层的参数最初是 FP32。打开 `torch.amp.autocast("cuda", dtype=torch.float16)`，允许特定算子用 FP16 运算，不会把这个参数对象永久改成 FP16。离开上下文后，已经产出的低精度 tensor 也不会自动变回 FP32。后面的算子如果要求另一种 dtype，要按需要显式转换。

需要分开四本账：

| 对象 | 本轮接口能支持的结论 | 不能直接推出的结论 |
|---|---|---|
| 模型参数的常驻 dtype | 来自模型的创建与显式转换；autocast 上下文负责状态选择 | 开 autocast 就把全部参数存储减半 |
| 某次运算的输入/输出 dtype | 由后端算子规则、输入类型和显式 dtype 决定 | 上下文里的所有运算都是半精度 |
| 中间梯度与叶参数 `.grad` | 低精度前向的对应反向涉及该精度；FP32 叶参数梯度不能笼统称为 FP16 | backward 在上下文外，所以所有中间反向都是 FP32 |
| FP32 主权重、优化器状态 | 取决于训练实现如何保存参数和优化器状态 | autocast/GradScaler 自动作出一套独立 FP32 主权重 |

`autocast` 进入时保存原状态、设置启用标志和 dtype；退出时恢复状态。嵌套最外层退出会清理权重缓存。这种缓存可能持有转换后的权重，不能把“没有永久转换参数”说成“从来不产生权重副本”。具体 cast 内核和缓存分配量未在本轮读到，也未测量。[autocast 类与状态操作](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/autocast_mode.py#L50-L425)

该版默认 CUDA autocast dtype 为 FP16、CPU 为 BF16，但使用时宜显式写出预期精度。CPU 也有 FP16 的允许类型，不能由接口接受 dtype 推出机器有高效硬件实现。`is_autocast_available` 只说明该设备类型的 autocast 支持，不是整套训练在某张卡上可用或更快的证明。

CUDA 的矩阵乘、线性层等在符合条件时可转 FP16；交叉熵、若干归约/归一化等有 FP32 规则。规则还区分 CPU、CUDA。原地操作、带 `out=` 的调用、显式 dtype、float64/非浮点张量有各自边界；未列出的操作也不是自动统一变 FP32，可能受输入 dtype 和普通类型提升影响。[算子资格与 CUDA 表](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/amp.md#L157-L310)

想强制一段用 FP32，不能只在仍启用 autocast 的子域写 `x.float()`，随后让矩阵乘再次自动降精度。应在该子域禁用 autocast，并将来自外层的低精度输入显式转成 FP32。上下文状态是线程局部的，新线程不能想当然继承。[嵌套和线程说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/autocast_mode.py#L176-L217)

这里与上一轮原论文的衔接是：Micikevicius 等人的 FP16 工作权重＋FP32 主权重是一个具体训练方案；PyTorch autocast 是运算精度管理接口。两者可实现相近目标，但不能用论文中的每参数字节数直接套算当前 API 的全部内存。

## 2. loss scaling 先改变反向数值，再在更新前撤销

令原损失为 L，正的缩放因子为 S。理想精确算术下：

\[
\nabla_\theta (SL)=S\nabla_\theta L,
\qquad (S\nabla_\theta L)/S=\nabla_\theta L.
\]

它希望让反向传播中的小梯度暂时落在可表示范围内。等梯度已经下溢成零，再对最后 `.grad` 乘 S，无法找回丢失信息。另一方面，S 过大可能溢出。BF16 与 FP16 的指数范围不同，不能把“BF16 训练过的模型”直接当作适合 FP16 的模型；官方文档特别指出有些 BF16 预训练模型会超出 FP16 的 65504 上限，scaler 的 scale 甚至可以小于 1，不能强行限制至少为 1。[精度与 scaling 说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/amp.md#L113-L155)

固定源码的普通、非自定义 AMP optimizer 路径如下：

1. `scaler.scale(loss)` 把损失乘以当前 S；首次使用才创建 scale 和增长计数 tensor。
2. 反向完成整个累积窗口。
3. `scaler.unscale_(optimizer)` 将这个 optimizer 的梯度除以 S，并记录各设备是否出现 inf/NaN。需要裁剪时先显式做这一步；否则 `scaler.step` 可以代做。
4. `scaler.step(optimizer)` 使用已记录结果，决定是否调用普通 `optimizer.step()`。
5. 所有参与本次迭代的 optimizer 都完成上述调用后，调用一次 `scaler.update()`。正常路径根据非有限值记录缩小 S，或经过规定次数的连续成功后增大 S；随后清空本轮各 optimizer 的状态。

源码用 READY、UNSCALED、STEPPED 防止重复反缩放、重复 step。**STEPPED 表示本轮 `scaler.step` 已处理，不等于 optimizer 更新一定执行。** `step` 返回的是 optimizer 本身的返回值，普通 optimizer 常返回 None；成功和跳过都可能是 None，不能写 `if scaler.step(...) is not None` 判断成功。[unscale/普通 step](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/grad_scaler.py#L291-L469)

反缩放检查只处理 optimizer 拥有且存在 `.grad` 的参数。普通路径拒绝 FP16 `.grad`；这与“中间反向可以涉及 FP16”不是一回事，也说明不能先把整个模型 `.half()` 再机械套用此流程。Sparse gradient 可能在 coalesce 后替换对象，不宜依赖一直持有的旧 `.grad` 引用。[分组与检查](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/grad_scaler.py#L238-L289)

需要明确检查发生在哪一刻：显式 `unscale_` 后，普通 `step` 看到 UNSCALED 就不再反缩放或重新扫描。若用户在其后随意把原本有限的梯度改成 NaN，这次 step 没有额外保证帮其发现；若原先记录了非有限值，随后把梯度改回有限，也不会抹掉已有跳过记录。课程只教标准反缩放→裁剪→step 顺序，额外梯度变换必须自己定义并检查其边界。不能把 GradScaler 描述成训练全过程的通用异常保护器。

自定义/fused optimizer 可以走 `_step_supports_amp_scaling` 分支：Python 层直接调用 optimizer，并传递缩放和 found_inf 信息，由该实现处理。观察到 Python `optimizer.step` 被调用，此时也未必代表应用了更新。本轮读过这段分支以界定范围，没有审查这些 optimizer 的内部实现。[特殊 optimizer 协议](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/grad_scaler.py#L410-L454)

## 3. 累积的分母与 scale 必须各自一致

一个完整更新中，microbatch j 的有效目标损失总和记为 H_j，整次更新有效目标总数为 N。相应梯度应为：

\[
g=\sum_j \nabla_\theta(H_j/N).
\]

在整个累积窗口保持同一个 S，可逐份反向 `S H_j/N`，最后得到 Sg，再统一反缩放。不同 microbatch 用不同 S，则留下的是 `S_1 g_1+S_2 g_2+…`，最后除一个 S 无法还原 g。累积中途既不能 update scale，也不能先反缩放一部分，再继续往同一 `.grad` 加缩放梯度。反缩放每个 optimizer 每次更新最多一次，并应等其全部梯度累积完。[完整累积合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/amp_examples.rst#L114-L155)

官方例子用固定 `iters_to_accumulate` 平均各份损失；迁移到本书的不等有效目标数时，要保留本书自己的 sum/N 分母，而不是复制平均次数就以为预算相同。loss scaling 的 S 与归约分母 N 是两个独立概念。

裁剪顺序可用纸笔说明。原梯度 `(3,4)` 的范数为 5，目标范数上限为 1，S=8：先反缩放，再按理想范数裁剪得到 `(0.6,0.8)`；先把 `(24,32)` 裁成范数 1，再除 8，只剩 `(0.075,0.1)`。这是忽略实现 epsilon 的数学例子，不是调用 `clip_grad_norm_` 得到的浮点实测。

## 4. scheduler 跟的是哪一个时钟

GradScaler 不调用 scheduler。固定 LRScheduler 基类只跟着用户调用 `scheduler.step()` 推进内部位置并改写参数组学习率。它会提醒部分错误调用顺序，却不会逐次查询 GradScaler 是否跳过更新；构造函数还会做一次初始化 step，不能简单把其 `_step_count` 当实际参数更新次数。[scheduler 基类](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/lr_scheduler.py#L82-L224)

因此设计新实验时，必须先选时钟：

- 若学习率按**成功执行的优化器更新**安排，overflow 跳过时不推进该 scheduler。
- 若配方明确按已处理 token、尝试次数或 epoch 安排，即使跳过也可能继续推进；它是另一套预先定义的算法，而不是“任何 skip 都一定不能推进”。
- 两个 optimizer 可能一个执行、另一个跳过。共享 scaler 的 `update` 汇总溢出，不能靠一个全局 scale 变化给两个 scheduler 同时下结论。[多 optimizer 示例](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/amp_examples.rst#L241-L283)

有些配方比较 `get_scale()` 前后判断溢出。对普通单 optimizer、正常动态 update、有效正有限 scale、无手工覆盖和特殊缩放路径，可利用该协议判断；但这不是公共的通用 did_update 返回值，更不能无条件推广给多个 optimizer 或自定义 optimizer。`get_scale()` 还可能产生 CPU/GPU 同步。本书更适合先讲“明确记录本次是否应用优化器更新”的状态要求；未来若实现观测机制，应限定普通 optimizer，不能把参数字节是否改变当成功标志——零梯度/舍入等也可能让成功调用未改变参数。

## 5. 保存 scaler 不等于保存训练

固定 `state_dict()` 只含 scale、growth_factor、backoff_factor、growth_interval、`_growth_tracker` 五项；禁用 scaler 时为空字典。文档要求在本次 `update()` 之后保存。它没有包含尚未完成的每个 optimizer 状态、累积 `.grad`、样本游标或 RNG。[状态保存与恢复](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/grad_scaler.py#L607-L677)

最容易教清楚的完整边界仍是：整次梯度累积结束，step/skip 已知，scaler update 完成，按预先约定推进 scheduler，清零梯度，再保存。模型、optimizer、scaler、scheduler、已尝试/已应用更新数、有效目标数、RNG、数据游标、配置和来源身份需要一起保存。构造新对象可能初始化 scheduler 或消耗 RNG，恢复必须在构造之后装载完整状态，并核对恢复后的实际学习率；不能只写“last_epoch 设成旧步数”代替全部恢复。具体各 scheduler 的特殊加载协议未在本轮阅读，后续采用哪一种再核哪一种。

不要把两个 checkpoint 混成一个东西：磁盘训练检查点服务中断恢复；activation checkpoint 在一次反向里用重算替代保存某些激活。后者不自动帮用户写模型文件，也不减少需要保存的 optimizer 状态。

## 6. nonreentrant checkpoint 保存了哪些边界

本书采用显式 `checkpoint(function, ..., use_reentrant=False)`。这一版记录前向 autograd 图，允许关键字参数和 `autograd.grad` 等用法。旧版文字含已过去的参数强制时间预告，源码省略时仍警告并回退 reentrant；本书显式传 False，就不依赖这些时间预告。[公共接口完整定义](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L343-L501)

它不是“不保存任何东西”：保存重新进入区域所需的输入及管理信息；原本要交给 backward 的若干内部 tensor 用 holder 代替，在需要时触发重算。外部仍持有的 tensor 引用、模型参数、梯度、优化器状态不会因为包上一层 checkpoint 自动消失。重算本身也有局部峰值。原论文链式等大小激活的 `k+n/k` 只能解释特定模型，不能据此承诺 PyTorch 对任意图都精确节省到平方根。[输入保存与 frame](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L777-L838)、[保存/解包 hooks](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1119-L1173)

默认 early_stop 会在收集够该次重算所需的已保存 tensor 后抛出内部 `_StopRecomputationError`，由外层捕获。因而不能把它说成“函数完整额外执行一次”，也不能要求函数尾部的日志、计数、文件写入必定再执行。`set_checkpoint_early_stop(False)` 的上下文只需包住原始 forward，就能让该次 checkpoint 记住设置；这不是普通 `checkpoint` 的 `early_stop=` 参数。给 checkpoint 传不在其签名里的关键字可能被传到用户函数，不应模仿更新版 API。[early_stop 上下文](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L738-L765)、[提前结束位置](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1060-L1106)

这也给副作用划出边界：学习助手的纯 tensor block 很适合作为初始例子；全局计数器、会变的缓存、更新 running statistics 的模块、在区域内改变参数或输入，都要先单独说明如何保持两次计算等价。RNG 保留不会回滚任意 Python 对象、文件、显式自建 generator 或模块 buffer。源码捕获非 tensor 参数引用，并没有给它们做通用深拷贝。

## 7. RNG、autocast 和 context_fn 各管一件事

`preserve_rng_state=True` 默认为原 forward 保存 CPU RNG，再保存一种推断出的非 CPU 设备类型的相关设备 RNG。这条固定实现通过 `*args` 中的 tensor 推断；其中有多个非 CPU 类型时只选一种：CUDA 优先，否则第一个。没有非 CPU tensor 时使用 DefaultDeviceType（默认 cuda）。这里“一种类型”不等于“必然只有一张 GPU”；同时也不等于自动保存所有可见设备。关键字参数虽然可传给用户函数，生成器的设备推断与设备 RNG 收集调用没有把 `**kwargs` 纳入；因此课程初始例子用位置参数传入张量，不把“支持 kwargs”扩写为“关键词里的设备必然被 RNG 收集覆盖”。[推断/保存代码](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L97-L201)、[生成器调用](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1498-L1521)

重算在 `fork_rng` 范围内恢复原状态，目的是使所覆盖的随机操作沿同一随机轨迹，并在离开重算后恢复外界 RNG 进展。源码没有替 NumPy/Python `random` 或任意独立 `torch.Generator` 保存状态。函数内部临时搬到输入未覆盖的新设备，也不能保证其 RNG 重放等价。若该设备原本未初始化而在区域 forward 内首次初始化，preserve 路径会在后置检查报错。[nonreentrant RNG 路径](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1511-L1569)

`preserve_rng_state=False` 省去这部分保存/恢复；含随机操作时不再承诺与无 checkpoint 的梯度相同。是否更快、节省多少是待测问题。公开文档说明 `torch.compile` 下仍保留 RNG；本轮仅记录合同，没有读完整编译实现或执行编译模式，后续示例先采用 eager。

重算还捕获 CPU 和所选设备的 autocast 启用状态、dtype、cache_enabled，再用对应上下文执行。它不会因此另建“主权重”。`context_fn` 返回两个上下文，分别供原 forward 和重算使用；用错上下文可能让两次计算改变语义，接口本身不替用户证明等价。在所读实现中 debug 模式不能与非默认 context_fn 同用；compile 下非默认 context_fn 必须返回两项 TorchDispatchMode。本书基础例子使用默认空上下文，进阶说明再介绍职责。[autocast 捕获](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L204-L220)、[context 与重算](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1481-L1542)

## 8. “determinism_check 通过”不能翻译成数值一致

默认元数据函数只返回 **shape、dtype、device**；frame 还检查保存 tensor 数量是否相符。默认模式不逐项比较 tensor 数值，也不比较最终梯度。`"none"` 让元数据函数返回 None，不是关闭所有结构一致性检查。debug 主要扩充错误里的操作追踪信息，也不是独立数值证明。[元数据函数](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1042-L1053)、[匹配检查](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L840-L908)

例如改变函数闭包中的系数，使原 forward 和重算的中间结果数值不同，却保留 shape/dtype/device。默认元数据没有足够信息排除这类错误。这是由检查字段得出的边界，不是已运行的反例成绩。未来验证应在同一精度/输入/参数/RNG 条件下，同时对照输出、损失、梯度和需要保持的外部状态；不以“没抛异常”作为唯一通过条件。

## 9. Lab32 的继承线

本轮实际补读范围见 reading 台账；未执行旧代码，旧数字仅作为既有记录身份。

- 可复用：44,608 参数的小 decoder；Block 与参数 FP32 初始化；有效目标 sum/N 累积；完整更新后清零并保存；源/数据/词表/配置/runtime 身份；恢复末尾设置 RNG；CPU 独立验证思路。
- 可引用但不能冒充新验证：旧 CPU FP32 的两条 200 步对照、77+123 磁盘恢复；这些没有 scaler/scheduler/activation checkpoint。
- BF16 入口的实际代码：CUDA autocast，scores/softmax 子域关闭 autocast 并把 q/k 转 FP32，交叉熵对 logits.float() 求和；参数与叶梯度保持 FP32。它不是已经跑过的 GPU 成绩。
- 新增 FP16 时必须另设计：GradScaler、溢出策略、成功/尝试两个计数、scheduler 时钟、scaler/scheduler 保存与恢复、同设备精度边界。旧 `select_device` 明确拒绝 FP16；旧报告也明确 `no_scaler_or_scheduler`，不能只换命令旗标。
- 新增 activation checkpoint 时：原 Block 无 Dropout/BatchNorm，适合先做确定性等价检查，但验证不了 RNG 保护和状态副作用。若要展示这些，需要单独原创小函数，不要修改旧冻结训练结果后冒称原实验已覆盖。
- 旧开发数据已见过，不恢复成新盲测；性能/质量/峰值都不得从 API 或原论文直接填写。

源码范围：`labs/32-training-upgrade/training_upgrade.py` 77–113、144–295、330–524；README 全文。本轮未审其检查脚本内部，故不把 README 中旧检查数量列为本轮执行数量。

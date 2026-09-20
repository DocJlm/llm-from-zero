# PyTorch 2.8：一次更新里，哪些东西还占着存储

2026-09-20。一手资料研究笔记，不是已完成的课程或实验。本轮没有导入 Torch、执行训练、调用 CUDA、安装依赖或测量内存。旧 Lab 的测量仍只属于旧记录。

源码固定为 PyTorch `v2.8.0`，提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7`。官方发布页的 tag 对应链接和完整提交页已核对。网页使用 `/docs/2.8/`，实际结论优先回到固定提交中的文档源码与 Python 实现。网页生成日期、页脚变动不当成新版本实现。

## 1. 先跟着一批数据走，不先背“显存公式”

学习助手已经会做一次参数更新。现在把运行暂停在几个位置，问一个具体问题：接下来还要用哪份数据？

| 暂停位置 | 为什么某些数组还在 | 不能据此推出什么 |
|---|---|---|
| 创建模型与新 AdamW | 参数已经存在；优化器保存参数引用和配置 | 不代表每个参数的两个矩状态都已经分配 |
| 执行前向 | 当前输出、临时中间结果出现；反向可能要用的张量被保存 | 不代表每个前向输出都被保存，也不代表所有临时结果同时存在 |
| 得到 loss | 最终 loss 图仍可能持有反向所需数据 | loss 是一个数，不意味着它只关联一个数的存储 |
| 执行 backward | 从保存数据计算导数；默认叶子参数的 `.grad` 累积梯度 | 反向不是把所有张量永久复制一遍 |
| 第一次 step | 有梯度的参数创建 Adam 状态并更新；更新计算还有临时值 | 参数+梯度+两个矩的字节和不等于此刻完整峰值 |
| 清梯度 | `None` 可以移除 `.grad` 这条引用；清零保留已有缓冲 | 两者都不等于清除 Adam 历史状态 |
| 第二次前向 | 参数、上一步留下的 Adam 状态还在，新一轮前向开始 | 第一轮前向的驻留条件不代表稳定训练时每轮前向 |

Autograd 按本次实际执行构建反向计算图，下一轮前向再构建。反向节点只保存其算法需要的东西，例如求平方的导数会需要输入，求指数的导数可以利用指数输出。保存对象的身份不属于用户应依赖的稳定接口：同一数据可能经打包、解包表现为不同 Tensor 对象，却共用底层存储。[Autograd history 与 saved tensors，固定源码 1–95 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst#L1-L95)

`backward(create_graph=False, retain_graph=None)` 把 `retain_graph` 设为 `False`。普通反向可以释放图中供反向使用的保存资源；不能改写成“所有 Tensor 都消失”或“loss 的 grad_fn 一定变成 None”。仍被变量、容器、模型、优化器或别的图引用的数据会有自己的生命周期。`create_graph=True` 是另一种条件，还可能经参数与梯度形成引用环，本章普通训练不采用它。[backward 实现与说明 243–363 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/__init__.py#L243-L363)

“这个参数不求梯度”也不等于“这次乘法不需要保留它”。例如 `y=x@W`，即使 `W.requires_grad=False`，只要 `x` 需要梯度，计算 `dx` 仍要用 W。冻结参数减少的是该参数自身梯度和相应更新需求；整段计算是否记图，要看其他输入和所处 grad mode。`model.eval()` 主要切换某些层的行为，它与是否记图是两个问题。[requires_grad 与 grad modes 166–336 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst#L166-L336)

## 2. 一张表可以有几个看法，数据不一定多出几份

Tensor 不只是元素数组，还带着 shape、stride、offset 等描述。视图重新解释已有存储，不必复制元素。把同一张 2×3 表展平为六项，或者取其中两列，可以得到不同 shape 的对象，却仍指向同一份底层数据。

因此必须区分三件事：

1. **一个 Tensor 的逻辑载荷**：`numel * element_size`，回答这张表有多少个有类型的元素。
2. **它关联的 storage 容量**：切片只露出原表一角，也可能让整个底层 storage 继续存在。
3. **分配器和进程使用的内存**：还受块大小、缓存、临时数组、异步操作、上下文等影响。

两个 Tensor 的逻辑载荷相加可以重复计算同一数据。反过来，小切片的逻辑载荷又可能小于它关联的完整 storage。`expand` 等视图还能重复引用相同元素，进一步说明不能把逻辑元素数量当独立字节分配数。

基本切片通常给视图，高级索引取值给拷贝；两种索引形式的赋值都是原地写入。`reshape`、`flatten` 可能返回视图，也可能复制；不能依赖某一次观察，把它们永久归类为“不分配”。已经连续的张量调用 `contiguous()` 返回自身，不连续时才复制成连续布局。[Tensor Views，全文 1–100 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/tensor_view.rst#L1-L100)

`detach()` 分离自动求导关系，仍与原张量共享存储。把 `x.detach()` 存进长期列表仍可能让底层数据活着；它不是释放数据的命令。若写日志只需要 loss 的数值，日志应保存普通数值，不保存连着图的 Tensor。这里是生命周期解释，不新增运行记录。

原地操作不保证省掉所想象的激活：Autograd 本来会做缓冲复用，原地写又可能破坏反向需要的旧值。官方通过版本计数发现一部分这类冲突。不要把绕过保护的 `.data` 修改、自定义内核和 hooks 输入修改说成同样有完整保护。[in-place 338–370 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst#L338-L370)

## 3. `None` 和一张全零的梯度表并不相同

`zero_grad(set_to_none=True)` 把已存在的 `.grad` 设为 `None`。如果没有其他持有者，原梯度存储可被释放或交还给相应分配器；不能保证操作系统或 `nvidia-smi` 读数立即下降。

`zero_grad(set_to_none=False)` 把**已存在的**梯度数组清零。原来就是 `None` 的参数保持 `None`，不会被补成全零数组。两种操作都不会重置 Adam 的 `step`、一阶矩或二阶矩。[Optimizer.zero_grad，997–1050 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/optimizer.py#L997-L1050)

对这里的 AdamW，参数本轮 `.grad is None` 会在 `_init_group` 被跳过；它不会进入本次更新列表，也不新建该参数的状态。已有全零梯度则会进入列表，step 递增，旧动量继续参与；若 weight decay 非零，也执行解耦衰减。只有再附加“没有旧动量、没有衰减”等条件，才可能说这一步参数不变。这是数值语义差异，不能只说 `None` 是“更省内存的零”。[Adam 参数筛选 138–211 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/adam.py#L138-L211)；[单张量更新 345–539 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/adam.py#L345-L539)

这与旧 `torch-optimization-notes.md` 已记录的 Lab15 观察相接。本轮只核固定版本源码，不重新执行旧实验。

## 4. AdamW 的两张历史表，什么时候建出来

v2.8.0 的 AdamW 继承 Adam，并显式启用 `decoupled_weight_decay=True`；函数式入口也传入同一选项。新建优化器时，基类把 `state` 建成一个空的 `defaultdict(dict)`。在某个参数首次带梯度执行 step 时，`_init_group` 才创建它的状态。[AdamW 全文 1–181 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/adamw.py#L1-L181)；[Optimizer 构造 372–406 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/optimizer.py#L372-L406)

默认非 AMSGrad 路径有：

- 与参数形状相同的 `exp_avg` 和 `exp_avg_sq`，通过 `zeros_like(p, preserve_format)` 创建。这里 dtype 跟随参数；不能推广为所有混合精度训练都如此。
- 每个参与更新的 Parameter 对象一个零维 `step`。它是参数对象数量，不是标量参数元素数量。
- 若 `capturable=False` 且 `fused=False`，此 step 放 CPU；否则走相应设备路径。非 fused step 的 dtype 看全局 `torch.get_default_dtype()`：默认 dtype 为 float64 时选 float64，否则选 float32。只把模型转换到 float64，不会由此改变全局默认 dtype。[初始化 159–187 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/adam.py#L159-L187)；[标量 dtype 函数 211–217 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/optimizer.py#L211-L217)

假设 N 个独立存储的 float64 参数元素都有 float64 梯度，使用此普通 AdamW、无 AMSGrad、状态全部已创建，则参数、梯度、两矩四类数组的**逻辑载荷**合计 `4 * N * 8` 字节。它不含 step、buffer、输入、激活、临时值、对象管理和分配器，不是全进程峰值。共享/绑定参数还要先去掉重复计数。Lab66 设计中的 N=1936，四类数组载荷为 61952 字节，是条件算式，尚不是本轮实测。

`amsgrad=True` 再增加一张最大二阶矩；`foreach`、`fused` 和普通逐张量分支的临时值也不一样。官方通用参数说明给出的 foreach 额外峰值量级约为参数大小，是实现条件下的说明，不能当成任何模型的精确附加常数。本次选择 `foreach=False, fused=False`，完整读了单张量实现与分派入口；没有通读另外两套内核。[foreach 说明 253–269 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/optimizer.py#L253-L269)；[分派 882–969 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/adam.py#L882-L969)

观察器也可能改变所观察的东西：为查询一个尚不存在的参数状态而访问 `optimizer.state[p]`，会给 defaultdict 插入空字典。只读统计应用 `state.get(p)`，不要制造“已经有状态项”的假象。插入空项仍不等于矩数组已初始化。

## 5. saved_tensors_hooks 能告诉我们什么

pack 在某个操作保存反向所需张量时收到 Tensor，它返回的对象由图保存；unpack 在反向需要读取时恢复相同内容、shape、dtype、device 的 Tensor。一个保存槽的 pack 只调用一次，unpack 可能多次调用。不能把 unpack 调用次数直接等同于保存张量数。[Autograd hooks 752–896 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst#L752-L896)

固定 `graph.py` 的 `saved_tensors_hooks` 完整类明确要求 pack 返回值不能持有原输入 Tensor 引用，以避免引用环；官方示例用 `x.detach()`。它是新 Tensor 包装，共享原存储。直接返回 `x` 不采用。pack/unpack 内不原地修改输入。只允许一组活动 hooks，嵌套时内层生效；线程局部性也是作用范围条件。[完整类 238–319 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/graph.py#L238-L319)

把 metadata 记进日志、把 `x.detach()` 交给 autograd，可以观察“本次前向曾经过哪些保存槽”。但历史事件不是某一时点的活跃内存表：某个分支可能已断开；同一存储可能有多个槽；地址可能释放后再使用；保存对象还可能包含权重、输入，而不只有通常所说的激活。

优先采用容易解释的两列：保存事件的 shape/dtype/逻辑载荷；它在该事件时所关联的 storage 元信息。若历史记录按地址归并，必须称“同指纹事件归并”，不能据此得到真实时点并集或峰值。

root 提出的弱引用变体可另有窄定义：每个 pack 返回 `packed=t.detach()`，日志只存普通 metadata 和 `weakref.ref(packed)`；在单一阶段边界临时解析仍有效的弱引用，按 `(device, storage.data_ptr, storage.nbytes)` 去重，然后释放临时强引用。结果只叫**这个检查点仍可经观察器的 packed 弱引用访问的 storage 集合**。弱引用失效不证明底层存储已释放，因为其他 Tensor 仍可能持有它；弱引用仍有效也不能证明唯一持有者是最终 loss 图。Python 包装对象的死亡时机并非完整 storage 生命周期的官方保证。

它不必增加训练分支，但实现需防止临时列表、闭包和最后循环变量把 Tensor 留到下一阶段。若这些额外条件妨碍新手理解，保留保存槽事件足够支撑本章，不必为得到一个看似更精确的字节数引入更多生命周期观测。无论选哪种，不把控制臂与 hook 臂的 Python Tensor 包装对象个数当必须相等的断言；比较计算结果、梯度和更新状态即可。

## 6. GPU 上的几个数字回答不同问题

| 数字 | 在固定 2.8 接口中的含义 | 典型边界 |
|---|---|---|
| `memory_allocated()` | PyTorch CUDA 分配器当前 allocated bytes | 不是逐个 Tensor.numel 求和；别名和分配舍入都影响解释 |
| `memory_reserved()` | 缓存分配器管理的字节 | 包含可复用缓存，不等于全是模型当前在用 |
| 两者各自的 `max_...` | 各自从跟踪起点以来的最大值 | 两个最大值可能不在同一时刻，不能相减当某时刻缓存 |
| `memory_stats()` | allocated、reserved、active、inactive split、请求字节等详细计数 | backend 不同，一些 native 分配器统计在 cudaMallocAsync 下不适用并返回零 |
| `nvidia-smi` / 设备级用量 | 更广的设备占用视角 | CUDA 上下文、其他库或进程等不一定在 PyTorch 分配器统计中 |

`memory_allocated()` 实现取 `allocated_bytes.all.current`；它与 `requested_bytes` 还可能因分配舍入而不同。上述 API 的“由 Tensor 占用”说明不意味着所有 Tensor 逻辑载荷加和精确相等。[统计项 227–338 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py#L227-L338)；[四个读数 525–601 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py#L525-L601)

缓存让重复训练避免每次都向 CUDA 申请/归还同样大小的块。`empty_cache()` 只释放符合条件的未占用缓存，不释放仍被活跃张量占用的数据，也不会清除参数、梯度或优化器状态。不要把它教成每步强制调用的“修复 OOM”命令。[CUDA memory management 420–577 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/cuda.rst#L420-L577)；[empty_cache 212–224 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py#L212-L224)

`reset_peak_memory_stats()` 重置统计，不是释放当前张量。将来做 CUDA 设计，先写清设备、backend、初始化/预热是否计入、每次计量前基线、峰值起点和同步点；第一步含状态创建与第二步已有状态要分开。不从本次 CPU 逻辑账制作 GPU 曲线。同步使计量边界更清楚，也会改变异步重叠，因此协议必须记录，不能说它还原所有生产并发条件。[reset 360–376 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py#L360-L376)；[异步与 stream 234–370 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/cuda.rst#L234-L370)

## 7. snapshot 给出分配器线索，不给全机器真相

官方使用流程是先启用 history，在观察范围执行代码，然后保存 snapshot。只有启用后的相应事件和保留的 history 范围可见；环形记录达到 `max_entries` 后覆盖旧事件。默认上限很大，记录本身及堆栈有成本，长任务应限定范围和条数。官方对 trace 开销的数值属于其文档说明，本项目没有复测，不作为保证。[history 与 dump 864–1056 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py#L864-L1056)

snapshot 结构里，segment 是向 CUDA 取得的块，内部可拆成多个 block。block 有 `active_allocated`、`active_awaiting_free` 和 `inactive` 三种说明；最后一种可以复用，第二种仍在等别的 stream 用完。发出 free 请求与存储真正可重用，不一定是同一个时刻。全闲置 segment 才能经 empty_cache 等途径归还。`requested_size` 与实际 block `size` 也要分开。

地址会复用，官方查看器的地址后还附一次分配的编号；因此仅保存一个裸地址，不能跨整个训练历史证明“这是同一份分配”。公开 `memory_snapshot()` 返回 segments，而 `_snapshot()` 返回含 traces 的字典，不能混称同一结构。下划线 API 按固定版本使用，将来升级需重核。[snapshot 定义 617–627、963–1037 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py#L963-L1037)

此工具只看 PyTorch 分配器管理的 CUDA 内存，NCCL 等直接使用 CUDA 的分配可能不可见。查看器按官方文档在本地浏览器处理文件，不上传 snapshot。本文已读官方说明正文和接口源码；两个查看器截图没有查看，也没有打开查看器或生成 snapshot。[Understanding CUDA Memory Usage，固定全文文字 1–97 行](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/torch_cuda_memory.md#L1-L97)

## 8. 写成教程时按什么顺序

先问“第一步之前 Adam 的历史表在哪”，引出延迟创建；再暂停在 backward 前，看某个中间值为什么暂时不能扔。接着用一个切片解释两种 shape 不等于两份数据，再回到 decoder 的 Q/K/V 视图。此时读者才有条件理解参数账、保存槽账与分配器账为何不能机械相加。

之后解释 None 与零数组的更新区别，最后才进入 CUDA allocated/reserved/snapshot。CPU 例子负责可见的对象与数组关系；CUDA 部分先给明确的测量设计，不借 CPU 输出推断显存。

仍未核的范围包括：C++ autograd engine 的具体释放实现、CUDA caching allocator 全部内部实现、另两种 Adam 内核、编译图/cudagraph/private backend、所有特殊视图、其他 PyTorch 版本与所有外部工具。没有把这些算作已通读，也没有把官方性能说明当实测。

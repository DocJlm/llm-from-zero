---
id: course-training-memory-lifecycle
title: 为什么能加载，却不能完成一次更新
description: 沿小解码器的两次实际更新，分清权重、梯度、Adam状态、保存的中间结果和共享存储，再解释GPU的allocated、reserved与峰值。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1202
prerequisites:
  - id: course-training-step-execution
    title: 一次参数更新，程序到底做了什么
    link: /zh-cn/course/12-training-systems/training-step-execution
  - id: course-moving-training-to-gpu
    title: 把同一训练任务搬到GPU：设备、精度、分母和计时
    link: /zh-cn/course/07-first-training/moving-training-to-gpu
related:
  - course-compute-and-bandwidth
  - course-architecture-budgets
  - course-rl-resource-costs
  - resource-memory-ledger
goals:
  - 按阶段说明参数、梯度、Adam历史状态和保存的中间结果为什么还在
  - 区分逻辑元素载荷、共享storage与分配器读数
  - 从Lab66字段核对首次状态创建、清梯度和第二次前向
  - 给资源估算写明精度、训练方式、共享关系和未计入项目
  - 判断一份内存记录能否支持峰值或释放结论
code: labs/66-training-execution/observe.py
sources:
  - title: PyTorch Autograd mechanics
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst
    version: v2.8.0；history、saved tensors、grad modes、in-place和saved-tensors hooks相关范围
  - title: PyTorch Tensor Views
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/tensor_view.rst
    version: v2.8.0；全文
  - title: PyTorch Adam与Optimizer实现
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/adam.py
    version: v2.8.0；初始化、参数筛选、单张量更新及分派；并核AdamW与zero_grad相关源码
  - title: PyTorch CUDA memory接口
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py
    version: v2.8.0；统计、峰值重置、history和snapshot相关函数
---

<script setup>
import TrainingStorageLab from '../../../.vitepress/theme/components/TrainingStorageLab.vue'
</script>

# 为什么能加载，却不能完成一次更新

学习助手的模型加载好了，第一批材料也算出了 loss。你以为最难的一关已经过去，结果程序走到 `optimizer.step()` 才报内存不足。

这时先别急着缩短材料。前向已经成功，出问题的位置可能是在创建优化器的历史状态；缩短输入能减少一些中间结果，却不会让这些历史表跟着变小。

还有一种情况更让人困惑：第一步完成，第二步前向却失败了。两次输入明明一样长，为什么第二次要更多空间？

我们沿 Lab66 的两次更新查看。这里的小解码器顺利完成了两步，记录中没有内存不足；用它看清各阶段多了什么，才能判断更大模型的失败发生在哪里。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab66 的 `observed.json` 里有每个检查点的对象、字节数和底层存储记录。

## 1. 更新参数，还要带着哪些数据

先挑学习助手里的一个权重矩阵。训练开始时，它是一张装着参数的表。算出 loss 并执行反向传播后，参与求导的权重会收到与它同形状的梯度表；Adam 又要为它保留两张历史表。

| 记号 | 是什么 | 为什么需要它 |
| --- | --- | --- |
| $w$ | 参数，或代码里的 Parameter | 用来计算模型输出，也是更新要改变的数 |
| $g$ | 当前梯度，通常放在 `w.grad` | 表示本次目标对各参数的局部变化方向 |
| $m$ | 梯度的一阶移动平均，`exp_avg` | 让更新参考最近多步的梯度 |
| $v$ | 梯度平方的移动平均，`exp_avg_sq` | 为各参数的更新提供尺度信息 |
| `step` | 该 Parameter 已参与更新的步数 | 用于 Adam 的偏差修正等计算 |

“一阶移动平均”可以直接看公式。第 $t$ 次更新时，Adam 把旧历史与新梯度混在一起：

$$
\begin{aligned}
m_t&=\beta_1m_{t-1}+(1-\beta_1)g_t,\\
v_t&=\beta_2v_{t-1}+(1-\beta_2)g_t^2.
\end{aligned}
$$

$t$ 是该参数参与更新的次数；$\beta_1,\beta_2$ 是保留旧历史的比例；平方逐元素计算。这里先关心两件事：$m,v$ 与参数同形状，而且下一步还要用，所以一次更新结束后不能把它们随手删掉。完整更新公式在[优化器与学习率](/zh-cn/course/04-neural-networks/optimizers-and-learning-rate)中已经推过。

同一张大矩阵对应一个 Parameter 对象。PyTorch 的这条 AdamW 路径给每个参与更新的 Parameter 保存一个 `step` 标量，并不是给矩阵的每个元素各存一个计数器。

Lab66 有1936个参数元素，分在29个 Parameter 对象里。参数和梯度采用 float64，每个元素8字节；两个矩状态也由 `zeros_like(parameter)` 创建成 float64。本例没有 AMSGrad，没有额外的最大二阶矩表。

$$
\begin{aligned}
M_w&=1936\times8=15\,488\ \text{字节},\\
M_g&=15\,488\ \text{字节},\\
M_m+M_v&=2\times15\,488=30\,976\ \text{字节}.
\end{aligned}
$$

这些 $M$ 表示对应数组的元素载荷。例如 $M_w$ 只数权重元素，不数 Python 对象和分配器管理信息。

本实验明确把全局默认 dtype 设为 float32，模型先按默认方式初始化，再由复用的解码器转换为 float64。AdamW 的 `capturable=False, fused=False`；固定 PyTorch 2.8.0 实现在这条路径上用 CPU float32 的零维 `step`。因此29份计数共116字节。**参数是 float64，不足以推出 step 也是 float64。**[Adam状态创建](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/adam.py#L159-L187)、[step的dtype选择](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/optimizer.py#L211-L217)

## 2. 第一轮与第二轮，起点已经不同

新建 `AdamW(model.parameters(), ...)` 时，优化器知道要更新哪些参数，但两张矩表还没创建。固定2.8源码是在某个参数第一次带着非 `None` 梯度进入 `step()` 时才初始化它的状态。这个动作叫**延迟创建**：等到真的要用时才分配。[参数筛选与初始化源码](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/adam.py#L138-L211)

下面来自 Lab66 已保存的 `observed.json`。表中只列四类参数相关数组，单位都是字节；输入、输出和中间结果另看后文。

| 检查点 | 权重 | 梯度 | 两个矩 | step标量 | 已有状态的Parameter数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 初始化后 | 15488 | 0 | 0 | 0 | 0 |
| 第一次前向与loss后 | 15488 | 0 | 0 | 0 | 0 |
| 第一次backward后 | 15488 | 15488 | 0 | 0 | 0 |
| 第一次step后 | 15488 | 15488 | 30976 | 116 | 29 |
| 第一次清梯度后 | 15488 | 0 | 30976 | 116 | 29 |
| 第二次前向与loss后 | 15488 | 0 | 30976 | 116 | 29 |

表里梯度为0表示该检查点没有对应梯度数组，不表示保存着一张全零数组。本实验用的是 `zero_grad(set_to_none=True)`。

由此可以解释开头的两种失败：

- **第一次step才失败：** 前向、反向已经占用一部分空间；此时首次创建两张矩表，更新算子本身还会产生临时量。
- **第二次前向才失败：** 前向的输入和形状相同，但优化器历史已经驻留。新一轮中间结果要和这些历史表同时存在。

不是每次失败都由这两个原因造成，但它们提示了排查顺序：先看失败发生在哪个阶段，再看该阶段新增或保留了什么。

“把 batch 减半”主要改变这一批输入带来的工作和中间结果。对同一模型做相同的全参数 AdamW 更新，它不会自动把每份权重、梯度和矩状态也减半。

## 3. loss只有一个数，反向为什么还要保存东西

假设某一步先算

$$h=\exp(u),\qquad L=h.$$

$u$ 是输入，$h$ 是指数结果，$L$ 是本例的标量 loss。反向需要

$$\frac{\partial L}{\partial u}=\exp(u)=h.$$

如果已经算过 $h$，把它保存到反向时再用，就不用再算一次指数。其他算子的需要可能不同：有的保存输入，有的保存输出，有的保存辅助量。PyTorch 不是无条件把每个中间输出永久留一份。[官方saved tensors说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst#L41-L87)

模型前向产生的中间表示通常叫**激活**。讨论训练内存时，更值得问的是“哪些中间数据要留到反向、留多久”，而不是只问前向总共产生过多少元素。

反向保存的内容也不全是浮点激活。Lab66 的第一个 `saved_events` 条目就是形状 `[2,4]` 的 int64 输入索引，共64字节，`requires_grad=False`。嵌入层需要知道哪些词表行在输入里出现，才能把梯度加到对应的权重行；索引自己不求梯度，仍可能对求别的量的梯度有用。

同理，冻结某个权重并不保证计算不再需要它。对矩阵乘法 $Y=XW$，若上游梯度是 $G_Y=\partial L/\partial Y$，则

$$G_X=G_YW^\mathsf{T}.$$

$G_X$ 是输入 $X$ 的梯度。即使不求 $W$ 的梯度，若前面还有需要更新的模块，就可能仍要借助 $W$ 把梯度传回去。冻结参数、关闭整段梯度记录、以及切换 `eval()` 是不同操作，不能只看“这个层不训练”就从激活账里把它整段划掉。

### 少保存，反向时再算

上面的指数例子给了另一条路：保存 $u$，反向时再算 $h$。在一个由多层组成的模型里，可以保留某个片段的边界输入，让反向重新执行片段内的部分前向，这就是激活重计算的基本想法。

它改变的是中间数据保留的方式，不会自动消除权重、梯度或 Adam 状态。是否省空间，还要看边界输入多大、原来保存了什么、重算时又与哪些数据同时存在。

重新执行也要与原来的计算对应：遇到 dropout 等随机操作，需要处理随机状态；片段若修改了 buffer 或有其他副作用，不能简单认为“再跑一次就完全相同”。这里先建立这个问题，后面的重计算章节再具体实现。Lab66 没有启用重计算，不把本节例子当成节省内存的测量结果。

## 4. 两个Tensor，可能只是同一份数据的两种看法

先用纸上的六格表看一个例子，不必启动新训练。设 float64 参数表

$$
p=\begin{bmatrix}-1&0&1\\2&-2&0.5\end{bmatrix}.
$$

它有6个元素，元素载荷是48字节。取后两列 `v=p[:,1:]`，得到一个 `[2,2]` 的基本切片；再写 `d=v.detach()`。

| 对象 | shape | 逻辑元素载荷 | 与谁共享原表存储 |
| --- | --- | ---: | --- |
| p | `[2,3]` | 48字节 | 自己 |
| v | `[2,2]` | 32字节 | p |
| d | `[2,2]` | 32字节 | p和v |

三行相加是112字节，但三者指向的那份紧密原表数据仍只有48字节。这里的**视图**就是改变 shape、步幅或起始位置等描述，用另一种方式访问同一份底层存储。底层存储在接口里叫 **storage**。[Tensor Views](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/tensor_view.rst#L1-L100)

`detach()` 断开自动求导关系，没有把数据复制出来。因此长期保存 detached Tensor，仍可能让底层数据活着；不能把 detach 当成释放内存的命令。

反过来，一张小切片虽然只露出原表的一部分，却可能让整个原表的 storage 继续保留。删掉变量名 p 后，v 或 d 仍有机会访问那些数据。一个变量名消失，不代表所有引用都消失。

在模型里，Q/K/V 的切分、转置或展开也可能产生视图。不能看见几个不同 shape，就给它们分别算一份独立存储。也不能把所有调整形状的操作都当作视图：`reshape`、`flatten` 可能复制；`contiguous()` 对已经连续的输入可以返回自身，对非连续输入则需要复制出连续结果。

### 比较地址，也得选对时刻

切片的首个元素可能位于原 storage 中间，所以 Tensor 的 `data_ptr()` 与 storage 的起始地址不是一个概念。Lab66 记录 `untyped_storage().data_ptr()`、容量和设备，用于同一个检查点的别名归并。

某份存储释放后，分配器可以把同一地址再次给另一份数据。于是“第一轮出现地址A，第二轮又出现地址A”不能证明两轮一直持有同一份分配；跨进程比较地址更没有这种意义。

## 5. 把梯度清成零，为什么还可能更新参数

下面两行都叫清梯度，但含义不同：

```python
optimizer.zero_grad(set_to_none=True)
optimizer.zero_grad(set_to_none=False)
```

这里只对照两种写法，不要求把两行连续放进训练。第一种让已有 `.grad` 变为 `None`，即这条属性不再持有梯度 Tensor；第二种把已有梯度 Tensor 的元素改成零。如果某个参数的 `.grad` 本来就是 `None`，第二种不会替它创建一个零数组。[zero_grad固定实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/optimizer.py#L997-L1050)

区别还会进入更新逻辑。在本章采用的 AdamW 路径中：

- `.grad is None` 的参数跳过本次更新，不新建它的状态，也不递增它的 step。
- 梯度是一张全零数组的参数仍进入更新。它的 step 递增，旧的 $m,v$ 按公式变化；如果旧动量不为零，参数仍可能移动。若启用非零 weight decay，解耦衰减也是另一条改变参数的来源。

例如上一步某个参数的一阶矩为 $m_{t-1}=0.2$，本步 $g_t=0$，且 $\beta_1=0.9$，那么 $m_t=0.18$，并没有归零。完整位移还取决于二阶矩、偏差修正、学习率等，不能只凭0.18推出位移大小。

Lab66 的 weight decay 为0，且每步实际都计算了梯度。这个算例是在解释 API 的区别，不是声称 Lab66 做了另一个零梯度更新分支。

最后，清梯度不会清 Adam 状态。想让一次真正的续训接着旧优化轨迹走，正需要保留这些历史。手动删掉状态后再训练，会改变更新过程。

### 第二次没有新梯度，计数器会走吗？ {#none-or-zero}

用一个只有一个数的参数试试。第一次手动填入梯度 2，让两条路线有完全一样的历史。第二次不再做反向传播，只改清理办法。先猜一猜两次 `step()` 之后，计数器会写 1 还是 2。

```python
import torch

for clear_to_none in (True, False):
    p = torch.nn.Parameter(torch.tensor(1.0, dtype=torch.float64))
    opt = torch.optim.AdamW([p], lr=0.01, betas=(0.9, 0.95),
                            weight_decay=0.0, foreach=False, fused=False)
    p.grad = torch.tensor(2.0, dtype=p.dtype)
    opt.step()
    previous = p.item()
    opt.zero_grad(set_to_none=clear_to_none)
    opt.step()
    state = opt.state[p]
    print(clear_to_none, int(state["step"]), round(state["exp_avg"].item(), 2),
          p.item() != previous)
```

用本节指定的 CPU 环境，第一行是 `True 1 0.2 False`，第二行是 `False 2 0.18 True`。最后一列只比较第二次调用前后参数有没有动。两次都关闭了权重衰减，可以把差别追到已有梯度被设为 `None`，还是保留了一张值为零的表。这个单参数例子与 Lab66 的两轮解码器训练分开计数。

## 6. 看Lab66：能观察到的集合，不是整个程序的峰值

实验用 Python 3.12、PyTorch 2.8.0+cpu，CPU单线程，计算 dtype 为 float64。两层小解码器的词表为7、宽度8、两头、FFN宽32；输入是两条序列各4个位置，每步8个有效目标，没有PAD。AdamW学习率0.001，betas为(0.9,0.95)，eps为1e-8，weight decay为0，关闭foreach、fused、AMSGrad与capturable。

无hook对照分支和有hook观察分支各完成两步，总共4次前向、4次反向和4次更新。已存 `checks.json` 的39项检查全部通过，包括两分支从相同初值出发、两步数值轨迹相同。这支持“本次观察没有改变这些计算结果”，不代表hook没有时间或存储开销，也不代表模型能力得到了验证。

### 先读已有结果，不必重跑

打开实验包里能看见 `labs` 的那一层，把下面的代码保存为 `read_memory.py`，运行 `python -X utf8 read_memory.py`。如果用的是教材仓库，就在根目录做同样的操作。

```python
import json
from pathlib import Path

folder = Path("labs/66-training-execution/results/reference-v1")
report = json.loads((folder / "observed.json").read_text(encoding="utf-8"))

for row in report["phase_snapshots"]:
    print(row["update"], row["phase"], row["category_logical_bytes"])
```

先比较输出中以 `1 optimizer_step` 和 `1 zero_grad` 开头的两行。前一行的 `gradients` 占 15,488 字节，下一行找不到这一项了。再找 `optimizer_moments`，两行都写着 30,976。清掉本轮梯度，优化器仍要留着跨轮使用的状态。这两行统计的是列出来的张量，进程占用的内存未必跟着下降 15,488 字节。

读已有结果只用 Python 标准库。要亲自生成记录，请在仓库指定的实验环境中从根目录运行下面的命令，给它一个还不存在的输出目录。

```bash
python -B -X utf8 labs/66-training-execution/observe.py --output labs/66-training-execution/results/my-observation
```

第一次看报告，先找这四个字段：

| 字段 | 回答的问题 |
| --- | --- |
| `category_logical_bytes` | 当前检查点，明确持有的权重、梯度、状态、输入输出各有多少元素字节 |
| `saved_events` | 前向构图过程中，反向保存接口曾登记哪些槽 |
| `packed_reachable_storages` | 此检查点，仍能经观察器的packed弱引用访问到哪些storage |
| `known_plus_packed_storages` | 将明确持有对象与上述可达对象合并后，同一检查点去重的storage集合 |

**保存槽**可以理解为反向节点留下的一条“之后从这里取数据”的记录。两个槽可能引用同一份底层数据；不能把槽数当新分配的数组数。

[Lab66 的观察记录 observed.json](https://github.com/DocJlm/llm-from-zero/blob/main/labs/66-training-execution/results/reference-v1/observed.json)中，保存槽由覆盖模型和交叉熵前向构图的 hook 记录。pack 把 `tensor.detach()` 交给 autograd 保存，报告收集器只保存普通元信息和这个packed包装对象的弱引用。弱引用允许稍后询问“这个对象还在吗”，不会仅仅因为记录它，就让它一直活着。这种pack返回方式符合2.8官方接口。[saved_tensors_hooks合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/graph.py#L238-L319)

观察臂两步各登记63个保存槽。第一次前向结束时63个packed包装仍可访问；第一次反向后这63个包装的弱引用均已失效。这只说明**观察器不能再通过这些包装访问数据**。权重、输入或别的Tensor可能还持有同一storage，不能把63次失效翻译成“释放了63份激活”，更不能翻译成释放了多少GPU显存。

### 一个实际的重叠账

第一次前向与loss结束时，报告给出：

| 观察范围 | 同一检查点去重后的storage字节 |
| --- | ---: |
| 明确持有的对象 | 16200 |
| packed弱引用仍可访问的对象 | 33096 |
| 上述两组的并集 | 35792 |

前两行直接相加是49296，比并集多13504字节。原因是两组有重叠：保存槽会涉及参数、输入等已经明确持有的数据，不能再作为一份“额外激活”全部加上去。

第二次前向结束时，与第一次采用相同规则的观察集合并集变为66884字节，比第一次多

$$
\begin{aligned}
66\,884-35\,792&=31\,092\\
&=30\,976+116.
\end{aligned}
$$

多出的正是两张矩表和step标量。它让“第二次前向带着优化器历史”成为可以在报告里核对的事实。

不过，这两个并集仍只覆盖观察器列出的对象。它们没有扫描每一个临时量，没有记录CPU进程占用，也没有CUDA分配器读数。不能把66884写成训练峰值。JSON里的数值列表和观察器自身也有开销，它们不在这张工作张量账里。

把下面的观察时点选在“第 1 步 · 前向与损失结束”。假如把两份互不共享、也没和第一行重叠的 512 字节中间结果列入第一行，第一行会增加 1,024 字节。最后一行会跟着增加吗？先想想这两个结果是否已经在第二行里，再到[第 1206 节展开对照题，查槽 3 和槽 53](/zh-cn/course/12-training-systems/activation-recompute#storage-overlap)。

<TrainingStorageLab />

## 7. 峰值要沿时间找，不能把所有最大值相加

先做一个与Lab66数值无关的纸上例子。假设已经去除了共享存储的重复，下面各列互不重叠；单位是MiB。数字是为讲解手定的，不是测量。

| 时刻 | 权重 | 梯度 | 两矩状态 | 留着的中间结果 | 更新临时量 | 同时活跃合计 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 第一次前向末 | 40 | 0 | 0 | 100 | 0 | 140 |
| 第一次反向中某刻 | 40 | 40 | 0 | 60 | 0 | 140 |
| 第一次更新中某刻 | 40 | 40 | 80 | 0 | 20 | 180 |
| 第二次前向末 | 40 | 0 | 80 | 100 | 0 | 220 |

如果假设表中已经覆盖全部可能达到最大值的时刻和全部活跃类别，本例活跃峰值就是220MiB。

如果分别取各列最大值再相加，会得到280MiB。它把不同时间出现的40MiB梯度、100MiB中间结果和20MiB更新临时量拼到了一起，这种同时存在的状态并没有出现在给定时间表中。

用公式写：

$$
M_{\mathrm{live,peak}}
=\max_t\sum_j M_j(t).
$$

$t$ 表示时刻；$j$ 表示去重后、不重叠的存储类别；$M_j(t)$ 是那一类在时刻 $t$ 仍活跃的字节。先在同一时刻相加，再找最大值。一般只有

$$
\max_t\sum_j M_j(t)
\leq\sum_j\max_t M_j(t).
$$

右侧可以作为已知这些类别的一个上界，却不一定能达到。若类别有遗漏，连整个程序的上界也不能这样保证。

还有一个更实际的限制：只在少数检查点看一眼，会错过检查点之间的临时峰值。即使检查点的存储去重完全正确，它们中的最大值也不是完整连续执行的峰值证明。

## 8. GPU显示的几个数，分别在数什么

GPU上的缓存分配器会把从CUDA取得的部分内存留着，供之后的张量复用。一个Tensor不再使用某块数据后，块可能已经可供PyTorch复用，但还没有归还给CUDA。于是“活跃张量少了”和“设备面板上的占用下降了”可能不同步。

| 指标 | 主要含义 | 不该怎样解释 |
| --- | --- | --- |
| `memory_allocated()` | PyTorch CUDA分配器当前allocated字节 | 不等于把所有Tensor的numel相加 |
| `memory_reserved()` | 缓存分配器当前管理的字节 | 不等于全部都被活跃模型张量占用 |
| `max_memory_allocated()` | 从跟踪起点以来的allocated峰值 | 不等于某个阶段末尾的当前值 |
| `max_memory_reserved()` | 从跟踪起点以来的reserved峰值 | 不能与上行相减，称作某时刻的缓存量 |
| 设备级占用 | 更广的设备使用情况 | 不一定都来自PyTorch分配器或当前模型 |

两个峰值不一定发生在同一个时刻。这是前一节“先固定时刻”的同一个问题。

allocated也不是精确的元素载荷总和。共享storage不能重复数；分配器还可能按块对申请大小做舍入。`memory_stats()` 中的请求字节、分配字节、活跃块与闲置分裂块因此有不同含义。分配器backend也要记录：一些native backend的统计，在`cudaMallocAsync`下没有相同意义。[统计项与边界](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py#L227-L338)

`empty_cache()` 处理符合释放条件的未占用缓存。它不会把仍在用的参数、梯度、Adam状态或保存的中间结果变没；不应作为每一步都调用的固定训练动作。`reset_peak_memory_stats()` 则重置峰值统计的跟踪起点，也不会释放这些活跃数组。[CUDA memory management](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/cuda.rst#L420-L577)

### snapshot能补上什么

需要排查GPU分配时，可以在明确的观察区间开启内存history，再保存snapshot。快照显示分配器取得的大块如何拆成小块、哪些在用、哪些闲置，以及启用记录后保留下来的分配/释放事件。

其中还可能出现 `active_awaiting_free`：释放已经请求，但另一个stream还在使用，块尚未可重用。地址之后也可能被重新分配，官方查看器用分配出现次数进一步区分；仅凭一个历史地址不能判断生命周期。

snapshot只看到PyTorch分配器管理的CUDA内存。比如NCCL等库直接申请的某些内存可能不在里面。history还有条数上限，旧事件可被覆盖；收集堆栈与保存日志本身也占资源。[snapshot官方说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/torch_cuda_memory.md#L1-L97)、[固定接口和结构](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/cuda/memory.py#L864-L1056)

真正做CUDA记录时，先写清模型、精度、batch、序列长度、分配器backend、是否包含初始化和首次step、峰值重置点及同步边界。第一步与已有优化器状态的后续步分别看。Lab66提供的是CPU对象与storage证据，没有对应的GPU峰值或snapshot曲线。

## 9. 给较大模型估算时，先把训练方式写完整

设 $P$ 是去除重复之后的参数元素数，$K$ 是参与更新的Parameter对象数。考虑一套明确条件：

- 单设备、全参数训练，所有参数都收到梯度；没有状态分片或卸载。
- 参数、梯度和Adam两个矩全部为FP32；没有另一份主权重副本。
- 使用本章固定实现的普通AdamW，无AMSGrad；step为float32标量。

当这些状态都已创建、梯度也还在时，已列状态的逻辑载荷为

$$
\begin{aligned}
M_{\mathrm{listed}}
&=P(4+4+4+4)+4K\\
&=16P+4K\quad\text{字节}.
\end{aligned}
$$

括号里的四个4依次来自权重、梯度、一阶矩、二阶矩。这里的“16”是上述条件推出来的，不是所有训练实现的固定常数。

若 $P=10^9$，仅这四类大数组就是16GB，约14.90GiB，再加step。加载一份同样参数数量的FP32权重只数到4GB；加载成功显然不能证明整次训练放得下。即使设备刚好能装下这16GB，也还没给保存的中间结果、输入输出、buffer、更新临时量和运行时留空间。

把模型改成某种“半精度训练”，要继续问哪些数组真的变成了两字节：是算子输入变了，还是参数存储变了？梯度和两个矩是什么dtype？是否另有FP32主权重？不能见到autocast就把整个式子除以二。

LoRA只训练少量新增参数，会改变梯度和优化器状态的规模；被冻结底座的权重与向前传递梯度所需的中间数据仍要单独考虑。序列长度、batch和具体attention实现又影响中间结果。需要进一步换配置时，用[资源账本](/zh-cn/resources/memory-ledger)分项填写，而不是拿一个状态系数直接选设备。

## 10. 出现内存问题时，先缩小到一个阶段

| 看到的现象 | 先核对什么 | 常见误判 |
| --- | --- | --- |
| 第一次step失败 | 哪些参数第一次创建状态、状态dtype、更新临时量 | 认为前向成功就证明全部训练状态可容纳 |
| 第二次前向更吃空间 | 上一步矩状态是否驻留；日志是否还持有旧Tensor/图 | 认为输入shape没变，所有驻留条件就没变 |
| 清梯度后占用不明显下降 | 用None还是零；其他引用；缓存分配器；观察的指标 | 把保留缓存当成一定泄漏 |
| 删除一个大Tensor变量没下降 | 是否有切片、detached别名、容器或计算图仍持有storage | 认为del一个变量名就释放全部数据 |
| 某参数grad是None | 是否参与loss、是否需要梯度、是否已清除 | 一律改成零后继续step，改变更新语义 |
| hook记录很多保存槽 | 是否重复别名、是否含权重/输入、是否只是历史事件 | 用槽载荷相加报“激活峰值” |

记录日志时，只需要标量loss就保存普通数值；需要数值快照也要明确副本的保存时长。不要为了调查内存，把每轮带着计算图的输出都追加进列表。

改动仍应保留具体目标：缩短输入主要针对随输入增长的中间结果；重计算改变保存策略；减少可训练参数或分片则改变另一部分状态。先说明要减少哪一项，再验证那一项确实下降，以及计算结果和训练目标是否仍符合要求。

## 练习

### 1. 第一次step之前，能先把两矩算作已驻留吗

一张包含1000个元素的FP32 Parameter，使用本章普通AdamW，初始化后没有加载旧优化器状态。它第一次收到FP32梯度后，还未执行step；随后执行step。分别计算这两个时刻的权重、梯度、两个矩和一个FP32 step的逻辑载荷。不计临时量。

<details>
<summary>展开详解</summary>

未step时，权重和梯度各4000字节。两个矩尚未创建，step也尚未创建，合计8000字节。

第一次step后，两个矩各4000字节，再有一个4字节step，总计16004字节。不是为1000个元素建1000个step；这里仅有一个Parameter对象。这也不是完整训练峰值，题目明确排除了临时量等项目。

</details>

### 2. 清梯度后，第二次前向的起点多了多少

使用Lab66的参数与状态设置。第一次step后清除梯度，并删除命名输出。与最初初始化时相比，下一次前向开始之前多了哪些参数相关状态、多少字节？

<details>
<summary>展开详解</summary>

权重仍然存在，元素数量没变，只是值更新了。梯度被设为None；两矩和step没有清除。新增载荷为30976+116=31092字节。

初始化的已知对象storage合计15744字节；第一次`drop_outputs`记录为46836字节，差也为31092。这里还没有开始新前向，不能把稍后产生的激活提前算进去。

</details>

### 3. 六格表删掉原变量后，还会剩什么

按第4节的p、v、d例子，只删除变量名p，仍保留v和d。能否说已释放48字节？能否把v、d的32+32记成64字节独立存储？

<details>
<summary>展开详解</summary>

两种说法都不成立。v和d仍共享原表的storage，它们可以继续使这份48字节的数据存活。两者逻辑载荷各32字节，但不是两份独立数据。

这只是给定视图关系下的存储推理，没有执行六元素训练，也不包含Python对象与分配器块的实际占用。detach没有为d制造一份独立数据。

</details>

### 4. packed变成不可达，能推出释放量吗

第一次前向后，Lab66明确持有对象的storage为16200字节，packed可达storage为33096字节，两者并集35792字节。计算重叠部分。反向后packed包装弱引用失效，能否认定释放了33096字节？

<details>
<summary>展开详解</summary>

由集合大小关系，重叠是16200+33096−35792=13504字节。因此不能把packed集合的全部容量都当作额外激活。

弱引用失效只说明那批packed包装对象不可再经这些引用访问。重叠的权重、输入等可能仍由其他对象持有，其他别名也可能存在。不能据此算出完整存储释放量，更不能得出GPU释放或峰值结论。

</details>

### 5. 分别取最大值，为什么多算了60MiB

使用第7节的四时刻表，解释220与280MiB的差别。如果只知道这四个检查点，但不知道它们之间发生了什么，能否保证整次运行峰值为220MiB？

<details>
<summary>展开详解</summary>

四行合计分别是140、140、180、220MiB，最大为220。各列最大值相加是40+40+80+100+20=280MiB；后者把分别出现在反向、前向和更新阶段的最大项拼在了一起。

只有按例子假设，这些行覆盖了所有可能达到峰值的时刻、各列覆盖了全部活跃项且没有别名重复，220才是完整活跃峰值。若它们只是稀疏检查点，中间可能出现额外临时量，220只能是这几次观察的最大值。真实allocated/reserved和设备占用还属于另一个口径。

</details>

### 6. 梯度是零，就一定不更新吗

某参数有旧一阶矩0.2，$\beta_1=0.9$。对比本次`.grad=None`和本次`.grad`为全零Tensor，在固定AdamW中step与一阶矩有什么差别？如果使用`zero_grad(False)`时原梯度就是None，会变成零Tensor吗？

<details>
<summary>展开详解</summary>

None会让该参数跳过本次更新，已有step不递增，一阶矩不因这次step改变。

零Tensor仍让参数进入更新，step递增，一阶矩变为0.9×0.2=0.18。因旧动量仍在，参数可能移动；题目没有给全套条件，不能算具体位移。非零weight decay还可能造成额外变化。

`zero_grad(False)`只清零已存在的梯度，不会替原本None的参数创建零Tensor。这正是检查None与零时应先核对的前提。

</details>

# Lab 16：评估模式与保存后继续训练

这个实验检查验证是否悄悄改变训练状态，以及中断后能否从同一个位置接着走。模型只有 13 个参数，不代表中文理解能力，也不用它评选 Dropout 是否改善真实任务。

## 环境与运行

固定记录环境：Python 3.12.10、PyTorch 2.8.0+cpu、NumPy 2.5.3，CPU、float64、单线程；启用确定性算法。沿用已有课程环境即可。本实验不下载模型，不调用 API。

从仓库根目录运行，Windows：

```powershell
.venv\Scripts\python.exe -X utf8 labs/16-validation-checkpoints/validation_checkpoints.py
.venv\Scripts\python.exe -X utf8 labs/16-validation-checkpoints/check_examples.py
```

macOS/Linux 上，已有相同依赖环境时，将解释器换成 `.venv/bin/python`：

```bash
.venv/bin/python -X utf8 labs/16-validation-checkpoints/validation_checkpoints.py
.venv/bin/python -X utf8 labs/16-validation-checkpoints/check_examples.py
```

`requirements.txt` 固定的是这次验证的 CPU wheel 环境；其中 `torch==2.8.0+cpu` 不是所有操作系统都提供的通用包。Apple 平台应依据 [PyTorch 2.8 官方安装说明](https://pytorch.org/get-started/previous-versions/#v280) 使用对应 wheel，并重新运行检查、记录实际版本。

默认只打印摘要，不写文件。希望保留结果时，指定一个**尚不存在**的目录：

```powershell
.venv\Scripts\python.exe -X utf8 labs/16-validation-checkpoints/validation_checkpoints.py --output labs/runs/lab16-run-a
```

输出：

- `report.json`：数据、配置、版本、主程序 SHA-256、逐步前向/梯度/更新、模式探针与遗漏状态对照。
- `history.csv`：连续训练 6 行，含样本编号、所用/下步学习率、训练 batch MSE、更新后验证 MSE。
- `checkpoint-step3.pt`：完成第 3 次优化器更新与调度、清空梯度之后的真实检查点。

重复指定现有目录会退出，原文件不变。写入被意外中断时可能留下不完整的新目录；检查内容后另选新目录。本程序没有提供生产系统的原子替换或远程容错。

从自己刚保存的可信检查点恢复：

```powershell
.venv\Scripts\python.exe -X utf8 labs/16-validation-checkpoints/validation_checkpoints.py --resume labs/runs/lab16-run-a/checkpoint-step3.pt --output labs/runs/lab16-resumed-a
```

新报告只记第 4、5、6 步，`source_checkpoint_sha256` 对应加载文件。`--resume` 同样默认不写文件。程序用 `torch.load(..., map_location="cpu", weights_only=True)`；这个限制不是对任意文件的信任凭证，只加载自己生成或其他可信来源的文件。

## 数据与完整配置

所有记录都是课程构造数据，非真实学习者数据。输入是题数，目标是完成练习的分钟数：

| 编号 | 划分 | 题数 | 分钟 |
|---|---|---:|---:|
| t1 | 训练 | 1 | 3 |
| t2 | 训练 | 2 | 5 |
| t3 | 训练 | 4 | 8 |
| t4 | 训练 | 5 | 11 |
| v1 | 验证 | 3 | 6.5 |
| v2 | 验证 | 6 | 12.5 |

输入除以 5，目标除以 10，是预先指定的单位换算，没有从验证集拟合均值或方差。报告 MSE 位于“10 分钟”单位，换回分钟平方应乘 100。每次输入/目标 shape 均为 `(2, 1)`。

模型为 `Linear(1,4) → ReLU → Dropout(p=0.25) → Linear(4,1)`，参数数目 `4+4+4+1=13`。为了保存可独立复算的随机掩码，先对同形状全 1 张量应用 `nn.Dropout`，再乘隐藏激活。这仍是逐元素反向缩放 Bernoulli 掩码，取值 0 或 `1/(1-0.25)=4/3`；不声称其他写法或内核会消耗完全相同的随机序列。

| 配置 | 值 |
|---|---|
| 模型/全局随机种子 | 37 |
| 排列 Generator 种子 | 901 |
| DataLoader Generator 种子 | 902 |
| batch / workers | 2 / 0 |
| 优化器 | SGD，momentum=0.9，无衰减，无 Nesterov，foreach=False |
| 初始学习率 | 0.02 |
| StepLR | 每完成 2 次更新乘 0.5，优化器之后调用 |
| 总更新 / 保存时刻 | 6 / 完成第 3 次更新 |
| 损失 | 全部 batch 元素 MSE 的平均 |

这不是寻找最优超参数的试验。数据少、训练短、没有测试集，不作泛化或正则化性能结论。

## 数据位置保存了什么

`BatchStream` 每轮用独立 `shuffle_generator` 生成完整排列，记录 `permutation`、下个样本的 `cursor` 和 `epoch`。每次交给 `DataLoader(batch_sampler=[indices], num_workers=0)` 一个已确定的 batch。每个 batch 创建一次迭代器是为了核验，不是吞吐优化写法。

DataLoader 创建迭代器会为内部 base seed 抽随机数，即使本例没有后台 worker。它使用单独的 `loader_generator`，避免挤占 Dropout 的全局 Torch 随机序列。这个 Generator 的状态也保存。

第 3 步之后，第二轮排列为 `[3,2,1,0]`，游标为 2。接下来应取 `[1,0]`，即 `t2,t1`。只保存“第 2 轮”或者“已训练 3 步”不能替代这个位置。

## 恢复顺序与保存边界

保存模型状态、SGD 动量与参数组、StepLR 状态、配置、数据摘要、步数、排列/游标/两个 Generator、CPU Torch/Python/NumPy RNG 和模式标记。NumPy RNG 数组转成普通列表，避免受限加载依赖额外类型；Torch 版本号也转成普通字符串。

先构造模型、优化器、调度器和数据流，再加载模型、调度器、优化器与数据位置，**最后恢复 RNG**。优化器参数组的数量、顺序和模型结构必须对应，不能靠参数名猜配。

每次从同一检查点开启对照，先 `deepcopy`，避免加载后复用的动量张量被前一条对照修改。保存本身也是深快照，防止继续训练后“旧状态”变化。

本例只在完整更新边界保存：`optimizer.step → scheduler.step → zero_grad` 都完成，数据游标与步数一致。如果在梯度累积一半中断，还要保存未应用的梯度和累积进度；程序发现未清空梯度就拒绝保存。

## 真实结果

固定环境中，连续 6 步与 3 步加加载再 3 步，所有逐步记录完全相同：样本、Dropout 缩放、预测、梯度、动量、学习率、参数和验证值。

| 步 | 样本 | 学习率 | 更新前 batch MSE | 更新后验证 MSE |
|---:|---|---:|---:|---:|
| 1 | t2 t1 | 0.02 | 0.264460438 | 0.711998710 |
| 2 | t3 t4 | 0.02 | 0.452684252 | 0.499274283 |
| 3 | t4 t3 | 0.01 | 0.843545880 | 0.348069256 |
| 4 | t2 t1 | 0.01 | 0.001995905 | 0.234086727 |
| 5 | t1 t3 | 0.005 | 0.024134612 | 0.191982240 |
| 6 | t4 t2 | 0.005 | 0.037720180 | 0.152808010 |

两列 MSE 的数据、模式、参数时点不同，不应拿高低判断过拟合。

| 故意漏掉 | 首次参数不同 | 最终参数最大绝对差 |
|---|---:|---:|
| 优化器动量（保留当前 lr） | 4 | 0.0573806184 |
| 调度器计数 | 5 | 0.0142218436 |
| 全局 RNG | 4 | 0.0125492360 |
| 游标（改回 0） | 4 | 0.0172729847 |

调度器状态恢复时已经不同，但第 4 步仍使用优化器保存的 0.01，参数到第 5 步才分开。报告分别记录“任意记录首次不同”和“参数首次不同”。

验证临时使用 `eval()+no_grad()`，最后恢复每个子模块原来的 training 标记。正确验证与完全跳过验证的训练轨迹一致。只用 `no_grad()`、忘记 `eval()` 的对照会额外抽掩码，最后参数最大差约 0.0535212492。这个结论只针对本程序；随机增强或自定义会写状态的模块需要另查。

## 检查与边界

`check_examples.py` 的 19 组检查涵盖：Dropout 模式、eval 求导、BN biased/unbiased 手算与缓冲区、单值报错、验证模式/RNG、排列跨轮恢复、无效状态拒绝、weights_only 往返、三种 RNG、对象构造时点、深快照、累积中间边界拒绝、四个遗漏状态对照、磁盘恢复和拒覆盖。

独立验证器读取真实 JSON，用 NumPy 单独实现 MLP 前向、ReLU 导数、MSE 梯度、SGD 动量和更新，复算 6 步正例及 12 步遗漏状态对照，另核对 BN 和 CSV。它不调用训练程序的前向或反传。

```powershell
.venv\Scripts\python.exe -X utf8 research/reading/torch-checkpoints-verify.py
```

验证器读取维护记录中的正式目录并执行两章独立 Python 块。练习答案容器数量只检查版式，答案由单独人工核算。

<a id="two-frames"></a>

## 同一段输入换一位同伴

在本目录执行。两帧各有三个数，依次表示查询、键和值。第一帧是 (1, 1, 10)，第二帧是 (2, 2, 20)。要放进更宽的批次时，在末尾补行。只想先看直观区别，比较 `alone` 和四种 `mean` 即可。

~~~sh
python padding_check.py --width 2
python padding_check.py --width 4
python padding_check.py --width 11 --pad -20
~~~

第一条没有补行。第二条末尾多了两行零。`neither` 两处都没处理，`keys` 在注意力里忽略补齐的键，`pool` 只对前两行的输出求平均，`both` 两处都处理。只有最后一种能在这三次运行中一直得到约 18.0593。此处 [MultiheadAttention](https://docs.pytorch.org/docs/2.8/generated/torch.nn.MultiheadAttention.html) 的布尔键掩码以 True 表示忽略。查询所在的行是否进入均值，要另外筛选。

再看 `padded_gradient_l1`。它把短样本的均值对所有补入数值的偏导取绝对值再相加。默认实验只屏蔽键时，这个和仍是 1.25。因为补行的查询会去读真实的值，结果还被算进了平均数。程序还改变同伴的内容并检查短样本输出，另外用梯度检查两个样本是否互相影响。全程使用单头、单位投影、有限输入和正的有效长度。这里只研究算子，不能直接修改现成语音模型约定的窗口。

常见问题：

- 现有输出目录：换新名字，保留旧实验。
- 模型或参数顺序变化：这是迁移，不是原样续训；不要用 `strict=False` 掩盖。
- 重新设相同 seed：回到随机序列开头，不是第 3 步之后。
- 只恢复权重：仍缺动量、学习率时间和数据位置。
- 细小差异：先查版本、dtype、设备、线程和随机消费顺序，不要先放宽误差。

本例没有异步预取、多 worker 随机增强、多 GPU、混合精度缩放器、分布式分片或中途梯度累积。它证明当前 CPU 程序的恢复一致，不保证跨设备、版本、平台逐位一致。更大系统还需分别保存各进程 RNG、分片和数据进度。

出处见两章正文和 `research/reading/torch-checkpoints-notes.md`。四点回归、模式探针、遗漏状态对照和 NumPy 复算均为原创。

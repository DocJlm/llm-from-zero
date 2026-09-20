# Lab 15：分批、损失输入与优化规则

对应第四编407–409。这个实验使用原创小矩阵与309已有的四条构造回归记录，检查分批统计、损失接口和参数更新。没有下载数据、调用模型API或执行GPU训练。

## 环境与命令

固定Python3.12、PyTorch2.8.0和NumPy2.5.3；实际检查环境为Python3.12.10 / torch2.8.0+cpu / NumPy2.5.3。浮点数用float64，设备CPU，程序在当前进程设置Torch线程数1，DataLoader使用num_workers=0。

在已建立的独立虚拟环境安装。Windows/Linux CPU：

```bash
python -X utf8 -m pip install numpy==2.5.3
python -X utf8 -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```

macOS Apple Silicon：

```bash
python -X utf8 -m pip install numpy==2.5.3
python -X utf8 -m pip install torch==2.8.0
```

命令沿用已核查的[官方2.8.0安装分支](https://pytorch.org/get-started/previous-versions/)，本实验只需torch。NumPy2.5.3要求Python>=3.12。这里不将macOS arm64 wheel的方案承诺为Intel Mac安装方法，也没有重新执行所有平台安装。已有对应环境无需重装；不改其他lab的固定依赖。

在仓库根目录运行，Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/15-batches-loss-optimization/batches_loss_optimization.py
.\.venv\Scripts\python.exe -X utf8 labs/15-batches-loss-optimization/check_examples.py
```

macOS/Linux用 `./.venv/bin/python`，已激活环境时可用 `python`。

主程序默认只打印JSON。保存时指定尚不存在的新目录：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/15-batches-loss-optimization/batches_loss_optimization.py --output-dir labs/runs/lab15-first
```

生成 `report.json` 与 `optimizer-probes.csv`。已有目录会被拒绝，不覆盖旧结果。报告保存原始构造数据、形状、标签、mask、参数、优化器配置与真实结果；CSV是**人为指定梯度的更新规则观测**，不能称为模型训练损失曲线。

## 1. 四条记录分成3+1

原始数据：

```text
t1: x=1, y=3
t2: x=2, y=5
t3: x=4, y=8
t4: x=5, y=11
```

Dataset单条x/y形状均为(1,)，默认整理后的两批为(3,1)、(1,1)。编号列表与标签共同保留。自定义collate从原始字典构造同样的批，检查它与默认方案数值一致。

评估固定预测为2*x，不更新任何参数。平方误差为[1,1,0,1]：

- 两批均值为2/3和1。
- 误差总和3、样本数4，正确MSE=.75。
- 错误的批均值再平均为5/6。
- drop_last=True且不shuffle只读t1/t2/t3，不能算作全数据评估。

shuffle使用独立Generator，seed=20260919，连续遍历两轮；每轮每条出现一次。记录实际批顺序，不要求每两轮必然不同。

## 2. 损失的输入和分母

三类CE的完整logits：

```text
[[ln(2), 0, 0],
 [0, ln(2), 0]]
```

类别概率分别[.5,.25,.25]、[.25,.5,.25]；索引标签[0,2]，int64。两条loss是ln2和ln4，mean为1.5ln2≈1.0397207708。mean对logits的梯度：

```text
[[-.25, .125, .125],
 [ .125, .25, -.375]]
```

软标签为[[.5,.25,.25],[.1,.7,.2]]，mean为1.4ln2≈.9704060528；梯度为(p-target)/2。它们是教学指定的目标分布，不是真实模型或标注者的置信度测量。

检查函数 `checked_ce` 刻意限定二维[N,C]、C>=2，覆盖索引与软标签两种输入：

- 索引为int64[N]，数值在[0,C)或等于ignore_index。
- 软标签为浮点[N,C]，有限、在[0,1]、逐行和为1。
- logits有限浮点，空样本/全忽略标签明确报错。
- 权重向量为同dtype/device的非负有限[C]。
- 无效输入主动拒绝；不是因为原生CE在所有错误情况下都会替调用者检查。

启用类别权重[1,2,3]后，索引标签加权CE的分母是1+3=4，结果7ln2/4≈1.213007566；浮点软标签的原生mean口径仍按样本数2平均，本例为2.9ln2≈2.010126824。不能把所有“mean”都当成同一种权重归一化。

追加一行logits[1,2,3]、标签-100，CE ignore_index=-100；只剩两条有效标签，平均值保持不变，被忽略行梯度为零。全被忽略时本lab选择抛出ValueError，调用者应明确选择跳过等策略，不能靠NaN或虚构零损失继续更新。

序列布局对照为[B=2,T=2,C=3]，logits与targets完整保存在token_layout。目标[[0,2],[-100,1]]；展平成[4,3]与[4]、或把类别维移成[B,C,T]都得到4ln2/3。按句子均值再平均却得到1.25ln2，含义不同。

### BCE与mask

稳定BCE例子：

```text
logits  = [1000, -1000, 0, ln(3)]
targets = [0, 1, 1, 1]
```

逐元素loss为[1000,1000,ln2,ln(4/3)]，mean≈500.2452073133，mean梯度[.25,-.25,-.125,-.0625]。不先sigmoid，不用clip掩盖梯度。

mask例子logits为2×2全零，目标[[1,0],[0,1]]，mask[[真,假],[真,真]]。仅3个有效元素，mean=ln2；将被忽略loss置零后直接按4个元素mean会错误得到3ln2/4。

`checked_masked_bce` 先按布尔mask选择有效值，再做有限值/范围校验和损失计算。这样允许无效填充位置存在NaN而不送进BCE；这不意味着任意上游网络里生成的NaN都能靠末端mask修复。有效值本身非有限会被拒绝。全空mask报错。

## 3. 优化器规则的可手算观测

每个方案都从标量参数θ=1开始，学习率.1；依次人为提供梯度[2,-1,3]。这不是用数据计算的梯度轨迹，而是隔离更新公式的观测：

| 方案 | 额外设置 | 三步后的参数 |
|---|---|---:|
| SGD | 无momentum/decay | .6 |
| Momentum SGD | momentum=.9,dampening=0 | .348 |
| Adam | betas=(.9,.99),eps=1e-8,decay=0 | .8099008374 |
| AdamW | 同上且decay=0 | .8099008374 |

保存每一步参数和momentum/一阶矩/二阶矩状态。用独立普通Python标量公式逐步核对；没有把更小的参数数值当成更好的优化结果，更没有算法性能排名。

解耦衰减对照重新从θ=1、全新状态开始，提供实际零梯度Tensor，lr=.1、decay=.1：

- 默认耦合L2的Adam先把.1θ加进梯度，结果约.90000001，矩状态变成非零。
- AdamW单独缩放θ，得到.99，矩状态仍为0。
- PyTorch2.8 Adam显式设置decoupled_weight_decay=True时可匹配AdamW。
- `grad=None` 与保存了零Tensor不同：本版本AdamW会跳过前者，不能把这个例子写成“没有梯度时也必然衰减”。

## 4. 大batch、3+1累积与错误累积

都用原回归数据、Linear(1,1)、w=b=0、CPU float64、SGD lr=.05。大batch一次求均值梯度[-50,-13.5]，一步后w2.5/b.675/MSE3.093125。

正确累积：先清零，前三条的loss_sum除以总数4再反传，最后一条也除以4；两次反传之间不更新参数，最后只step一次，结果与大batch一致。

错误累积：每个microbatch先mean，再各除以microbatch数量2，实际把3条组与1条组各占一半。梯度为[-70,-49/3]，一步后w3.5/b.8166667。

另存“每批分别更新”的对照：前三条更新一次，再用新参数算最后一条并更新一次，得到w2.9833333/b.83。它有两次optimizer.step，不是同一个大batch更新。

如果目标有mask，累积所除的应是整次更新的有效元素数或该损失定义的权重分母。此处单输出、无mask，所以恰好等于样本数4。

## 5. 调度时点

独立标量参数1，每次提供梯度1，SGD lr=.1；StepLR(step_size=2,gamma=.5)，每次参数step之后调用一次scheduler.step：

```text
本次使用lr: [.1, .1, .05, .05, .025]
下一次的lr: [.1, .05, .05, .025, .025]
```

这里只演示按优化器更新次数推进。若每个epoch后才调用，则同一个step_size=2就指两轮；不能只看参数名猜时间单位。没有使用验证表现调整调度，也没有保存续训。

## 检查和排错

27组检查涵盖分批形状/对应关系/shuffle复现/drop_last，CE硬软标签/类别权重/有效分母/差分梯度，BCE极端logits、mask与无效值，优化器逐步标量复算、AdamW衰减的None边界，不等大小累积、调度时点及新目录保存。default CLI在独立临时目录测试不写文件。

如果报空有效标签，先核查mask与数据，不能直接除以1让程序继续。如果最后一批出错，打印实际shape，不要先丢数据。如果累积结果不等于大batch，检查参数是否中途变化、平均分母、是否多step了几次。本实验模型没有随机前向或批间耦合；不能据此保证所有模型在改变分批方式后都完全等价。

这个lab足够小，无需GPU；没有测真实吞吐或训练成本。所有大模型相关解释仍要在后续架构、序列损失、分布式训练章节中补上具体条件。

## 技术出处

PyTorch2.8 [数据加载](https://docs.pytorch.org/docs/2.8/data.html)、[CrossEntropyLoss](https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html)、[BCEWithLogitsLoss](https://docs.pytorch.org/docs/2.8/generated/torch.nn.BCEWithLogitsLoss.html)、[SGD](https://docs.pytorch.org/docs/2.8/generated/torch.optim.SGD.html)、[Adam](https://docs.pytorch.org/docs/2.8/generated/torch.optim.Adam.html)、[AdamW](https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html)、[StepLR](https://docs.pytorch.org/docs/2.8/generated/torch.optim.lr_scheduler.StepLR.html)，以及已安装2.8.0+cpu的对应Python函数源码。

实际阅读范围和验证记录归档在research/reading/torch-optimization-*；没有把API文档阅读冒充原论文或所有实现分支的全面审计。

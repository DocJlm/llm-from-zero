# Lab 13：模块、初始化与一次完整训练更新

对应 [404 参数管理](../../docs/zh-cn/course/04-neural-networks/modules-and-parameters.md)、[405 激活与初始化](../../docs/zh-cn/course/04-neural-networks/activations-and-initialization.md)、[406 训练更新](../../docs/zh-cn/course/04-neural-networks/training-step.md)。

这三个实验分别回答：模型怎样找到参数、初始化怎样影响数值传播，以及一步训练实际改变什么。所有输入是本书明确构造的数据或固定种子的随机数。XOR 仍是手工权重；六层 ReLU 只观察初始化，没有训练目标；只有四条回归数据执行了真实的 100 次更新。

## 固定环境

- Python 3.12；实际检查为 3.12.10。
- PyTorch 2.8.0；实际为 Windows CPU 构建 2.8.0+cpu。
- NumPy 2.5.3。
- 计算设备为 CPU，浮点计算默认 float64；buffer 类型演示会主动转换一个独立对象为 float32。

NumPy 2.5.3 的包元数据要求 Python>=3.12，PyTorch 2.8.0 要求 Python>=3.9。本实验固定 Python 3.12，不改变其他 lab 的依赖版本。使用已经学过的独立虚拟环境；不要直接改系统全局依赖。

Windows/Linux 的 CPU 安装命令：

```bash
python -X utf8 -m pip install numpy==2.5.3
python -X utf8 -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```

macOS Apple Silicon 的命令：

```bash
python -X utf8 -m pip install numpy==2.5.3
python -X utf8 -m pip install torch==2.8.0
```

安装分支依据 [PyTorch 官方历史版本页的 2.8.0 小节](https://pytorch.org/get-started/previous-versions/)。这里只需 torch，不需图像或音频附加包。此前核查的 Python 3.12 macOS wheel 为 arm64，不将这些命令承诺为 Intel Mac 的安装方案。程序明确用 CPU，不使用 CUDA/MPS。跨平台实际安装没有在本实验中逐一执行。

`requirements.txt` 记录精确的两项版本。Windows/Linux 应先按 CPU 索引安装 torch，避免让默认索引替你选择不同构建。已具备对应环境时不必重装。

## 运行与保存

以下命令在仓库根目录执行。Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/13-modules-and-training/modules_training.py
.\.venv\Scripts\python.exe -X utf8 labs/13-modules-and-training/check_examples.py
```

macOS/Linux 使用 `./.venv/bin/python` 替换解释器路径；激活环境后可以写 `python`。第一个命令打印 JSON，不写任何结果文件。第二个命令运行 27 组针对性检查。

需要保留本次结果时，指定一个**不存在的新目录**：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/13-modules-and-training/modules_training.py --output-dir labs/runs/lab13-first
```

将生成：

- `report.json`：版本、脚本哈希、原始数据、参数、实验条件与全部观测。
- `regression-history.csv`：真实的 100 次回归更新，逐次保存更新前后参数、损失和所用梯度。

目录已经存在时，即使里面为空，也拒绝覆盖。再次保存请换一个名字。文件使用 UTF-8，JSON 禁止 NaN/Infinity。程序在当前进程将 Torch 线程数设为 1，不调用外部数据、付费 API、网络或 GPU。

## 模块与参数实验

原始四点及标签为：

```text
X = [[0,0], [1,0], [0,1], [1,1]]
y = [0,1,1,0]
hidden.weight = [[1,-1], [-1,1]]
hidden.bias = [0,0]
output.weight = [[2,2]]
output.bias = [-1]
H = relu(X @ hidden.weight.T + hidden.bias)
Z = H @ output.weight.T + output.bias
```

这里参数按 `Linear` 的“输出 × 输入”布局保存。输出为 `[-1,1,1,-1]`，非负分数判为 1。模型包含 9 个参数元素，程序没有训练这些值。

另一个独立模块计算 `(x-3)*2+1`，输入为 `[2,4]`，输出为 `[-1,3]`：

- 乘数 2、偏置 1 是 `Parameter`。
- 训练侧事先确定的中心 3 作为 buffer，演示管理身份。
- `scratch=9` 是普通 Tensor 属性。

转换为 float32 时，参数和 buffer 转换，普通 Tensor 属性保持 float64。这个例子没有从验证数据计算均值，也没有声称它是一套完整预处理管线。

检查还覆盖非方阵权重方向、只改变最后一维、冻结后的总量与可训练量、普通 Tensor 有梯度但不被参数更新、非持久 buffer、ModuleList、共享参数去重及模块调用路径。

## 激活、对称性和初始化实验

激活输入为 `[-8,-2,-1,0,1,2,8]`。逐项记录 sigmoid、tanh、ReLU、精确 GELU 的值和局部导数。GELU 结果另用 `math.erf` 表达的正态累积分布和中心差分核对，ReLU 检查当前实现对零点返回零梯度。

手算对称网络用单输入 x=1、目标0、两个相同隐藏单元 w=1/b=0、输出权重均1，无输出偏置。预测2、平方损失4、两组对应权重梯度均4。只把第一层权重各减0.1×4，均得到0.6。报告明确这段只显示相等的更新，**不是完整训练一轮的轨迹**。

死单元反例使用 x=[1,2]、w=0、b=-1、目标均1，输出 ReLU 全零，w/b 梯度也均零。它只支持这个输入范围和计算图中的结论。

默认 `Linear(4,3)` 使用 seed=20260919。记录实际权重和偏置，并将构造器的随机序列与 `uniform(-0.5,0.5)` 对照。默认权重分布方差为1/12，ReLU Kaiming 目标方差为1/2；这些是分布理论值，不是12个抽样权重的样本方差。

### 六层传播实验

配置固定为：

| 配置 | 值 |
|---|---|
| seed | 20260919 |
| 输入 | 128×64，标准正态抽样 |
| 层数/宽度 | 6 层，每层 64→64 |
| 偏置 | 全部为零 |
| 激活 | ReLU |
| 每层权重 | 相同基础正态矩阵 × scale × sqrt(2/64) |
| scale | 0.25、1、2 |
| 前向统计量 | 每层所有元素的平方平均值，以及均值 |
| 反传探针 | 最后一层所有输出的均值 |
| 梯度统计量 | 探针对输入梯度的均方根 RMS |

先按固定顺序抽取输入，再抽取六个 64×64 方向矩阵；三种幅度复用这些数。不因每个方案单独抽样而引入另一项变化。

正式结果中，输入二阶矩为0.9902313992。六层后：

| scale | 二阶矩 | 输入梯度 RMS |
|---:|---:|---:|
| 0.25 | 5.8229340130e-8 | 4.8389517577e-8 |
| 1 | 0.9769262169 | 1.9820346399e-4 |
| 2 | 4001.4897844 | 0.01268502170 |

每层统计量都在报告中。种子、生成顺序、形状及脚本哈希共同给出重建条件；报告不复制32万字符的全部随机矩阵。固定版本同设备可按代码重建，不承诺不同平台/版本浮点位完全相同。

二阶矩与方差分开命名。零偏置 ReLU 的正齐次性使第k层输出乘scale^k、二阶矩乘scale^(2k)，第6层均值探针的输入梯度乘scale^6。检查逐层核对这些比例。此处没有数据标签、没有参数更新，不应将层数横轴叫作训练步数。

## 回归训练数据与更新

完整原始训练输入：

```text
x = [1, 2, 4, 5]          # 题数
y = [3, 5, 8, 11]        # 构造的分钟数
prediction = w*x+b
loss = mean((prediction-y)^2)
```

保持 `x`、`y` 都为 `(4,1)`。模型为 `Linear(1,1)`，w=b=0，float64 CPU。优化器是 SGD，lr=0.05，momentum=0，weight_decay=0，foreach=False，fused=False；固定执行100步，每步都用全部4条训练记录。

首步：

- loss=54.75。
- grad_w=-50，grad_b=-13.5。
- 更新后w=2.5、b=0.675。
- 用更新后参数重新前向，loss=3.093125。

第二步的新梯度为11.55、2.85，更新后w=1.9225、b=0.5325。

100步后w=1.9173484890515413、b=0.9846731465905366、MSE=0.16342882040177895。它接近这四点的解析最小二乘结果w=1.9/b=1.05/MSE=0.1625；没有因此证明真实用户用时预测有效。

CSV 的 `step` 从0开始：第0行记录第一次更新，行中的 `weight/bias/loss` 是更新前状态，`weight_grad/bias_grad` 是该状态的梯度，带 `_after` 的字段是该次更新后的新状态。第99行完成第100次更新。最终报告的 `final` 对应最后一行的更新后状态。记录后不再多做一步。

这100步只演示训练计算，没有调用验证集或测试集，没有按测试表现挑选步数，也没有加入早停。评估和泛化的含义沿用第三编，不把训练下降自动当泛化提升。

## 检查与排错

`check_examples.py` 的27组检查覆盖：

- 参数布局、注册、buffer与普通属性、共享参数等模块行为。
- 激活解析值/导数、中心差分、零点约定、死单元与对称梯度。
- 默认初始化的边界与随机序列、六层正缩放关系、相同种子复现。
- 前向/反传不更新参数，step更新且保留参数对象，旧loss不随参数自动变化。
- 独立使用普通Python求和，重算100行的损失、解析梯度、更新前后参数。
- 非零参数处数值差分；mean/sum/none；忘记清零、复用旧梯度、广播错位。
- 无效步数/非有限学习率被拒绝；溢出不保存；默认CLI不写文件；新目录保存及重复目录拒绝。

正文的18道答案由人工逐题核算，不能用“出现了18个折叠容器”替代正确性审查。

常见错误：

- `No module named torch`：确认运行和安装用同一个虚拟环境解释器。
- 类型不匹配：确认数据与模型均为float64，别把独立的float32 buffer演示对象混进回归。
- 参数列表为空：检查是否把普通Tensor或普通列表误当注册参数/子模块。
- 保存时报目录已存在：换新路径，不删除之前的实验来掩盖差异。
- 把方差写成二阶矩或反过来：检查是否减去了均值平方。
- 首步不是2.5/.675：核对零初值、lr=.05、四条数据、mean口径及目标列形状。

无需降低到更小机器规格；这只是CPU小矩阵和两参数训练。若自行把六层实验缩成更窄的网络，可以运行更轻，但抽样波动会更大，应另存配置和结果，不沿用本表数值。

## 一手依据

接口以 [PyTorch 2.8 Module](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html)、[Linear](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Linear.html)、[Parameter](https://docs.pytorch.org/docs/2.8/generated/torch.nn.parameter.Parameter.html)、[GELU](https://docs.pytorch.org/docs/2.8/generated/torch.nn.GELU.html)、[初始化](https://docs.pytorch.org/docs/2.8/nn.init.html)、[SGD](https://docs.pytorch.org/docs/2.8/generated/torch.optim.SGD.html)、[MSELoss](https://docs.pytorch.org/docs/2.8/generated/torch.nn.MSELoss.html)为准。已安装的2.8.0+cpu Python源码也核查了Linear构造与reset_parameters、calculate_gain。

实际阅读范围、执行环境、保存结果与正文验证见仓库 `research/reading/torch-modules-notes.md`。没有声称通读全部PyTorch网站或底层C++/CUDA源码。

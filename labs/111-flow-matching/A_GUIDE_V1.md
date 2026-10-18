# Lab111 A：亲手改变路径，再看误差来自哪里

先准备Python 3.10或更新版本，在本书仓库根目录打开终端。下面两份入口都只用Python标准库，不需要安装Torch、下载权重或准备图片。路径中的`labs/111-flow-matching`是仓库内的文件夹；命令中的`python -X utf8`表示用UTF-8输出中文。

本次操作有两种：`a_playground.py`根据你给的数重新计算；`a_read_evidence.py`核对并显示仓库里已经保存的报告。前者让你做小实验，后者让你追查本书采用过的证据。不要把显示旧报告算成重新完成了里面的检查。

## 1. 用四个数看清位置和速度

先运行：

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py pair
```

输出是JSON：左边是字段名，右边是数值或数组。先找`result`里的四项：

| 字段 | 默认结果 | 它表示什么 |
| --- | --- | --- |
| `position` | `[1.5, 0, 0.5, 2]` | 时间0.25时的位置 |
| `velocity` | `[-2, 4, 2, -4]` | 每单位时间的变化量 |
| `Euler_next` | `[1.3, 0.4, 0.7, 1.6]` | 按当前速度走0.1时间后的近似位置 |
| `exact_conditional_next` | 约`[1.3, 0.4, 0.7, 1.6]` | 直接代入时间0.35的路径位置 |

默认端点是`[2,-1,0,3]`和`[0,3,2,-1]`。第一格从2走向0，所以速度是−2；在0.25时走过四分之一，位置是1.5。再走0.1，减少0.2，得到1.3。线性路径速度不变，Euler这一步在精确算术中应准确；实际输出约2.22e−16的`local_error_L2`是浮点舍入量级。

再改变路径，保留端点和时间：

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py pair --path cosine
```

这里用`alpha=sin(pi*t/2)`、`sigma=cos(pi*t/2)`，位置仍是`alpha*target+sigma*noise`。速度使用这两个系数的导数。此时一步Euler与直接代入下一时刻的位置不同，默认局部误差约0.0376721。只换路径就能出现数值误差，并不需要先训练一个网络。

尝试把步长减半：

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py pair --path cosine --dt 0.05
```

比较的是从同一时刻出发的一步误差，走过的时间长度也变了，不能称为“同一整段生成更准”。若要换端点，可在子命令后写`--noise 1 0 --target 0 2`。两个数组长度必须相同；每个数组允许1至32个数，数值须有限且绝对值不超过1000000。`time`和`time+dt`必须处在0至1，`dt`不能为负。

这一步的终点已经给定，所以我们在检查条件路径。生成时模型并不知道终点；下面改用已知解析式的整体速度场。

## 2. 准确的速度，也可能被一步Euler走错

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py gaussian --nfe 1
```

本例源分布是标准高斯，目标是均值`[2,-1]`、协方差仍为单位阵的高斯。训练路径假设两端独立配对、线性插值。程序直接使用这条分布路径的准确边缘速度，不训练模型。默认起点为`[1,1]`，准确ODE终点为`[3,0]`；一步Euler却到达`[2,-1]`。

这是因为时间0时速度为`mean-start`。把该速度保持整整一个时间单位，会让任何起点都落到目标均值。准确的连续运动需要随后更新速度，才能保留终点应有的分散程度。把这里的`--start`换成另一组两个数，就能检查“一步都到均值”这个结论。

本例为了手算使用等方差高斯。B路线的G分布采用均值`[1.25,-0.75]`和标准差`[0.6,1.1]`；两者不是同一份实验配置，不应合并结果。

## 3. 每种方法给16次询问机会

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py budget --nfe 16
```

本例每次询问都计算一次解析速度。输出中的`methods`有三行：

| 方法 | 步数 | 每种方法实际NFE | 默认终点误差L2，约 |
| --- | ---: | ---: | ---: |
| Euler | 16 | 16 | 0.109313 |
| 显式中点 | 8 | 16 | 0.000383421 |
| RK4，3/8规则 | 4 | 16 | 0.0000893942 |

中点每步问两次，RK4每步问四次。这里三种方法各自用16 NFE，总共48次，程序会实际计数；它们并非各走16步。误差都对同一准确终点`[3,0]`计算。这个例子中RK4误差最小，不代表所有速度场、预算和精度下它都最优。

把NFE改为4、8、32，可观察同一个场上预算变化的影响。`budget`要求正的4的倍数，最多4096。若只比较中点法，可运行：

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py gaussian --method midpoint --nfe 16
```

`--method`还可取`euler`或`rk4`。Euler没有倍数限制，中点要求2的倍数，RK4要求4的倍数；三者都要求NFE为1至4096的整数。路径记录会抽稀到约33个点，但`field_evaluations`仍计入全部实际调用。

## 4. 增加求解精度，能不能修正一个偏掉的场

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py gaussian --method rk4 --nfe 64 --bias 0.2
```

`bias`只给第一坐标的速度加一个常数。它是人为设置的误差，便于分开检查原因；不是某个训练模型的实测偏差。

| 字段 | 默认结果，约 | 比较双方 |
| --- | --- | --- |
| `true_field_exact_endpoint` | `[3,0]` | 无偏准确场的终点 |
| `used_field_exact_endpoint` | `[3.249290096,0]` | 加偏后场的准确终点 |
| `numerical_endpoint` | `[3.249290356,0.0000000693]` | RK4实际算出的终点 |
| `solver_error_L2` | 2.69e−7 | 数值终点对加偏场准确终点 |
| `given_field_bias_error_L2` | 0.249290096 | 两个准确场终点之差 |
| `endpoint_error_L2` | 0.249290356 | 数值终点对原始真值 |

求解器已经非常准确地走完了“加偏后的场”，却依然离原真值约0.24929。增加NFE主要减小第一种误差，不能把场本身改正确。报告也保存三份误差向量；前两份向量相加等于第三份。它们的L2长度一般不能直接相加，因为方向可能不同。

想理解0.24929从何而来，可以回到正文第8.4节：速度偏差沿轨迹受到收缩与扩张的影响，终点偏移为`bias*sqrt(2)*asinh(1)`，并非简单的`bias*1`。

## 5. 保存自己的结果，保留每次输入

默认命令只把结果打印到终端。需要保留时，在子命令后加一个新文件名：

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py budget --nfe 16 --output labs/111-flow-matching/results/my-flow-01.json
```

文件里包含命令所对应的参数、结果、Python版本、脚本SHA256与UTC创建时间。用另一组参数比较时，改成`my-flow-02.json`等新名字；程序拒绝覆盖已有文件。SHA256用于辨认脚本版本，不能证明一份报告的内容可信或经过独立审查。学习记录还应写清你改变了什么、预期是什么，以及实际结果是否支持预期。

若终端提示找不到脚本，先确认当前目录是仓库根目录。若提示找不到`python`，需先使本机Python命令可用；这两个入口没有额外的`pip install`步骤。若提示输入不合法，按错误信息修改参数，不要靠删掉校验来让命令通过。`--help`可显示各子命令的选项，例如`a_playground.py gaussian --help`。

## 6. 追查旧报告，包括没有通过的那一项

```powershell
python -X utf8 labs/111-flow-matching/a_read_evidence.py
python -X utf8 labs/111-flow-matching/a_read_evidence.py --group solvers --failures-only
python -X utf8 labs/111-flow-matching/a_read_evidence.py --group likelihood-fp32 --case 1
```

第一条列出12组报告、110条历史记录，其中109条记录为通过、1条为失败。这个总数混合了代数、小张量、材料和设计检查，不表示110次模型实验。后两条分别展示原失败和后来范围更小的补核：Guide图像Hutchinson分支曾因FP64输入与FP32内部投影不匹配失败；改用FP32的定点核对通过，不能由此宣称原FP64分支已修好。

入口会先核对12份原报告的长度和SHA256，再显示内容。读取不需要未提交的上游缓存；也不会启动原检查脚本。`--group foundations --case 1`可查看第一项四坐标证据；`--group d-mechanisms`先列出该组的编号，再用`--case`选择。编号从1开始，`--case`与`--failures-only`不能同时用。

报告身份不一致时，先核查是否修改或拿错了文件，保留差异；不要重跑旧脚本覆盖证据来消除提示。复做历史检查需要其各自清单绑定的缓存、环境和新的输出版本，具体条件见[实验总入口](README.md)。本指南的新CLI检查独立保存在[reader-interface-v1报告](results/reader-interface-v1/report.json)：13项通过，历史110条没有重跑。

## 7. 从小计算走向完整设计

接下来可以按问题选路线。B研究“怎样学得更接近正确场”，采用原创二维分布和既有原创关系图，区分路径、配对、参数化、求解器与质量指标。C研究“能否复现作者规定的行为”，分别锁定RF和SD3的代码、权重、输入、评测资产与许可。D研究“换设备后实验含义是否保持”，规定全局批、梯度累积、混合精度、恢复和真实资源计量。

三条路线已有完整设计，训练、完整生成和质量结果仍为`not_started/null`。阅读设计不自动执行这些作业。A的数学现象不能替代B的学习效果，C的加载接口检查不能替代真实模型质量，D的参数字节算术不能替代峰值测量。正文第8节把它们连成一个可以逐项复查的实验过程；具体算法与数据身份从[README](README.md)中的B/C/D采用入口继续。

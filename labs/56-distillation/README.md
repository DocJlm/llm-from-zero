# Lab56：教师分布、学生前缀与一次蒸馏更新

这个实验有两个提示、A/B两个事件、固定两步输出。教师是一张作者写定的概率表，学生是34参数的5→4→2 tanh网络。它让你检查软目标、前缀来源和梯度的区别，不训练中文模型，也没有下载权重或调用接口。

`fixture.json` 在运行前冻结，seed5601产生的34个初始数也保存在其中。六个分支从同一初态各做一次SGD，不是连续训练六步。

## 运行

正式记录使用 Python3.12.10 / PyTorch2.8.0+cpu，CPU float64、1线程。项目已有对应环境时，从仓库根运行：

```powershell
.venv/Scripts/python.exe -B -X utf8 labs/56-distillation/run_lab.py --output labs/56-distillation/outputs/my-distillation
.venv/Scripts/python.exe -B -X utf8 labs/56-distillation/checks.py
.venv/Scripts/python.exe -B -X utf8 labs/56-distillation/verify_saved.py labs/56-distillation/outputs/my-distillation/report.json
```

输出目录必须不存在，程序拒绝覆盖。省略 `--output` 时只打印摘要，不写报告。脚本以自身位置寻找fixture和代码；输出路径按当前工作目录解释。代码没有隐式长训练、模型下载、收费API或GPU分支。

需要独立环境时：

```text
python -m venv .venv-distillation
<新环境Python> -m pip install -r labs/56-distillation/requirements.txt
<新环境Python> -B -X utf8 labs/56-distillation/run_lab.py
```

Windows新解释器为`.venv-distillation/Scripts/python.exe`，Linux为`.venv-distillation/bin/python`。macOS用普通`torch==2.8.0`包；Linux/Windows的CPU包版本固定在requirements中，安装入口见[PyTorch官方历史版本](https://pytorch.org/get-started/previous-versions/#v280)。当前程序明确在CPU运行。正式旧报告的身份包含运行版本；换版本应新建自己的报告，再验证自己的报告，不声称不同运行时逐位相同。

## 每一行是什么

六行输入是两个提示各自的空前缀、A前缀、B前缀。输入`[6,5]`的5维是2维提示one-hot和3维前缀one-hot，输出logits为`[6,2]`。四个参数张量为`W_in[5,4]`、`b_hidden[4]`、`W_out[4,2]`、`b_out[2]`，共34个数。

这里没有EOS、PAD、真实分词、变长输出或sequence shift。每行已经表示一个完整前缀，下一事件只有A/B。输入的30坐标也做差分，但扰动one-hot是导数检查，不是重新定义一条自然语言提示。

教师条件概率为：

| 提示 | 前缀 | P(A) | P(B) |
|---|---|---:|---:|
| 学新概念 | 空 | .60 | .40 |
| 学新概念 | A | .55 | .45 |
| 学新概念 | B | .05 | .95 |
| 回顾旧概念 | 空 | .45 | .55 |
| 回顾旧概念 | A | .95 | .05 |
| 回顾旧概念 | B | .40 | .60 |

教师众数分别BB/AA，greedy却是AA/BB。固定资料参考序列人为选为AA/BB。因此硬众数与固定资料软目标改变了**监督形式和前缀来源两个条件**；它们的差异不能单独归因于软标签。

## 六个分支及真实结果

均为SGD lr=.05、momentum0、weight decay0、无裁剪、一次更新。下表是`outputs/cpu-formal-v1/report.json`中的本次实际结果：

| 分支 | 更新前loss | 更新后同公式loss |
|---|---:|---:|
| teacher众数硬NLL | .6954767891 | .6939500926 |
| 固定资料前缀forward KL，T1 | .0232658870 | .0225042954 |
| 固定资料软CE，T2并乘T² | 2.7833092232 | 2.7825377942 |
| 学生前缀精确期望，停测度梯度 | .1357291228 | .1351612745 |
| 同一期望，完整分布梯度 | .1357291228 | .1353927942 |
| 每提示3条采样轨迹，停采样梯度 | .1290784012 | .1287849614 |

这些目标有不同的常数、缩放或前缀，**不能直接按loss大小给算法排名**。每分支另报告同一教师/学生完整两步联合分布上的forward KL、reverse KL和TV。它们衡量对作者表格的贴合程度，不是事实正确率或语言质量。

半梯度分支更新后的`.1351612745`沿用本步固定初态测度；如果用更新后学生概率重新加权，得到`.1353004823`。报告分别命名，避免把两种含义都写作“after loss”。完整分布分支每次前向都重新算学生权重。

固定资料有4个预测位置，loss除4。精确期望是两提示、每条两步平均，也除4，但第二步A/B上下文按学生概率加权，不能把6行均分。采样共6轨迹、12位置，除12。此次两个提示各采到AB、BA、BB，访问次数为`[3,1,2,3,1,2]`；小样本结果无需等于精确期望。

## CE/KL和温度对照

固定前缀下，CE与forward KL差一个教师熵，学生梯度一致。固定采样权重时也一致。但是对学生怎样进入后续前缀也求导时，教师熵会受状态访问概率加权。本例后继教师熵不等：两提示的`H(P_A)-H(P_B)`分别约`.4896235704`与`−.4744964237`。完整CE与KL梯度的最大坐标差约`.0068259282`，与独立的熵加权项吻合。

T2分支的另一诊断是在**同一T2**下去掉T²，梯度变为四分之一。它不声称T1与T2的梯度完全相同。轨迹采样温度固定1，和匹配软目标的T2分开。

## 检查和保存

`distill.py`用PyTorch构建网络与显式目标；`oracle.py`只用标准库独立实现前向、目标和中心差分。正式运行45项检查通过；六分支加完整CE诊断，共7×(34参数+30输入)=448差分坐标、896标量前向。h=1e−6，最大绝对误差`4.1303e−10`，低于预定`2e−7`。

`checks.py`另有23项输入、身份与JSON schema检查；`verify_saved.py`从固定数组重建全部分支，重新生成轨迹、计算448差分和一步更新，并对报告的**每个字段、类型、数组长度及值**进行比较。源码/词表/teacher表/tapes/版本/归约或任何报告字段改变都会被发现。它不是只读一个`passed=true`。

只保存JSON，不提供通用checkpoint或长训练恢复接口。所有初始数组、梯度、更新后参数、基点测度与轨迹都在报告里，可重算这次确定性一步。没有Dropout、随机batch或在线多步生成；不能把此契约当成生产训练的RNG/数据游标恢复方案。

34个float64学生权重272字节，梯度272字节，教师常量96字节，输入240字节，logits96字节。这些只是指定张量的存储，不是进程RAM峰值。每次网络前向计算6个独特上下文，而采样loss有12次位置访问；去重缓存表格的便利不代表真实LM同倍提速。

## 常见错误

- 输出路径已存在：换一个新的目录，保留旧结果。
- `Approved fixture identity differs`：不要在原目录改seed/表/词表后仍把它当同一次实验。新研究需要新身份。
- `Temperature must be positive and finite`：检查温度，不把0作为直接除数。
- 验证器说某字段不同：按报出的字段路径核对源码、配置和结果，不关闭完整schema比较。
- 不同目标loss数值差很多：先看CE熵常数、T²和分母，再讨论优化；本例没有据loss大小宣布胜负。

## 来源与范围

基础来自[Hinton蒸馏论文v1](https://arxiv.org/abs/1503.02531v1)、[Kim/Rush序列蒸馏](https://aclanthology.org/D16-1139/)、[GKD v3](https://arxiv.org/abs/2306.13649v3)。原理和已读源码边界在`research/reading/distillation-primary-*`；本Lab所有网络/概率表/oracle均为原创，没有导入或执行上游TRL/Tinker。现代API式单token logprob配方属于正文的另外一段，不声称这个全词表小例复现了它。

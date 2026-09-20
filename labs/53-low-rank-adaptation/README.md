# Lab53：低秩增量与量化底座

用一个两层小网络看清 LoRA 更新范围，再用 NF4 / 双量化检查冻结底座的输入梯度、舍入误差和内存账。全部输入为原创固定数值，不加载语言模型，不运行 PEFT/bitsandbytes，不访问网络/API，不测 GPU 性能。

正式结果：`outputs/cpu-formal/report.json`。这是实际 CPU 计算，包含所有输入、梯度、一步更新、掩码、量化状态和解码数值；没有语言模型训练轨迹或泛化分数。

## 环境与运行

正式环境：Python 3.12.10、PyTorch 2.8.0+cpu、float64、CPU 单线程。实验不需要 NumPy。固定环境文件为 `requirements.txt`。

若已有本书环境，直接运行即可。另建环境时，Windows/Linux CPU 包可按 [PyTorch 官方历史版本说明的 2.8.0 段](https://pytorch.org/get-started/previous-versions/#v280) 使用 CPU 索引；本实验仅需 torch，不需 torchvision/torchaudio：

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu -r labs/53-low-rank-adaptation/requirements.txt
```

macOS 官方提供普通 `torch==2.8.0` 包，不使用这里带 `+cpu` 的固定 wheel 要求；本实验可把 tensor 放 CPU，但不同包/平台不承诺与保存结果逐位一致。安装命令核对于 2026-09-20，没有在制作过程中重装共享环境。

以下命令从项目根目录运行：

```bash
python -X utf8 labs/53-low-rank-adaptation/check_examples.py
python -X utf8 labs/53-low-rank-adaptation/verify_saved.py
python -X utf8 labs/53-low-rank-adaptation/adaptation.py --output-dir my-runs/lab53
python -X utf8 labs/53-low-rank-adaptation/verify_saved.py --report my-runs/lab53/report.json
```

`adaptation.py` 不传 `--output-dir` 只打印 JSON，不写文件。输出目录必须不存在；重复使用会在计算前拒绝。使用绝对脚本路径可以从其他工作目录运行；输入文件相对脚本自身定位。`verify_saved.py` 默认检查随仓库保存的正式结果，并检查它记录的 6 份源码/配置 SHA。

## 固定数据与更新

`fixture.json` 是实施前保存的设计快照；其中 `status` 描述设计当时的状态，正式执行状态以报告为准。没有事后挑选种子或步数。

- 输入原形状 `[2,3,4]`，实际逐行 MLP 展平为 `[6,4]`；3 是整理记录的槽位数，不是 token 序列长度。
- 标签 `[0,1,2,1,0,-100]`，前五个有效，最后一个 padding。三个类别只是构造的“解释概念/补充例子/安排练习”选择，四个特征不是文字编码器输出。
- 底座 W1 `[4,4]`、b1 `[4]`、W2 `[3,4]`、b2 `[3]`，共 35 个数；中间有 ReLU。
- 第一层 rank=1、alpha=2；第二层 rank=2、alpha=3。A/B 共 22 个数，bias 冻结。
- 初始两层 B=0、A 为固定分数；另有固定非零 B 诊断状态。初始化不随机。
- loss 为五条有效 CE 的总和/5。两个 microbatch 有 3 和 2 个目标，分别加权 3/5、2/5；另保存错误平均反例。
- 全量分支不计算 adapter 路径，只更新四个底座数组；LoRA 分支只更新 A/B。两者从同一预测出发，各做一步普通 SGD，lr=0.05，无 momentum、weight decay 或 clipping。
- 为方便逐项比较，`steps.full.before/after` 也保留共同 fixture 的 A/B 数组，但它们未进入全量分支的前向或可训练参数计数。

三组完整诊断（零B、非零B、固定Dropout）各检查 81 个连续坐标：X24、底座35、adapter22。诊断副本把底座临时视作自变量，只为核数学导数；真正 LoRA 更新不分配底座参数梯度。NF4 与 NF4+DQ 两组各检查 X24+adapter22，冻结解码底座，共计 335 个坐标。

## 文件分工与独立核查

| 文件 | 作用 |
|---|---|
| `adaptation.py` | 张量网络、梯度诊断、一步更新、目标选择、保存模式与报告 |
| `quantization.py` | 原创 CPU NF4 打包、分组、双量化及误差分解 |
| `scalar_oracle.py` | 标准库列表前向/手动反传/中央差分，以及 Fraction 码本与独立编码 |
| `check_examples.py` | 输入边界、初始化、有效分母、更新范围、恢复与量化行为检查 |
| `verify_saved.py` | 不调用主计算/量化函数，独立重算保存结果的关键证据 |
| `sources.json` | 论文版本、固定源码、已读范围与本实验边界 |

差分步长为 1e−6，误差阈值为 1e−7。所有实际前激活距 ReLU 零点至少约 0.04067，不在不可导点上强求中央差分一致。保存报告逐坐标保留数值差分，最大误差约 1.74e−10；标量解析梯度最大差约 5.55e−17。

## 如何读实际结果

| 观察 | 正式数值或结果 |
|---|---|
| 相同初始预测的 loss | 1.102476239367538 |
| 全量一步后 loss | 1.089395320613094 |
| LoRA 一步后 loss | 1.098485805397657 |
| LoRA 真正变化的数组 | B1、B2；初始 A 梯度为零 |
| 正确 microbatch 梯度最大差 | 2.78e−17 |
| 错误平均 microbatch 梯度最大差 | 0.038131318877008 |
| eval 合并 logits 最大差 | 此组有理数恰为 0；程序仍按容差判断 |
| 固定训练 Dropout 与合并 logits 最大差 | 0.031110127766927 |
| 解码底座加增量、再量化的 logits 最大变化 | 0.033617565386521 |

这些是同一组固定数据的机制观察。一部分类别 loss 下降或某条路径 loss 更低，不作为方案优劣或语言能力证据。

Dropout 只对 adapter 输入生效，p=0.25、独立 CPU Generator seed=5301；保存两张真实 mask。差分使用同一张 mask，不在每次扰动时重采样。验证器检查从序列化 Generator state 恢复下一次随机数。

## NF4、双量化和误差

NF4 常量来自 QLoRA 附录 E。教学约定为 float64 最近代表值、等距时取较低编号；先高四位后低四位，奇数补零码7，同时保存真实 count。这个自定义格式不兼容真实库的 checkpoint。

主网络每个矩阵都不足 64 个元素，仅一个尺度，去均值后为零；因此本例 NF4 与 NF4+DQ 网络结果相同。这不证明双量化无损。另设两组尺度实验：

1. 16 数手算：四个 block，尺度 1/2/4/8，每块模式 `[-1,-.25,0,1]`。为可手算，一级/二级块均为4。
2. 16,449 数：257 个完整64块与1个尾元素，共258尺度，二级分组256+2。每块scale由 fixture 的固定有理数公式生成，没有随机正态权重，也没有模型训练。

动态8bit码本是 bitsandbytes 0.40.0 数学构造的 float64/Fraction 解释，不是 E4M3，也不承诺与其 float32/CUDA逐位相同。第一层 NF4 编号在双量化前后不变。报告保留 NF4 MSE、尺度变化 MSE、交叉项和最终 MSE；不能把两级 MSE 直接相加。

真实块尺寸示例：NF4 MSE约0.000644518609，尺度MSE约0.000000559961，交叉项约−0.000000347796，总MSE约0.000644730773。代码保留可能的负还原尺度统计，不静默clamp；本固定例没有负还原尺度。

## 保存与恢复边界

报告包含三种模型状态：adapter-only、完整未合并、merged deployment。重建需核对原base数值SHA、目标名、rank/alpha、dtype和bias策略；错误base、重复叠加merge会拒绝。NF4状态另保形状/count、编号、码本和全部尺度信息。

本实验没有长训练，不声称完成了通用训练中断恢复。这里验证的是新对象恢复同一前向，以及独立Dropout RNG的下一张mask。实际训练还需优化器、调度器、完整RNG、数据顺序/游标等，本实验不再次实现。

## 内存数字的使用条件

报告 `memory` 逐矩阵列一个未实例化的4层decoder：d=256、FFN=768、V=1024、Q/K/V头数4，embedding/head不绑定、无bias、9个RMSNorm向量；每层7矩阵均rank8。窗口128、microbatch2、每批256个有效目标，累积4次；训练无KV cache。

指定未量化base/adapter/gradient为BF16、Adam双状态为FP32、无master，静态核心载荷4,777,392字节；共享两码本另1,088字节。未计activation、反量化/优化器临时数、allocator/workspace和Python/文件开销。它不是GPU峰值，也不代表本实验float64张量的进程内存。未实现分页优化器，未报告GPU速度或云成本。

## 常见问题与低资源运行

- `output directory already exists`：换一个新目录；程序不会替你覆盖旧结果。
- 标签报错：使用Python整数0/1/2，忽略项为−100；浮点1.0、布尔值、越界类别及全忽略批次拒绝。
- shape报错：本实验故意固定小形状，不是通用框架；如果改变fixture，先重新推导数据、梯度与参数账，另命名实验版本。
- 量化状态缺scale/shape：无法恢复真实值，必须保留元数据。
- A第一步没变化：零B初始化的预期结果；B是否非零才是此处要观察的路径之一。
- 想更省资源：网络只有57个存储参数，最大构造权重向量16449个数，无需GPU。独立 `verify_saved.py` 只需标准库即可复算已保存证据。

后续把同样检查思想移到真实PEFT/bnb时，需要另核当时安装版本、GPU支持、模型具体targets、训练数据与显存。这里的历史源码用于解释方法，不能当作现行一键训练指南。

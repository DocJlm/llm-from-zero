# Lab 17：训练排错与设备迁移

本实验有两部分：在 CPU 上定位一个小分类网络的行为，再把同一份 float32 初值放到指定设备，核对一次更新并测量明确范围的前向耗时。它不下载权重，不调用 API，也不把九条训练请求分对说成理解语言。

## 运行与输出

正式 CPU 记录固定 Python 3.12.10、torch 2.8.0+cpu、NumPy 2.5.3。训练诊断使用 float64、单线程、确定性算法；设备比较和计时统一 float32，矩阵乘法精度设为 highest。依赖在 `requirements.txt`，不要求改变已有课程环境。

从仓库根目录运行，Windows：

```powershell
.venv\Scripts\python.exe -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device cpu
.venv\Scripts\python.exe -X utf8 labs/17-training-diagnostics/check_examples.py
```

macOS/Linux 的相同环境将解释器路径改为 `.venv/bin/python`。也可在已激活的对应环境里使用 `python -X utf8`。

默认仅打印摘要，不写结果。保存到尚不存在的目录：

```powershell
.venv\Scripts\python.exe -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device cpu --output labs/runs/lab17-cpu-a
```

- `report.json`：原始请求、关键词、配置、版本、主程序摘要、660 次更新的参数/梯度/指标、故障探针、设备比较、原始计时。
- `history.csv`：同样的 660 行更新指标，含条件名、步数、更新前后 loss、准确率、梯度范数与更新范数。

目录已经存在会拒绝执行，不覆盖原结果。写入意外中断可能留下不完整的新目录；换新目录重跑，不以覆盖旧记录挑选结果。

## 数据和表示

数据来自本课程 Lab 09 的原创请求，全文和类别在本程序 `RECORDS` 常量中。没有外部数据授权问题。类别顺序固定为概念、数学、代码，对应 0、1、2。

| 编号 | 请求 | 原标签 |
|---|---|---:|
| t1 | 解释 token 的含义 | 0 |
| t2 | 什么是训练 | 0 |
| t3 | 解释矩阵的含义 | 0 |
| t4 | 计算两个概率的和 | 1 |
| t5 | 计算矩阵乘积 | 1 |
| t6 | 请计算结果并解释步骤 | 1 |
| t7 | 给我 Python 代码 | 2 |
| t8 | 这段代码报错了 | 2 |
| t9 | 用代码计算概率 | 2 |

输入三列分别计算字符串包含概念关键词（什么/解释/含义）、数学关键词（计算/概率/矩阵）、代码关键词（代码/python/报错）的个数。每个词只计是否出现，英文转小写；不是词频分词器，也不懂否定。

完整特征矩阵为：

```text
[[2,0,0], [1,0,0], [2,1,0],
 [0,2,0], [0,2,0], [1,1,0],
 [0,0,2], [0,0,2], [0,2,1]]
```

本批仅做训练链路诊断，九条一直作为同一个 batch，没有验证集或测试集，也不做选模型或报告泛化。真实任务不能沿用“训练全对即完成”的验收口径。

## 四组真实训练

| 条件 | 输入与模型 | 初始值 | 学习率 / 步数 |
|---|---|---|---|
| good | 关键词，3→8 ReLU→3 MLP | seed=29 | 0.2 / 250 |
| zero_lr | 同一个表示与 MLP | 同 seed、相同参数 | 0 / 10 |
| shuffled_features | 关键词，标签重排 | 同 seed、相同参数 | 0.2 / 250 |
| id_memorization | 九维独立编号，Linear(9,3) | 权重/偏置全 0 | 1.0 / 150 |

所有组使用无动量、无衰减的 SGD、全 batch 平均 CE、float64 CPU。MLP 有 59 个参数，另注册一个全 1 的 `feature_scale` 缓冲区用于设备迁移检查；它不改变输入数值。

标签排列使用独立 `torch.Generator`，种子为 811。实际排列索引为 `[7,6,5,1,8,3,4,0,2]`，乱标签为 `[2,2,1,0,2,1,1,0,0]`。t4/t5 的特征相同而标签不同，t7/t8 也如此。确定性模型在这些特征上最多正确 7/9；自由选择每个输入的分布时，平均 CE 下界为 `4*log(2)/9≈0.308065`。

ID 组输入单位矩阵，每行代表一个唯一编号；它使用**完全相同的乱标签**。因为编号可区分九条记录，线性模型可以记住对应关系。这组对照不声称与 MLP 在相同容量/预算下公平比性能，而是反驳“随机标签一定不能学”的过度推断。

固定正式环境的最后结果：

| 条件 | loss | 准确率 |
|---|---:|---:|
| good | 0.0196084623 | 1 |
| zero_lr | 1.2506137892 | 0 |
| shuffled_features | 0.3356753010 | 7/9 |
| id_memorization | 0.0445569351 | 1 |

zero_lr 的梯度范数不为零，但更新范数全部为 0。正常普通 SGD 的每一步满足更新范数等于学习率乘梯度范数；这是特定更新规则的关系，不推广到 Adam、动量或裁剪之前的梯度。

## 故障探针

- 隐藏表示 detach：隐藏层梯度为 None，输出层仍收到梯度。下降的 loss 不能证明所有层都在训练。
- 整个 logits detach：loss 不需要梯度，backward 报错；不能靠给 loss 再设置 requires_grad 修复原图。
- optimizer 绑定另一个模型：当前模型有梯度但参数不变，对象 ID 对比揭示错误。
- `sqrt(0).square()`：前向 0、反向 NaN；异常检测报告 SqrtBackward。
- logit=-1000、正标签：直接 log(sigmoid) 得到 inf，稳定 BCEWithLogits 得到 loss=1000、梯度=-1。
- 梯度 [3,4]、裁剪范数 2：返回裁剪前范数 5，按 `2/(5+1e-6)` 整体缩放。非有限梯度应报错，不能当裁剪可以修好。

JSON 中故意制造的 `inf`、`nan` 保存为明确字符串，不输出不合规的非有限 JSON 数字。正常训练部分在更新前检查输入、logits、loss 和梯度均有限。

## 设备比较

`--device cpu` 默认完整可运行。准备好对应环境后才选择：

```powershell
python -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device cuda --output labs/runs/lab17-cuda-a
python -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device mps --output labs/runs/lab17-mps-a
```

训练诊断四组仍固定 CPU，以便比较；**只有设备正确性和计时部分**使用指定目标设备。`--device auto` 会按 CUDA→MPS→CPU 选择可用后端，实际目标写入报告。显式请求不可用设备会报错，不静默回退。

`requirements.txt` 固定的是正式 CPU 验证用 wheel，`torch==2.8.0+cpu` 不是 CUDA/MPS 环境的通用安装规格。设备环境应依据 [PyTorch 2.8 官方说明](https://pytorch.org/get-started/previous-versions/#v280) 单独配置，保持 torch 主版本并如实记录实际包版本；本实验不会自动装包或修改环境。

比较方法：在 CPU 初始化一个 float32 模型，deepcopy 同一状态到目标设备，输入与标签同步迁移；优化器在模型迁移后创建。分别比较 logits、CE、每个参数梯度和一次 lr=0.1 SGD 更新，使用 `rtol=1e-5, atol=1e-6`。报告含全部原始值及 buffer 的 dtype/device。

比较不是长期训练跨设备逐位一致保证。容限也不是所有模型、算子与精度的通用门槛；若失败，应先定位前向或某个梯度，不盲目增大容限。

本次维护记录的 CUDA/MPS 检测均为不可用，故实际只执行 CPU 正确性与 CPU 计时；GPU 分支只完成接口/代码审查，没有 GPU 实测结果。

## 计时到底测了什么

输入 shape=(288,3)，由九条特征重复 32 次组成；模型仍为 3→8→3。float32，eval+no_grad，模型与输入提前驻留设备，预热 10 次；每组运行 100 次前向，共 5 组。

每组开始前同步，结束计时前再同步。CUDA 使用 cuda.synchronize，MPS 使用 mps.synchronize，CPU 不需要这一步等待。结果读取与 checksum 在计时之后。

范围包含模型前向、Python 调用与该过程中产生的分配开销，排除输入搬运、读文件、反传、优化器。它不是端到端耗时，也不是纯设备内核时间。正式报告保留五组秒数、每组折算单次耗时及中位数。计时会随运行环境和负载波动，没有用固定“应快多少”作为测试，也没有为不可用设备填数字。

## 检查与独立复算

`check_examples.py` 的 19 组检查覆盖：

- 逐条特征、类别/shape、参数与 buffer 数量；
- 中心差分核对隐藏权重梯度，单批拟合、零 lr 与 SGD 范数关系；
- 冲突标签上限/下界、唯一 ID 记住相同乱标签；
- detach、错绑优化器、None 与零梯度、非有限数、稳定 BCE 和裁剪；
- Tensor/Module.to 行为、混合 dtype 报错、CPU 一次更新比较；
- 不可用设备明确报错、计时原始值/中位数、拒覆盖。

维护验证器不调用 Lab 的 forward/backward，用 NumPy 独立计算全部 660 次更新的前向、softmax CE、MLP/线性解析梯度、SGD 更新、范数和更新后指标，并核对 CSV、设备比较与计时 checksum：

```powershell
.venv\Scripts\python.exe -X utf8 research/reading/torch-diagnostics-verify.py
```

它同时执行两篇正文的 11 个独立 Python 块和默认无文件输出 CLI。每章六个答案容器只做版式检查；答案的推导与边界由人工另外审读。

## 排错与低资源条件

这个规模无需 GPU，内存占用不以训练报告 JSON 文件大小估算；报告体积较大是因为保留了逐步参数和梯度。若只想观察结果，默认不落盘即可。

遇到形状/标签错误先看原始九条记录；遇到非有限数检查第一个异常张量；遇到 device 不可用先看实际后端检测。文件名、标签映射、配置或程序改动后应另存新结果，而不是用旧报告宣称新程序已验证。

技术阅读范围与已知官方文档勘误保存在 `research/reading/torch-diagnostics-notes.md`。没有把接口浏览登记为原论文全文阅读，也没有运行云服务或付费训练。

沿用同一个 59 参数分类器，可以继续[逐项核一次更新的张量字节](precision_bill.md)，观察 BF16 前向、FP32 参数和 AdamW 状态分别保存了什么。

[结业项目](topic-project.md)沿用本目录的九条训练请求，增加固定验证、按步选择权重、跨进程恢复及独立留出评测。运行 `python norm_groups.py` 还可用前面相同的请求比较 BatchNorm 和 LayerNorm 的统计范围，以及变换后与原行相加所需的宽度。

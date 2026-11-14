# Lab32：先做对照，再迁移设备

本实验包含两件工作：预先固定的“8项与32项可见历史”CPU对照；同一锚点预测任务的单卡float32/bfloat16训练入口。实际保存的正式结果只来自CPU，没有下载权重、调用API或租用GPU。

## 文件与数据

| 文件 | 含义 |
|---|---|
| `configs/context8.json`、`context32.json` | 训练前固定；只差history_limit |
| `configs/predeclared.json` | 原Lab30来源、派生数据与两配置SHA，以及预先声明的比较范围 |
| `data/notes-development.jsonl` | 24篇原文不改；16 train、8 development；source_split保留旧角色 |
| `training_upgrade.py` | 独立可移植decoder、锚点、累积、评估、保存恢复、单卡入口 |
| `check_examples.py` | 21组CPU行为检查 |
| `verify_saved.py` | 独立float64重算保存权重的NLL，实际磁盘77＋123恢复 |
| `outputs/formal-20260920/` | 两个实际200步分支和comparison.json |

恢复核验会逐项比较模型、优化器、采样游标、随机状态和训练记录。若复跑用的是同一 Python 主次版本的另一补丁版，报告里的 `python_versions` 会分别保留归档和本次版本。设备、精度、PyTorch 版本及其余运行时字段仍须一致；只有训练状态也逐项相同时，验证才通过。

Lab30原验证与测试已经被观察过，本次都作为开发材料。没有独立未见测试集。字符词表只看16篇train，V=283；782训练目标、392开发目标（54UNK），含每篇EOS，不含BOS/PAD。未知映射是有损表示，不把PPL称完整原文无损概率。

每个原目标为一个锚点，只在最后有效输入位置提供一个标签。完整历史至多32项，短分支保留其中最后8项且保留对应位置ID。原目标位置40时：长读原位置8…39/ID0…31，短读32…39/ID24…31。两边的32行位置表相同。

这不是Lab30片段内所有位置监督的同一训练协议；本次两臂可互比，不把它们与Lab30曲线直接当作改进前后成绩。

## CPU环境与最短运行

正式环境为Python3.12.10/PyTorch2.8.0+cpu，计算float32、单线程、确定性算法。无需NumPy。已有课程CPU环境可直接使用；不改共享环境。

Windows PowerShell，在项目根新建环境：

```powershell
py -3.12 -m venv .venv-lab32-cpu
.venv-lab32-cpu/Scripts/python.exe -m pip install -r labs/32-training-upgrade/requirements-cpu.txt
.venv-lab32-cpu/Scripts/python.exe -X utf8 labs/32-training-upgrade/check_examples.py
```

Linux：

```bash
python3.12 -m venv .venv-lab32-cpu
.venv-lab32-cpu/bin/python -m pip install -r labs/32-training-upgrade/requirements-cpu.txt
.venv-lab32-cpu/bin/python -X utf8 labs/32-training-upgrade/check_examples.py
```

macOS安装官方该平台的`torch==2.8.0`，不使用Windows/Linux的`+cpu` wheel。程序支持CPU路径，但不同平台/构建不承诺与正式记录逐位一致。后面的`python`请换成选定环境的解释器。

固定对照：

```bash
python -X utf8 labs/32-training-upgrade/training_upgrade.py --compare --output labs/32-training-upgrade/outputs/my-comparison
```

省略`--output`只打印，不写文件。有输出时拒绝已有目录。比较运行自动核对预登记数据和配置SHA，执行两个200步分支，比较参数初值、目标索引、有效数量和配置差别；不选好seed或丢弃结果。

单分支短检查：

```bash
python -X utf8 labs/32-training-upgrade/training_upgrade.py --config labs/32-training-upgrade/configs/context32.json --until-step 5 --output labs/32-training-upgrade/outputs/my-short-run
```

默认数据与配置按脚本位置定位；显式提供的相对`--config`、`--resume`、`--output`均相对调用目录。可以在实验目录使用`python -X utf8 training_upgrade.py ...`。代码不再依赖Lab28/30源程序导入，没有修改它们。

## 固定模型、更新与公平范围

模型：V283、position_capacity32、width32、heads4、FFN128、layers2，pre-LN、GELU、独立输入输出权重。参数44608，原始float32权重+梯度+Adam两矩=713728bytes≈0.681MiB，**不含激活/缓存/运行时峰值**。无Dropout、无BatchNorm。

初始化相同，Linear/Embedding正态std0.1；两臂实际初始参数SHA相同。AdamW lr=.003、betas=(.9,.95)、eps=1e-8、weight_decay=.01、foreach=False；所有参数同一组。完整梯度范数clip1，非有限值报错。恒定学习率，无scheduler。

每次更新至多16个锚点，默认microbatch4；每份损失**总和**除以整个更新真实目标数，再反向。全部积累完成后裁剪、step、清零。每个锚点恰好一个有效标签，因此当前分母是实际锚点数；更改监督协议时必须重新数labels!=ignore。

782锚点一轮49更新（48×16+14），200更新处理3192目标。两边实际目标索引与计数逐步一致。输入历史工作量不同，算力不被伪装成相同。评估在0、40、80、120、160、200步，遍历完整train/development，每次按sum/count求均值。评估默认batch32。

## 正式结果如何看

| 200步终点 | train NLL | development NLL | development PPL |
|---|---:|---:|---:|
| history8 | 2.574258 | 5.241078 | 188.87 |
| history32 | 2.579508 | 5.293438 | 199.03 |

8分支最好已测时点200；32分支160，开发NLL5.290546。这次更长输入没有改善开发总NLL。开发材料很小、只有一组初始化，也不是必须利用长依赖的任务；不推广成短上下文普遍更好。

独立float64重算保存的float32权重，已知目标338项：8/32的NLL约4.908944/4.859487；UNK54项约7.319991/8.009649。总体由同样392项目标加权，不能删除UNK后改宣布结果。

`report.json`包含配置/源数据SHA、实际参数初值hash、200行history、所有评估和best步数；`last.pt`保存完整当前状态及最佳模型；`evaluation.csv`有每个时点的两个split。`comparison.json`汇总配对条件及实际终点，`sha256.json`保存各分支文件校验值。`history`不含墙钟时间，避免非确定时间混入训练状态。

## 单卡GPU：另建环境，不混装

需要兼容的NVIDIA GPU、驱动和CUDA版PyTorch；CPU包不能执行CUDA。示例使用官方2.8 CUDA12.6 wheel，实际硬件需满足其要求。其他构建见[官方历史版本页](https://pytorch.org/get-started/previous-versions/#v280)。不需要为本微型实验租GPU。

Windows PowerShell：

```powershell
py -3.12 -m venv .venv-lab32-cuda
.venv-lab32-cuda/Scripts/python.exe -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126
.venv-lab32-cuda/Scripts/python.exe -X utf8 labs/32-training-upgrade/training_upgrade.py --device cuda:0 --precision fp32 --until-step 5 --output labs/32-training-upgrade/outputs/my-cuda-fp32
```

Linux：

```bash
python3.12 -m venv .venv-lab32-cuda
.venv-lab32-cuda/bin/python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126
.venv-lab32-cuda/bin/python -X utf8 labs/32-training-upgrade/training_upgrade.py --device cuda:0 --precision fp32 --until-step 5 --output labs/32-training-upgrade/outputs/my-cuda-fp32
```

支持原生bf16的所选设备可将精度改为`--precision bf16`，使用另一新输出目录。参数/梯度/Adam矩仍float32，前向在CUDA bf16 autocast下进行；注意力scores与softmax在显式关闭autocast的子域使用fp32，CE对logits.float()求和，反向在autocast外。本实现不提供fp16或GradScaler路径，CPU只支持fp32。没有GPU静默回退。

TF32在本程序里关闭，cuDNN benchmark关闭；进程初始化前设置默认CUBLAS_WORKSPACE_CONFIG=:4096:8，启用确定性算法。若运行库报告某操作没有确定实现，先检查其错误说明，不暗中关闭条件继续声称精确复现。这里没有跨平台/版本/硬件的bitwise承诺。

## 保存恢复

CPU示例（GPU只需在首次运行明确相同device/precision，恢复默认沿用记录）：

```bash
python -X utf8 labs/32-training-upgrade/training_upgrade.py --until-step 77 --output labs/32-training-upgrade/outputs/my-step77
python -X utf8 labs/32-training-upgrade/training_upgrade.py --resume labs/32-training-upgrade/outputs/my-step77/last.pt --until-step 200 --output labs/32-training-upgrade/outputs/my-resumed
```

检查点只在完整optimizer更新、梯度清零后保存。包含模型、optimizer、配置、步数、初值SHA、源数据/词表/程序SHA、CPU/Python RNG、当前所选CUDA RNG（若有）、洗牌generator、当前排列/游标/epoch、评估、最佳快照和训练模式。tensor保存为CPU副本；恢复构造对象、装状态之后最后恢复RNG；optimizer按当前参数device恢复状态。

runtime的设备/精度/Python/Torch/CUDA名称等必须匹配，源码及数据SHA必须匹配；跨设备继续属于新的迁移实验，不自动承诺精确延续。没有中途microbatch梯度恢复；没有异步worker或prefetch状态；没有多卡状态。

`torch.load(..., weights_only=True, map_location='cpu')`只加载自己生成或明确可信文件。重复使用同一已加载状态前会深复制，避免optimizer tensor别名污染。

## 计时、内存和OOM

开始前做两次无更新前向预热，不改训练状态。每次更新前后CUDA同步；计时包括Python取样/批处理/传输、前向、损失数值读取、反向/裁剪/step，不包括验证、保存、预热。因此它是此教学循环的端到端更新时间，含输入校验和同步日志，不是精细内核基准。恢复后计时只覆盖恢复片段，不续加旧时间。

吞吐分子是实际有效目标：正式每臂3192。CPU计时实际保存，但不可推断GPU速度。CUDA峰值allocated/reserved从预热后reset开始，包含随后验证；只涉及PyTorch分配器，不是全卡所有进程。CPU报告这两字段为null。

低激活实验可以复制配置另存，把microbatch4改1而保留update_targets16；梯度累积保留目标预算。验证默认batch32，扩大网络后需要同时检查它；如需改eval batch，修改`evaluate`的batch_size参数并记录新源码版本，而不是只减训练batch。上下文/宽度减少是另一类学习条件变化，需另记实验。

OOM在首次AdamW.step出现时，可能是矩状态此时新建；训练能过、验证失败时检查验证batch；逐步增长时检查是否保存了带计算图tensor。empty_cache释放闲置缓存，不释放还被引用的活跃tensor，不能替代合理预算。

## 验证与范围

```bash
python -X utf8 labs/32-training-upgrade/check_examples.py
python -X utf8 labs/32-training-upgrade/verify_saved.py
```

两者默认不写。独立验证可用`--output new-result.json`创建新文件（父目录需存在），不能覆盖旧结果。

21组行为检查覆盖：预登记单因素、数据角色、锚点/EOS/位置、右padding、相同初值/顺序、causality、有效标签/忽略梯度、不等microbatch与大batch（含错误分母对照）、末小批、真实更新、完整与重复恢复、eval/warmup不改变轨迹、手算NLL、sampler RNG、非法输入/设备/配置、拒覆盖以及CPU报告不冒GPU测量。

独立验证器重新从原文构造每个目标，使用保存tensor以float64写前向（LayerNorm/QKV/causal/FFN/erf GELU）和logsumexp，与原float32批量结果对照，容差3e-5，实际最大均值差小于8e-8。它还真实保存77步临时文件，恢复123步与正式32分支的完整checkpoint相等，重复恢复并在foreign cwd运行CLI到78步，拒绝重复输出目录。

本轮实际CUDA可用性为false、CUDA/bf16均未执行；只检查缺设备时的明确报错及官方API/源码条件。GPU命令是具备条件时可运行的路径，不把CPU通过当GPU实测。源码与24条数据是本书原创/本书既有原创派生，不复制第三方模型权重或训练脚本；一手依据与精确实际阅读范围在`research/reading/training-upgrade-sources.md`。

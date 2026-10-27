# Lab155：门后还有什么

你站在入口，看见一块隔板。它后面可能有书架，也可能是空墙。本实验把两个房间做成一对：入口图片完全相同，走到侧面才出现区别。单图模型应该表达不确定性，双图模型才有足够的观测区分这对答案。

当前版本已实现解析数据、M/S/V三个学习模型、训练选点、严格恢复与独立推理包，并接上持久网格导出和独立资产评分，见[资产链说明](ASSET_GUIDE.md)。全对象评估队列、成对汇总及多卡执行设计见[运行说明](RUN_GUIDE.md)；[正式实验页](../../docs/zh-cn/labs/doorway-world.md)和交互已于2026-10-25通过本地验收，多卡训练运行时尚未实现。已导出资产不等于质量合格；短诊断的两项双图结果均未达到联合标准。

## 文件怎样分工

- `doorway_world/data.py`生成原创建筑数据；`geometry.py`负责解析盒求交，`cameras.py`规定坐标和相机。
- `observations/`只包含RGB、K、c2w和视图约定。目录以内容摘要命名，文件不含分支答案。`truth/`单独保存连续参数、隐藏分支及26视图的RGB、Z深度、法线、标签等监督。
- `model.py`实现M多视图参数模型、S单视图参数模型和V逐目标像素模型；模型前向只接收图像、相机和V所需目标查询。
- `learning.py`按完整布局对累积梯度，记录采样、学习率、验证选点与恢复状态；`infer.py`只加载观测和推理权重。
- `results/`保存实际诊断。`local-checkpoints/`保存本地完整训练状态并由Git忽略；摘要、采样日志和选中推理权重保留在备份中。推理权重是本实验的小模型产物，不是上游权重下载。

## 安装与生成

环境版本记录为Python3.13、NumPy2.3.5、Pillow12.3、PyTorch2.9.1。使用已有环境或自行建立环境安装依赖；以下命令从本实验目录执行。输出目录必须不存在，避免覆盖证据。

```bash
python cli.py generate --profile diagnostic --out data-diagnostic-new
python cli.py generate --profile cpu-v1 --out data-cpu-new
python cli.py verify-data --data data-cpu-new
```

CPU完整集包含128训练、32验证、40测试布局对，另有64对OOD，每对两个世界，共528世界。诊断集独立使用4对：训练2、验证1、测试1。每世界保存入口/侧视2张，以及12训练目标和12保留目标。OOD只改变隔板宽度或一个墙色通道；它有意超出参数模型的训练输出范围，用来暴露局限，不悄悄扩大输出范围。

在生成每个完整数据集前先检查8个极值角点和32个随机布局。所有组都要通过入口一致和侧面书架可见率门；失败即停止，不删除困难组来修改分母。当前CPU集264对的入口数组全部相同，最小侧视书架占比24.21875%。

## 三种模型学什么

M和S各有409991个参数。图像经四层卷积和线性层编码，再加入16个相机特征，按实际提供的视图取均值，输出六个连续参数和书架概率。M训练时每次一半布局组使用入口，一半使用入口加侧视；S始终只有入口。M与S使用独立权重，实际读图数量分别记录。

V有430597个参数，使用同样的观测编码器，拼接目标相机和像素位置特征，预测线性RGB、Z深度和命中概率。它没有持久三维表面；不能把未提供的网格、碰撞项当作零误差。

相同入口对应两个相反答案，合理书架概率是0.5。此时Brier为0.25，BCE为ln2，固定argmax的成对准确率为50%。这是一条信息限制，不是训练应该突破的纪录。观察保持、真实几何与回访一致性需分别评价。

## 训练与恢复

```bash
python cli.py train --profile diagnostic --model M --seed 17 --data data-diagnostic-new --out run-M
python cli.py train --profile diagnostic --model M --seed 17 --data data-diagnostic-new --out half-M --stop-after 5
python cli.py train --profile diagnostic --model M --seed 17 --data data-diagnostic-new --out resumed-M --resume half-M/local-checkpoints/step-000005.pt
```

将`M`替换为`S`或`V`即可运行另外两种配置。恢复保留原12步预算；`--stop-after 5`只表示在同一计划的第5步落盘，不另起五步学习率计划。只有更新边界保存，保存模型、AdamW、使用中的Torch/NumPy RNG、学习率游标、全局采样历史、验证选点及源码/数据摘要。损坏文件、不同数据/源码/配置或越界步数会拒绝。

每个microbatch是一对完整房间，梯度始终除以整个更新的世界数量。默认全局4世界的诊断以两次microbatch组成；不会把两个各自平均的loss直接相加。完整CPU预算每次16世界、4000更新，三个模型各跑seed17/29/43共36000更新；GPU扩展是64世界、20000更新，共180000更新。代码提供`--profile gpu-scaled-v1 --device cuda`单进程CUDA分支，需要CUDA版PyTorch，并在启动进程前设置`CUBLAS_WORKSPACE_CONFIG=:4096:8`以满足确定性矩阵运算要求。**该分支尚未执行；多卡调度与BF16仍按原协议设计，当前入口不声称实现DDP。**

完整CPU命令：

```bash
python cli.py train --profile cpu-v1 --model M --seed 17 --data data-cpu-new --out cpu-M-17
```

学习率前100次更新warmup，之后按原预算cosine下降。step0参与选点，每100更新和预算末次验证；诊断末次是第12步。只根据验证损失选择更好的点，误差在1e-9内选更早的点。测试/OOD通过`run_cli.py evaluate`接入固定选点与完整分母评分，训练入口不会读取它们作为监督；完整CPU测试/OOD模型运行仍未执行。

## 当前实际运行结果

M、S、V各执行连续12步，以及另一次5步加新进程7步恢复。M/S两组各85个张量叶、V组91个张量叶及全部保存状态/后7步日志逐位一致。三配置重复诊断合计72次优化更新，最长仍12步，不能相加声称完成72步训练。

| 模型 | 选中更新 | 选中验证损失 | 第12步验证损失 |
| --- | --- | --- | --- |
| M | 0 | 0.7302915007 | 0.7302984446 |
| S | 0 | 0.7303144038 | 0.7303229868 |
| V | 12 | 0.9110254645 | 0.9110254645 |

这验证了实现、恢复与选点规则，不能推出双视图学习已经成功。M/S的短诊断没有优于起点，保留第0步结果；V目标与参数模型不同，其loss数值不可跨模型排名。完整训练与资产联合成功率尚无实测结果。

## 只凭观测进行推理

```bash
python cli.py infer --weights results/train-M-v1/best-model.pt --observations INPUT/input.json --out predicted
python cli.py infer --weights results/train-M-v1/best-model.pt --observations INPUT/input.json --branch-mode sample --draw-index 3 --out sampled
```

默认以`p>0.5`选择书架，正好0.5时选择无书架。分布模式用16个固定公共均匀数，固定输入/权重/抽样编号得到同一分支，回访时不要重新抽样。M/S推理入口产出参数与概率JSON，再由`asset_cli.py export`生成PLY和碰撞盒。V需要`--targets targets.json`，输出每目标相机的RGB、Z和命中概率数组；Z是米制相机深度，PNG显示值不代替它。

`results/inference-package-v1/doorway-inference-v1.zip`是25成员的原创诊断包，含选中权重、观测、目标相机和必要推理源码，不含truth、生成器或训练引擎。项目外解压后运行同一入口，34个输出文件与本地逐字节相同；入口目录改名后参数预测也相同。执行复用了已有依赖环境，网络防护仅为Python socket方法拦截，不是操作系统沙箱。

## 接下来的完整评估与读者链

持久解码、独立PLY/BVH、球与盒/三角网格碰撞、固定真值分母和机制正负对照已完成检查，详细结果见资产链说明。完整对象队列、多seed汇总和CPU至多GPU执行设计已接入运行说明；正式读者页与交互已于2026-10-25通过[本地验收](../../research/hunyuan-world-formal-acceptance-v1.json)。一个诊断布局对的检查不能代替完整测试/OOD结果，多卡执行合同也不等于DDP/BF16运行时已经实现。


## Seed空间增量设计与CPU伴随包

[seed-spatial-v1](seed-spatial-v1/README.md)提供18组标准库核查与独立保存复核，含498个选定公开数值以及相机/点集/AUC例子。DESIGN.md冻结B1透视depth/ray学习、B2同预算粗到细查询、B3部件/关节及独立评分、数据隔离、CPU至多GPU预算和恢复；新增学习入口尚未实现或执行。旧数据、训练、资产与失败诊断不覆盖，不把算式通过当新的模型成绩。

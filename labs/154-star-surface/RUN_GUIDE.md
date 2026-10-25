# 从诊断运行到完整实验

先读[README](README.md)理解输入输出，再读[合同](CONTRACT_V1.md)及[运行补充](AMENDMENTS_03.md)。下列命令从项目根目录执行。Python需要NumPy、Pillow、PyTorch；GPU档需要CUDA版本，单机多卡还需NCCL。命令不下载权重，不调用模型服务。

## 先跑短流程

```powershell
python -B labs/154-star-surface/cli.py generate --profile diagnostic --output labs/154-star-surface/my-diagnostic-data
python -B labs/154-star-surface/run_cli.py train --data labs/154-star-surface/my-diagnostic-data --config labs/154-star-surface/configs/run-v2-diagnostic-shared.json --output labs/154-star-surface/my-diagnostic-run
python -B labs/154-star-surface/run_cli.py train --data labs/154-star-surface/my-diagnostic-data --config labs/154-star-surface/configs/run-v2-diagnostic-shared.json --resume labs/154-star-surface/my-diagnostic-run/checkpoint-000003.pt --output labs/154-star-surface/my-diagnostic-resume
```

训练与配置输出必须使用新目录/新文件。诊断最多6次更新，验证在第3、6步，生成`best-model.pt`及其两个校验/描述文件。完成不等于学成；先检查原始`selection.json`和验证`summary.json`。用`independent_views`对应配置运行C，`no_consistency`和`single_view`对应A/B。

## CPU完整预算

```powershell
python -B labs/154-star-surface/cli.py generate --profile cpu --output labs/154-star-surface/my-cpu-data
python -B labs/154-star-surface/run_cli.py config --profile cpu --variant shared --seed 17 --world-size 1 --micro-batch 1 --output labs/154-star-surface/my-cpu-config.json
python -B labs/154-star-surface/run_cli.py train --data labs/154-star-surface/my-cpu-data --config labs/154-star-surface/my-cpu-config.json --output labs/154-star-surface/my-cpu-run
```

这是5000步执行设计，可能耗时较长。每个variant分别使用17、29、43三个seed，数据清单共用；共4×3次。不要反复生成不同划分，也不要用测试集选择步数。显式中断可加`--stop-after 750`，随后用`checkpoint-000750.pt`在新目录恢复；总预算仍是5000。检查点旁的`.sha256`必须一并保存。

## 单GPU与2/4 GPU

先以`--profile gpu`生成对应数据。配置生成时使用`--profile gpu --world-size 1`、2或4，全局B=16、Q=2048、20000步保持。`--micro-batch 1`按有效点总数累积，便于控制每次前向工作集；默认microbatch为每卡局部batch。训练命令与CPU一致，由配置决定设备。`--precision bf16`为独立扩展，先完成FP32流程核验，再比较误差，不能预先称数值等价。

不需要外套torchrun。每个进程占一张可见GPU；先在目标环境验证通信和小规模恢复，再开展完整预算。源代码的参数配置检查与CPU分母算术不替代真实NCCL验证。当前执行证据仅覆盖单CPU，双CPU初始化失败，GPU未运行。

## 测试、OOD与跨seed汇总

```powershell
python -B labs/154-star-surface/run_cli.py evaluate --data labs/154-star-surface/my-cpu-data --weights labs/154-star-surface/my-cpu-run/best-model.pt --split test --output labs/154-star-surface/my-cpu-test
python -B labs/154-star-surface/run_cli.py evaluate --data labs/154-star-surface/my-cpu-data --weights labs/154-star-surface/my-cpu-run/best-model.pt --split ood --output labs/154-star-surface/my-cpu-ood
```

如在GPU推理，加`--device cuda:0`，整个队列保持同设备。`--max-objects 1`可先完成一个物体，之后使用同参数、同输出目录续跑；分母仍是整个split。场默认64³，C默认10相机64²。缺失/失败保留在原始记录。测试和OOD分别汇总，不能混入验证结果。

```powershell
python -B labs/154-star-surface/run_cli.py aggregate --reports SEED17_TEST_SUMMARY.json SEED29_TEST_SUMMARY.json SEED43_TEST_SUMMARY.json --output my-test-seeds.json
```

替换为同一variant、同一清单的三个实际summary路径。没跑的seed留空，不复制seed17并改编号。`planned-runs.json`只有24项计划及null结果槽，不是实测表；运行时另存真实文件，不覆盖原计划。

## 保存、重建与资源记录

独立推理用`run_cli.py predict --input ONE_PUBLIC_L0 --weights MODEL.pt --output NEW_RAW`；输入文件夹只含声明的条件文件。场输出和C输出格式不同，`grade`或`evaluate`负责区分。权重、`.sha256`与`.metadata.json`三件必须一起移动。所有命令避免覆盖旧证据。

当前检查结果在`results/run-*`，维护验收记录在`research/hunyuan-3d-lab-run-v1`。初版运行源码快照含全部本地模块，可在新目录解压后调用其入口，数据/检查点使用绝对路径；当前运行用当前源码，不能混换签名。解析资产的包外回读沿用`results/asset-package-v2/asset-package.zip`，它不是学成模型。

182039/182040参数是实际统计。FP32权重字节按4P估算，梯度/权重/Adam两矩通常至少16P，另计激活、渲染数组、缓存和序列化副本。体积场单标量64³×4=1048576字节，额外材质通道另计。完整资产验证还包括网格、图集、BVH与10相机×4灯渲染，不能只按模型参数推断显存或耗时。

性能测量方案为5次预热、25次计时，GPU计时前后同步；前后向清梯度但不更新，分别报告编码、查询、导出、文件回读和评分。记录环境、batch/Q、峰值内存及原始耗时，再按阶段外推范围。当前没有该25次性能测量结果，已有命令耗时混合进程启动/验证，不能称训练吞吐或硬件购买保证。

# 送进优化器的量和参数实际走的距离

2026-12-11。先前已用[本书微批网络枚举 255 种非空选择](microbatch-angle-20261211.md)。这次先在 `b8ca579c6` 提交[对照方案](../../labs/193-microbatch-reduction/step_plan.json)，再测两类问题。例甲 `01011101` 从上次已知结果中挑出，不能看作盲测。保留[原两进程实验](../../labs/193-microbatch-reduction/results.json)。

## 把例甲送入两进程

用[原始训练步](../../labs/193-microbatch-reduction/run_pipeline.py)与检查器的未改副本，在临时目录中给相同网络换上[全选与例甲两份掩码](microbatch-steps-20261211/cross_plan.json)。运行时 PyTorch 2.9.1+cpu，各阶段一个进程，一条本地双向管道。每个方向每个进程四次各 48 字节的数值负载，另有消息头。[实跑输出](microbatch-steps-20261211/pipeline.json)含 2 种选择、2 种排程和 3 种反传目标，共 12 组。比较的是反向后的参数梯度，未在这两个进程更新权重。

例甲的有效数为 1、1、2、1。两种排程下，第一段首项梯度均在位置等权时约为 0.01311606，非空微批等权时约为 −0.00917078。把四个微批均值直接相加时约为 −0.03668314。后两种的日志同为约 0.60939240。两进程的 144 项梯度与原解析解最大绝对差小于 `2e-16`。[浏览器计算另核](../first-edition-review/gradient-steps-math.json)。

## 单独执行更新

[单进程程序](../../labs/193-microbatch-reduction/step_torch.py)继续用同一网络。FP64、单线程、CPU。实际调用 SGD 与 AdamW，参数迭代时重新前向、反传，不复用旧参数上的梯度。令学习率为 0.01，SGD 无动量和衰减。AdamW 的衰减系数 0.01，两个矩系数 0.9、0.999，分母加 $10^{-8}$。没有裁剪、调度、融合实现或并行同步。

每个优化器从新状态分别走三条输入序列。第一条先全选，再用 `11100011`，另两条各从初始状态单独走原例、例甲一步。每条序列分别按有效位置平均、按非空微批平均、把后者乘四、直接相加非空微批均值。共 24 条轨迹，32 次更新。[逐步记录](microbatch-steps-20261211/updates.json)保存各项权重前后值、目标、梯度、适用时的矩状态和在新参数上重算的两种平均损失。[标准库实现](../../labs/193-microbatch-reduction/step_math.py)按相同初始条件独立计算这 24 条轨迹，逐个比对 1,632 个数，最大绝对差约 `4.44e-16`。

| 先全选，后为部分有效 | 第一步后第一项权重 | 第二步后第一项权重 | 第二步后与非空微批等权相比的最大参数绝对差 |
| --- | ---: | ---: | ---: |
| SGD，非空微批等权 | 0.299622635 | 0.298603247 | 0 |
| SGD，两步都乘四 | 0.298490539 | 0.294432711 | 0.00417054 |
| SGD，按非空微批数乘四、乘三 | 0.298490539 | 0.295447168 | 0.00315608 |
| AdamW，非空微批等权 | 0.289970003 | 0.280587092 | 0 |
| AdamW，两步都乘四 | 0.289970001 | 0.280587089 | 5.95 × 10⁻⁹ |
| AdamW，按非空微批数乘四、乘三 | 0.289970001 | 0.280259202 | 0.00122554 |

AdamW 后两条放大路径之间，第一步的权重、一阶矩和二阶矩完全一致。在第二步开始时只改本步缩放，后两条路径最大差约 0.00122553548，位置是第一段第二行第三列。将这两条路径对比，能避开第一步因 $\epsilon$ 产生的差异。四倍缩放实验中的参数近似重合只针对该输入及设置。原例另从 0.4 出发，位置等权和非空微批等权的梯度本身换号，AdamW 首步也分别到约 0.38996000 和 0.40995999。

## 读回源码

重核 [Picotron 单阶段](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/train.py#L28-L55)、[AFAB](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/pipeline_parallel/pipeline_parallel.py#L94-L127)、[1F1B](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/pipeline_parallel/pipeline_parallel.py#L149-L222)及[选择路径和更新处](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/train.py#L187-L235)。三份源码按[原清单](../manifests/ultrascale-pipeline-20261210.json)核 SHA-256。旧实验曾单独执行指定训练步，见[原文及运行范围](ultrascale-picotron-20261210.md)。这次的缩放与优化器比较是本书另设的四条路径。没有在上游的完整实现中加入可变掩码或测其训练质量。

另读 [PyTorch 2.9 的 AdamW 公式](https://docs.pytorch.org/docs/2.9/generated/torch.optim.AdamW.html)、[2.9.1 的解耦设置](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/optim/adamw.py#L20-L57)和[单张量的偏差修正与参数更新](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/optim/adam.py#L521-L538)。本次安装的 `adamw.py` SHA-256 为 `cdb96600aa1933dbdabc1880813e90a2aeeeed591adb07068b723c4c3d566dd5`，`adam.py` 为 `33958420f7d9aba7bb813a525f7dda4f1b049b6c54cec82e2bb9cfa42551fda2`。区分第四编原有 2.8 实验和本次 2.9.1 的增补。

[读者包核算](../first-edition-review/gradient-steps-replay.json)保存解压后的复跑结果。另有[真实两进程的梯度桶核算](picotron-buckets-20261211.md)。

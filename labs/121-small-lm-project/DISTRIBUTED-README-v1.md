# 单卡与多卡：让一次更新仍然代表同样多的目标

先想一件容易弄错的事：单卡每次取16段文本，累积2次再更新；换成4张卡后，如果每张卡仍取16段，一次更新看到的目标就增加4倍。这时速度与损失发生变化，不能只归因为“卡更多了”。

`train_distributed_v1.py`复用原创模型和固定优化配置，按进程分配设备。`distributed-contract-v1.json`规定更新、累积、每个rank的采样器、保存边界和执行用途。当前可核对的算术与状态格式检查，和需要真实通信后端的执行验证，分开记录。

## 一次更新的分母

本项目训练窗口都长L，没有被忽略的PAD标签。每rank微批m、累积A次、进程数R，则一次更新有R×m×A×L个目标。

| 档位 | R | m | A | L | 每更新目标 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 单GPU研究结构 | 1 | 16 | 2 | 256 | 8192 |
| 四GPU研究结构 | 4 | 4 | 2 | 256 | 8192 |
| CPU通信检查结构 | 2 | 2 | 2 | 8 | 64 |

单卡/四卡研究配置均计划2048更新、16,777,216次目标呈现，模型均6层、256维、8头。CPU检查另用1层16维的小模型、4更新；它只服务通信逻辑，不能把三个档位的损失连成规模曲线。

每个微批先算标签平均损失，再除以A累积。DDP将各rank梯度取平均，所以最终梯度是：

$$
g=\frac1R\sum_{r=1}^{R}\frac1A\sum_{a=1}^{A}
\frac1{mL}\sum_{i=1}^{m}\sum_{t=1}^{L}\nabla\ell_{r,a,i,t}.
$$

这里各rank、各微批标签数相同，才能合并为全局全部RAmL个标签的均值。如果以后加入变长填充、mask或不等批次，直接平均各卡均值可能错，需要以真实有效目标数重新推导权重。本代码不声称已支持那种情况。

前A−1个微批的前向与反向都位于`no_sync()`内，最后一个微批触发同步。只把反向放进去，不能保证前向阶段设置的同步行为被关闭。

## 谁保存什么

所有rank从相同模型状态开始，但各用独立CPU采样Generator，seed规则为`seed+1000003+1009*rank`。相同研究seed不表示不同world size会取到逐条相同的样本次序；单卡和四卡比较时，这也是需要保留的执行差别。

每个rank执行同样的更新数。验证由rank0在未包裹的模型上执行，其他rank等待其结果，不能让一部分rank提前进入下一次反向。只有rank0写公共文件；所有rank先收集各自随机/采样状态，并核模型和优化器内容摘要相同，保存结束后同步。

检查点包含公共模型、优化器、完整历史、已完成更新，以及每rank的CPU/Python/采样器状态；CUDA分支另存当前卡随机状态。恢复要求相同world、用途、配置、来源与代码身份。更换卡数不是本入口支持的恢复方式。

内容摘要检查需要CPU副本，完整保存需要额外空间与同步时间。这些开销进入实际资源记录，不能将其当作免费操作。

## 先做最多四次的工程检查

下面分别给出单卡和四卡的工程检查。单卡需可用CUDA设备；四卡入口还要求支持NCCL的Linux/CUDA环境。PyTorch 2.9文档将Windows列为原型支持，并明确不含NCCL；不能仅凭Windows中CUDA可用就执行同一四卡路径。[固定版本的后端说明](https://docs.pytorch.org/docs/2.9/distributed.html#backends-that-come-with-pytorch)

用主README的原创材料准备`results/my-data`，先保存其manifest SHA。工程用途只接受原创fixture，并要求显式`--stop-after 1..4`；它沿用研究结构的计划学习率，不把4次检查改称完整训练。下面命令不会租卡或下载权重。

单卡示例使用PowerShell：

~~~powershell
$lab121DataSha = (Get-FileHash 'labs/121-small-lm-project/results/my-data/manifest.json' -Algorithm SHA256).Hash.ToLowerInvariant()
python -X utf8 labs/121-small-lm-project/train_distributed_v1.py --profile single_gpu_research --purpose engineering --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-one-gpu-check --stop-after 4
~~~

四卡示例在Linux的Bash中运行，从同一份已准备材料计算身份：

~~~bash
lab121_data_sha=$(python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('labs/121-small-lm-project/results/my-data/manifest.json').read_bytes()).hexdigest())")
python -m torch.distributed.run --standalone --nnodes=1 --nproc-per-node=4 labs/121-small-lm-project/train_distributed_v1.py --profile four_gpu_research --purpose engineering --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 "$lab121_data_sha" --output labs/121-small-lm-project/results/my-four-gpu-check --stop-after 4
~~~

四卡各进程选自己的LOCAL_RANK。两种配置都使用明确FP32并关闭TF32，不混入低精度、分片优化器或张量并行。启动前应核设备数量和实际NCCL可用性；本项目的CPU检查不替代这些硬件条件。

要验证恢复，另开一个新目录用相同命令停在2，再在第三个新目录传入`--resume`、原检查点`--resume-sha256`和`--stop-after 4`。最终逐项比较4与2＋2的模型、优化器、历史、各rank随机状态和下一批样本。只看到文件存在或一次启动成功，不算恢复通过。

研究用途要显式写`--purpose research --study-material ...`，材料身份必须匹配且两训练条件不同。当前固定公开子集若被判为退化，入口拒绝研究比较；工程模式不能用来绕过该判定并发布效果结果。

## 用哪些证据决定能否继续

| 检查 | 当前证据范围 |
| --- | --- |
| 原CPU单进程连续12与5＋7 | 实际通过，完整参考在cpu-stage-v1 |
| 分布式权重的平均与累积公式 | 六项单进程方法中有真实autograd对照，和同批合并梯度比较；不是通信测试 |
| 设备通用验证计数、内容摘要、预算和研究门 | 六项单进程方法通过，含实际相同训练流拒绝；真实公开材料的拒绝也已检查 |
| 双进程Gloo连续4与2＋2 | 首次在设备初始化失败，未进行优化；原stderr保留，没有通过记录 |
| CUDA/NCCL连续与恢复、容量和性能 | 需要具备对应后端的环境实际验证，不从CPU结果推定 |

CPU通信运行设计保存在`research/run-small-lm-ddp-check-v1.py`，失败原件在`results/ddp-cpu-v1/`。错误`makeDeviceForHostname(): unsupported gloo device`发生在进程组初始化；不能把失败前耗时算成训练吞吐。维护记录区分“API报告Gloo可用”和“实际能创建设备”，没有修改全局环境或安装其他框架来掩盖这次失败。

只按基本参数载荷估计，4,870,912参数的FP32参数约19.48MB，参数/梯度/两个Adam状态约77.93MB。数据并行的每张卡都保留一份，并非除以卡数；还要另计激活、注意力临时量、通信、校验副本、运行时和保存开销。应先在目标设备完成短程容量与恢复检查，再决定能否执行完整设计，不能由这两个数字给出显存或货币成本承诺。

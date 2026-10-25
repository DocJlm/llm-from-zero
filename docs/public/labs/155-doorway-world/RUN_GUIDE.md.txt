# 让每一间房都有一行结果

一次推理成功，并不保证一组实验已经评完。程序可能在第七间房退出，也可能重复计算相同入口，还可能把解码失败的房间漏掉。这里用固定的对象清单串起推理、资产导出、回读渲染和评分，并保存每一步的文件摘要。

队列接受训练目录中已经由验证集选定的`best-model.pt`。它核对训练配置、数据清单、源码签名、选点步数和权重摘要；中途停止的训练不能当作完整预算结果进入测试。诊断集和完整CPU集也不能混用。测试/OOD评分不会重新挑checkpoint。

## 先用已有诊断结果走完整条路径

以下命令从本实验目录运行。`evaluate`的输出是可复用的工作目录，其余导出命令仍要求新路径。

```bash
python run_cli.py evaluate --data data-diagnostic-v1 --run results/train-M-v1 --mode single --split test --out evaluation-diagnostic --max-worlds 1
python run_cli.py evaluate --data data-diagnostic-v1 --run results/train-M-v1 --mode single --split test --out evaluation-diagnostic
python run_cli.py evaluate --data data-diagnostic-v1 --run results/train-M-v1 --mode dual --split test --out evaluation-diagnostic
python run_cli.py evaluate --data data-diagnostic-v1 --run results/train-S-v1 --mode single --split test --out evaluation-diagnostic
python run_cli.py evaluate --data data-diagnostic-v1 --run results/train-V-v1 --mode single --split test --out evaluation-diagnostic
python run_cli.py evaluate --data data-diagnostic-v1 --run results/train-V-v1 --mode dual --split test --out evaluation-diagnostic
```

第一行只处理一个世界，第二行继续同一队列。尚未处理的世界仍在分母中，阶段成功率是下界，区间暂不生成。全部对象都有结果后才形成完整报告。相同命令再次运行，会核对已保存文件，不再推理和评分。

`queues/<摘要>/summary.json`是报告；`queue.json`保存已提交的对象顺序，`calls/`记录每次调用实际新增的工作。`cache/<摘要>/attempt-XXXX/`保存各阶段的命令、日志、真实工作进程身份、终态和文件清单。保留这些目录才能核查一次“恢复”究竟复用了什么。

## 同一张入口图片为什么只预测一次

原始推理缓存由权重摘要、输入内容摘要、目标相机、分块大小和执行源码共同标识，不包含真值分支。单图的两个世界因此读取同一份预测，再分别对照各自真值。M/S生成同一份静态资产；V复用同一组逐视图输出。

这里仍有两次评分，因为答案不同。把“只推一次”误写成“只保留一行真值”，就会删掉任务中最重要的歧义。

推理在独立Python进程中执行，只收观测、权重和目标相机；评分在另一进程中读取真值。原有推理入口的Python socket限制保留。这些是运行路径与文件边界检查，不是操作系统安全沙箱。

## 保存一个抽中的世界，再去回访

默认`argmax`在概率严格大于0.5时选书架，其余选空墙。分布检查使用16个固定公共数`(i+0.5)/16`，每个输入的同一索引始终选同一分支。它们是确定性的分层取点，不是16次独立模型推理。

```bash
python run_cli.py evaluate --data data-diagnostic-v1 --run results/train-M-v1 --mode single --split test --branch-mode sample --draw-index 0 --out evaluation-diagnostic
```

这个命令复用原始概率，只重新选择分支并导出、渲染、评分该场景。回访期间不会重新抽取书架。索引可取0至15；V不提供持久分支，入口会拒绝这种用法。报告同时保留argmax正确率、实际选中分支和16个取点的分支，避免把抽样正确率混成argmax正确率。

## 失败和恢复怎样记

数据损坏、完成记录被篡改、相机清单变化等属于实验完整性错误，会停止队列，不能作为模型质量结果继续计算。推理、导出或评分进程明确失败时，则给对应世界保留`runtime_failure`；同一失败缓存不自动重试，失败行仍计入共同图像或适用的资产成功率分母。连续误差无法定义时为null，并另列可用样本数，不能把失败补成零误差。

缓存文件由摘要验证，目录存在不代表完成。父进程和Windows Python启动器也不能代表真正工作进程的状态：工作进程自行记录PID与创建时间，并写终态。恢复时从操作系统核对身份；仍在运行就不启动第二份。进程已退出且有终态时可补交完成记录，不重复计算。没有完整终态的已退出尝试保留，再开新attempt；任意硬终止窗口不能保证恰好执行一次，未知的部分工作量也不会填写成零。

工作目录还使用操作系统文件锁防止并行写入。锁文件本身会保留，进程退出后锁由操作系统释放。不要凭看见锁文件就认定程序仍活着，也不要删除记录来伪装第一次运行。修复后若需要重新实验，使用明确的新输出目录并保留旧批次。

## 看报告时先看分母

| 字段 | 解释 |
| --- | --- |
| `expected_worlds` / `layout_pairs` | 完整世界数与独立布局对数 |
| `failed_worlds` / `pending_worlds` | 运行失败与尚未处理分别计数 |
| `rates.common_image_success` | M/S/V共同的RGB、Z和覆盖门 |
| `rates.observed_constraint_success` | 真实已见条件的RGB与覆盖门；单图只含C0 |
| `rates.joint_success` | 仅M/S双图适用的完整资产联合门；单图与V为null |
| `image_means` | seen、novel、额外未见视图及共同ROI；可用均值和完整分母均值分列 |
| `geometry_F1` | 目标物与固定墙分列；缺几何时不冒充零误差 |
| `calibration` | Brier、BCE、argmax准确率、10桶校准及每桶数量 |
| `factor_slices` | ID、隔板宽度OOD、各墙色通道OOD分列 |

主要成功率和几何F1的区间按整对布局重采样2000次，随机源为PCG64、seed20261028。两个分支一起抽取，不能假装增加了两个独立布局。另列的世界计数Wilson区间只作独立同分布近似参考。

只有一个布局对时，成对bootstrap可能退化成一个点；这并不证明总体误差为零。当前诊断就是这种情况。

三seed汇总命令接收三个报告路径：

```bash
python run_cli.py aggregate --summaries REPORT_SEED17 REPORT_SEED29 REPORT_SEED43 --out three-seeds.json
```

汇总会核对模型、数据、模式、分支规则、执行源码和对象清单。缺seed29/43或有未完成队列时，跨seed均值与样本标准差保持null。相同布局在各seed重复出现，不合并成一个扩大独立样本数的Wilson区间。

## 完整CPU和多GPU预算怎样衔接

先查看完整固定分母，不运行模型：

```bash
python run_cli.py plan --data data-cpu-v1 --split test --mode single --out cpu-test-plan.json
python run_cli.py plan --data data-cpu-v1 --split OOD --mode dual --out cpu-ood-plan.json
```

已核对CPU测试40对/80世界、OOD64对/128世界；单图分别40/64个唯一输入，双图分别80/128个。完整CPU训练设计仍是每配置、每seed4000次更新；M/S/V与17/29/43合计36000次更新。完成对应训练后，用其输出目录传入同一`evaluate`入口。训练命令仍见README，不把12步诊断的权重塞进完整CPU数据来充数。

多卡部分提供可执行的分组和恢复合同`doorway_run/distributed_contract.py`，尚未提供DDP/BF16训练运行时。合同列出CPU等价全局16世界、扩展全局64世界在1/2/4/8个rank上的完整组划分、microbatch、no_sync与损失缩放。已有`cli.py train --device cuda`是单设备分支，不接受多卡参数。

先生成同一份全局组、观测模式、视图顺序和像素清单，再切给rank。若默认DDP对rank梯度取平均，每个rank的局部损失和应乘`world_size / 全局世界数`。no_sync须同时包住前向和反向，全部累积后才裁剪并更新。这个约定核对了[PyTorch2.9 DDP文档](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)。

启用梯度缩放时，同一有效batch期间保持scale不变，累积完再反缩放、裁剪和step/update，参见[AMP累积说明](https://docs.pytorch.org/docs/2.9/notes/amp_examples.html#gradient-accumulation)。是否使用scaler须显式记录，不因为写了BF16就假设已使用。恢复必须带完整更新边界状态、各rank RNG、全局游标与选点记录；精度变化不能静默恢复，rank数变化需要单列数值等价实验。

## 这次实际运行到了哪里

当前58项协议、算术、进程与恢复检查通过。实际队列覆盖一个诊断布局对的五配置，共10个世界；另完成一个公共采样索引的两世界评分。7次编码、252次V像素分块查询、80次三角形渲染，0次优化器更新。全局分母只另做CPU标量梯度检查，没有执行DDP、BF16或完整CPU训练。

M双图仍为0/2联合成功，几何与图像分数与上一资产批次一致。已完成的五个队列在新进程重开后没有新增推理；丢失对象游标的受控夹具复用了阶段结果。显式exit9失败夹具保留两行失败并拒绝篡改后的成功记录。16个公共索引都从同一旧概率导出了资产，其中只有索引0走了本批实际重渲染与评分，不能把其余15个写成已评分。

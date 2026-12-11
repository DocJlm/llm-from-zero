# 2026-12-11 两份副本怎样分四个有效目标

沿用 [Lab193 的网络与输入](../../labs/193-microbatch-reduction/plan.json)，先固定[双进程计划](../../labs/193-microbatch-reduction/share_plan.json)，再执行[程序](../../labs/193-microbatch-reduction/run_rank_shares.py)。本次按[第十二编的题目](../../docs/zh-cn/course/12-training-systems/data-parallel-training.md#half-on-one-side)重查空进程与最后一批为空的区别。通信语义参考 [PyTorch 2.7 DDP](https://docs.pytorch.org/docs/2.7/generated/torch.nn.parallel.DistributedDataParallel.html) 的 `no_sync` 说明及 [Picotron 固定版本的桶实现](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/data_parallel/bucket.py#L16-L57)。上游阅读和许可范围沿用[原记录](picotron-buckets-20261211.md)。

## 先核每个位置的分量

每个进程各有完整的十二个参数。左端取第 0、1 批，右端取第 2、3 批，每批有两个输入。先合计有效位置数 N 和非空批数 K，再用下表的系数乘每个有效位置的损失。n 是该批目标数，L 是所在进程的目标总数。表中第二列已经计入两端取平均的效果。

| 规则 | 最终每个有效位置的系数 | 反向前在本地乘的系数 |
| --- | --- | --- |
| 按位置 | 1/N | 2/N |
| 非空微批等权 | 1/(Kn) | 2/(Kn) |
| 两端等权，空端贡献零 | 1/(2L) | 1/L |

第一次前向和反向都包在 `no_sync` 里。第二次反向触发同步，即使本批目标为空也保留连在计算图上的空和。日志单独归约一份脱离计算图的标量，随后检查梯度未被更改。全空 `00000000` 在交换计数后共同跳过，无反向读数。各次运行之间不更新参数。

[标量检查器](../../labs/193-microbatch-reduction/rank_shares.py)逐次只留一个有效位置，调用原标量推导取出八份损失和梯度。再用分数算两端的总权重，按上述系数组合每个分量。对照[两个进程的记录](rank-shares-20261211.json)时，分别查第一次本地梯度、累计的本地损失、最终损失和同步梯度。两端最终值逐项相同。255 种非空选择各测三种规则，共核 9,180 个同步梯度分量，全部数值检查中的最大绝对误差为 4.44×10⁻¹⁶。

## 三个可以直接验算的例子

- `11100001` 右端只剩一个有效位置。按上表三种顺序，它得到 1/4、1/3、1/2 的权重。同步后第一个梯度分量依次为 0.15714485、0.17403978、0.21325568。
- `11001100` 两端的第二批均为空。按位置平均，第一次本地读到 0.10646006、0.10226342，同步后为 0.10436174。这里能直接检查前一批是否保留。
- `11110000` 右端全空。按位置平均，第一批两端先读到 0.10646006 和 0，最后得到 −0.03049255。用两倍最终值减掉两端第一次读数，推出第二批合计贡献约 −0.16744516，这个差值由原始精度反推。若仍给空端一半权重，最后得到 −0.01524628。原桶笔记中两处末位已按原始数据改正，保留旧实验文件。

只有一端非空有 2×15＝30 种。两端等量且非空有 4²＋6²＋4²＋1＝69 种，余下 156 种不等量。以位置平均为参照，按微批有 90 种、按进程有 96 种至少一个分量反号。计入反号的两个数绝对值均须大于 10⁻⁹。这是这组固定输入上的计数。

## 复算、差异和范围

Windows CPU，Python 3.13.7，PyTorch 2.7.1+cpu，Gloo，FP64。第一次把文件存储放在项目目录内出现 `torch.distributed.DistStoreError: No such file or directory`。换到系统临时目录后完成，未隔离出具体路径因素。[下载包](../../docs/public/labs/rank-shares/rank-shares.zip)的 [11 项清单](../first-edition-review/rank-shares-bundle.json)和[解压复算](../first-edition-review/rank-shares-replay.json)保留校验值。重开两进程生成的记录逐字节一致。另查五个非法掩码、四处分别改坏的记录和已存在的输出文件，均按预期拒绝。

[重跑两组旧实验](../first-edition-review/rank-shares-originals.py)分别得到了原来的 [60 组 Picotron 结果](../first-edition-review/rank-shares-picotron.json)和 [Lab72 的四组记录](../first-edition-review/rank-shares-lab72.json)。Picotron 的五种掩码、两种精度、两种分桶、三种规则可与本次逐项对照。梯度、本地损失和首次读数的最大绝对差为 FP64 约 1.11×10⁻¹⁶、FP32 约 9.37×10⁻⁹，日志的最大绝对差约 2.62×10⁻⁸。[Lab72](../first-edition-review/lab72-cross-runtime.md)用 Python 3.12.16，54 个参数并执行 SGD，只用于对照通信与更新顺序。未测 GPU、通信耗时或训练质量。

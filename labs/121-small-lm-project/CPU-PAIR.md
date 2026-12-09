# 把两个进程接回同一条训练轨迹

先看 [trace.json](trace.json)。打开它不需要训练环境。下面的起点是训练编号流里从 0 数起的位置。一个位置存一个编号，不是原文第几个汉字。

## 先查一行

在 `history` 里找 `update` 为 3 的记录。第一个进程（rank 0）的第一批窗口从 2258 和 2668 开始。上一步已经读到哪个位置？这里没有一根从头走到尾的指针。每个进程有自己的抽样器，每次用它抽两个起点。

在 `records` 里找 `step` 为 2 的记录。对着 `samples` 中 rank 0 的两种选择读第一行。

- `restored` 从保存的状态继续抽，得到 2258、2668，对上第 3 步。
- `reset` 把生成器重新设成开头的种子，得到 2013、1981，对上第 1 步。这里仅试抽，没有再训一遍。

换 rank 1 做同一题。正确接续时，两批应为 2379、1367 和 321、2195。两个进程的起点不必相同。要比较的是同一进程在两条路径的相应位置。再看第 4 步，只做了下一步抽样检查，训练到此结束。

## 从头跑一次

在能看见 labs 的目录操作。使用单机 CPU、Python、NumPy 和支持 Gloo 的 PyTorch。参考复跑用 Python 3.13.7 和 PyTorch 2.7.1+cpu。一次只需启动下面一个命令，程序代你为每段创建两个进程。只用新的输出目录。

~~~powershell
python -E -B -X utf8 labs/121-small-lm-project/run_cpu_pair.py --output my-pair
~~~

保持解压的文件不变。使用作者自写材料、保留副本的训练流、种子 17 和工程模式。不要把外来检查点放进输出目录。运行只读本次刚写出的状态，先核对记录的文件摘要，再用受限的加载方式读回。没有单卡或多卡训练。

| 在 my-pair 中打开 | 要核对的内容 |
| --- | --- |
| continuous/run.json | 从 0 到 4，新增 256 次目标呈现 |
| prefix/run.json | 从 0 到 2，新增 128 次 |
| resumed/run.json | 从 2 到 4，已有历史仍保留，新增 128 次 |
| audit.json | 第一轮梯度对照、最终状态与下一微批的起点 |
| boundaries.json | 第 2 步与第 4 步各两份文件的摘要、九项比较 |

每步有两个进程，每进程两次微批，每次两个窗口，每窗预测八个目标。三段实际新增 8 步，一共 512 次呈现。在任意一次完整的 4 步轨迹上只有 256 次。这里没有 512 个独立样本。

[参考检查](results/ddp-cpu-v2/audit.json)和[两处比较](results/ddp-cpu-v2/boundaries.json)来自保存的那一次。比较对象包括各进程的随机状态，不比较耗时。新环境可能改变轨迹和文件摘要。先比较自己这次运行内的两条路径。附带的 trace.json 是课堂记录，运行命令不会重写它。

## 如果在一开始就停了

先看输出根目录里的 continuous-exit.json 和 continuous-0.stderr、continuous-1.stderr。若错误出在 Gloo 建组，记录实际版本与报错，确认有没有发生更新。仅能导入软件、查询接口返回真或算通单进程梯度，都不足以证明两进程集体通信成功。修正运行环境后另取新目录。无需改变共享环境或租用设备。

本次保留 V3 训练和审计代码，增加启动器和抽样记录。文件建组与梯度累积可查 [PyTorch 进程组文档](https://docs.pytorch.org/docs/2.7/distributed.html)和 [DDP 的 no_sync](https://docs.pytorch.org/docs/2.7/generated/torch.nn.parallel.DistributedDataParallel.html#torch.nn.parallel.DistributedDataParallel.no_sync)。对象描述和张量存储见[保存格式说明](https://docs.pytorch.org/docs/2.7/notes/serialization.html)。本练习只检查固定进程数、相同配置下的接续。

# 第 513 步接对了，还记得第 256 步吗

本实验把四个词的位置压成一张索引卡，用一个很小的网络学习怎样给位置分配权重。这里把训练切成两段，检查同一件事的两个结果。下一个批次还会抽到原来的例子吗？训练结束时，还能挑回同一份模型吗？

## 准备

在解压后同时看得到 `train.py` 和 `restart.py` 的目录打开终端。训练数据在本地生成，不下载模型。下面是一组用过的 Windows 64 位 CPU 环境。需要 Python 3.13、PyTorch、NumPy。若当前环境已有对应版本，可以跳过安装。安装步骤会联网，训练和检查不需要联网。使用独立虚拟环境，保留 Python 断言。

```sh
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -c "import torch, numpy; print(torch.__version__, numpy.__version__); print(torch.arange(3).numpy())"
```

最后一行会打印版本和数组 `[0 1 2]`。训练器用数组字节核对抽样记录，单独安装 PyTorch 未必能带来 NumPy。[PyTorch 的 CPU 安装命令](https://pytorch.org/get-started/previous-versions/)和[张量转 NumPy 的接口](https://docs.pytorch.org/docs/2.9/generated/torch.Tensor.numpy.html)可用来排查环境差异。

## 先做一次不中断的训练

```sh
python -B -X utf8 train.py --out continuous
```

这条命令用 133、134、135 三个种子各训练 1,024 步。每步抽取 16 个查询，每 256 步在固定的验证集上算一次平均 KL。这个数越小，表示两种分组概率越接近。候选分数相同就保留较早的那次。打开 `continuous/seed-133/report.json` 看四次验证的记录，先把你选择的步号写下来。程序还会为每个种子多做一次从第 512 步接下来的单步校验。

为能与原包对照，保留了原来的训练器。PyTorch 2.9.1 可能在它用 `float(loss)` 检查有限值时提示应先分离梯度。该行在反向传播与参数更新之后，不参与下一步梯度计算。复查脚本按每一步的实际记录判断是否相同。

## 关掉进程再继续

```sh
python -B -X utf8 restart.py start --seed 133 --out first
```

看到 `updates 1 512 selected 256` 后，第一条命令已经结束。现在可以关掉终端。在同一目录打开新终端并进入相同的环境。先看看 `first/record.json` 的 `validation`。它只允许有两个候选，后面的结果还没有产生。再执行下面两条命令。

```sh
python -B -X utf8 restart.py finish --seed 133 --first first --out last
python -B -X utf8 restart.py check --seed 133 --first first --last last --reference continuous
```

第一条从第 513 步运行到第 1,024 步。它只读取前半段的记录和状态，从固定种子重新生成数据，不读 `continuous`。第二条才使用连续训练作参照，比较分区与输入张量摘要、两段合计 1,024 行日志、四次验证、两个停点的参数、AdamW 状态、抽样器状态及选中模型。另两个种子可以共用同一份 `continuous`，将三条命令里的种子一起改掉，并给两段换新目录名。

## 看懂两种结果

- `best_step` 来自全部四个候选。三个种子都选到 256。`post_restart_only` 只在重启后新增的 768 和 1,024 中挑选，三个种子都选到 768。如果在恢复时额外把第 512 步也重新评一次，候选集又变了。
- `global_matches_reference` 单列两个停点的 PyTorch 全局随机数状态。原训练器没有给这条随机数流设相同起点。数据生成、抽批和重采样都有自己的生成器。这里每半段都检查全局状态从头到尾没被消耗。因此这个字段可以为假，仍然逐步复得相同参数。换成使用随机丢弃的网络，需要重新核对随机数流。
- `checked_model_optimizer_batch_rng` 通过还要求旧模型、新模型和优化器内部张量逐项相等。只对日志不够。第 513 步若把 AdamW 的历史丢掉，更新前的损失、梯度范数、批次和学习率仍可以全对，更新后的参数已经不同。

原包中的 `resume-step512.pt` 可用来继续参数更新。它没有把第 256 步的入选权重装进同一个文件。本练习的 `first/state.pt` 同时保留当前权重、迄今最佳权重及验证记录，所以能在新进程中接着比较。若要将它移到另一处，要保留 `first` 的三个文件和原程序。只读取自己生成的记录或校验过的教材文件。改变种子、程序、输入或环境时，用新目录单独检查。

本练习重放的是合成数据上的小型选择模型，不能证明实际语言模型提升或多卡恢复等价。

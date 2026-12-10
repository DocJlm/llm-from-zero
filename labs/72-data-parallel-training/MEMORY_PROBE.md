# 同一次参数更新，要为哪些张量留地方？

本补充实验使用 Lab72 的 54 个 float64 参数、四行输入和两份固定掩码。每次只执行一次更新。一个进程使用完整批次；两个进程各处理两个微批，先累计、再同步，在同一组有效目标上核对每个梯度和参数。选择 A 时，两边有效目标数为 5、1；选择 B 时为 5、0。

## 先运行 CPU

在解压后的包根目录，使用 Python 3.12 和 PyTorch。在独立的 Windows 或 Linux CPU 环境，可用 `python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu`。首次安装依赖需要联网。实验使用随包数据，无权重下载。

```shell
python -B -X utf8 labs/72-data-parallel-training/memory_probe.py --optimizer sgd --output run-sgd.json
python -B -X utf8 labs/72-data-parallel-training/memory_probe.py --optimizer adamw --output run-adamw.json
python -B -X utf8 labs/72-data-parallel-training/memory_probe.py --ranks 2 --case B --optimizer adamw --output run-two-cpu.json
```

每次另选新文件名。读每个进程的 `stages`，先看 `weights`，然后看 `backward_1` 时的 `gradients`，最后看 `updated` 时的 `optimizer`。程序用底层存储去重，分别给出 CPU 和 CUDA 字节数。54 个权重的数据占 432 字节，反传后梯度也有 432 字节。无动量 SGD 在本例没有优化器张量；AdamW 会在第一次更新时创建两份矩和每个参数张量的步数计数器。CPU 运行的 `cuda_allocator` 为 `null`。

## 再看单张 GPU

使用支持设备和驱动的 CUDA 版 PyTorch。在与 CPU 环境分开的 Windows 或 Linux 环境，本例的 CUDA 12.6 构建可用 `python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126` 安装。[官方版本与安装索引](https://pytorch.org/get-started/previous-versions/)

```shell
python -B -X utf8 labs/72-data-parallel-training/memory_probe.py --device cuda --optimizer adamw --output run-one-gpu.json
```

将 `stages` 中每行的张量账与该行 `cuda_allocator` 比较。后者四项的单位均为字节。当前已分配量和当前保留量会随阶段变化，峰值从本次窗口开始累计。窗口在 CUDA 上下文初始化后开始，包含模型构造、输入、前后向与更新；各边界同步设备。校验结果拷回 CPU 发生在最后一次读数之后。框架分配器以外的驱动和库占用没有计入；CUDA 计数只描述当前进程在该设备上的分配器。

对原生 CUDA 分配器，`weights` 阶段还从快照中按存储地址匹配三个权重的块，只输出请求字节与块字节。地址不写入报告。两个 192 字节矩阵和一个 48 字节偏置在本次快照中各使用了 512 字节；可对照自己的运行查看分配粒度。

## 两张 GPU 的对照

单机需有两张可见 CUDA 设备和支持 NCCL 的 PyTorch；常见安排是 Linux。下面的命令自行启动两个进程，各自选择对应设备。每个案例使用新的输出文件，从独立进程开始测量。

```shell
python -B -X utf8 labs/72-data-parallel-training/memory_probe.py --device cuda --ranks 2 --case A --optimizer adamw --output run-two-gpu-a.json
python -B -X utf8 labs/72-data-parallel-training/memory_probe.py --device cuda --ranks 2 --case B --optimizer adamw --output run-two-gpu-b.json
```

依次核对两个进程的有效目标数、全部 54 个梯度和更新值，再看每张卡上的梯度、优化器与峰值。DDP 使用完整模型副本，`gradient_as_bucket_view=False`；每卡还有通信和临时工作区。若改为分片策略，需重新列出驻留、临时聚合与通信边界。两张卡各自在不同时间取得的峰值不能相加当作一次整机实测。这个小实验适合比较正确性与记账口径，吞吐评测另需足够大的固定负载、预热和重复测量。

## 怎样知道更新正确

随包提供原 Lab72 的全批参照。SGD 的全部梯度和更新后参数逐项对回；AdamW 的梯度仍用同一参照，更新值另按首次、无权重衰减的公式复算。容差取自固定配置。文件中的 `max_gradient_error`、`max_update_error` 是绝对误差的最大值。[原始模型](model.py) · [固定输入和容差](config.json) · [示例 A 的全批参照](results/reference-linux-v1/reference-A_unequal_targets.json)

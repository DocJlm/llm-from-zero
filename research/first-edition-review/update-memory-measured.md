# 同一个 Lab72 更新的 CPU、单 GPU 与分配器记录

沿用四行输入、两套掩码、三个 float64 参数张量和固定全批参考值。新程序增加按迭代阶段读取张量存储、按设备统计优化器状态、同步后读取 CUDA 分配器四个计数的能力。默认 CPU、一次更新。分别在单 CPU、两个 CPU/Gloo 进程、单 GPU 上运行两种优化器、两套掩码，共 12 次独立启动；每个 rank 的 54 个梯度和更新后的 54 个参数均逐项通过。SGD 和历史参考对齐；AdamW 关闭权重衰减，其第一步另以偏差校正后的闭式更新比较。相同优化器、相同掩码还直接对照本次 CPU 全批结果。[完整数值与每个阶段的字节数](update-memory-measured.json) · [核验程序](update-memory-evidence.py)

| A 的一个进程 | 权重数据 | 反传后梯度数据 | 更新后优化器张量 |
| --- | ---: | ---: | --- |
| CPU SGD | 432 B | 432 B | 0 B |
| CPU AdamW | 432 B | 432 B | CPU 876 B |
| CUDA SGD | 432 B | 432 B | 0 B |
| CUDA AdamW | 432 B | 432 B | GPU 864 B，加 CPU 12 B |

单 GPU 使用 CUDA 12.6 版 PyTorch 2.7.1 与 native allocator，具体设备和驱动在 JSON 中。原生快照匹配到三个权重实际使用的块，请求 192、192、48 B，块均为 512 B；此刻当前分配 1,536 B，保留 2,097,152 B。单卡 A 的 SGD 更新结束时，分配量 17,042,944 B，分配峰值 17,048,064 B，保留量与保留峰值均为 23,068,672 B。这些计数不构成整卡占用、进程峰值或端到端性能测量；本次也未将余额逐字节归因给某个库。两个 CPU 进程的 `cuda_allocator` 为 null。双 GPU/NCCL 有同输入的实验入口与操作说明，仅列设计，本机可见 CUDA 设备数为一。[资源页](../../docs/zh-cn/resources/memory-ledger.md#one-update-storage) · [实验说明](../../labs/72-data-parallel-training/MEMORY_PROBE.md)

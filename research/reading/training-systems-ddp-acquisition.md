# 1210 DDP 资料获取与范围

最新阶段（2026-09-20）：9份来源已准确下载；2020论文14页TXT/14张整页PNG已完整阅读，全部图1–12/表1/算法1，末尾无附录。PyTorch源码正在限定范围阅读，见reading台账。以下“尚未下载或通读”是最初盘点时点的历史状态，不代表最新进度。

2026-09-20，进行中。已读 collectives 的 notes/design/root-intake，继承原语、SUM/平均、成员与调用顺序、异步生存期；不重新审 NCCL/Gloo 整库。已筛读 Datawhale/CS336 既有真实台账中的 DDP 源码与作业记录，原文未在本轮重读。最初批量输出有截断，DDP具体记录与collectives末段已经分开补读。

当前只确认 [2020 DDP论文](https://arxiv.org/abs/2006.15704) v1、[PyTorch2.8 DDP接口](https://docs.pytorch.org/docs/2.8/generated/torch.nn.parallel.DistributedDataParallel.html)、[DDP设计说明](https://docs.pytorch.org/docs/2.8/notes/ddp.html)入口和必要网页首段；**尚未下载或通读论文，尚未阅读新固定源码**。后续阶段在此追加，不能把本段初始状态倒改为已完成。

计划采用《PyTorch Distributed: Experiences on Accelerating Data Parallel Training》arXiv:2006.15704v1全文与全部图表/附录（如有）；PyTorch2.8固定提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7` 的 DDP文档/构造同步、Reducer分桶与默认平均、no_sync、DistributedSampler和DataLoader相关最小范围。源缓存仅在 `.references/training-systems-ddp/`；下载与阅读分别记录。

主题止于复制参数、分数据、同步梯度、全局有效目标分母、通信重叠、累积和采样/检查点。FSDP/TP/PP/EP不提前扩读。后续给2rank一次更新的有界CPU真实复现设计及GPU条件，本轮不import Torch、不创建Lab、不运行模型/进程/通信/benchmark。

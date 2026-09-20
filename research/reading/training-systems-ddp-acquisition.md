# 1210 DDP 资料获取与范围

最终阶段（2026-09-20）：9份来源已准确下载；2020论文14页TXT/14张整页PNG已完整阅读，全部图1–12/表1/算法1，末尾无附录。PyTorch2.8八个文档/源码文件的限定阅读已完成，三个文件全文、五个文件选段，见reading与acquisition.json。notes与CPU/GPU条件式设计已完成，本轮不执行实验。以下“尚未下载或通读”是最初盘点时点的历史状态，不代表最新进度。

最初盘点（2026-09-20）：已读 collectives 的 notes/design/root-intake，继承原语、SUM/平均、成员与调用顺序、异步生存期；不重新审 NCCL/Gloo 整库。已筛读 Datawhale/CS336 既有真实台账中的 DDP 源码与作业记录，原文未在本轮重读。最初批量输出有截断，DDP具体记录与collectives末段已经分开补读。

当前只确认 [2020 DDP论文](https://arxiv.org/abs/2006.15704) v1、[PyTorch2.8 DDP接口](https://docs.pytorch.org/docs/2.8/generated/torch.nn.parallel.DistributedDataParallel.html)、[DDP设计说明](https://docs.pytorch.org/docs/2.8/notes/ddp.html)入口和必要网页首段；**尚未下载或通读论文，尚未阅读新固定源码**。后续阶段在此追加，不能把本段初始状态倒改为已完成。

计划采用《PyTorch Distributed: Experiences on Accelerating Data Parallel Training》arXiv:2006.15704v1全文与全部图表/附录（如有）；PyTorch2.8固定提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7` 的 DDP文档/构造同步、Reducer分桶与默认平均、no_sync、DistributedSampler和DataLoader相关最小范围。源缓存仅在 `.references/training-systems-ddp/`；下载与阅读分别记录。

主题止于复制参数、分数据、同步梯度、全局有效目标分母、通信重叠、累积和采样/检查点。FSDP/TP/PP/EP不提前扩读。后续给2rank一次更新的有界CPU真实复现设计及GPU条件，本轮不import Torch、不创建Lab、不运行模型/进程/通信/benchmark。

## 最终获取与阅读说明

官方原始入口已实际浏览核实；缓存直接来自arXiv与PyTorch固定Git提交。获取脚本只用标准库HTTP下载和SHA；PDF用已有pypdf提取、已有Poppler渲染，没有安装依赖或导入Torch。14份TXT与14张PNG是本地派生阅读材料，非新增一手来源；freeze分别登记。字体/旋转文本提取提示与人工图读边界见reading。

来源总数9：论文1，PyTorch8。全文文件为ddp.rst、DistributedSampler和default_comm_hooks.cpp；DDP主体、Reducer、同步辅助、DataLoader与BatchSampler所在文件仅指定范围。固定源码能支持本文所采用的默认DDP语义，不代表验证了所有硬件/后端、动态模型、编译或分片方案。

论文版本仍固定2020 v1；不以当前文档补写成2020已实现的功能。PyTorch2.8设计文档内部的1.4历史声明也保留，而不是把URL版本当源码年代。已有collectives与CS336/Datawhale台账按reading继承，不重复下载原作业或冒称本轮再读。

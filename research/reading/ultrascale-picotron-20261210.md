# 流水线排程图上的编号、空档和实际梯度

《The Ultra-Scale Playbook》是批准方案点名的系统资料。本次固定 Hugging Face Space 的 c93890dd 版本，读流水线章节里从单微批到 AFAB、1F1B 及对应吞吐图的段落。实际查看三幅排程图和一幅双面板吞吐图。另固定 Picotron 的 59714b1b 版本，检查两种排程、阶段反传、通信入口和单阶段训练步。Space 的元数据声明 Apache 2.0，教材库保存原创观察、程序和源文件摘要。[手册固定稿](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/ultra_blog.md#L1618) · [Picotron 固定实现](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/pipeline_parallel/pipeline_parallel.py)

第一幅图把 16 层分给 4 台设备，前向编号 1 至 16 表示层；第二幅中每个设备都出现编号 1 至 8，表示微批。第一台在第一个微批让出边界激活后，即可处理下一微批。假设每阶段同速、通信不计，前后向时长分别为 $t_f,t_b$。四阶段、八微批时，每阶段理想忙时为 $8(t_f+t_b)$，额外时间为 $3(t_f+t_b)$。以理想忙时为分母得 37.5%；以实际总时长为分母得 $3/11$，约 27.27%。比较两份资料报出的气泡百分数，首先要核分母。[AFAB 微批图](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/assets/images/pp_afab2.svg) · [1F1B 排程图](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/assets/images/pp_1f1b.svg)

吞吐图横轴是流水线规模，纵轴是每秒每 GPU 的 token 数。左图随规模改变微批数，图题给出微批数等于阶段数减一；右图把微批数固定为 32。规模从 8 变 16 时，粉色标注分别为 −14.9% 和 −32.4%。两幅图改变的条件不同，且图上的吞吐来自作者集群。本次没有把柱高当成本地测速或据此推算购卡回报。[作者的吞吐比较图](https://huggingface.co/spaces/nanotron/ultrascale-playbook/blob/c93890dd4b22356ee18ed9b863e6f2d0909729bc/assets/images/pp_1f1b_scaling.png)

## 两个 CPU 进程可以实核哪些步骤

取固定实现中完整的两个排程函数和 `PipelineParallel.backward`，用两个 CPU 进程分别承载一个小的可微阶段。进程间用一条双向本地管道真实传输激活和反向梯度。每次传六个 float64，共 48 字节；四微批时，每端实际发送和接收的有效负载各为 192 字节。采用恒定权重、两类交叉熵，没有优化器更新。首次尝试把收发接到 Gloo，在初始化阶段返回 `makeDeviceForHostname(): unsupported gloo device`；指定 UV 后同样失败。成功数据仅属于管道传输，不包含 CUDA 同步、NCCL 或原硬件时延。[两进程复算与传输条件](ultrascale-picotron-20261210.py) · [实测记录](ultrascale-picotron-20261210.json)

四微批的 AFAB 两端都先做四次前向再做四次反传，待回传输出的峰值各为四份。1F1B 的第一阶段次序为 FFBFBFBB，第二阶段为 FBFBFBFB，峰值分别为两份和一份。这里只数已经产生但尚未完成反传的输出份数；它与显存分配器的峰值字节需要分别测量。仅一微批时两种排程都是 FB，能检验填充接排空的边界条件。

## 日志的平均数和反传的缩放

四个微批等长，两种流水线函数最后一阶段报告的平均损失均为 0.6809648041，与单张计算图的全批平均相合。两段参数的梯度却分别等于全批平均梯度的四倍，逐元素最大误差约 $5.6\times10^{-17}$。固定源码在线路末端产生每个微批的平均交叉熵，对日志中的数除以累积步数，再逐个对原损失反传。单阶段 `train_step` 在调用 backward 前就除以微批数。用同样的输入和权重执行这个单阶段原函数，结果与解析的比例关系相合。一微批时比例为一。本次只验证这些函数；真实模型、优化器、并行梯度同步与最终训练轨迹仍有各自的条件。[单阶段原训练步](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/train.py#L28-L55) · [流水线损失与反传](https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/pipeline_parallel/pipeline_parallel.py#L94-L127) · [本书第十二编流水线课](../../docs/zh-cn/course/12-training-systems/pipeline-parallel-training.md)

重算时按[固定文件清单](../manifests/ultrascale-pipeline-20261210.json)把原件放回所列忽略目录。在已有 PyTorch 2.8.0 CPU 环境运行同目录的复算程序即可。两个工作进程只交换每个边界张量的六个实数，不下载模型或改变系统网络配置。

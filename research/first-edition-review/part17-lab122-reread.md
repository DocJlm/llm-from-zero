# 1708 · 逐题保持率与学习、遗忘的边界（2026-12-09）

本次以[既有阅读笔记](../reading/capability-project-primary-v1.md)为索引。[程序](part17-lab122-sources.py)核对两份清单共 18 份源文件的字节数及 SHA-256，保留[复算结果](part17-lab122-sources.json)。文件校验不计作新通读。

- 复读 [LoRA v2](https://arxiv.org/abs/2106.09685v2) 已保存第 4 页文本的第 22–39 行，理解冻结原权重、低秩分解及零初始化的一支。对照[本书 CPU 实现](../../labs/122-capability-project/cpu_model_v1.py)的 LowRankLinear，A 用独立发生器均匀取值，不能把论文中 A 的高斯初始化照搬成这里的事实。提取文本会把公式中的分数线丢掉，实际缩放以代码为准。
- [学习与遗忘研究 v2](https://arxiv.org/html/2405.09673v2)复读本地提取第 218–227 行及 246–252 行，并对网页第 4.3 节的讨论。数据域、训练时长、秩和学习率都关系到对照。代码和数学数据的相对关系不完全相同，不能因为一个方法改变得少就断定相同学习水平下保持更好。未取图上精确数值，未读全部附录。
- [固定配置](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/config.json)对照 [Transformers 4.57.3](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/qwen3/modeling_qwen3.py)的归一化、七个投影、嵌入和语言头定义及 labels 分支。Q 的 16 个头和 K/V 的 8 个头都用显式头维 128。每层另有两条长 1024 和两条长 128 的归一化权重。按共享词嵌入、末尾归一化和 28 层算，唯一基座参数 596,049,920，196 个目标模块共 5,046,272 个秩 8 增量参数。复算没有下载权重。
- [PyTorch 2.9.1 DDP](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/nn/parallel/distributed.py#L393-L409)本地源码第 393–409 行说明按进程平均梯度和训练时的同步假设。第 1436–1449 行强调 no_sync 也要包住前向。对照[本书实现](../../labs/122-capability-project/public_steps_v1.py)，先取得有效目标总数，再将各局部损失和乘进程数、除以该总数。首次单进程检查中各微批不等长，交错分片后总数却恰好相同。另有 20/16 的独立输入，才足以显出错误均值的差别。

课堂里 24 道整数复制题来自本项目的作者材料，按题和按父组是三个不同的统计问题。重复写同一个值也能碰巧答对两题。这个例子只描述实际输出，未定位内部机制。按组补算没有参与选择模型，未被用作公开模型的测量或外部论文的实验结果。

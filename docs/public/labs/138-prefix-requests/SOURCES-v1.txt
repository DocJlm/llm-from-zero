# 来源、改编与验证范围

- [MiniMax‑M2系列报告2605.26494v2](https://arxiv.org/abs/2605.26494v2)：窗口FIFO、真实请求状态和前缀合并是本实验的问题起点。原报告35文本页及18图像页的实际阅读记录在完整项目research/reading/minimax-m2-primary-v1.md。本包不包含论文、图片、上游实现或模型权重。
- [固定M2远程源码与模板](https://huggingface.co/MiniMaxAI/MiniMax-M2/tree/757303d492a50514c312788b5247a4f696a4c6a3)：版本/消息合同问题的来源。源码审校与一处兼容适配的小配置检查属于research/minimax-m2-code-v1，和本实验不同，不能借用其运行计数。原文件许可仍由其自身声明决定。
- [M2.1后训练博客](https://www.minimax.io/news/post-training-experience-and-insights-for-agent-models)：真实请求日志、上下文管理和评测流程的教学参考；不能把博客或系列报告的后来信息归为首发时已公开的实现。
- `task_data.py`逐字节复制本书Lab137原创数据程序，保持5050世界的原始SHA划分与20词表。`prefix_model.py`从同一实验的原创普通注意力核心改编，加入显式位置、祖先掩码与映射；没有复制MiniMax模型实现。
- `run.py`来自本书research/minimax-m2-primary-v1/check-forge.py，保留原数学检查，修正命令溯源为sys.orig_argv并新增queue_state检查。`queue_state.py`、request_data、数据/模型检查与资源预算均为本书原创。
- PyTorch CPU依赖沿用Lab137已核的2.9.1固定版本，见[官方历史安装说明](https://pytorch.org/get-started/previous-versions/)。制作时复用既有安装，未安装新依赖；实际解释器、版本、源文件SHA见provenance.json。

项目原创材料沿用CC BY-NC-SA4.0，见LICENSE.md。参考资料的版权与许可独立保留；没有官方背书或隶属关系。便携包排除上游缓存、预训练/随机检查点、依赖和虚拟环境。

数据均为合成教师控制，虚拟队列时间不是实测。模型检查结果只有在对应results.json写明passed时才代表该次有限CPU检查通过；不等于完整训练、GPU、分布式、计时或MiniMax复现。失败版本保留在完整项目research/prefix-lab-v1及labs/138-prefix-requests的相应结果目录中。

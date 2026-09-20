# Systems reading checkpoint 42

新增27条：8篇独立正文、12份配套代码/配置/样例、7幅图；另补全批40的Llama4透明图（原条升级，不重复计数）。范围为MiniMax-M2四篇、M3四篇及finetune全部12文件，M2架构三图/服务与显存两图/评测一图，M3训练曲线。记录见systems-batch42-self01..02.jsonl。

本书具体价值：
- MoE路由的实际操作：M2正文是乘性jitter，图却画加号；route函数被省略，因此不能靠该片段解释sigmoid归一化及correction_bias如何参与topk/权重。后续须依据固定原始实现。
- 接口返回≠事实正确：两部署教程自我介绍输出含无出处参数、模态和性能数字。部署材料证明请求返回，不可作为模型家族事实来源。服务截图默认top_k=40，正文建议20，需记录实际采样。
- 评测口径：AIME只5题、LCB10题、BFCL六子集各3题。BFCL子分数简单计数为13/18，但NON_LIVE=.8055、OVERALL=.0806是另一聚合口径，未固定evalscope/BFCL源码前不擅判算法错误；也不可把少样本输出当全榜能力。LCB命令缺续行符需核真实命令。
- 资源与训练证据：M3训练文章报告BF16约796GiB/427B、880GiB容器内存、LoRA约20.15M参数，明确4样本1step只验证链路。前3篇220GB推理需求未说明精度，不能套到BF16基底。后附曲线实际3step/3epoch、runtime约445s，与1step313.1s分开记录。
- 源码细节：M3全序列labels，非assistant-only；pad=eos时collator可能屏蔽真实EOS，待固定框架确认。is_world_process_zero缺方法调用括号是静态疑点（固定框架未读取）；不称已复现多rank写冲突。下载未固定revision，patch只针对指定版本/命名。完整patch已读，但未读取/执行Transformers5.12.1整体。
- 图像显示缺口解决：原透明图不改动，用System.Drawing DrawImageUnscaled置白画布后实际读完，派生显示证据systems-render-m2-01..03.png及systems-render-llama4-04.png。Llama4图明确Easy50%筛除、Medium+Hard50%进入SFT，RL再筛中难反馈；不替代原始报告。

只做静态阅读、图像显示与简单计算，没有执行上游/模型/补丁/服务/安装/API/GPU，没有把作者结果写成自己的实测。未固定的外部原始框架/模型卡仍是下一步采用概念前的核查项。继续OpenELM及其余模型正文。

累计1225记录/456独立全文；2803下载SHA全过；剩余1834（P1=169/P2=1159/P3=506）。

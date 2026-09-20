# 语言与训练资料第19批检查点

本批20份独立全文+4份导航/图册规划，language-batch19a—c.jsonl。累计1117路径：804全文、112去重、195非教程、6部分；剩440未读（algo414、DIY26）。队列已刷新。

完成backpropagation_training_mechanism全10页、fine_tuning_training全11页、post_training_alignment前3页。逐页读正文表格与代码，非外链论文全文；对应Notebook及运行工具在此前已完整读，不重复算独立教程。本批未执行上游代码。

具体发现：attention反向写成dV→dP有依赖误导，dV与dP实际同为dO的并行分支；AMP示意固定BF16但启用FP16分支；SFT response-only是目标选择而非唯一正确loss；恢复只存seed不够，需要RNG状态/数据位置/scaler等；PPO系统账本遗漏critic；SFT本身属于后训练，不能定义为SFT之后才叫后训练。

继续余下后训练专题，再通信/算子/编译/推理/量化/性能与显存专题，完成后核对docs镜像差异和工具脚本。保留DIY译文、PDF和图表缺口。

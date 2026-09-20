# 语言与训练资料第18批检查点

本批实际全文20份，导航/预留/资产规划23份，记录在 language-batch18a—d.jsonl。累计1093路径：784全文、112去重、191非教程、6部分。尚有464未读：llm-algo-leetcode438，diy-llm26；部分PDF/图表缺口继续保留。

本批完成CUDA原始主线及model_architecture专题全部Markdown：算法、习题、答案、测试全部实际阅读；未编译CUDA、未跑训练或性能测试；外链论文不计已读。原库的Part04/05若干页实际是预留，并未把这些页算教程完成数。

关键核查：
- CUDA17参考答案wait_stream依赖串行化，练习版缺结束同步导致提交时间冒充运行时间；AST检查无法证实重叠。
- CUDA16共享GEMM输入限制未强制，tile64产生4096线程；共享内存字节数与HBM逻辑复用收益表错。
- DeepSpeed配置batch32仅与world_size1匹配；13B Adam FP32状态算低一倍并漏主权重，固定显存百分比及35%速度例无来源。
- CUDA21技术栈实例加速无出处，分算子倍率不能相乘为端到端倍率。
- 模型专题把NSA三分支和DSA索引器混接；MLA缺解耦RoPE与矩阵吸收，Qwen上下文要按checkpoint区分原生与扩展。

language-remaining-queue.jsonl与language-inventory.json已重新生成。继续专题正文，再逐份核对docs镜像差异、维护代码，最后补DIY译文与PDF/图表。此批是检查点，不是终点。

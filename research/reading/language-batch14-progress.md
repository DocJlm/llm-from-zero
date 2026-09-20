# 第六个 20 份全文检查点

累计 965 个有记录路径：704 份全文、112 重复、143 元数据、6 部分阅读。本次完整阅读 llm-algo-leetcode 02_PyTorch_Algorithms 27—46 的全部文字、教学代码、答案、测试及可选实验配置。无上游代码运行；SVG仅图注、外链另排。

台账 language-batch14a—14g.jsonl。重点：1F1B示例仅前向时间轴；TP答案丢整除验证且测试吞掉自身assert；PD把整请求分类而非拆阶段；KV cache recency实际恒1；GPTQ路径没有校准补偿；q_proj hook非None返回篡改输出且del batch后再用；KV量化FP32原始计费与FP16标题冲突；offload比较只算单程；统一内存可卸载movable=False；显存裁剪把组件全部扣除；通信overlap依赖添加事件次序。各结论具体条件见逐条笔记。

继续47起及配套代码、后续Triton/CUDA/综合项目。未完成来源队列仍按实际状态保留。

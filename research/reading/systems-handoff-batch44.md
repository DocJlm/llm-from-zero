# Systems reading checkpoint 44

新增20条：Qwen低精度正文/脚本/4bit与8bit两Notebook，Qwen1.5八篇/两Notebook/测速源码，以及5张实际读图。累计1266记录、475独立正文，2809下载SHA通过；剩余1798（P1=143/P2=1151/P3=504）。记录systems-batch44-self01..03.jsonl。

对本书具体价值：
- 参数量/存储：4bit Notebook报告all=4,501,213,184，但打包U8张量每字节2码。用作者保存259张量shape/dtype表逐项静态算，逻辑基底7,721,324,544+17,891,328 LoRA=7,739,215,872。与8bit所报总量一致。systems-qwen-quantized-counts.json保存逐张量算式；这是日志算术，不是加载权重/实测显存。raw命名参数字节不含quant_state、buffers、KV或优化器。
- 精度：DoubleQuant被译双精度量化不等float64；model.dtype FP16不代表全部权重FP16。4bit只保存33/348步，8bit699步1667.8314秒；环境/总batch未控制，不能和BF16日志632秒直接比较速度。
- 微调证据：Qwen1.5两Notebook12组非空输出完全相等，仅134/699步。SwanLab图独立读到约610步/epoch2.45且loss量级不同，不能拼成同次完成run。Qwen1.5 assistant头已masked，尾仍endoftext非im_end，是模板/标签教学的具体检查点。
- MoE：激活2.7B与驻留14.3B有助于分清计算和容量；固定20%余量不是通用KV估计。来源中的75%成本/1.74倍需原博客实验条件。cp310/torch2.1轮子与声明Python3.12/torch2.3不符，device未定义属静态疑点。
- 性能评测：14898字符benchmark源码完整读，分子为声明input+output而不是decode；合成hi没有校验实际分词长度、n未乘进分子；vLLM ignore_eos而HF可早停，HF计时含tokenize/搬运/解码，vLLM添加请求在timer外；无显式warmup/repeat。作者6.34 vs4.03req/s不适合作普遍框架排名。
- 读图：vLLM截图BF16加载14.3919GB与基准fp16不是同条件；API max_tokens2029+prompt19=2048，低负载周期吞吐不是压力测试。生成回答把GPT3写成通义千问，不能作模型史资料。

未执行上游、训练、模型、API或安装。外部框架/模型版本与剩余图片未全读；下一批Qwen-Audio及Qwen2主线。阅读观察只服务本书LLM知识与原创实验，不沿用上游界面教程选题。

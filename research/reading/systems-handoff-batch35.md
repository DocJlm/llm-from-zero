# 系统应用组第35批交接

2026-09-19。新增20条：14篇独立正文、3份Notebook、1份源码、1份精确重复Notebook、1份截图视觉记录；另将第22批AutoDL端口页从partial升级为全文（补齐核心截图）。累计1070记录/378篇独立全文，2751下载SHA核验通过。余1947项（P1 256/P2 1182/P3 509）。

- systems-batch35-self01.jsonl：GLM4 benchmark、旧版/HF LoRA正文、旧NB；HF NB SHA256逐字节相同，去重不冒充新实验。
- self02：GLM4.1V三篇，含文本风格训练后视觉回答循环的作者失败输出。
- self03：GLM4.5-Air部署/评测/LoRA正文与28单元NB。
- self04：GLM4.7-Flash部署/LoRA三正文及13单元NB。完整模块树在工具输出截断处分页补读。
- self05：GLM5.2三篇，端口截图记录。第22批systems-batch22-self01.jsonl内端口页升级而不重复计数。

关键证据：

1. GLM4 benchmark吞吐分子是预设输入+输出长度，合成hi字符串未核真实分词；vLLM ignore_eos而HF可能早停，n>1未乘生成条数。作者比值不能推广为decode-only速度。
2. GLM4.7 vLLM工具调用直接eval模型提供函数名/参数，schema用int/str/float；不应复用。SGLang页的completions输出model=MiniMaxAI/MiniMax-M2，chat代码块实际是模型回答；不能用作本模型跑通证据。
3. GLM4.5-Air NB仅23/702步，LoRA783005184参数；4.7 NB有30步1epoch结束日志、14767616参数但最终输出反复重复。后者路由专家在named_modules中为融合参数容器，静态推断target_modules可能只触达共享专家等Linear模块；须固定PEFT/模型源码与requires_grad清单，当前不是复现实证。
4. GLM5.2 vLLM页给出8×RTX PRO6000、NVFP4/FP8 KV、32k服务、20请求单并发/两次warmup的作者基准，比早期指标条件更具体。仍不是本次实测，也不能据此证明1M或高并发性能。SGLang页H20路径与Blackwell优化描述分开记录。
5. GLM5.2原报告解读引用Bebop/GLM5论文、官方博客、Transformers main、slime；仅本教程阅读全文，原始资料不算已读。多步接受长度公式需处理条件前缀/历史期望，不能不加说明把边际接受率直接相乘。

没有运行上游代码、模型、API、编译或云服务。Notebook中的凭据展示已由读取工具脱敏，没有复制或使用。截图、widget、原始外部框架/论文缺口保留。下一批推进Gemma3/4和后续模型部署/微调材料。

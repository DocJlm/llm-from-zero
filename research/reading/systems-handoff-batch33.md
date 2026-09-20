# 系统应用组第33批交接

2026-09-19。新增20条：10篇独立正文、2份完整Notebook、5份源码、1份摘要导航、2张必要截图局部视觉记录。累计1030记录/347独立全文；2749下载SHA256全通过。余1987项（P1 294 / P2 1184 / P3 509），图像仍含未审和遮挡范围。

- systems-batch33-figures01.jsonl：BaiChuan Chatchat配置两图。截图model路径比正文下载多一层model；红框遮文字按partial记录。
- systems-batch33-self01.jsonl：CharacterGLM四篇/README摘要/35单元Notebook/Python。
- systems-batch33-self02.jsonl：ChatGLM 01–06六篇/38单元Notebook/四份源码。

CharacterGLM和ChatGLM预处理均有总序列未截断问题：指令和回答分别限长或不统一限长，负pad_len不会截断。正文batch4可能暴露堆叠错误，Notebook/Python batch1可能掩盖。没有导入上游或运行这些代码，属于静态疑点。

ChatGLM Notebook用get_command构造角色ID，正文/Python却encode字面特殊标记；是否等价必须核固定tokenizer，decode看起来相同不足为证。Notebook保存路径与代码不同、train单元无日志，不能推断完整跑通。CharacterGLM则包含作者保存466步日志，并非本次实测。

ChatGLM RAG正文少torch import、使用缺/root的相对路径，配套文件修正；因此不把正文错误泛化到源码。UI history不传给模型，source_documents未展示。Code Interpreter教程已固定ChatGLM3外部commit，但具体执行隔离/内核行为未读，保留缺口。

下一批继续ChatGLM Pipeline、BGE训练/检索评测Notebook和剩余self-llm正文。所有API、训练、网页服务均未运行。

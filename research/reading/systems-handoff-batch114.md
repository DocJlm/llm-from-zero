# 系统/应用资料第114批交接

StockSage共创项目内HelloAgents Optimized/hello_agents的17份框架源码全文完成，17 AST通过。未运行应用、API或任何业务建议。记录systems-batch114-agent-conversations-and-streams.jsonl。

本书具体价值：Conversation的保存/分支/截断与模型实际上下文不同；ReAct和Reflection本轮消息未使用存储history/system_prompt。默认Agent.stream_run完整run后再发事件，LLM.stream_invoke丢本次max_tokens等kwargs；流事件接口不等于真正逐token生成。反思记录名execution只是生成文本，不能说执行代码或验证正确。

累计2154记录/592独立完整教程，2977下载SHA全过，余945=P2 513/P3 432。继续相关应用核心代码及配套资料，不扩大金融产品审计；全语料与图片未完成。

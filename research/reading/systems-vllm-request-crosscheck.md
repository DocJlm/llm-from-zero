# vLLM 请求体定点核查

2026-09-19，只阅读官方文档 Extra Parameters 与 Chat API 的 chat_template_kwargs 字段，不计作全文阅读。

来源：https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/#extra-parameters （页面标注2026-09-16更新）。官方明确区分 SDK extra_body 参数和原始 HTTP JSON：后者直接合并附加字段。Chat API 的 chat_template_kwargs 是请求字段。

对应 self-llm 固定提交 e0fe14a35123f5cab6d32cb9e716b571bf0994cf，models/minicpm5/01-MiniCPM5-1B-vLLM 部署调用.md 的 curl JSON 约149行多包了一层 extra_body；Python SDK例则可用 extra_body。当前文档支持纠正请求体结构，但尚未以原文vLLM0.23.0实际请求验证对未知字段的处理，不声称已复现“忽略”或错误码。

因此原文将非思考输出 think 直接归因于后训练习惯，证据不足；应先检查实际渲染前缀、模板参数与固定版本响应，再作模型行为解释。SGLang篇调用形式不同，不能把本错误扩展到它。

同批进一步全文发现 models/Qwen3.5/01-Qwen3.5-4B-vLLM 部署调用.md 第188行亦将extra_body写入curl JSON。默认启用thinking可能掩盖该错误。

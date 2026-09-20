# Hello-Agents FAQ 的 API 错误码与流式表述核查

核查日期：2026-09-19。教程固定提交 `b4aca1af44b7a492b4bfdec5aa100d556c65db54`，文件 `Extra-Chapter/Extra04-DatawhaleFAQ.md`。

1. 第 7 节 Q25 将 401 统一解释成余额不足。DeepSeek 官方 [Error Codes](https://api-docs.deepseek.com/quick_start/error_codes/) 的完整错误表已读：401 为认证失败，402 为余额不足。应先核提供商、状态码、错误体与密钥/端点配置，不能让新手遇到 401 就充值。其他提供商状态定义需分别查询，不能从这一家推广。
2. 同节 Q21 说 DeepSeek、Qwen 推理模型默认只提供流式 API。官方 [历史非流式推理示例](https://api-docs.deepseek.com/guides/thinking_mode_api_example_non_streaming/) 明确使用非流式调用；[首次 API 调用](https://api-docs.deepseek.com/) 也展示 thinking enabled 且 stream false。已读工具检索返回的这些代码段，未读取所有站点页面，未发送 API 请求。这足以否定该句对 DeepSeek 的笼统判断，但本次没有独立核 Qwen 各平台兼容性。
3. 官方当前 [Thinking Mode](https://api-docs.deepseek.com/guides/thinking_mode/) 检索返回的参数与多轮/工具部分说明：是否回传 reasoning_content 取决于工具参数与接口要求。因此不能沿用历史版本“不回传推理字段”的一刀切方式。本次仅定点读取相关部分，未阅读全文或运行示例，不计全文原文精读。

限制：网页为核查日可见版本，未获得固定网页提交。最初无尾斜杠错误码页面抓取超时，之后尾斜杠页面成功；这些网络读取不等于服务调用测试。搜索中出现的模型更新及接口参数不因此计作系统调查完成。

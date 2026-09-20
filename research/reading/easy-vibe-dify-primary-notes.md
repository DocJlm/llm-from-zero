# Dify 教程的定点一手资料核查

日期：2026-09-19。用于easy-vibe-root-71，不计作完整Dify产品研究。没有登录、发送消息、部署、使用API或真实密钥。以下范围均指工具返回且实际阅读的正文；截图和外链未读，界面隐藏字段不冒充已读。

- [Variable Aggregator](https://docs.dify.ai/en/cloud/use-dify/nodes/variable-aggregator)：正文101–132完整阅读，页标2026-06-06。明确互斥分支只有一个路径运行，不用于合并并行分支；同类型输出共享引用，多个Aggregation Group各自汇合。这与上游后半段将并行论文摘要全部交给Aggregator的设想冲突。两张图未看。
- [Parameter Extractor](https://docs.dify.ai/en/cloud/use-dify/nodes/parameter-extractor)：102–180正文完整阅读，页标2026-05-14。输入文字、模型、字段类型/必需项/描述、提示词、tool-call与prompt模式、memory，以及__is_success/__reason均已读。它是LLM抽取，不是上游所说的正则/JSON路径解析器。两张图未看。
- [Send Chat Message](https://docs.dify.ai/en/api-reference/chat-messages/send-chat-message)：71–327可见正文及340–397重复示例已读，页标2026-09-10；files和metadata的Show child attributes未展开，不称完整接口字段研究。Key留服务端；user决定同用户可见范围，空conversation_id开始新对话；blocking返回单JSON，streaming为SSE，Agent/Legacy Agent仅流式。文档示例价格/延迟是接口示例，不作为实测或当前报价使用。
- [Consume Streaming Responses](https://docs.dify.ai/en/api-reference/guides/streaming)：68–165全文含Python例与SSE帧已读，页标2026-09-01。data JSON、bare ping、不同app事件、答案累加与终止、HTTP200里的失败、task_id/workflow_run_id区别、重连及超时条件均已读。示例requests使用stream=True；未运行handle或网络。文档中的重连接口仅阅读链接与描述，接口页未读，也不据此给任意版本兼容保证。
- [Manage Apps](https://docs.dify.ai/en/cloud/use-dify/workspace/app-management)：73–239全文已读，页标2026-07-29。DSL为YAML，知识库连接不携带数据，工具Key通常不导出但Secret环境变量可选择包含；复制和删除影响已读。官方自身“imported files always compatible”过于绝对，与版本/插件条件需合并判断；本条不沿用为保证。全部界面图未看。
- [Iteration](https://docs.dify.ai/en/cloud/use-dify/nodes/iteration)：101–242正文含Python与Jinja两种数组转文本代码完整阅读，页标2026-05-14。支持顺序和并行，array输入与item/index，三种失败处理会改变数组对齐；并行上限10是该页所述条件，不推广至任何自托管版本。图像未看，未执行工作流。

本轮初始搜索返回的其他仓库、论文和第三方教程没有用于核实结论，不记录为全文已读。上游Dify自身授权、Coze私有部署、平台报价、推荐模型比较等仍未核；本书若采用会另查实际版本和原始条件。

`easy-vibe-dify-code-audit.py`实际运行6组离线检查：两种错误JSON模板输入、结构对象序列化往返、Log in图的限定静态解释、Love Loop中核对过的纯拼接函数、Flask代理AST检查。输出依赖版本与三份源文件SHA在同名JSON。没有执行代理服务；requests缓冲、缺CORS分支、公开debug等另按已读源码分析，不伪称浏览器部署复现。

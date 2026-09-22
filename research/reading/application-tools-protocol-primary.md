# 1504来源：客户端工具协议的有限采用

2026-09-22，root。固定快照为[OpenAI function calling指南](https://developers.openai.com/api/docs/guides/function-calling)和[Claude handle tool calls指南](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)。前者为75,013 B Markdown响应，后者13,434 B。身份与实际阅读范围分别存manifest/ledger；获取网页不等于全文通读。

OpenAI采用Responses的自定义function调用，选读开篇、Python往返、函数定义、调用处理、结果与配置小节；未通读2200余行全部语言/流式/自定义语法示例。Claude这份handle页的全部固定正文、示例、折叠区文字与结尾卡片均已读；链接出去的定义、strict、Tool Runner、服务器工具、浏览器和防注入页面不计已读。未安装/审核SDK源码，未发模型请求，未验证服务端兼容性。

## 1．OpenAI Responses形状

自定义function的描述对象使用平铺的type/name/description/parameters/strict。本页网页展示还包含其他API标签页；不能把Chat Completions的嵌套function或tool_calls结构混到本书的Responses示例。

返回output中type为function_call的条目包含id、call_id、name和JSON编码字符串arguments。条目id与用于对应工具结果的call_id不同。回传使用type为function_call_output的输入条目，将原call_id与实际output配对；本书采用JSON序列化后的字符串结果。指南也提到图片/文件数组，但相关API参考未在本轮全文阅读，不引入本章有限文本合同。

Python例子先将response.output保留进历史，再追加结果，继续请求。475–477行另要求推理模型返回的reasoning items随工具结果回传。不能把示意中的一个function条目当完整生产响应，从而丢弃其他必要项目。一个响应可能零、一或多次提议；本章内部模型一次一件受限工具，实际适配器仍须检查服务输出条数，不能只取第一项。

parallel_tool_calls=false的文档作用是限制每回合零或一次调用；它不检查当前用户是否有权访问某张卡。tool_choice/allowed_tools控制模型选择面，也不能代替执行器的独立允许集合和参数来源检查。文档“调用后执行”的流程描述不构成应用必须无条件执行的授权。

## 2．strict只约束其支持的结构

指南要求strict模式各object的additionalProperties=false、properties中字段全部required。兼容JSON Schema的部分特性，不能据此推定本书1503的完整2020-12合同都在服务端实现。省略strict的默认行为区分API，且本次页面写有Responses尝试规范化、不能兼容时fallback；本章直接写清显式配置，不依赖省略字段的推断。

示例把units类型写成string或null，enum却只包含两种字符串；按JSON Schema的合取语义，null仍不在enum内。页面示例还有//highlight行，不能原样当严格JSON解析。本书用原创的全必填小合同，不复制这些展示标记。公开指南也有动态更新，2026-09-22快照只约束本次讲解依据。

函数描述说明用途、输入和输出含义。已知的任务权限与版本应由应用持有，不要求模型自报授权。指南建议把永远连续的操作合并、减少初始工具数量，这属于设计建议；本章为了观察查卡与计算的证据关联分成两件工具，不虚构“两工具实测准确率更高”。

## 3．Claude Messages形状

客户端工具分支返回stop_reason=tool_use，assistant.content中含type=tool_use的块。块id标识该提议，name选择工具，input已经是对象；不要再把input默认当成arguments字符串解析。

执行观察装入role=user的content数组，块type=tool_result，tool_use_id对应原tool_use的id，content保存结果，出错可用is_error=true。结果消息紧接相应assistant工具消息，全部结果块应在可选普通文字之前。原assistant.content需要保留。服务器工具以及混用未完成服务器调用的额外限制虽在本页读到，但不纳入Lab86，不把“所有Claude工具均由本地代码执行”写成通则。

computer/browser工具集在本次页面有toolset_name及结果内容限制；它们不是本章两件自定义工具，不能无差别要求所有自定义工具也带该字段。只依靠tool_use/name解释所有工具分支同样会漏掉真实差异。

页面明确工具结果可含不可信外部内容，应保留为工具结果而非system指令。协议位置有助于维持来源边界，但不能保证模型永不受注入影响；应用还要在工具执行前独立检查允许动作。错误示例中的“会尝试2–3次”是描述，不是本书执行器已经实现的硬预算。

## 4．本书内部记录与厂商协议分开

内部记录拟包含run_id、call_id、tool、arguments、admission、execution、observation和最终回答状态，字段由Lab86自己定义。服务的原始消息须先保存，适配结果另存，保留服务响应身份和调用身份。拒绝执行也可产生错误观察，但不能伪装工具已经执行失败。

本章可以展示同一查卡调用在两种协议中的不同外壳。它们是原创、人工编写的消息示意，不是返回日志；没有真实模型选择工具的证据。完整联网重试、流式拼接、并行批次、SDK自动循环和持久恢复不由本轮有限阅读宣布完成。

# 1310客户端：先保留收到的东西，再判断是否完成

2026-09-21，root制作设计。上轮完成1309正文及网页验收并push 22728b1，是实际进展；本轮进入1310。服务端固定vLLM 0.29.0的启动、生成与协议分三组补读。本文记录客户端采用范围，未运行服务或模型。

## 教材路径

使用Python 3.12标准库的一个小客户端，直接发往`127.0.0.1:8000/v1/chat/completions`。先原始JSON非流式，再用相同消息与采样参数改为流式。每次命令只发一条请求，n=1，不自动重试，不重连，不并发。模型别名拟为`llm0-qwen3-06b`，原权重沿用1309固定Qwen3目录。

在新目录保存原始请求、响应头、收到的响应体、解析出的部分/最终文本及结果状态。目录已存在即停止，不覆盖旧请求记录。原始body指HTTP库去掉HTTP分块传输编码后的响应体字节，不声称是含TCP/HTTP framing的抓包。错误与主动停止也保存已收到部分，记录不能只留退出码0的请求。

客户端承担的完整范围是文本、n=1、非thinking、无工具调用。它不是完整OpenAI SDK或浏览器EventSource实现：不实现重连、Last-Event-ID回放、工具/多模态/多候选合并。`extra_body`是SDK调用层参数，本客户端的采样扩展直接在JSON顶层。

## 标准与源码实际阅读

- WHATWG SSE正文缓存`sse-spec.html`的331–538行，即9.2.5与9.2.6全文，另539–563行9.2.7开头。已实际读语法、解码、行处理、data/空行/注释、EOF未完成事件及该节例子；未称整个HTML规范全文。网页首个工具结果与其他结果合并时被截断，因此以缓存文本补读，最后一例单独读完。
- CPython采用v3.12.10 tag原始文件，另保存逐文件SHA；网页3.12文档现显示3.12.14，采用源码身份不会由浮动网页改成3.12.14。`Lib/http/client.py`实际读416–443、655–720、867–904、1000–1028、1335–1452；包括完整read1、_read1_chunked、连接/关闭和request/getresponse关键方法。相邻peek、tunnel片段不称完整研究。
- `Doc/library/http.client.rst`实际读1–69、469–580；`Lib/socket.py`694–732、823–875；`Doc/library/socket.rst`1612–1641、1948–1959、2038–2075。只读必要超时、socket文件缓冲和连接方法，不展开网络协议栈。
- 五份原件只作参考缓存，尚未执行任何socket、CLI请求、模型加载或安装。获取记录为当时acquired状态，后续manifest/ledger单列真实已读范围。

## 解析与状态合同

网络返回的一块bytes可以切在UTF-8字符、SSE行或JSON任意位置。先增量解码，再识别CRLF/CR/LF行；去掉流开头一个BOM，注释不产出内容。data行之间加入换行，空行才分派事件；EOF留下半个事件不能补一个虚构空行。只剥掉冒号后的一个ASCII空格，不把内容随意strip。本服务的JSON客户端特意采用严格UTF-8解码，非法字节成为协议错误并保留原体；不能称其完全实现浏览器EventSource的错误替换、重连及事件处理。

保留event字段以辨别默认message与其他事件类型；本客户端不订阅其他命名事件。不使用id/retry进行自动重发，避免把新的生成请求当成原请求恢复。有限文本客户端设1MiB响应体上限，超过即作为客户端停止/错误保存；不是服务端输出token上限。

vLLM普通流的首块可只有role与空content，终止块仍可能有最后一段content；先收delta，再记finish_reason。请求include_usage=true时，最终usage块可能choices为空。服务端已读实现也可能error之后发[DONE]，因此仅有HTTP200或[DONE]均不足以完成。本书的协议完成条件是已收到index0的stop/length终止原因、最终结束标记、没有服务端/解析错误；usage另外保存，缺少时标missing_usage，不填假计数。stop与length分开，length只说明生成到预算，不能当题目回答完整。

非流式同样核HTTP状态、error、choices[0]、finish_reason与usage。JSON中的计数来自服务端；不从content片段数推算token数。没有计数时保留未知，不用字符数填usage。

## 超时、关闭与观测

`HTTPConnection(timeout=...)`限制阻塞socket操作，不是从发请求起算的完整回答总时限。HTTPResponse.read1避免为了凑满大缓冲才交给解析器；chunked辅助步骤仍可包含额外底层读取，不能宣称每次read1必然只有一个syscall或整段只等一次timeout。

每次只建一个连接。超时、Ctrl+C或`--stop-after-content-events`主动停止后，同时关闭response和connection，不继续读已经超时的socket文件对象。客户端关闭是客户端事实；服务端是否已经完成abort和KV回收需另有证据，不能由本地finally直接推出。

记录HTTP响应头到达、首个非空content被本客户端解析、结束/停止的相对时间。命名应为client_headers_seconds、client_first_content_seconds、client_elapsed_seconds，不能称引擎TTFT、逐tokenITL或性能基准。解析、网络、本地写盘和显示均可能影响此观测；1311另讲测量条件。

## 拟新增Lab80的有限检查

只执行一轮标准库单元测试，使用显式标注为人工构造的短协议fixture，无网络、socket、服务器、sleep、模型或训练。覆盖UTF-8分片、CRLF/CR/LF与多data行、role空块、终止块含文本、usage空choices、服务错误后DONE、缺少完整结束、非流式length、主动取消与响应体上限。完整实现后先写具体测试清单与调用数，再执行；失败只做对应修正和必要重跑，不把同一成功测试反复当进展。

这些fixture用于协议解析正确性，不能放进教程冒充模型的回答或性能。依赖安装、服务启动、真实HTTP往返、超时/断连到服务器资源清理均为读者实验设计，维护记录如实保留未执行范围。

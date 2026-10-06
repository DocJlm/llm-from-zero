# Lab96有限网络与子进程合同

2026-10-06，输入合同；尚无执行结果。适配器只访问可信profile中的127.0.0.1端口及两个固定路径/tokenize、/v1/chat/completions。两次请求各用新连接，无代理、重定向、自动重试或复用连接后的补发。发送规范JSON的UTF-8 bytes，不能把中文str交给http.client的ISO-8859-1路径。

## 父进程和网络子进程

父进程持业务writer锁，负责全部SQLite写入和期限。网络子进程只负责一次HTTP往返，不接收数据库路径、前台令牌或任意文件名。Windows复用已核的直接解释器启动方式：venv中以sys._base_executable创建Popen，仅对子进程环境设__PYVENV_LAUNCHER__=当前sys.executable；CREATE_NO_WINDOW。不扫描/终止其他Python进程，不依赖猜测的历史PID。

协议为UTF-8 NDJSON，所有frame含version=1、nonce、从1递增的seq和type。stdout只放协议，stderr为有限诊断。父进程先发start，含随机nonce、请求role、路径、profile端口、body_base64、剩余时限和字节上限；role只允许tokenize或generate。不得把stderr文字、服务正文或模型字符串解释为frame。

1. 子进程ready给实际PID、解释器和prefix；父核它与亲自拥有的Popen及预期环境一致。
2. 子进程只建立TCP连接，成功后发connected，不发送HTTP请求。
3. 父已持久保存请求原件及发送意图后，才回grant_send（相同nonce）。generate此时记submission_possible；tokenize不改变“生成尚未提交”的状态。父在grant前退出时，子进程遇stdin关闭即结束。
4. 子进程收到唯一grant后发送一次POST，返回headers、body片段和最终end/error。body用base64，decoded每片至多4096 B。header列表保留重复项，不能先转字典覆盖。
5. 父持续保存自己实际收到的原体前缀和事件。完整原体只在framing检查、终结frame和子进程正常退出均通过后标complete。最后frame本身不是远端语义完成证明。

每frame<=16384 B、stdout合计<=3145728 B、frames<=4096、stderr<=65536 B；读取线程给父进程有界队列，不能无限readline或不排空PIPE而只wait。多余frame、错nonce/seq/PID、终结后再发body、缺end或非零退出都保留原件并拒收成功。管道满时可能形成背压，这不是模型吞吐测量。

父至多每50ms查期限/取消/子进程状态。取消或180000ms应用期限后不再接受成功，先terminate自己的Popen，最多2秒仍未退出再kill，最多5秒确认并收集剩余有限输出；不能把TimeoutExpired本身当已杀进程。若仍未确认退出，不调度下一网络子进程，状态为worker_cleanup_unknown。Windows kill/terminate语义不写成POSIX信号。父死亡后孤儿网络子进程也不得写业务库；恢复保留旧生成submitted_unknown，不自动重发。

子进程只从一次start/grant协议取输入，不启动孙进程。同版本受控代码自身遵守剩余时限；这不是任意恶意代码的沙箱保证。HTTP响应头持续慢速到达等情况仍由父总期限监督，不能只依赖socket单次超时。

## 响应边界

收头后用getheaders列表核重复Content-Length、重复Transfer-Encoding、CL与TE并存等歧义并拒绝。解析后的头最多32项、总名称/值UTF-8至多4096 B，名称至多128、单值至多2048码点；拒名称非HTTP token字符、值中的CR/LF/NUL等控制字符（HTAB除外）。这个小上限是本适配器约束，不称HTTP普遍标准；Python解析头时的内部缓冲也不计作已接受原件。超限记backend_headers，不把截断列表标完整。

可接受的原头按列表随RawArtifact保存并标headers_complete，重复项仍保留，不能先折叠。头未取得或拒收时headers=null/headers_complete=false。接受单一非负十进制CL、单一chunked，或两者都没有的连接关闭定界；不解压Content-Encoding，仅接受缺失或identity。JSON类型允许application/json及UTF-8 charset；其他类型拒绝，但有限原件仍留存。

read1每次最多4096 B。CL必须与实际decoded实体字节数相等；提前EOF为backend_incomplete，即使现有字节已经恰好构成合法JSON。chunked由固定Python reader去包装，缺正常终结/IncompleteRead同样失败。关闭定界只有正常EOF才接受；异常、父取消或超时不能充当EOF。保存的body是HTTP库去传输包装后的实体字节，不是网络抓包。

预先看到CL超1MiB就停止接收正文；未知长度达到上限后仍有数据则停止并保留最多1MiB前缀。实际网络/stdio缓冲可能多收到数据，但不得将其算已接受原体。HTTP非200为backend_http_error，3xx也不跟随；错误体和头尽可能保留，在子进程限制内处理。HTTP200含error对象仍为backend_error。

完整wire原体随后严格UTF-8/JSON/深度检查、wire Schema、输入IDs相等及usage算术。缺usage/token IDs、多个choice、错model、预检count与数组长度不等、不支持的reasoning/refusal/tool/终态分别拒绝；stop仅允许继续候选Schema和引文检查。真实vLLM wire扩展不冒充通用厂商接口。

## 状态分类

Attempt.transport_state专指生成，不把tokenize往返当模型已生成。extract/replay为not_requested；generate预检阶段仍not_sent。连接失败在grant前为not_sent；grant后失联/超时/中断为submitted_unknown；完整非200为http_error；完整200原件为complete_response，即使随后wire/候选检查失败。

主要stop_reason：backend_not_sent、tokenize_not_sent、tokenize_http_error、tokenize_contract、input_budget、backend_http_error、backend_error、backend_incomplete、backend_body_limit、backend_headers、backend_content_type、backend_encoding、backend_utf8、backend_json、backend_duplicate_key、backend_nonfinite、backend_json_depth、backend_schema、backend_contract、backend_length、backend_refusal、backend_reasoning、backend_finish_reason、backend_outcome_unknown、deadline、cancelled、worker_protocol、worker_cleanup_unknown。全部由真实路径决定，不能从一个泛化异常臆测“肯定没执行”。

## 作者网络输入的意义

fixtures/network记录完整HTTP头、实体原件、实际发送片段、关闭/延迟策略与预期，不运行模型。其中的token IDs、usage和文本均是协议替身的作者值，不能进入模型性能/质量表。协议替身绑定loopback临时端口，脚本必须保存实际请求次数和原体接收范围；仅启动替身不算已运行这些案例。

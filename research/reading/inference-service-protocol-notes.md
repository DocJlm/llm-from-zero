# 1310：固定 vLLM 请求协议与少量服务指标

状态：本次有限源码阅读完成，没有安装、导入或运行 vLLM，没有发出模型请求，也没有生成服务日志或指标样本。资料固定为 **v0.29.0 / `98dff2a81d747d1dba01a47f939f48c3526d4206`**，核查日期 2026-09-21（Asia/Shanghai）。本记录继承 `inference-service-vllm-intake.md` 的版本身份与教材范围，仅补请求拒绝、错误封装、请求 ID、SSE 保活和指定指标。

缓存位于 `.references/inference-service/protocol/`；逐文件 SHA、实际阅读行段与未读范围见 `inference-service-protocol-reading.jsonl` 和 `research/manifests/inference-service-protocol.json`。大文件仅选读，目录页只用来找文件，不算正文通读。没有审计所有模型、采样器、消息类型、指标 exporter、SDK 或底层调度器。

## 1. 请求体：额外字段被接受，不代表写对了位置

`OpenAIBaseModel` 的真实定义在 `vllm/entrypoints/serve/engine/protocol.py:22–51`。它使用 `ConfigDict(extra="allow")`；wrap validator 先调用 Pydantic handler，然后比较输入键与声明字段/别名。发现未知键时记录 debug 日志，描述这些键被忽略，最后返回解析结果。

这里应区分两件事：未知字段在模型的额外字段策略中被允许；它没有因此获得任何业务含义。“允许”不是“服务端把任何字典都自动展开成参数”。不要把 `extra="allow"` 改写成严格拒绝未知键，也不要把日志中的 ignored 改写成解析器一定物理删除了该键。

原始 HTTP 请求应把 `top_k` 和 `chat_template_kwargs` 放在 JSON 顶层。`ChatCompletionRequest` 在 266、357–363 行分别声明这两个字段；`to_sampling_params:661–750` 读取 `self.top_k`，为空时取服务默认采样参数，随后显式传给 `SamplingParams.from_optional`。`build_chat_params:570–605` 显式使用 `self.chat_template_kwargs`。这两条路径没有读取未知顶层 `extra_body` 并把里面的键提升出来。

因此，其他字段合法时，误写 `{"extra_body":{"top_k":20}}` **不能作为一个必定返回 400 的故障样例**。这个未知键本身允许出现，但其中的值没有成为本例使用的顶层 `top_k`。若省略正确的顶层字段，就会沿服务默认值处理；实际输出还取决于模型默认采样配置等条件，本次没有执行去猜输出。

SDK 的 `extra_body` 属于客户端调用接口，intake 已核官方服务文档的说明；本次没有读取或固定 SDK 序列化实现。教材 raw curl 路径与 SDK 参数字典必须分开呈现。

出处：[OpenAIBaseModel](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/engine/protocol.py#L22)、[请求字段与采样转换](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/openai/chat_completion/protocol.py#L661)。

## 2. 哪些错误会被拒绝，返回结构是什么

`ErrorInfo` 与 `ErrorResponse` 在 engine/protocol.py:54–62 定义统一外壳：顶层 `error` 对象含 `message` 字符串、`type` 字符串、`param` 字符串或 null，以及整数 `code`。不同处理路径的 `type` 不完全相同，不能要求所有 400 都只有一个固定拼写。

实际注册链是 `launchers/app.py:53–54` 调用 `init_exception_handler`；`serve/exception_handling/register.py:27–43` 分别注册 HTTPException、RequestValidationError、VLLMError 及遗留异常兜底。Chat router:64–67 对直接返回的 ErrorResponse 用其 `error.code` 作为 HTTP 状态。

| 条件与范围 | 固定源码支持的响应行为 | 需要保留的边界 |
|---|---|---|
| 未知、非空模型名；正常启用模型名校验，且不是已载入 LoRA | 404，`type="NotFoundError"`，`param="model"`，信息说明该模型不存在 | 服务别名才是此处比对的名字；不是去 Hub 自动下载这个名字 |
| `model` 省略、为 null 或空字符串 | `_is_model_supported` 对 falsy 值返回真 | 本版本不能用“没写 model 必报 400”解释协议；教材仍显式写别名，便于复核 |
| 已知字段缺失或类型/约束导致 FastAPI RequestValidationError | 自定义 handler 返回 400，`type="Bad Request"` | 没有运行 Pydantic；不固定不同依赖版本下完整错误长文本、错误数量或联合类型分支顺序 |
| 直接抛 VLLMValidationError，例如已解析的 `temperature=-1` | create_error_response 映射 400，`type="BadRequestError"`，采用异常中的 parameter | 和上一行同为 400，但 type 拼写不同 |
| 非空 `stream_options` 同时没有真值 `stream` | 请求 before validator 抛 VLLMValidationError，parameter 是 `stream_options` | 代码判断的是原始数据的 truthiness；不要把空字典也说成必定触发同一判断 |
| 原始 Content-Type 的主媒体类型不是 `application/json` | validate_json_request 抛 RequestValidationError，经注册链返回 400 | 不是通常凭经验猜的 415；代码会 lower 并在首个分号处切开，可接受正常 charset 后缀 |
| 不支持 Chat Completions 的 handler | router 抛 NotImplementedError；当前兜底映射 501/NotImplementedError | 不是模型名不存在的 404，也不等于健康端点一定异常 |

模型校验来自 `serve/engine/serving.py:40–75`。它还允许已载入 LoRA；若开启运行时 LoRA 更新，会走另一个解析路径。本章普通固定基模不启用该路径。`envs.py:1178–1182,2085–2091` 确认 `VLLM_ALLOW_RUNTIME_LORA_UPDATING` 与 `VLLM_SKIP_MODEL_NAME_VALIDATION` 默认读取 `"0"`；跳过模型名校验的开关能改变前述 404 条件。本次没有操作这些环境变量。

RequestValidationError handler:95–138 先从错误上下文查找 VLLMValidationError 的 parameter；没有则取首个错误的 loc，以 `clean_loc_for_param:73–92` 去掉内部 wrapper/union 标记后用点连接。message 由错误列表组装并经过 sanitize，不是直接 `str(exc)`，也不是未经处理的服务器堆栈。`sanitize_message` 尝试去除地址、特定路径和 traceback 片段；本次没有把这几条正则当作通用信息泄漏审计通过证明。

`SamplingParams.from_optional:382–481`、`__post_init__:483–543`、`_verify_args:545–656` 的完整函数已读。与本章有关的限制是 temperature 必须有限且在 [0,2]，top_p 在 (0,1]，top_k 为整数、0 禁用、正整数启用，并兼容 -1 禁用；不能只摘报错文案就说 -1 非法。有限参数成功通过 schema 也不等于已经完成采样器或模型能力验证。

这不是一份“所有不合字段都必定 400”的承诺。未知字段、已知字段的类型校验、参数间关系、模型校验、模板失败和服务异常分别在不同位置处理。未采用的工具、音频、结构化输出组合没有做穷举测试。

出处：[错误映射](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/exception_handling/error_response.py#L14)、[请求校验错误](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/exception_handling/handlers/validation.py#L95)、[模型校验](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/engine/serving.py#L40)、[采样范围](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/sampling_params.py#L545)。

## 3. 上下文长度不是只数用户这一句话

ChatCompletionRequest.build_tok_params:607–625 优先采用 max_completion_tokens，否则采用 max_tokens；把模型 max_model_len 作为 max_total_tokens，所需输出预算作为 max_output_tokens。TokenizeParams.max_input_tokens:204–210 计算剩余输入空间。输入在聊天模板渲染后再分词，因此系统消息、历史对话与模板标记也占这份预算。

沿 `BaseRenderer.render_chat_async:1065–1103 → tokenize_prompts_async:640–647 → tokenize_prompt_async:630–638 → _tokenize_singleton_prompt_async:551–571`，实际调用分词前、分词后验证。默认没有主动截断时：

- 输出预算本身大于上下文上限，TokenizeParams.__post_init__:225–237 抛出带输出字段名的 VLLMValidationError；本例 parameter 对应 max_completion_tokens。
- 分词前的文本已超过 `max_input_tokens × tokenizer.max_chars_per_token` 的上界，`_text_len_check:342–370` 可以先拒绝，parameter 是 input_text。该上界只是提前排除明显过长输入，不是中文字符与 token 的固定换算。
- 分词后 `len(tokens) > max_input_tokens`，`_token_len_check:451–476` 拒绝，parameter 是 input_tokens。报错中的计数可能带“至少”：get_encode_kwargs:315–340 在默认不截断模式下允许分词器先处理到上限加 1，以节省超长输入工作；不能把该错误数当作完整原文的精确 token 总数。
- 主动设置 truncate_prompt_tokens 会进入先截断、再 padding、再长度检查的另一条路径。教材主例不靠悄悄截断来让过长会话通过。

这是固定源码的条件说明，没有实际构造超长请求。没有把任意异常的 parameter 都写死成 messages，也没有读取所有 tokenizer/多模态编码后端。

出处：[长度约束](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/renderers/params.py#L204)、[分词后拒绝](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/renderers/params.py#L451)。

## 4. 请求 ID：三个地方相似，不能默认相等

`--enable-request-id-headers` 默认 false（cli_args.py:322–323）；开启后 middleware/register.py:38–41 添加 XRequestIdMiddleware。其完整实现 x_request_id.py:10–38 只在 `http.response.start` 时给响应头追加 X-Request-Id：有传入 header 就原样采用，否则生成 `uuid.uuid4().hex`。它没有把这个新值写回请求体或请求头。

模型生成的正文 ID 来自另一条路径。请求字段 request_id 默认 random_uuid（chat protocol:389–396）；BaseServing._base_request_id:116–126 优先采用传入 X-Request-Id，否则采用传进来的 default；Chat serving:281–283 再在前面加 `chatcmpl-`。

所以，最容易核对的记录方式是客户端给每次尝试一个明确、非空、唯一的 X-Request-Id，并同时保存请求头、响应头和 JSON 的 id。正文 id 通常会带 chatcmpl- 前缀，不能要求它逐字等于原 header。没有传 header 时，响应 middleware 和请求对象会各自生成值，不能假定两者一致。即使关闭响应头 middleware，已传入 header 仍可被 BaseServing 用来确定正文 ID。

这里的 ID 用于关联，不是幂等性保证，也不是历史会话状态。错误若发生在生成 metadata 建立之前，日志中的 request_metadata 可以还不存在；不能只靠正文 id 追踪所有失败。本次未发请求检验任意反向代理或重复 header 行为。

出处：[响应头 middleware](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/middleware/x_request_id.py#L20)、[生成 ID 取值](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/engine/serving.py#L116)。

## 5. SSE 保活：有字节不等于有答案

`openai/sse_keep_alive.py` 共 65 行，本次全文阅读。Chat router:75–80 在已得到流生成器后，将它传给 with_sse_keep_alive，响应 media_type 是 text/event-stream。CLI 的间隔是整数、默认 0；cli_args:436–441 拒绝负数。底层包装函数还单独检查 `0 < interval < inf`，非正数与非有限值直接返回原生成器，不包装。

启用后，如果等待下一个 chunk 达到该间隔，会发送 `: keep-alive\n\n`。冒号开头的这是 SSE 注释，不是 data JSON，不是模型 token，不是成功终止，也不能拿它计入客户端首段有效答案时间。其作用是让连接在排队、prefill 或输出间隔中仍有字节流动，不能据此承诺所有代理永远不会断开。

实现保留一个 anext(generator) task，用 asyncio.wait 观察等待；间隔到期只发注释，没有取消这次待取数据。正常收到 chunk 后再创建下一次读取。finally 取消待完成的 next_task，并等待它、调用上游 generator.aclose；清理中的异常受 suppress 保护。这说明该包装器提供确定性的上游关闭机会，**不单独证明引擎取消已完成或 KV 已经回收**；引擎 abort 与后端终态归生成链记录。

流在响应头发出后发生错误，不能再从已经发送的 HTTP 200 反推出全程成功。错误 handler 的文档与 GenerateBaseServing.create_streaming_error_response:187–202 区分 JSON 错误内容和外层 HTTP 状态；本次没有替代生成代理对 data/[DONE]/usage 的完整核查。

出处：[保活完整实现](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/openai/sse_keep_alive.py)、[Chat 流响应入口](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/openai/chat_completion/api_router.py#L54)。

## 6. 本章只采用的七项观测

`docs/usage/metrics.md` 中的一般指标表确实来自 `gen:metrics-general`。`mkdocs.yaml:50–63` 定位到 docs/mkdocs/gen_files/generate_metrics.py。该生成脚本全文 137 行已读：它用 AST 找 _gauge_cls/_counter_cls/_histogram_cls 的 name/documentation 常量，填入文档标记；**它不会替我们核查 record 的实际增量语义**。没有执行该脚本或展开它列出的其他 exporter。

本次因此继续读 PrometheusStatLogger 的相关构造段和完整 record 函数（1100–1259），再读它使用的统计结构与必要调用点。共同 label 是 `model_name`、`engine`；engine 值是对应引擎编号字符串。以下名字采用 Prometheus 文本导出的 Counter `_total` 后缀；构造器里 Counter 名字不带该后缀，固定设计文档 617–622 行说明这一转换。

| 指标 | 类型与精确定义 | 不能直接代表什么 |
|---|---|---|
| vllm:num_requests_running | Gauge；make_stats 取 len(self.running)，record 对该 engine set | 不是 HTTP socket 数、GPU 利用率或每秒完成量 |
| vllm:num_requests_waiting | Gauge；len(waiting) + len(skipped_waiting)，后者也纳入等待总量 | 不能只数普通 waiting 队列；也不是已拒绝的 HTTP 请求数 |
| vllm:kv_cache_usage_perc | Gauge，1 表示 100%；取 block pool 使用比例 | 不是整卡显存占用比例，也不包含权重/工作区的同一分母 |
| vllm:prompt_tokens_total | Counter；每次增加 IterationStats.num_prompt_tokens，即 PromptTokenStats.total | 包含缓存命中/外部 KV 贡献，不能当纯本地 prefill 计算量 |
| vllm:generation_tokens_total | Counter；增加本轮各 EngineCoreOutput.new_token_ids 的长度 | 不是文本字符数、SSE 行数、网络 chunk 数，也不等于有效答案数 |
| vllm:request_success_total | Counter；对 finished_requests 按 `finished_reason` 标签计增 | 名字含 success，不代表答案正确或 HTTP 200，也不保证每个客户端取消都有这条终态记录 |
| vllm:time_to_first_token_seconds | Histogram；记录固定服务器路径的首次输出延迟，单位秒 | 不是客户端首字节、首个 SSE 注释、首个角色空块或首段可见文字 |

running/waiting 来自 scheduler.make_stats:2676–2712。KVCacheManager.usage:192–199 转到 BlockPool.get_usage:812–823：可用总块数为 `num_gpu_blocks - 1`，减 1 排除 null block；分母为 0 返回 0，否则是 `1 - free_blocks / 可用总块数`。只读了这个状态函数与必要构造/转交点，没有展开所有块分配、混合架构或 cache 回收策略。

prompt 统计的 total 是本地计算、local cache hit 与 external KV transfer 三者之和（stats.py:376–422）；PrefillStats.set:278–291 建立计算量与缓存量的关系。这个 Counter 与控制台 LoggingStatLogger 的 prompt throughput 还不相同：loggers.py:144–157 只把 computed tokens 累加到日志窗口，再除以该窗口的时间差。因此两个地方都写“prompt”时，也要先看分子定义。

finished_reason 的当前枚举在 v1/engine/__init__.py:33–69，含 stop、length、abort、error、repetition。loggers.py:713–725 为各枚举建 label；1221–1224 对收到的 finished_requests 每项计增。本章不应只摘旧文档的 stop/length/abort 三类，也不能把全部 label 求和叫作“完成正确答案的次数”。请求在进入引擎统计前就被 HTTP/schema 拒绝，不应凭 Counter 名字假设已计入。客户端断开后是否产生对应 finished record，仍需生成链或实际记录支持。

出处：[指定指标构造与 record](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/metrics/loggers.py#L1100)、[token 增量](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/metrics/stats.py#L453)、[KV 分母](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/core/block_pool.py#L812)、[完成原因枚举](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/engine/__init__.py#L33)。

## 7. TTFT 的起止点已经追到哪里

针对本章普通、非 beam、非输入流式 Chat 路径，已核到以下必要赋值与调用点：

1. BaseRenderer.render_chat_async:1074 先取 time.time，随后聊天模板渲染、分词；process_for_engine_async:974 把 arrival_time 写入 EngineInput。
2. Chat serving:368 起把 EngineInput 交给 engine_client.generate，未传另一个 arrival_time。AsyncLLM.add_request:423–438 的已渲染输入分支送入 InputProcessor.process_inputs。
3. InputProcessor.process_inputs:309–311 在没有显式 arrival_time 时取 EngineInput 值，418–434 构造 EngineCoreRequest 时保留它。RequestState.from_new_request:276 将值传入构造，183 建立 RequestStateStats。
4. AsyncLLM 输出循环:764–782 取得一批引擎输出后建立 IterationStats；其构造 stats.py:428–438 保存 time.time 作为 iteration_timestamp。
5. OutputProcessor.process_outputs:658–682 先更新统计，再处理 token/反分词，并在首次处理后将 is_prefilling 置 false。_update_stats_from_output:831–850 将该标志传给 IterationStats.update_from_output。
6. stats.py:465–471 在 is_prefilling 分支把 `iteration_timestamp - req_stats.arrival_time` 加入 TTFT 列表；loggers.py:1216–1217 才将这些样本 observe 到 Histogram。

这里的精确触发条件是“处理输出时 req_state.is_prefilling 为真”，该小函数没有额外依据 SSE 字节或可见文字判断。计时结束也不是客户端屏幕更新时刻。当前路径把模板渲染/分词等工作放在起点之后；不应把 HTTP 连接建立、前置 schema 校验都声称纳入此值。没有展开所有替代输入路径、分布式时钟、重配置和重复输入流段，也没有把 wall-clock 差描述成自定义 monotonic 客户端时钟。

Histogram 的 bucket/count/sum 与 Counter/Gauge 是不同数据类型。正文可教保存同一服务生命周期、同一组 label 的快照和采集时刻，再说明窗口差分；本次不设计并发压测、不计算 QPS、不拿累计 token 总量除以单条请求耗时，也不从某个 bucket 造出“实测 P99”。

出处：[服务器 TTFT 样本计算](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/metrics/stats.py#L428)、[处理输出前更新统计](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/engine/output_processor.py#L658)、[Chat 渲染起点](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/renderers/base.py#L1065)。

## 8. 交接与未执行项

主任务已先收到上述可用事实，尤其是额外字段不自动提升、两种 400 type、请求头与正文 ID 的区别、finished_reason 的准确拼写与五类枚举、包含 skipped_waiting 的队列长度和包含缓存的 prompt Counter。后续正文、客户端和实验由主任务整合。

本次网络仅固定源码小文本与 GitHub 目录元数据。先前猜测根目录 `mkdocs.yml` 的一次 raw 请求得到 404；随后实际读取固定目录页定位为 `mkdocs.yaml`，失败获取记录保留。web 工具的一次目录打开失败，另一次 urllib 目录读取成功；没有借此宣称浏览工具访问成功。继承已缓存的固定源码时逐文件比对原获取记录 SHA 后复制到本次缓存，没有修改他人快照。

没有运行源码、解析请求实例、导入包、启动服务、访问模型文件、下载权重/GGUF、执行旧 Lab、验证机制、安装依赖、调用 CLI help 或生成 benchmark。没有修改 intake、docs、labs、Git 或公共部署。以上返回行为为固定源码支持的说明，并非一次真实 HTTP 交互记录；未锁定的 Pydantic/Starlette/Prometheus-client 运行组合、平台差异和外部代理行为不伪装成已验证。

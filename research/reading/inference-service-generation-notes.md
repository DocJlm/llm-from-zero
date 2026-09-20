# 1310：一条 Chat 请求从模板到终态

状态：固定源码的有限调用链阅读完成；没有安装、导入或执行 vLLM，没有服务、模型、采样、网络推理或旧 Lab 运行。日期：2026-09-21（Asia/Shanghai）。采用 vLLM **v0.29.0 / `98dff2a81d747d1dba01a47f939f48c3526d4206`**，继承上一批 intake 的真实版本依据，不回改旧包。

本文只处理：原 `Qwen/Qwen3-0.6B@c1899de289a04d12100db370d81485cdf75e47ca` 的文本聊天、`n=1`、普通 sampling、非 thinking 模板、无 tools/LoRA、无远程 KV connector、单引擎 API 服务。涉及其它分支时，只为看清同一函数的边界，不扩展为各 parser、各 tokenizer 或整个 scheduler 的审计。标准库 raw HTTP 客户端由 root 设计；本轮没有增加 SDK 路径。

所有代码路径在下文均相对上述固定 vLLM commit；逐文件字节、SHA、实际行段和未读部分见对应 reading.jsonl 与 manifest。新缓存 `.references/inference-service/generation/` 中的大文件，只按记录范围阅读；下载整文件不等于通读。

## 1. 先把数据流说清楚

本章主线可以按下面顺序讲：

```text
HTTP messages 与显式请求参数
  → ChatCompletionRequest
  → 模板默认值/请求值合并，渲染成提示并分词
  → 一个 EngineInput + SamplingParams
  → AsyncLLM 的请求登记与输出队列
  → 引擎输出 RequestOutput
  → 非流式 JSON，或一系列 SSE data 事件
  → 客户端保存文本、finish_reason、usage、错误和传输终态
```

这里的“流式”指输出逐步返回，不表示请求输入也必须一边到达一边生成。`AsyncLLM.add_request` 中另有 streaming-input 分支，本章普通 messages 不走它。

已读的关键入口：

| 层次 | 固定源码位置 | 本轮核定的职责 |
|---|---|---|
| Chat 外层 | `openai/chat_completion/serving.py:242–415` | render、建立 ID、采样参数、一次 engine.generate、选择 full/stream |
| 模板入口 | `renderers/online_renderer.py:117–218,379–477` | 模板信任检查、请求参数/默认参数、调用具体 renderer |
| 模板合并 | `renderers/params.py:28–40,99–137` | 默认值与覆盖值的准确规则 |
| HF 模板 | `renderers/hf.py:640–801,1056–1174` | 只传允许的变量、应用模板，再形成 prompt |
| 引擎生成 | `v1/engine/async_llm.py:348–515,625–738,824–836` | 登记、取输出、取消与 abort |
| 全量响应 | `openai/chat_completion/serving.py:912–1212` | 最终 message、finish reason、token 用量与响应 |
| 流式响应 | 同文件 `450–910` | 角色空块、delta、终止 choice、可选 usage、错误及 DONE |
| 取消清理 | `output_processor.py:494–555`；`core_client.py:1108–1156`；`core.py:498–504,1540–1573`；scheduler 指定清理行段 | 前端登记、消息发送、core分派、条件归还缓存块；不代表硬件同步释放 |

表中是为了教学组织的链路入口，不是“每个下游 helper 都已通读”的声明。完整的长 full/stream generator 都实际逐段读过；其中工具、reasoning、spec-decode、multimodal 分支没有沿其下游再追。

## 2. 默认参数、请求参数、模板变量：三层不要混

`OpenAIServingChat._effective_chat_template_kwargs` 先让 request 构造 `ChatParams`，再 `.with_defaults(server_defaults)`。`OnlineRenderer.preprocess_chat` 也调用同一组 request/ChatParams 合并接口，而不是另写一套互不相关的模板规则。

`merge_kwargs(defaults, overrides)` 的准确规则是：先取 defaults，再覆盖 overrides 中值不属于 `None`、`"auto"` 的键。它没有把 false 当缺省值。因此对于本章的变量：

| 服务默认 enable_thinking | 请求 enable_thinking | 合并含义（纸面按代码分支，不是执行结果） |
|---|---|---|
| true | false | false，显式请求可以覆盖 |
| false | 未给 | 保留 false |
| false | null 或字符串 auto | 该覆盖值被视为未设置，保留 false |

这不是所有参数无条件“请求永远优先”的口号：`request.build_chat_params` 还会把正式请求字段放进 `extra_kwargs`，有些同名模板控制键会受这些正式字段影响。正文主例只显式设置需要的 `enable_thinking:false`，不同时塞相互竞争的 generation/continuation/reasoning 开关。

`validate_chat_template`（online_renderer 310–329）会在默认不信任请求模板时，拒绝 request.chat_template 非 None，或 kwargs 内另带 `chat_template` 非 None。它并不拒绝普通 `enable_thinking` 变量。不要为了传 false 而开启 `--trust-request-chat-template`。

HF 路径还做一次变量筛选：`resolve_chat_template_kwargs` 只保留 tokenizer 明确接受的参数、HF 基类参数和模板实际引用的变量；`chat_template`、`tokenize` 在这一层属于已单独处理的保留参数。`enable_thinking` 能进入固定 Qwen 模板，是因为模板确实引用它，不是服务见到任意键就能获得新能力。

`safe_apply_chat_template` 调 tokenizer 的 `apply_chat_template`。没有另行运行 Jinja、Tokenizer 或 AST 模板求值，也未审计整个 Transformers。

### 原 Qwen 的 false 到底做了什么

本轮只定点回读已有 `tokenizer_config.json` 的 `/chat_template` 逻辑行 81–89；原文件 SHA 为 `d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101`，未重新下载。其末尾在 `add_generation_prompt` 为真时加 assistant 起始；显式 `enable_thinking is false` 时，又把下面这段加入**输入前缀**：

```text
<think>

</think>

```

这是告诉模型从已经结束的 thinking 区域之后接着写，不能把这几个字符当“模型已经生成了一段思考”。它也不是删除任意未来思考文字的过滤器，不能据模板推出输出质量保证。

`ParserManager.get_parser`（75–138 行完整读）在 tool/reasoning parser 名称均未设置时直接返回 None。结合本章不启用工具或 reasoning parser 的条件，full 路径将 `output.text` 作为 content，reasoning 为 None；stream 路径将 `output.text` 放入 content delta。这里的“无 parser”是配置选择，不能外推到带 reasoning parser 的服务。

模板文本的通用优先级还有一个易漏处：`hf.py:262–313` 是显式模板 → 能取得的 ProcessorMixin 模板（无 tools 时）→ tokenizer 模板 → 固定 fallback。不能把“任何 HF 模型都只读 tokenizer_config”写成定律。原 Qwen 的教材目录应维持已固定文件与模板；本轮没有实际构造 AutoProcessor 或证明运行时最终选择，因此实际渲染前缀仍应作为未来观察项。未展开其它模型 fallback。

## 3. response id 与 model 不都等于请求原值

`_create_chat_completion:281–291` 构造外部响应 ID：

```text
body.id = "chatcmpl-" + base_request_id
```

`BaseServing._base_request_id:117–126` 的顺序是 `X-Request-Id` 请求头优先，其次传入的 request.request_id；后者在 schema 中未填时会生成 UUID。显式给一个标识便于关联记录，但不同尝试仍应使用可区分的 ID，别用同一个 ID 把未知重试混成一条请求。

body.id、原始请求头、服务器内部 ID 分开记录。`AsyncLLM.add_request:462–477` 会经 InputProcessor 指派引擎内部 ID并以它建 collector；本轮未展开该生成算法，不声称它与 `chatcmpl-...` 字节相同。取消路径用 `q.request_id, internal=True`，不是随意把外部 ID 当内部 ID。

模型名也不是简单回显：`OpenAIServingModels.model_name:144–147` 在无 LoRA 时返回 `base_model_paths[0].name`。多个服务别名都可能被接受，但响应统一用第一个；本章只注册一个别名并用它请求，能避免初学者误认模型被换了。stream/full 都使用同一 `model_name`。实际模型权重身份仍看保存的文件与服务配置，不从这个别名反推。

补读 `OpenAIServingModels.show_available_models:149–165` 全部方法：它先取 registry 的列表，再追加已登记的 LoRA cards。基座 registry 的完整方法 64–77 构造 `ModelList(data=[...])`；每张卡的 `id=base_model.name`、`root=base_model.model_path`、`max_model_len=model_config.max_model_len`。无 LoRA 主路径可以检查列表 data 中是否含选定别名；这与后续响应统一用第一个别名不矛盾。该检查只核模型标识，并不能替代一次生成或权重 SHA 核验；本轮未调用 `/v1/models`。

`created` 在对应 full/stream generator 开始时取 `int(time.time())`，不是高精度延迟记录，也不是“最后一个 token 完成”的时间戳。

## 4. 非流式：一个 JSON 并不代表只有一步计算

`ChatCompletionRequest.to_sampling_params:661–750` 本轮完整读，明确：stream 使用 `RequestOutputKind.DELTA`，非 stream 使用 `FINAL_ONLY`。这说明两条协议返回的对象粒度不同，不改变它们都需要生成 token 的事实。

full generator 等到 result_generator 结束，使用最终 `RequestOutput`：

- 无 parser、无 tools 时，`message.role` 取正常 assistant 角色，`message.content=output.text`，reasoning 为 None。
- `choices` 来自最终输出，`index=output.index`；本章 n=1 对应单一序列，正常使用 index 0，不扩 n>1 父子采样。
- finish_reason 由引擎输出传入；假值才回退 stop。`finish_reason="error"` 会先转成 GenerationError，不包装成普通完成。
- `usage.prompt_tokens` 是最终 prompt token ID 长度；有 encoder prompt 时另加其长度，本章纯文本不引入那一路。`completion_tokens` 是最终各 output.token_ids 长度之和，`total_tokens` 两者相加。不要用可见汉字数、字符串长度或声明的 64 上限代替真实生成量。
- 本章未启用 reasoning parser，因而不能期待自动统计出可靠 reasoning_tokens；模板非 thinking 也不等于已经实测 reasoning_tokens=0。
- 没有拿到输出时返回明确的 InternalServerError。遍历引擎结果时捕获 CancelledError，会构造 `Client disconnected` 错误；客户端连接已经断开时，不能据这段代码声称它一定收到这个 JSON。

全量响应的普通异常如何被统一 HTTP 异常处理层映射，由同批协议研究负责。本轮只确认已读函数中的分支，不给未读异常层编固定状态码。

## 5. 流式：应该重建什么，不能数什么

完整读 450–910 行后，n=1 普通内容路径的顺序可写成：

1. 第一个引擎结果到来时，先发送 `delta.role` 和空 `delta.content` 的角色事件。它没有可见回答文字。
2. 后续普通数据是 content delta；客户端依 index 拼接，不把每条 JSON 当一份完整回答。`output_kind=DELTA` 与这里的直接取 `output.text` 配合。
3. 单条 terminal choice 可以同时有**最后一段 content delta**和非空 finish_reason。客户端须先保存这段文字，再登记终止原因；不要一见 finish_reason 就丢最后几个字。
4. 若启用 usage，发送另一个 `choices=[]` 的 usage 事件。
5. 正常走到函数尾部时发送 `data: [DONE]`，结束该 SSE 生成器。

JSON role 事件、content 事件、usage 事件、SSE keep-alive 注释、TCP 读取块是不同东西。一个读取块可能包含半条或多条事件；一个 content delta 也可能包含多个 token，空 delta 也不自动等于零模型工作。chunked prefill 的首个无 text、无 token_ids、累计生成量也为零的输出，会在 645–651 行跳过内容发送；角色事件的处理在这段判断之前。

本书不需编一套假模型输出演示成功，只需给读者解析结构和保存要求。首个可见文字应判断实际 content 非空；角色空事件或 `: keep-alive` 不能充当“第一个字出现”。

### usage 的开关与单独事件

`should_include_usage`（旧 cache 的 api_utils.py:289–301，本轮全文读此函数）确定：

- 普通默认不报告流式 usage。
- `stream_options.include_usage=true` 使最后增加完整 usage 事件。
- continuous_usage_stats 只有在 include_usage 也为真时生效；本章不需要逐块连续 usage。
- 服务 `enable_force_include_usage` 会同时强制这两者，不能把服务配置当作未发生。

末尾 usage 的 completion_tokens 来自各次 `len(output.token_ids)` 的累计，不是 content 字符长度。n=1时仍应读取服务原件；没有最终 usage 就保存“缺失”，不要从已收到文本猜出精确 token 数。usage 事件的 `choices=[]` 是设计行为，不应被当作格式损坏或 `choices[0]` 访问。

### DONE 不是成功的充分条件

stream generator 在捕获 GenerationError 时发 error JSON data；捕获普通 Exception 时也发 error data；随后仍能发送 `[DONE]`。初始化 parser 失败的前置分支同样 error 后 DONE。因此客户端应该分别保存：

- 是否看到了 HTTP/流内错误；
- 是否收到本章允许的 terminal finish_reason（例如 stop/length，length 仍要作为限长状态保留）；
- 是否收到 DONE；
- usage 是否收到；
- 传输是否异常断开，以及截至当时的部分文本和原始事件。

stop/length 的客户端分类是本章的明确规则，不应抹平“自然停止”和“触到长度限制”的效果差异。对于 aborted、error 或未知终止原因，不强行列为成功。DONE 也不能覆盖此前 error。

`asyncio.CancelledError`、GeneratorExit 不属于这里两个普通 Exception 捕获分支保证处理的情形。断流后没有 DONE/usage 是可能的；“EOF 就当 DONE”会把不完整结果伪装成成功。这里未声称列尽所有崩溃或传输错误。

## 6. 取消：从客户端事实到引擎事实，要跨几步

继承 intake 已读的 route/with_cancellation：非流式 handler 期间，前端同时等待工作和 `http.disconnect`；流响应返回后，框架负责后续断连监听。本轮没有重读或运行 Starlette 的完整实现，不把框架接口约定当作已实测取消时刻。

进入 `AsyncLLM.generate` 后的已核链为：

```text
generate 收到 CancelledError 或 GeneratorExit，且 q 已取得
  → abort(q.request_id, internal=True)
  → OutputProcessor 删除该内部请求登记、关联映射并产生终止输出
  → EngineCoreClient 发送 ABORT 消息
  → core 分派该消息
  → scheduler.finish_requests(..., FINISHED_ABORTED)
  → 请求状态/队列清理与条件归还缓存块
```

本章普通 n=1 在 add_request 的 475–477 行直接添加一个请求，不做 n>1 的子请求 fan-out。OutputProcessor 的 abort 仍支持外部 ID 到多个内部 ID 的映射，但正文不把这当作所有标识可互换。

重要边界有四个：

1. **发送完成不等于清理确认。** 单引擎 AsyncMPClient 的 `abort_requests_async` 只是 await ABORT 的 `send_multipart` 路径，不像 utility call 那样等待一个处理结果 future。不能说 abort 返回就证明 scheduler/显存已经清完。
2. **已进入计算的工作不保证瞬间撤回。** scheduler 明确区分尚未完成的 GPU step；同一个取消消息也可能在输入队列/专用 abort 队列中处理。这里没有测量最后一次 kernel 是否又执行。
3. **generate 的 q 条件要保留。** 它只在 q 非 None 时发 abort。`add_request` 内部先本地注册，再 await core 添加；本轮没有故障注入证明“在添加尚未返回时被取消”的每个交错都已清理。这是静态保证的边界，不能把一般路径推广成覆盖所有取消竞态；也未凭此宣称已经复现泄漏。
4. **关闭连接不保证客户端收到取消响应。** full 路径的错误对象、OutputProcessor 内部最终 abort 输出和客户端成功读到 JSON 是三件事。

旧 `create_chat_completion` 外层的 `_with_kv_transfer_rejection_cleanup` 只在使用远程 KV connector、do_remote_prefill 等条件下，通知被拒请求的远端资源清理；普通本地 Qwen 无 connector 时直接 await 主调用。不要因函数名含 KV cleanup 就说本地所有异常都由它兜底。

### 流包装器能保证什么

`sse_keep_alive.py` 全文 65 行。默认 interval=0 时直接返回原 generator；启用正有限间隔时只保留一个 anext task，超时发注释，未取消该 pending advance。包装器 finally 会取消并等待这个 task，再 `generator.aclose()`。

因此它提供启用时的显式 close 路径，但不能把这段 finally 冒认为默认无包装器路径也逐行执行了。默认路径的生成器终止/回收、ASGI断连和 engine 取消仍需按各自层次理解。标准库客户端应显式关闭 response/连接并记录事实；没有服务端终态证据就保留未知。

## 7. 清的是请求占用关系，不是承诺整卡内存立刻下降

本轮只看 scheduler 的 finish/free 相关完整函数与 KV manager 两个接口，没有读取调度主算法、分配算法、各 attention backend 或 GPU allocator。

`finish_requests:2417–2478`：忽略不存在/已完成 ID，从 running 或 waiting 列表移除有效请求，设置 finished_status，再 `_free_request`。`_free_request:2480–2507` 会处理 connector/encoder 相关结束信息，随后在不需延迟时 `_free_blocks`。

`_free_request_blocks:2522–2535` 精确区分：

- 不需要 defer，或该请求最后调度的 step 已处理：调用 `kv_cache_manager.free(request)`。
- 仍可能有 in-flight 写入：先 `pop_blocks_for_free`，把块与 fence step 放入 deferred_frees，暂不返还块池。

`_drain_deferred_frees:2548–2561` 只在 fence 已满足时取出并调用块池 free_blocks；队头仍等待时，后面已满足的项也可能稍后才释放。`_connector_finished` 在无 connector 时返回不延迟；远程 KV 或其它 connector 条件不能混入本章主配置。

KV manager 的 `free:566–574` 转给 coordinator；`pop_blocks_for_free:595–606` 明确只移除请求的登记、返回块，尚未把块归还池。下层 coordinator、block pool refcount、前缀缓存复用与 CUDA allocator 本轮没有通读，所以正文只教这里已见的**请求占用释放/可复用**层次，不声称块内字节清零、操作系统显存回收、缓存命中率变化或 `nvidia-smi` 数值下降。

## 8. 本轮能交给正文/客户端作者的条件

- 固定一个服务别名；body model 按该服务第一别名核，不盲目要求等于任意 request.model。
- 不启用工具和 reasoning parser；请求明确 n=1、enable_thinking:false；保留模板和 generation config 身份。
- 非流式保存原 JSON 和 finish/usage；流式按 SSE 事件缓冲、拼接 content，先收 terminal delta，再记 finish。
- 客户端把 HTTP error、流内 error、finish、DONE、usage、传输结束分别记。缺计数保留缺失；失败保留部分文本。
- 客户端停止请求后记录 close/timeout；服务器 abort/队列清理/KV归还分别需证据，不能靠客户端异常倒推出已清理。
- 流中没有 usage、没有 DONE、只有角色空事件，都不能制造缺失数据。单次成功也不变成并发容量或质量评测结论。

原始输入选择与生成长度、CPU/单卡部署可行性、真实 HTTP 发送次数、超时/重试上限仍由单独执行设计决定。本轮没有运行这些设计，也没有新增性能结果。

## 9. 已读与未读的交接界线

本轮新固定 19 个源码文件，其中 5 个短文件字面全文、14 个按行段；另复用旧固定 protocol、api_utils 与原 Qwen tokenizer 配置的小范围。实际范围逐条存 reading.jsonl；该文件同时列出每个采用函数的范围及重要未读下游，不能把 locator/搜索结果计为全文。

明确不证明：全部 tokenizer/Transformers 行为、完整 Starlette 断连语义、所有 admission/请求拒绝错误、所有停止条件实现、全部 engine output_handler 统计、所有 scheduler 竞态、远程KV connector、底层块池/allocator、GPU取消延迟、服务容量、模型质量。TTFT统计与HTTP错误类型的其它同批工作由协议代理负责，本轮仅向其提供已读 renderer 起点和 token 参数传递位置，没有重复其统计研究。

未执行：任何 vLLM/Torch/Tokenizer import、模型/请求/服务/采样、Jinja求值、CLI帮助、上游测试、取消仿真、故障注入、旧Lab或benchmark。工具只下载固定小文本、读取既有快照、解析 JSON 与核文件哈希。正文尚未写入 docs；本轮没有 Git 修改或部署。最终三文件交接后停止写入。

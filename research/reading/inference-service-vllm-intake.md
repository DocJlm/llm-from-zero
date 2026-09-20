# 1310：vLLM 服务入口的有限资料准备

状态：本轮资料入口准备完成，尚未写成 1310 正文，也未验收任何安装、服务或模型调用。核查日期为 2026-09-21（Asia/Shanghai）。仅采用本章需要的安装、文本 Chat API、模板、健康检查、断连与基本观测入口；没有审计整个 vLLM。

## 1. 本轮采用版本，以及旧资料能继承什么

固定 **vLLM v0.29.0**，tag 对应 commit 为 **`98dff2a81d747d1dba01a47f939f48c3526d4206`**。

- 官方 `releases/latest` 在本次浏览中跳到 [v0.29.0 发布页](https://github.com/vllm-project/vllm/releases/tag/v0.29.0)，页面将该项标为 Latest，显示 9 月 9 日发布。这里只读版本、提交入口和发布标识，未把长更新清单计作全文阅读。
- 官方 [提交页](https://github.com/vllm-project/vllm/commit/98dff2a81d747d1dba01a47f939f48c3526d4206) 给出完整身份。一次只读 `git ls-remote --tags` 查询同名 tag 与 peeled tag，返回 `98dff2a81d747d1dba01a47f939f48c3526d4206 refs/tags/v0.29.0`，未返回另一条 peeled ref。这是读取公共远端元数据，没有 clone，也没有改变本项目 Git。
- GitHub REST 的 latest release 和 tag ref 两次请求都收到 HTTP 403 rate limit；没有绕限流、使用凭据或编造 API 成功结果。相关错误、远端查询原输出和 HTML 字节另存缓存。
- 后续 23 份仓库小文本全部由上述完整 commit 的 raw URL 取得，未使用漂移的 `main` 作为正文依据。release tag 将来仍可能被移动，因此正文资料身份同时保留 commit 与逐文件 SHA。

这是一条为本书冻结的教材路径，不意味着推荐它永远是最新版，也不意味着已经证明该版本在任意设备都能安装。

本次重新读取旧 `inference-deployment-intake.md` 的服务/测量段（65–89、159–211 行）和 `systems-vllm-request-crosscheck.md` 全部 11 行。前者给出 C/D 的待核问题；后者仅是 2026-09-19 latest 文档的局部阅读，已指出 raw curl 不应套 `extra_body`。本轮以固定 0.29.0 文档与请求字段补足版本身份，没有重读整套 Datawhale 部署教程，也没有把旧 vLLM 0.23.0 示例变成新版本的执行证明。

缓存目录为 `.references/inference-service/vllm-intake/`；完整来源 URL、字节、SHA、阅读范围见同名前缀 manifest 与 reading.jsonl。下文路径均相对固定 vLLM commit。获取记录保留 `acquired_not_yet_read` 的获取当时状态；最终实际阅读状态以本次 reading.jsonl 为准，二者不互相覆盖。

## 2. 安装与启动：先固定一条 Linux 主路径

实际读完 `docs/getting_started/installation/README.md`、`gpu.md`、`python_env_setup.inc.md` 和 quickstart 文件；GPU 文档的 include 指令本身不等于已读所有平台内容。只展开 CUDA include 的 1–149 行，其中本章主要采用预编译安装的 1–48 行。ROCm、XPU、Apple 插件、TPU/NPU 外链和源码构建余下内容都未展开。

固定资料说明：

1. `gpu.md:27–31` 给出的系统条件是 Linux、Python 3.10–3.13，并说明 Windows 无原生支持，WSL 是兼容 Linux 的替代环境入口。不能把它改写成已经在 WSL 检查过完整 GPU 服务。
2. `gpu.cuda.inc.md:4–39` 说明默认预编译包使用 CUDA 12.9；CUDA GPU 的通用最低 compute capability 写为 7.5。这个总入口条件不是对所有 attention backend、dtype 或所选显卡的逐项保证。
3. 同文件 17–19 行说明 CUDA/PyTorch 构建组合可能有二进制不兼容，建议新环境。不要把旧训练实验的 `.venv` 直接当作服务环境。
4. 官方环境示例是 `uv venv --python 3.12 --seed --managed-python`；安装示例是 `uv pip install vllm --torch-backend=auto`。课程拟将包约束改成 `vllm==0.29.0`，而不是执行文档的 floating/latest/nightly 例子。**这只是待完成的固定安装设计**：uv 的采用版本、实际选中的 wheel、PyTorch/驱动组合及最终依赖清单尚未在本轮锁定或安装。

CPU 与 Apple 不应硬套 CUDA wheel 命令。安装首页列出 CPU 与 Apple 相关入口，quickstart 又指向独立的 vllm-metal/MLX 路径；本轮只记这些入口存在，不声称它们能复用同一二进制、权重格式或达到同样速度。1310 主服务先讲明 Linux/NVIDIA 的条件；资源不足的读者仍可沿 1309 本地路径理解客户端/服务端分工，Apple 专用实现另按需要补读。

源码入口已经变化：`vllm/entrypoints/openai/api_server.py` 全文 59 行只是弃用兼容转导出。实际 `vllm serve` 进入 `vllm/entrypoints/cli/serve.py`，本次读 1–177 行；正常单 API server 分支在 150–153 行转到 `launchers/api_server/entry.run_server`。没有沿多副本、Rust frontend、headless、集群分支继续审计。

**本书必须显式指定 `--host 127.0.0.1`。** quickstart 的 localhost 文字不能代替默认绑定检查：`launchers/cli_args.py:253–256` 的 host 是 `None`、port 是 8000；`launchers/launcher.py:265–281` 使用 `args.host or ""`，日志空地址显示为 `0.0.0.0`。这已足以避免把“不写 host”教成只监听回环地址。本轮未创建任何 socket；CLI 的最终参数解析和底层 socket helper未执行。

## 3. 同一条请求，SDK 与原始 JSON 的层次不同

固定 `docs/serving/online_serving/openai_compatible_server.md` 全文中，69–81 行明确区分两层：Python OpenAI SDK 用 `extra_body` 传兼容服务的额外字段；原始 HTTP 直接把这些字段并入请求 JSON。

例如本书下一轮可以设计这样的原始请求；以下不是已发出的请求或保存结果：

```json
{
  "model": "llm0-qwen3-06b",
  "messages": [
    {"role": "system", "content": "你是一名中文学习助手。"},
    {"role": "user", "content": "用一句话解释参数和数据的区别。"}
  ],
  "max_completion_tokens": 64,
  "temperature": 0.7,
  "top_p": 0.8,
  "top_k": 20,
  "chat_template_kwargs": {"enable_thinking": false},
  "stream": false
}
```

`top_k` 与 `chat_template_kwargs` 都是顶层键。若改用 SDK，它们才可由调用参数 `extra_body={...}` 带入。这里未固定或读取 SDK 的序列化实现，因此只把后者称为 vLLM 官方文档给出的 SDK 用法，不声称已经捕获某个 SDK 版本的实际 HTTP 报文。

本次读 `openai/chat_completion/protocol.py:212–466` 的请求字段，以及 570–605 行完整 `build_chat_params`。与本章直接相关的内容是：

- `messages`、`model`、`max_completion_tokens`、`stream`、`temperature`、`top_p` 是请求字段；旧 `max_tokens` 标为 deprecated。正文主例可用 `max_completion_tokens`，不要再把过时字段当唯一写法。
- `n` 默认 1；`user` 字段在此版本明确忽略，不能用它代替服务器会话记忆或可靠的请求追踪。
- 额外采样参数包括 `top_k`、`min_p`、`repetition_penalty` 等。输入 schema 接受字段不等于已证明模型、采样器和输出质量满足某种效果。
- `add_generation_prompt` 默认真、`continue_final_message` 默认假、`add_special_tokens` 默认假。后两个不同于“用户已经填好 assistant 回答”和“模板中已含特殊 token”；基础章先保持默认，不在此扩展半条 assistant 消息续写。
- `chat_template_kwargs` 的类型是字典或 None。模板必须实际消费对应变量，不能凭任意键名创造新模型功能。
- `build_chat_params` 中，在提供 `reasoning_effort` 且用户 kwargs 没有显式 `enable_thinking` 时，才据其是否为 `none` 补此变量。教材明确传 `enable_thinking: false`，并不同时混入另一套 reasoning_effort 意图。

尚未读 `OpenAIBaseModel` 的未知字段策略和整套 Pydantic validators，也没有执行解析。因此这里**不预言错误地嵌套 `extra_body` 一定被忽略、一定 400，或一定产生某一输出**。已确认的是正确结构及官方说明；错误响应的准确结构需下一步有限补读并按未来运行结果留存。

## 4. Qwen 模板：格式开关与推理输出解析不要混成一个东西

继续采用 1309 已固定的原模型 `Qwen/Qwen3-0.6B@c1899de289a04d12100db370d81485cdf75e47ca` 的完整原始配置、tokenizer 和 safetensors 目录。这里只继承原产物研究结论，没有重新读取权重。该路径与官方 GGUF `23749…` 的部署路径分开，不把 GGUF 的模型名当作已经证明适用于此 vLLM 主例的文件。

`launchers/cli_args.py:80–98` 给出三件不同的事：

| 项目 | 固定入口说明 | 本书处理 |
|---|---|---|
| `chat_template` | 服务默认使用 tokenizer 中的模板，也可给定模板文件 | 优先继承固定原模型模板，不随手换社区模板 |
| `trust_request_chat_template` | 默认 false；是否允许请求提供模板文本 | 不为传 kwargs 而开启任意模板文本 |
| `default_chat_template_kwargs` | 与请求级 kwargs 合并，文档说明请求值优先；例子包含 `enable_thinking:false` | 启动默认值与每条请求实际值均记账，不把默认当不可覆盖政策 |

该表的优先级目前有固定字段说明支撑；真正把服务器默认值、请求值交给 renderer 的完整调用链仍待读，未假称只看到 dataclass 注释就语义证明了全链。`build_chat_params` 的局部 merge 与 renderer 的变量过滤也未混称成同一个步骤。

关闭 thinking 的模板变量，和把生成文本拆分成 `reasoning`/`content` 的解析器，是两个层次。本轮没有读取 Qwen reasoning parser，也未观察 `enable_thinking:false` 后的实际生成。基础非思考请求先不加入 parser 或工具调用配置；若正文要展示 reasoning 字段，必须再核所用 parser 和响应生成函数，不能靠其他版本例子补空白。

## 5. `/health`、取消和超时各自回答什么

### 健康检查只提供一层证据

全文读 `serve/instrumentator/health.py` 33 行：普通引擎调用 `client.check_health()` 后返回 200，捕获 `EngineDeadError` 返回 503；render-only 且没有 engine 的服务也能返回 200。**所以 200 不等于本书模型已经生成正确答案，不等于还能接下任意并发量。** 后续完整步骤仍需模型身份检查与一次真实 chat 请求。底层 `check_health()` 方法没有在本轮展开，其他异常也不能都归成同一个 503。

`basic.py` 的 `/version` 返回引擎版本；`/load` 返回 app state 中的 `server_load_metrics`。后者的开关与 `api_utils.py:100–145` 统计 HTTP handler 生命周期有关，不能直接改名为 GPU utilization、运行中的序列数或 scheduler 队列长度。字段说明默认 `enable_server_load_tracking=false`；没有读 app-state 初始化之前，不把“无开关调用 /load”当稳妥的必做主例。

### 断连取消已经追到哪里

全文读 `openai/chat_completion/api_router.py` 112 行和 `serve/utils/api_utils.py:1–147`：Chat endpoint 套 `with_cancellation`；装饰器同时等待 handler 与 `http.disconnect`，先完成者导致另一个 task 收到 cancel。它要求请求体已经解析完。handler 返回 `StreamingResponse` 后，这个装饰器不再负责后续监听，转由流响应对象处理断连。

因此当前可教“客户端断开会触发服务器前端的取消路径”，但**还不能教“关闭连接后 KV 已经立即释放，或所有已排队工作必定没有继续一步”**。完整终态还缺 `OpenAIServingChat.create_chat_completion` 的 generator 路径、流式 close/异常传播和 engine abort/清理的有限调用链。它们列入下一轮，不在这次展开整个 scheduler。

也不要凭端点名称抄错接口：固定 online-serving README 列出 `/v1/responses/{response_id}/cancel`，这是 Responses API；`/abort_requests` 的相关说明分别限于 tokens-only 或开发模式。它们都不是本轮普通 Chat Completions 主例已经核定的取消 API。本书不为一个初学者取消演示开启开发模式。

### 不同“超时”不能混用

- 客户端 connect/read/整体等待限额属于客户端；本轮没有固定 SDK/http 库版本，也没有执行超时请求。
- `sse_keep_alive_interval` 是闲置流上的 SSE 注释行间隔，字段说明默认为 0（关闭），可帮助避免中间代理的 read timeout。注释不是模型输出 token，也不延长已经确定的“生成任务允许多久”预算。
- `launcher.py:133–158` 的 `shutdown_timeout` 属于停止整个服务时的 engine shutdown，0 对应 abort、其他值日志称 drain；**不是单个请求的推理时限**。
- `serve_http` 把参数转交 Uvicorn；连接 keep-alive 的实际调用参数在 `launchers/api_server/entry.py` 尚未读。不能拿某个框架的默认 keep-alive 秒数填作本章的最大生成时间。

## 6. 日志和指标：先保留证据，不先造吞吐表

日志分开记：启动/模型/非默认参数日志，HTTP access log，模型输入/输出日志，周期引擎统计，并非同一份东西。已核的选定 CLI 字段说明：Uvicorn log level 默认 info；`enable_log_outputs` 默认 false，启用必须同时 `enable_log_requests`；`max_log_len=None` 的字段说明是无限；`enable_per_request_metrics` 默认 false，不能与关闭 engine statistics 的设置混用。这里只核读取的参数范围，没有导入 logger，也没有验证日志是否实际落盘。

全文读 metrics 注册短文件与 `docs/usage/metrics.md`。前者把 Prometheus endpoint 挂到 `/metrics`，后者真正的一般指标表由 `gen:metrics-general` 生成，并不在该 58 行 Markdown 中。`v1/metrics/prometheus.py` 82 行全文只负责 registry/多进程目录/清理，**不是完整指标定义**。本轮不把它计作已经读过每个 Counter 的增量实现。

选读 `docs/design/metrics.md:1–42,134–256,280–354` 后可用于引导的问题：

| 观察 | 教材可以怎样解释 | 尚不可承诺 |
|---|---|---|
| running、KV 使用比例等 Gauge | 某个观察时刻的状态；KV 比例针对块，文档范围为 0–1 | 不直接称整卡内存利用率；等待队列精确指标名仍须核定义 |
| prompt/generation token Counter | 服务累计处理量；重启、失败与取差分窗口都要注明 | 不能把 Counter 原值除一条请求的时间冒充它的吞吐 |
| TTFT/ITL/e2e Histogram | 观察来自服务器定义的事件和样本；bucket 是累积桶 | 不能把服务器 TTFT 当客户端首个可见字节/文字时间 |
| `request_success_total` | 文档按 finish reason 区分；例子明确列 stop、length、abort | 不能看到名字含 success 就把所有 label 求和当有效任务数 |

设计文档将服务器 TTFT 的 arrival_time 说明为 tokenization 开始附近，讨论 engine/frontend 不同事件；1310 应要求保存“在哪一层开始与结束”，而不把这些设计文字当已实核的全链时间戳。该文档关于跨进程 monotonic 起点的一般性表述也不直接照搬为所有 Python/OS 的定律；本书保守采用同一记录器起止计时即可，本轮不扩计时库研究。

设计文档出现“每 5 秒 INFO 统计”等历史设计表述，尚未读当前 logger 及环境间隔配置，正文不固定成永远 5 秒。原页三个时间线 PNG 链接未在本轮下载或看图，所以只称指定文字范围阅读，未称图文全文通读。没有展开 Grafana、Prometheus 部署或所有指标/后端。

## 7. 下一章可据此展开的最小完整流程

以下是读者操作设计的接口，不是新增模型运行的批准或已完成实验。

1. **保留文件与环境身份。** 使用 1309 已定义的原模型目录，检查其完整固定文件清单。服务独立环境，版本 0.29.0；记录 Python、vLLM、PyTorch、wheel 来源、CUDA/驱动、设备、模型 commit、tokenizer/模板与启动配置。不要由模型别名推断权重版本。
2. **同一个引擎进程服务多次请求。** 显式回环地址、未占用的固定端口；计划一个服务别名。上下文上限可设计为 2048、每请求生成上限 64、一次一条 `n=1`，但实际启动字段/内存设置须下一步核定。这些是教学预算，不保证任意卡可运行，也不复用用户硬件描述。
3. **分层就绪。** 启动日志、`/version`、`/health`、`/v1/models`、一条非流式请求分别验证不同事实。保留 HTTP status、原始响应、模型名、usage、finish reason 和错误，不能只截一个 200 说全部通过。
4. **同语义流式请求。** 沿同一个服务进程，将 `stream` 改为真；从保存的事件重建最终内容。解析 SSE 的 event/data/注释与终止信息，不把一个网络块或保活注释计为模型 token。最终终止/usage 协议要先读所选流函数。
5. **一次故障的终态怎么记。** 客户端超时或主动停止后，分别保留客户端事实和服务器可查证事实；没有终态证据就写未知，不推断 KV 已清理。未来次数、等待上限与清理范围应在运行前独立定下，不因输出不好无限重试。
6. **只作基本服务观测。** 对同一服务期间的指标快照说明 Counter/Gauge/Histogram 和各自分母。启动加载、编译/预热与请求处理时间分开。并发、开放到达负载、达标吞吐及分位数留给 1311 的单独设计，不在本轮制造 benchmark 分数。

正文应先用“客户端发一封请求，常驻程序处理并回一封响应”的具体数据流解释进程、监听和请求体，再教命令。每一条外链只能补出处，不能代替这些步骤的输入、预期结构、失败检查与停止方法。

## 8. 下轮还缺的精确小范围；完成后即可写命令与终态

| 最小补读 | 已定位位置 | 要解决的问题与停止点 |
|---|---|---|
| 启动配置实际传递 | `vllm/entrypoints/launchers/api_server/entry.py` 的 `run_server`/`run_server_worker`，以及它调用的配置字段定义 | 模型本地目录、别名、dtype、context、KV/显存限制、revision/tokenizer revision、HTTP keep-alive；只读采用字段和正常单服务分支，不扩多机 |
| 依赖/模型支持 | 固定 tag 的预编译发布产物元数据、采用的 requirements/依赖声明与 Qwen3 支持注册条目（具体文件待定位） | 固定一个 Linux/NVIDIA 安装方案与原模型能由何类实现加载；不下载 wheel/权重、不读所有架构 |
| 模板与生成终态 | 已确认存在的 `openai/chat_completion/serving.py` 中 `OpenAIServingChat.create_chat_completion`、实际非流式/流式 generator；再沿其实际 imports 定位 renderer 与 engine abort | kwargs 优先级与 Qwen 模板消费；完成/限长/取消的响应、SSE结束和usage，关闭流后取消如何传播。只追这一路，不扫 scheduler |
| 请求拒绝行为 | `OpenAIBaseModel` 的实际定义路径、所选 request validators 和错误转换注册（尚未读） | 错字段、超长、错误model返回什么；不把文档支持字段推断成错误码 |
| 请求ID/流保活 | router 已观察到的 `openai/sse_keep_alive.py`；`X-Request-Id` middleware 实际位置待沿 app 构建定位 | 关联ID来源/响应值、comment与data、客户端何时算可见输出；不审全部 middleware |
| 基本指标精确定义 | `gen:metrics-general` 生成入口及 `PrometheusStatLogger`/`LoggingStatLogger` 的真实定义文件待定位 | 仅核本章采用的 running/waiting、KV、token、finish reason、TTFT；不全面覆盖所有 exporter |
| 可选SDK | 官方 SDK 的一个固定版本及 chat.create 到 JSON 合并的必要代码 | 若正文保留 SDK 路径，再固定 timeout/retry/SSE；否则基础段直接用 raw HTTP，避免再开一套无用依赖 |

这是已知剩余接口清单，不是承诺上述文件都已下载或全部阅读。1311 的 benchmark 发送/流读取/聚合函数仍未读，本轮没有给出其固定参数、请求数或性能预算；下一轮需要时与 0.29.0 同版本定位，不启动全套 benchmark 审计。SGLang/MLX 也没有被本轮顺便推进。

## 9. 实际范围与交接

- 23 份固定仓库文本中，15 份全文阅读、8 份明确范围选读；另两份官方 HTML 只用于发布/提交元数据。全文是指相应文件字面内容，include 或链接不自动扩为已读。
- 两份既有本地研究作相关范围继承；没有重新计算 Lab43 的 KV、运行 Lab79、旧实验、模型、服务、CLI help、推理或指标脚本。
- 本轮网络仅网页、小文本和公共 Git tag 元数据。没有 wheel、权重、GGUF、range 请求、安装、Torch/vLLM import、CUDA、端口监听、压测或 API 生成。
- 所有笔记中的响应、速度、内存“应观察”均为下一章设计；无虚构日志、曲线或运行成功主张。没有修改 docs、labs、共享台账、Git 状态或部署。
- 最终 manifest 绑定缓存与 reading.jsonl、本文磁盘字节；manifest 不包含自己的 SHA，避免自哈希循环。交接后停止本轮写入，后续接口补读单独分配。

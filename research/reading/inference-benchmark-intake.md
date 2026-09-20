# 1311：固定 vLLM 服务评测入口及指标口径

状态：本次有限入口阅读完成，2026-09-21（Asia/Shanghai）。采用 **vLLM v0.29.0 / `98dff2a81d747d1dba01a47f939f48c3526d4206`**，继承 1310 已核的 tag 身份。本次没有执行 CLI/help、上游脚本、benchmark、模型、tokenizer、采样或请求；没有安装、下载权重/数据集，也没有生成性能结果。

只读三份核心文件的采用函数：`vllm/benchmarks/serve.py`、`lib/endpoint_request_func.py`、`datasets/datasets.py`。另读 CLI 两个短分派文件、数据集导出文件、就绪 helper，以及结果转换 helper 的有限入口。大文件不登记为全库/全文件通读；实际逐段范围和 SHA 在 reading.jsonl，源身份及未读项在 manifest。这里是研究交接，不是课程正文或实验执行批准。

## 1. 实际入口及需要显式选择的路径

固定 CLI 的 `main` 导入 `entrypoints.cli.benchmark.main`；后者注册 `bench`，`benchmark/serve.py` 的短类把 `serve` 参数和执行交给 `vllm.benchmarks.serve.add_cli_args/main`。因此入口确为 **`vllm bench serve`**，但本文采用的是 Python 实现。

已有 envs.py 第 1401–1402 行显示 `VLLM_USE_RUST_BENCH` 默认 0；CLI 的 `maybe_exec_rust_bench` 在它为真时会转交 Rust 二进制。复现本文所读路径时需保存/显式固定该开关为 0，不能用同一条命令名字证明走了同一套计时代码。未读取或执行 Rust backend。

关键默认值不是 Chat 配置：

| 项目 | 固定实现 | 本章采用建议 |
|---|---|---|
| backend | 默认 `openai`，映射到 completions | 显式 `--backend openai-chat` |
| endpoint | 默认 `/v1/completions` | 显式 `/v1/chat/completions` |
| 模型 | 未填时 GET `/v1/models`，取第一张卡 id/root | 明确原模型/tokenizer 本地路径和 `--served-model-name llm0-qwen3-06b` |
| dataset | 默认 random、1000 条 | 不沿默认值；固定本地短请求集与条数 |
| request-rate | 默认 inf | 明确无限待发池或有限到达率，不混称 |
| ready check / warmup | CLI 默认 0 / 0 | 默认不增加这些生成；若启用，另计实际调用 |
| temperature | 默认不注入 0 | 显式保存采样条件，不能沿旧版经验称默认 greedy |

`--model` 明确时用于模型标识与默认 tokenizer 来源；`--served-model-name` 是实际 payload 的 model。为了沿 1310 已核文件，tokenizer 应明确指向同一个固定原模型目录，不能只传一个任意服务别名再假定它也是可加载的 tokenizer 名称。

出处：[CLI 分派](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/cli/benchmark/main.py)、[Chat backend 映射](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/lib/endpoint_request_func.py#L885)、[实际参数](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/serve.py#L1562)。

## 2. 计时从哪开始，什么事件被叫作 TTFT

`async_request_openai_chat_completions` 第 343–436 行完整读取。构造 payload 和 headers 之后，第 378 行取 `time.perf_counter()`，随后 `session.post`。其计时包括该请求实际 POST、连接取得及返回等待，却**不包括**进入此函数前的客户端 semaphore 排队；后者在 `benchmark.limited_request_func` 第 975–979 行。

一次 benchmark 共用一个 aiohttp ClientSession/TCPConnector：允许连接复用，keepalive_timeout=60，connector 总/单 host limit 都取 max_concurrency 或 0（无限制）；trust_env=True。不能把它当成每条请求强制新建 TCP 连接的测试。采用 HTTP 回环路径时，仍应记录代理环境和实际连接条件；这里没有实测 aiohttp 的连接池、DNS 或系统 socket。

| 输出量 | 这条固定 Chat 路径实际计算 | 阅读时的边界 |
|---|---|---|
| `start_time` | `perf_counter()`，在 payload/headers 完成之后、POST 之前 | 是客户端进程的性能时钟值，不是服务器 wall-clock 或请求计划到达时间 |
| `ttft` | 第一个解析到的、`data.get("choices")` 为真的事件时间减 start | 没有要求 `delta.content` 非空，角色空块也可触发；不同于 1310 首段可见内容 |
| `itl` | 后续 choices 事件时间减 `most_recent_timestamp` | 事件可能含多个 token、空文字或末尾停止块；不是已证明的逐 token 生成间隔 |
| `latency` / e2el | 最后一个非 `[DONE]` JSON 的 timestamp 减 start | 末尾 usage 可以延后它；DONE/EOF 的额外等待不计进这个存储值 |
| TPOT | `(latency - ttft)/(output_len - 1)`，只对 output_len>1 求普通统计 | 依赖本工具的前两种时钟定义和输出长度来源，不可改名为纯 decode kernel 时间 |

`most_recent_timestamp` 在每条非 DONE JSON 后更新，不只在 content 后更新。如果中间存在 usage 等其它 JSON，下一条 choices 的 ITL 是相对最近 JSON 时间；在本章默认最终 usage 路径，它至少说明 E2EL 的尾点并非最后可见字符。`itl` 汇总时把各成功请求的所有记录串起来，再求均值/分位数，所以它是事件加权，不是先算每请求平均再等权平均。

内部原始 ttft/itl/latency 单位为**秒**；打印及 `mean_*_ms`、`p*_..._ms` 乘 1000。`--goodput ttft:... tpot:... e2el:...` 的参数单位是**毫秒**。请求吞吐 req/s，输出/总 token 吞吐 tok/s。

此处已足以解释“同名 TTFT 不一定能直接比”。1311 主设计应沿自己的明确起止点；对这份工具结果应写成“固定 vLLM openai-chat 客户端口径”，不改写为首段可见答案或服务端 TTFT。[Chat 计时](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/lib/endpoint_request_func.py#L373)

## 3. success 与失败分母

固定 Chat 函数在 HTTP 200、流迭代结束且没有普通 Exception 时直接设 `output.success=True`。它没有要求出现非空内容、`finish_reason:stop/length` 或 `[DONE]`，也没有显式把流内 `error` 字典分类成失败。因此这里的 success 不能替代 1310 严格终态规则，更不是答案质量。

这可以从源码分支直接核对，不需要执行模型制造反例：一个 HTTP 200 流若只有合法 error JSON 再结束，该 JSON 没有 choices/usage，但代码没有在该处设置失败；后面的 EOF 分支仍设 success。相反，坏 JSON 引发普通异常时会被设为失败。**这只是静态条件分析，没有运行人工流或故障测试。**

`StreamedResponseHandler` 还允许缓冲区只要已经能被 `json.loads` 解析、或内容等于 DONE，就在没有双换行的情况下提取消息；Chat 入口先对每次收到的 bytes 做 strip。这里不继续审计所有 SSE 分片组合，只说明：它不是 1310 客户端按完整事件边界的严格验证器。不能把它的结束规则写成 SSE 规范本身。

`calculate_metrics` 第 562–771 行完整读取，分母是：

- `completed` 只数 output.success；`failed` 是其余输出数量。
- 延迟列表、输入 token 总数、输出 token 总数只采用 success 项；失败输出长度在结果中填 0，**0 不表示该失败实际没有消耗生成计算**。
- TTFT/E2EL 分位数是成功项条件分布；TPOT 常规分布再排除输出长度 ≤1 的项；ITL 为成功项事件池。
- 吞吐是 completed/整轮 duration、成功项输出 token/整轮 duration。整轮 duration 等待全部任务，包括失败返回和被限制在客户端等待的时间。
- goodput 数成功项中同时满足选定延迟阈值的请求，再除以整轮 duration；不包含任务质量标准。输出长度 ≤1 的项，goodput 中 TPOT 按 0 处理。
- 全失败时源码会告警，并以 `np.mean(ttfts or 0)` 等产生 0 类统计；不能把空集合的这种显示值解释为延迟为零的成功服务。

工具没有直接保存每请求 `success` 布尔数组；errors 也不能在所有未来异常情形下替代严格终态。课程应另列计划数、实际发出数、完成/失败/超时/取消、有效质量数，先规定各表的分母，而不是只复制工具一行“Successful requests”。

出处：[Chat success 分支](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/lib/endpoint_request_func.py#L383)、[聚合与分母](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/serve.py#L583)。

## 4. 长度来自请求预算还是实际 usage

Chat payload 请求 `max_completion_tokens=output_len`、stream=True、include_usage=True。服务最后 usage 的 completion_tokens 写入 output.output_tokens；prompt_tokens 若存在也覆盖本地 prompt_len。若没有可用的 output_tokens，聚合会用本地 tokenizer 对 generated_text 再分词；若 tokenizer 为 None，则以 1 代替。源码自己提醒重分词可与真实生成 token 数不同。

所以结果中的 output_lens 不总是服务端原始 usage，也不总是请求预算。失败填 0 的情况更应单列。与 1310“缺 usage 就保留缺失”的约定比较时，要写清这种回填，而不是宣称完全同一协议。

`--ignore-eos` 会加入 payload。main_async 还会对 random/random-mm 的兼容后端主动打开 ignore_eos，试图跑到请求长度；custom 默认没有这个自动动作。是否忽略 EOS、其它 stop 设置、长度上限和真实终止都影响质量/速度。不能为了得到齐整输出长度，悄悄改变学习助手的正常停止条件。

## 5. 输入集、模板及数量的最小采用方法

本轮只深入本地 `CustomDataset`，未读随机数据生成器、全部 HF 数据或其它 dataset 实现。采用的 `get_samples` 仅完整 custom 分支及公共返回位置，不计整个函数全文。

最基本的自定义行是：

```json
{"prompt":"请用一个例子解释为什么梯度不是目的地。","output_tokens":128}
```

这只是格式示意，不是新建数据集或性能输入。实际要写成 `.jsonl`，由 CustomDataset 的 pandas `read_json(..., lines=True)` 加载；因此这条入口也依赖 pandas，不能把“benchmark 客户端不用 GPU”写成“只用 Python 标准库”。本轮未安装或解析这组依赖。

重要参数与实际作用：

1. `--custom-output-len` 默认 **256**，会覆盖每行 output_tokens；指定 **-1** 才沿每行预算。`--output-len` 也会映射到 custom_output_len，不能两处写相反条件。
2. `--disable-shuffle` 保留文件顺序；未设置时 load_data 用 random_seed 后 shuffle。`--no-oversample` 避免样本不足时复制随机已有项补数。主线应文件正好 N 条、`--num-prompts N`，不靠负数“取全量”隐藏实际条数。
3. 默认 custom 在客户端把 prompt 应用一次 user 聊天模板。openai-chat 随后又将字符串装为 user 消息，由服务器应用模板。**本章普通文本 Chat 应使用 `--skip-chat-template`**，让服务只渲染一次。否则输入中可能嵌着另一整段模板文本。
4. `--chat-template-kwargs` 是 dataset 客户端渲染时的 kwargs；跳过客户端模板后，它不能替服务器打开/关闭 thinking。服务端设置放在 `--extra-body '{"chat_template_kwargs":{"enable_thinking":false}}'`，这个 CLI 参数会被展开到真正 HTTP payload 顶层。
5. 全局 sampling 参数先组成 extra_body，再被显式 `--extra-body` 覆盖；若 dataset 提供 request_overrides，分派时又作浅合并且逐请求键优先。本 custom 实现只构造 prompt/长度/ID，没有把任意 JSONL 列自动变成 overrides。
6. 固定 CustomDataset 是单一 user prompt 路径，不是“原样重放 1310 的 system+user messages”。不能为了凑同任务就把它称为完全相同请求。1311 的主设计更适合沿本书原 messages 与严格客户端，工具路径作为另列的口径对照。
7. `--seed` 固定 Python/NumPy 的客户端随机过程，不会自动写入服务端每请求 seed。也不是不同依赖版本、不同硬件或调度下输出逐字相同的保证。要研究生成随机性，应单独事前固定其政策；本次未执行或审计服务器随机数实现。

输出 ID 为指定 request_id_prefix 加数据遍历下标；应连同输入文件 SHA、顺序、实际 messages/请求预算保存，不能仅凭日期文件名恢复输入。CustomDataset 的实际本地 prompt_len 在 skip-chat-template 下未计服务端模板，最终有 usage 时才被覆盖，前后两者须分开。

出处：[CustomDataset 全部实现](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/datasets/datasets.py#L2505)、[custom CLI 默认](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/datasets/datasets.py#L1670)。

## 6. 到达率、并发与主时长

`get_request` 第 395–506 行及 `_get_current_request_rate` 完整读取。普通无 ramp-up、非 timed_trace 情况先生成累计延迟，再依照目标时刻 sleep/yield：

- request_rate=inf：所有延迟为 0，尽快创建任务；有 max_concurrency 时大量任务可先在 semaphore 外排队。
- 有限 request_rate、burstiness=inf：延迟取常数 1/rate。
- 有限 request_rate、有限正 burstiness：从 gamma 取间隔，shape=burstiness、scale=1/(rate×burstiness)；1 对应先取指数间隔。
- **随后**在无 ramp-up 时将整组累计时间缩放，使最终计划时刻等于 `N/request_rate`。因此不能只摘 CLI 的 Poisson 字样，把最终到达计划写成未作调整的独立指数间隔过程。首条有限速率请求也会等待它的第一个计划间隔，不必在 t=0。
- 调度等待用 time.time，单请求/主轮计时用 perf_counter。真实事件循环落后时只在仍需等待时 sleep，不保证实际发出时刻严格等于计划时刻。

主轮 duration 从建立 tasks 前的 perf_counter 开始，包含到达计划生成/等待、客户端排队、所有任务完成；截止在 gather 完成及进度栏关闭之后。单请求计时在取得 semaphore 后才开始，故**报告的每请求 E2EL 不包含本地 semaphore 等待，但主 duration 包含**。有限 request-rate 与 max-concurrency 合用时，服务端看到的发出率可能低于计划值。

这足以支撑一个清楚的对照设计：固定请求和停止政策后，分别说明“有限到达且无客户端并发瓶颈”与“inf 待发池、最多 C 个活跃 POST”。不要把第二种的 request_rate=inf 当服务器实际无限吞吐。本次没有生成到达时间表、抽随机数或求吞吐。

出处：[到达计划](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/serve.py#L395)、[semaphore 与主计时](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/serve.py#L969)。

## 7. 预热、准备请求和没有计入主轮的工作

Python CLI 默认 ready-check-timeout-sec=0、num-warmups=0。benchmark 函数签名里 ready check 默认 600，但 main 明确传 CLI 值；不能因此误写默认会发一条测试问题。

若启用 ready check，`wait_for_endpoint` 重复调用完整生成 request_func，使用**输入集首条**，不是 GET /health。成功就返回，失败可重试；每轮检查自己的 deadline，但 await request_func 没被该剩余时间强制包住，因此该参数不能简单当所有单次等待的硬截止。默认 session 的 aiohttp total timeout 为 **6 小时**；不要与 1310 socket 操作 30 秒混为一谈。

num_warmups>0 也重复使用首条，受自己的并发 semaphore 约束；gather 的输出被丢弃，日志“Warmup run completed”不单独证明每条都成功。这些请求会影响连接、前缀缓存、编译/加载状态，但在主 benchmark_start_time 之前，不在主 duration 中。它们的实际成本必须另记。

benchmark 还在主轮前后各调用两个 `/metrics` helper，即通常共四次 GET；不因为模型没有推测/扩散特性就完全跳过请求。它们在主 duration 外。明确给 model 可跳过自动 GET /v1/models；本轮 custom 路径不走 random/prefix_repetition 的 tokenizer 对齐请求。profile、probe_request_rate、timeline/数据图均应在最小设计中关闭，不额外制造模型请求或混入本章预算。

源码中的 session 可复用，不保证服务端所有缓存冷/热条件；没有取得真实服务状态就不能填“纯冷启动”“稳定热态”。不展开全部缓存清空 API 或另设性能扫描。

## 8. 结果保存了什么，缺什么

`--save-result --save-detailed` 才会保留逐请求数组。普通结果含 duration、completed/failed、输入输出总量、吞吐；detailed 加 input_lens、output_lens、ttfts、itls、start_times、generated_texts、errors。选择 `--percentile-metrics ttft,tpot,itl,e2el --metric-percentiles 50,95` 可要求所列分位数；少量样本只能教学查看，不能被写成可靠尾部容量估计。

即使 detailed，也**不等于完整原始请求审计包**：没有逐请求 latency 数组、finish_reason、DONE 状态、完整 SSE/HTTP 原体、完整原始输入/messages，也没有完整每请求 success 数组。异常发生时 generated_text 在函数退出前可能尚未赋给输出对象，不能说所有失败前的部分文本都完整保留。工具创建 timeline 时用 ttft+sum(itl) 重建 latency，它可能与包含末尾 usage 的 output.latency 不同；本章不采用该图反推独立精确 E2EL。

JSON 配置部分保存 backend/model/tokenizer/num_prompts、到达率/并发和用户 metadata，不自动绑定全部输入文件 SHA、模型/模板版本、环境/驱动、服务 flag、sampling extra_body、warmup 与完整原始输入。后续实验必须另存这些条件。metadata 是用户字段，不可当成已经自动查证的硬件或源码身份。

保存时采用 mode="w"，并非拒覆盖；result-dir 会 exist_ok 创建。课程应先创建唯一的新尝试目录再指定 result-filename，避免旧结果被覆盖。result 保存发生在 benchmark 返回之后，不能保证异常中断前的所有数组已经落盘。本轮不修改上游，也不再为它建立通用保存系统。

额外 PyTorch 格式的转换入口在环境变量未设置时返回空，不应把它当默认第二份完整明细。本轮仅读该 helper 入口第 1–55 行，未读取/承诺其余转换字段或写盘实现。

出处：[主结果数组](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/serve.py#L1271)、[配置与保存](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/benchmarks/serve.py#L2225)。

## 9. 交给 1311 的最小设计与停止点

建议主线仍采用本书同一份 system+user messages、固定模型目录/模板和 1310 的严格终态规则，再事前确定少量请求集、质量答案准则、到达/并发与资源记录。vLLM bench 作为**同版本工具定义的对照阅读**，无须硬改到与 Lab80 完全同语义。

若正文给读者该工具的可选设计，可先限一轮固定 **6 条**原创短请求、每条输出预算至多 **128**、文件顺序不变、无 oversample、无 ready/warmup/probe/profile、明确 custom/openai-chat/skip-chat-template、一个服务别名、相同非 thinking 参数；这些只是待作者事前选定的预算建议，**不是已经获准或执行的实验**。有限到达方案可用正固定 rate 与 burstiness=inf 避免为教学引入随机时间表；并发对照另固定 C，不同时扫许多配置。原 1310 messages 若需严格相同，使用本书客户端主线，不能冒称上述 custom 单 user 路径就是同请求。

后续仍待章节设计者明确：

- 哪份请求集及答案标准、多少重复、预热是否另有预算、冷/热缓存证据；本次不创建文件或评价生成质量。
- 单请求完整等待与客户端排队各记哪些时钟；如何报告工具宽松 success 与严格完成的区别。
- 生成 seed 与采样政策、输出长度/停止规则，以及质量集是否与性能负载分开。已读客户端 seed/shuffle 不证明服务器确定性。
- 所选已安装环境是否包含 custom 所需 pandas 和实际可用 tokenizer；本次未安装、未执行 resolver。
- 实际请求次数、失败/中断保存、原始结果与资源采样操作；CPU/Apple/GPU 的方案比较必须保留其模型格式/精度差异。

已按 root 收口要求停止扩大来源。未读所有 datasets、其它 endpoint、Rust bench、plot、aiohttp 内部、服务端调度/采样或 benchmark 所引论文；不以本轮部分函数阅读补写它们的全文状态。当前没有新成绩，所有“可能误读”的例子均来自静态分支与既定协议定义，不是执行反例。

## 10. 获取与工具范围

官方 GitHub 目录页通过 web 工具一次访问失败，随后只取得观察到的固定 raw 路径。曾按旧模块形状探测 `vllm/benchmarks/datasets.py` 返回 404；真实路径由 datasets/__init__.py 确认是 datasets/datasets.py。并行下载时 endpoint 文件已成功保存，另一文件 404 导致汇总中断；随后只恢复已存 endpoint 的身份，没有重复下载。初次 Windows rg 通配路径报错，改用 `--glob` 后继续；一次批量旧笔记输出截断，未把截断部分登记为新全文阅读。

这些都是资料定位/获取问题，没有执行上游程序、服务、模型或采样，也没有为获得通过次数重新运行任何实验。8 份新源码缓存保持固定字节；原有来源与课程未修改。最终本笔记、reading.jsonl 与 manifest 交接后停止写入。

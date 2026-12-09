# Lab80：把一次请求从开始记到结束

这个客户端一次只问一个问题，把发出的JSON、响应头、收到的响应体和结果状态存进一个新目录。回答中途断了，也能留下已经收到的内容。

它使用Python 3.12标准库，目标固定为本机`127.0.0.1:8000`的Chat Completions接口。它不下载模型、不启动服务，也没有自动重试或断线重连。先按课程服务章启动固定vLLM与Qwen3原模型，再在另一个终端运行下面的命令。客户端不是完整SDK，练习范围是n=1、普通文字、关闭thinking、没有工具调用。

## 发一条普通请求

下面命令都在本项目根目录执行。`request.json`里是与本地部署章相同的梯度问题；服务别名为`llm0-qwen3-06b`，最多生成128 token。

```bash
python -X utf8 labs/80-model-service/client.py --request labs/80-model-service/request.json --out labs/runs/model-service/nonstream-01
```

一个输出目录只放一次尝试。目录已存在时，脚本会停止；要重新尝试，就换成`nonstream-02`，不要把前一次失败删掉。

| 文件 | 保存什么 |
|---|---|
| request.json | 这次真正提交的JSON，包括stream开关 |
| response-headers.json | 服务返回的HTTP响应头；连接失败时可能没有此文件 |
| response.body | HTTP库交给客户端的响应体字节；已去掉HTTP分块传输包装，不是网络抓包 |
| answer.txt | 已经解析出的文本，可能是不完整的回答 |
| result.json | HTTP状态、响应ID、停止原因、usage、错误、客户端计时和响应体校验值 |

每次客户端都会生成一个新的`X-Request-Id`。服务启动时开启相应响应头选项，便于对照日志；请求ID不能让重发变成原请求的续接，也不是幂等保证。

## 换成边生成边显示

```bash
python -X utf8 labs/80-model-service/client.py --request labs/80-model-service/request.json --stream --out labs/runs/model-service/stream-01
```

`--stream`会设置`stream=true`及`stream_options.include_usage=true`。原始请求中的`top_k`、`min_p`、`chat_template_kwargs`直接位于JSON顶层；这里没有SDK的`extra_body`外壳。

流中的一个data事件可能只有角色、含一段文字、带停止原因，或者只有usage。程序先接好UTF-8与SSE事件，再合并文字；不会把一次网络读取或一个content片段算成一个token。默认接收体最多1MiB，这是本客户端的字节限额，和模型输出token预算是两项设置。

| status | 含义 |
|---|---|
| completed_stop | 收到正常停止信息；流式还收到DONE，且未观察到错误 |
| completed_length | 协议结束，但达到了生成长度预算；答案可能没写完 |
| incomplete | 缺少终止信息，或出现本练习没有采用的终态 |
| server_error | 响应体中收到服务端error；即使后面有DONE也保留错误 |
| http_error | HTTP状态不是200；原始错误体在response.body |
| client_stopped / client_interrupted | 达到本地停止条件，或用户按Ctrl+C |
| client_error | 超时、断流、解析或其他已捕获的客户端错误 |

前两类返回退出码0，只说明这次协议读取结束，不证明答案正确。其余状态返回1。usage缺少时，`missing_usage=true`，不会拿字符数补成token数。非流式和流式的采样请求相同，也不要求两次答案逐字相同。

## 主动停一次

```bash
python -X utf8 labs/80-model-service/client.py --request labs/80-model-service/request.json --stream --stop-after-content-events 1 --out labs/runs/model-service/stopped-01
```

收到第一个非空content事件后，客户端关闭响应与连接。这个事件可能含多个字；底层一次读取也可能已经收到了后面的事件，所以`response.body`有时比`answer.txt`走得更远。客户端停止时，服务器可能仍在处理，也可能已经算完，不能凭本地状态认定GPU工作立即停止或KV已经回收。`server_cleanup_observed=false`专门保留这个边界。

`--timeout 30`表示阻塞socket操作的等待限额，不是整个答案最多30秒。保活注释或持续收到数据可能让连接维持更久。需要停止本次客户端时按Ctrl+C；不要为了结束一条请求随手杀掉整个服务。

`client_headers_seconds`、`client_first_content_seconds`和`client_elapsed_seconds`来自同一个客户端时钟。首个content是客户端解析到第一段非空文字的时刻；它不是引擎TTFT。写文件、终端显示和网络都可能影响这些值，不能直接把一次练习当成吞吐基准。

## 不运行模型也能检查什么

`test_client.py`的中文片段、token计数和错误都是人工构造的协议样例。它检查UTF-8分片、事件边界、终止原因、错误后DONE、部分结果留存及关闭连接对象，不提供模型质量或速度结果。

```bash
python -X utf8 -m unittest discover -s labs/80-model-service -p test_client.py -v
```

另开一组测试，实际通过本机回环端口传送人工数据。

```bash
python -X utf8 -m unittest discover -s labs/80-model-service -p test_loopback.py -v
```

测试会临时申请端口并关闭服务。重点对比 `test_done_but_one_byte_short` 和 `test_done_but_missing_zero_chunk`。两者都能读到完整的 Chat 结束标记，前者少了声明的字节，后者少了 HTTP 分块终点。客户端应保存已经读到的文字并报告 `client_error`。正常接收时会读到 HTTP 正文结束，主动停读则按指定条件提前退出。

## 连接自己的服务

启动正文指定的 vLLM 服务后，先核对版本、健康状态和模型名，再运行前面的提问命令。

```bash
python -X utf8 labs/80-model-service/probe.py --out labs/runs/model-service/readiness-01
```

`records.json` 中三项都要通过。若有错误，先查对应的 `body-序号.bin` 和服务日志。加 `--metrics` 并换用新目录只会采集一次指标。探针与客户端都接受 `--port`，默认 8000。每次都用新目录。`labs/runs/` 在仓库里被忽略，请另存需要保留的记录。

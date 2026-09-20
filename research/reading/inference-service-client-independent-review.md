# Lab80：独立有限静态审查

2026-09-21，独立代理审查。全文读取客户端、测试、固定请求、README、设计和作者记录；只检查本次 n=1、普通文字、关闭 thinking、无工具调用的协议范围。没有执行或导入客户端、测试、服务或网络调用，也没有追加 fixture、validator 或其他执行。

初审结论：有一项需修订的非流式响应检查不一致。其余已读路径没有发现需要扩大任务的阻塞问题。应修复该项后再由主任务执行原定一轮七项测试；本记录不是测试通过证明。

## 初审文件身份

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| labs/80-model-service/client.py | 12702 | bc122fdfcfca05655ffcf032d0cf80f5d7fd7e43dc67b4b49ce3570c1897ce31 |
| labs/80-model-service/test_client.py | 6408 | 210d4055d58fbfa6d7ef95f5549015e494b48da13de5d291cd9daa2f1a0f4741 |
| labs/80-model-service/request.json | 500 | 270b8d6620b10f0bcd8d591fea50bcfcf756b469bfa21a1c9889e788b0d82ce4 |
| labs/80-model-service/README.md | 5345 | a0d49abbd971c26e56a486d2d9df97109ceb18002be2e0671999cc954019a2cf |
| research/reading/inference-service-client-design.md | 5999 | e1dd33e8b0cf64c1f1689e7cd8e7cba04e361aec86896363d95f8b36f4cf7495 |
| research/reading/inference-service-client-author-note.md | 2899 | bf54ab082a5388d79ad030223528eecc8143a817db93ea210767c11e881d970e |

以下行号对应这个初审版本；主任务若修订，后续定点复核另记身份，不覆盖初审事实。

## 1. 需要修订的事实

**非流式响应可以在缺少身份或 usage 类型不合时被判完成。** `client.py:150–172` 的 nonstream_result 只读取 id、model 与 usage，未验证前两者为非空字符串、usage 为对象或 null。只要 choices/message/content 与 stop/length 符合目前条件，缺少 id/model，或者把 usage 写成字符串，也能返回 completed_stop/completed_length；run:276 随后返回退出码 0。流式 accept:97–109 已经做了相应身份与 usage 类型检查，两条路径不一致。

此外，非流式 :154–155 只看到 error 键就采用其值；流式 :92–95 会先要求 error 为对象。建议对非流式补同样的最小 envelope、身份和 usage 类型校验。这里只要求已有协议字段的结构，不扩成完整 OpenAI schema 验证器，也不要求验证每个 usage 数值的真实性。

建议在已有 `test_nonstream_length_and_error` 方法中补缺身份、空身份、非对象 usage/error 的断言，保持七个测试方法。无需新增网络替身或更多服务场景。问题与行号已在首次测试前发给主任务；本代理没有修改代码或运行反例。

## 2. SSE 解析与状态合同

`sse_events:25–67` 使用严格的增量 UTF-8-sig 解码器，允许字符横跨任意收到的 bytes 块，并仅处理流开头的 BOM。after_cr 区分 CRLF 与单独 CR；LF 也能结束行。冒号注释不产生数据；字段冒号后只移除一个 ASCII 空格；多个 data 行以换行连接；空行才分派，EOF 不会人为补一条空行。

它保留 event 字段，ChatStream 拒绝非 message 命名事件；id/retry 不用于恢复或重试。范围声明与实现一致：这不是浏览器 EventSource 的完整重连、错误替换与历史 ID 行为。

ChatStream.accept:81–137 对普通事件要求对象、稳定 id/model、列表 choices 与一个 index=0 choice。角色空块或 content=null 贡献空字符串；收到的 content 先接入文本，再记录同一事件的 finish_reason，保留最终块中可能存在的最后一段文字。非空 reasoning/tool_calls 明确拒绝，符合本实验的文本路径。它只验证本实验用到的结构，并未声称穷尽全部聊天字段约束。

usage 可在 choices 为空时独立保存。收到 error 后保留错误，后续 DONE 也不会把 server_error 变成成功。只有 done 且 finish_reason 为 stop/length 时，status 才是对应完成状态；只有 DONE、没有结束空行或没有相应停止原因都不算成功。缺少 usage 单独标记，不从字符数或内容片段数伪造计数。run 收到 DONE 后停止读事件，这是本实验采用的终止点，不声称检查了 DONE 后远端可能继续发送的全部字节。

## 3. 收到的字节、已解析文本与主动停止

run:192–195 先独占创建新输出目录，再保存实际提交的 JSON。已有目录失败发生在创建 HTTPConnection 之前。一个 run 只调用一次 connection.request，没有循环重发、自动重连或跳转到另一个目标；目标固定回环地址，端口可配置。

读取函数 :216–228 的单次 read1 大小是 `min(4096, MAX_BYTES-total+1)`，最多多观察一个字节来确认超过总限额。先把允许范围内的前缀写入 response.body，再累计并判断超限。因此保存的文件不会超过 1 MiB；刚好达到上限后，下一次最多探读一字节。解析器还有独立字节上限，但不能把解析器测试等同于真实 HTTP 读取上限已经跑过。

HTTP 库返回空块时，如果尚有明确、非零 Content-Length 剩余，代码报提前结束。chunked 传输的解析和底层 timeout 属于标准库，本次没有网络或该实现的运行验证。response.body 是 HTTP 库交给本代码的 body 字节，不包含 TCP/HTTP framing；README 对此表述准确。

主动停止按非空 content 事件数计数，既不是 token 数，也不是网络 read 次数。由于 read1 可以先交回多个事件，原始 body 可比已消费并显示的文本更长。测试 6 的内存替身一次返回整个 STREAM，故预期原体完整而 answer 只含第一段中文；这不证明服务器中止生成，更不证明 GPU/KV 已清理。`server_cleanup_observed=false` 保留了这个界限。

## 4. HTTP 错误、异常保存、关闭和退出码

非 200 响应先在限额内保存原始 body，再记 http_error；错误 JSON 的细节保留在 response.body，没有伪装成正常聊天 completion。若读取错误体本身发生超限或断流，记录会是 client_error，同时已经保存的 http_status、响应头和 body 前缀仍留着。

流式 200 要求 text/event-stream。严格解码、JSON 解析、ProtocolError 与所捕获的 OSError/http.client.HTTPException 都进入客户端错误路径，并把 ChatStream 中已解析的文字写入记录；KeyboardInterrupt 单列 client_interrupted。超时不是客户端总时限，README 明确说明 socket 操作等待限额与保活延长连接存续的区别。

正常结束、主动停止和这些已捕获异常都会进入 finally，按顺序关闭 response（若已创建）和 connection，并写 elapsed、保存 body 的字节数/SHA、answer 与 result。它保留的是已经解析出的文字以及实际到手的 body；不承诺从非法字节或半个 JSON 中恢复尚未解析的文字。

这不是抗任意进程终止或文件系统故障的持久化系统。目录创建、请求文件写入发生在发请求前；磁盘写入或 finally 自身失败不属于这七项测试覆盖。无需为本次新手客户端扩成生产恢复框架，记录范围即可。

完成 stop 与完成 length 返回 0；后者仅表示协议收完但生成到长度预算，不能称问题答完整。其余返回 1。参数/路径在发送前校验失败可能由 Python/argparse 退出而没有一次请求记录，这不构成已发请求被丢失。

## 5. 尚未执行的七项测试究竟检查什么

| 测试方法 | 实际人工样例与断言范围 |
|---|---|
| test_utf8_arbitrary_cuts_and_final_delta | 相同完整 STREAM 一块和逐字节切分结果相等；中文、结束块文本、两次内容事件、独立 usage 与 completed_stop |
| test_sse_lines_bom_empty_multiline_and_eof | 分片 BOM、CRLF/CR/LF、注释、忽略 id/retry、多 data、一空格、空 data 与 EOF 半事件 |
| test_done_does_not_prove_success | 单独 DONE、DONE 缺结束空行不成功；error 后 DONE 保留 server_error 和前文 |
| test_invalid_bytes_json_identity_and_limit | 非法 UTF-8、坏 JSON、解析器极小字节限额、流中 model 改变报错 |
| test_nonstream_length_and_error | 初版只断言非流式 length 与 error 分类；本次建议在原方法内补上述结构拒绝断言 |
| test_local_stop_preserves_prefix_and_closes_no_retry | 第一个非空内容事件后停止，保存文本/收到的原体，关闭两个替身；同路径再调用在建连接前失败 |
| test_stream_parse_failure_still_records_and_closes | 已收到一个中文事件后 JSON 出错，记录前文、错误类型、关闭状态，只有一次替身 request |

这些测试方法目前均未由本代理执行。两项 run 测试通过 patch 替换 HTTPConnection，分别只登记一次内存 request 调用；它们不产生 HTTP 流量。其余测试直接处理人工字节或 JSON，没有服务。标准输出在 run 测试中捕获，临时目录退出时清理；局部时钟值不作为模型性能结果。

测试文件中的 USAGE、中文片段、fixture model/id 和错误都是人工设定，注释、README 和作者记录对此一致。它们未覆盖真实 HTTP 状态错误往返、真实 socket timeout、服务器断连清理、所有响应 schema、安装、模型能力或吞吐；不应在一轮测试通过后把这些范围写成已验证。

本次仅新增本审查文件；没有改动客户端、测试、请求、设计、作者记录、正文或 Git。主任务仍需先处理第 1 节问题，再执行已经约定的一轮测试。

## 6. 最小修订后的定点复核

2026-09-21，收到主任务修订后，仅复读 `client.py:150–179` 的 nonstream_result，以及 `test_client.py:112–125` 的原测试方法；核对实际文件字节与 SHA，没有重新执行任何路径或扩大审查。

| 文件 | 修订后字节 | SHA-256 |
|---|---:|---|
| labs/80-model-service/client.py | 13122 | dfd38d34eb6473bb0a9ce759c5032ba83617315ca00c96b32c95b8c540a8e45a |
| labs/80-model-service/test_client.py | 6832 | d1bdc728f9b55f41b8a26781006312f4b942a194c487ffab066f53bf188bc9d8 |

第 1 节问题已经在静态层面闭合：error 存在时先要求对象（154–157），正常响应先要求 id/model 为非空字符串（158–160），非 null usage 必须为对象（161–162），之后才进入 choices 与完成状态判断。缺字段时短路条件不会进一步索引不存在的字段。这些检查与本实验的流式最小结构要求一致。

原 `test_nonstream_length_and_error` 内新增四种拒绝断言：缺 id、缺 model、usage 为字符串、error 为 null；仍保留正常 length 与错误对象的原断言，没有增加测试方法或网络替身。空字符串身份由代码条件直接覆盖，本次没有要求另开更多 fixture。测试总数仍是七个方法。

最终静态结论：本次发现的阻塞已修正，可以交由主任务执行原定一轮七项测试。**截至本定点复核，本代理未运行测试，不能写成七项已通过；没有真实服务、网络或模型执行。** 初审身份、缺陷与建议保留在前文，以上修订结论取代初审中的“待修订”状态。

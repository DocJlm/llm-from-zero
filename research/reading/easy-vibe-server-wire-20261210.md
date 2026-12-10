# 改了姓名，报文长度跟着变了吗

这次只读固定快照的片段。[HTTP 四版笔记](easy-vibe-server-http-protocol-20261210.jsonl)、[请求链路七版](easy-vibe-server-request-journey-20261210.jsonl)和[序列化四版](easy-vibe-server-serialization-20261210.jsonl)分别列出所读内容。另做了三项小检查，原始材料仍在本地。[脚本](easy-vibe-server-wire-20261210.py)只把上游示例当数据读取，[结果](easy-vibe-server-wire-20261210.json)记录了哈希与版本。复跑需要本地固定快照、Python 和 Node.js。

```powershell
python -B -X utf8 research/reading/easy-vibe-server-wire-20261210.py
```

## 从正文算回请求头

把相邻的请求头与 JSON 当成一组，响应头与 JSON 当成另一组。上游没给实际抓包，以下只检验这种拼法。四版的头分别写 45 和 156。按 [RFC 9110 第 8.6 节](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.6)，这里检查有正文、未另做内容编码的消息时，要数内容的字节。先保留示例缩进，行间用 LF，最后一个右花括号后没有换行。再把同一对象按原字段顺序写成紧凑 JSON，不转义非 ASCII 字符。两种都转为 UTF-8。

| 版本 | 请求字节，原排版与紧凑版 | 响应字节，原排版与紧凑版 |
|---|---|---|
| 日 | 55、46 | 68、44 |
| 韩 | 56、47 | 71、47 |
| 阿、越 | 57、48 | 68、44 |

两种写法都对不上相邻的长度头。日文和韩文还改了姓名和邮箱。教学时可以让一份编码结果同时供长度计算和实际发送使用，避免手抄一个常数。[本书模型服务一节](../../docs/zh-cn/course/13-inference-deployment/model-service.md)另有声明 501 字节而只送达 500 字节的反例。那一节讨论接收端遇到不完整消息时怎么办。本次没有把上游示意报文送入网络。

问答段的幂等定义还需要限定范围。判断重复请求时要看在服务器上产生的预期效果，资源变化时响应可以不同，见 [RFC 9110 第 9.2.2 节](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)。HTTP/1.1 允许在收到前一条响应前发出下一条请求，对应响应仍要按请求顺序发送，见 [RFC 9112 第 9.3.2 节](https://www.rfc-editor.org/rfc/rfc9112.html#section-9.3.2)。协议允许的行为与某个客户端实际采用的策略要分开。

## 同一行 JSON，压完变大了

七版请求链路展示的单行响应正文哈希相同，旁边标有 gzip。取这 42 个字节，按级别 6 单独压成一个 gzip 数据流，得到 57 字节，解压后原样恢复。这里只测这条短样例，不含 HTTP 头。不能据此推断一个 100 KB 文档的压缩率或端到端延迟。

## 看替换函数收到什么

自编 Node 样本里放了日期、集合、映射和两个引用同一对象的字段。序列化日期时，替换函数拿到的已经是字符串，判断它是否为日期实例得到假。集合和映射按默认规则各得到一个空对象，见 [MDN 的 JSON.stringify 说明](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/JSON/stringify)。两条属性指向同一对象，路径都不会回到根。默认序列化保留两条路径，一旦过滤所有曾访问过的对象，第二条路径就丢了。用这个输入可以区分共享引用与循环引用。没有运行上游拼接代码、测吞吐量或询问模型。

# Lab80：作者检查与执行预算

2026-09-21，root。初版路径为`labs/80-model-service/`，当前只完成代码、请求清单、静态AST与JSON解析；尚未进行单元测试，也未发送真实HTTP请求。研究依据及严格UTF-8、EOF、超时合同见inference-service-client-design.md。

## 首次静态身份

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| client.py | 12702 | bc122fdfcfca05655ffcf032d0cf80f5d7fd7e43dc67b4b49ce3570c1897ce31 |
| test_client.py | 6408 | 210d4055d58fbfa6d7ef95f5549015e494b48da13de5d291cd9daa2f1a0f4741 |
| request.json | 500 | 270b8d6620b10f0bcd8d591fea50bcfcf756b469bfa21a1c9889e788b0d82ce4 |

采用请求与1309同一梯度问题、非thinking采样参数，输出预算128；这个变化是1310教学配置，不把1309的256或入口草拟64当成同一次实验。用户未来执行客户端每次只发一请求；源码不会自己运行模型。

## 一轮预定测试

独立静态审查后运行一次`python -m unittest discover -s labs/80-model-service -p test_client.py -v`。七个测试方法如下：

1. 同一人工流整块/逐字节两种切分，比较恢复中文、终止块中的最后文本、两次非空content事件与独立usage。
2. BOM分片、CRLF/CR/LF、注释、id/retry忽略、多data、一个ASCII空格、空data与EOF半事件。
3. 单独DONE、缺结束空行、error后DONE，均不能判成功；已收到文本保留。
4. 非法UTF-8、非法JSON、极小字节限额、流中身份变化成为明确错误。
5. 非流式length与error，length是协议完成而非答案质量成功。
6. 以内存FakeResponse/FakeConnection替代HTTPConnection的一次`run`：首个非空content后停止，保留文本、记录原始收到体，关闭两个对象，不重试；同输出目录再次调用在创建连接前失败。
7. 另一次内存替身`run`：收到一段人工文本后JSON错误，仍保留记录和关闭两个对象。

真实网络、socket、服务、模型、权重、torch/vLLM import、sleep、性能测试、旧Lab执行均为0。只有两个HTTP替身会登记request调用，每个一次；它们不产生HTTP流量。临时目录自动清理，标准输出被捕获；所测计时只是调用代码产生的本地值，不作为实测性能保存或引用。

主动停止测试的FakeResponse一次交回整个短STREAM，所以保存body包含比已经解析显示更多的事件。这正好检验“已收字节”和“已消费事件”不能混为一谈；不将它作为服务器确实被取消的证据。原始fixture内的文字和usage都是人工设定，源码注释明确标记。

测试范围不覆盖真实TCP、HTTP chunking实现、CUDA安装、服务端取消/KV释放或实际生成质量；这些有固定来源和完整读者设计，但不能由内存替身测试推出已运行通过。最终结果在实际运行后追加，不预写成功。

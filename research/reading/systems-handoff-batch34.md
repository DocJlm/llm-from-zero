# 系统应用组第34批交接

2026-09-19。新增20条：16篇独立正文、3份完整Notebook、1份依赖清单。累计1050条记录/363篇独立全文；2750份下载文件SHA256核验通过。余1967项（P1 275/P2 1183/P3 509）；图片、widget和外部未固定框架仍有明确缺口。

- self01–04：ChatGLM Pipeline、BGE训练和C-MTEB Notebook、ChatGLM requirements。BGE两个训练图及一个评测图已看像素。
- self05–06：ERNIE 0.3B文章/Notebook，Gemma和Gemma2各四篇/Notebook。
- self07：GLM4 API、LangChain、Web、vLLM四篇。

BGE训练循环用341样本/batch80/累积2，每轮5个microbatch仅2次更新；缺少尾批flush和epoch清梯度导致下一轮首更新混入上轮21样本，最后尾批被丢弃。独立标准库控制流核算已执行，保存在systems-bge-loop-audit.py/.json/.md；没有运行Torch或上游训练。缓存history写在追加eval之前，磁盘少最后一次评测。in-batch negatives也不会因普通梯度累积自动翻倍。

Gemma一代LoRA代码中mask比ids多一位，Gemma2已不同、长度一致。Gemma2 Notebook只存196/2796步、0.21/3epoch，不能写已完成三轮。ERNIE Notebook同一单元存两组不一致日志，不能归于同一次实验。BGE作者保留T2Retrieval退化结果可用于讲领域适配代价，但不代表完整C-MTEB；模型其实是双塔embedding，不是标题所称reranker。

GLM4 API正文model.chat与尾部“已替换generate”提示冲突；vLLM部署多行客户端代码粘连、依赖版本相互覆盖，配套benchmark将下一批阅读全文确认token吞吐口径。资源/速度数值均只记录作者设置与报告，不是本次复测。

下一批继续GLM4配套benchmark和LoRA正文/Notebook，推进GLM多模态及剩余self-llm材料。没有执行模型、云服务、上游脚本或网站改动。

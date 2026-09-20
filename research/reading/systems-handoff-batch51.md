# Systems reading checkpoint 51

新增28：AMD十二全文、Ascend四全文、三个支持索引，七原图和两张字节重复图。累计1423记录/546独立全文，2849下载SHA通过；剩1673（P1=56/P2=1118/P3=499）。本批systems-batch51-self01/02/03.jsonl；正文对照systems-qwen-ascend-copy-evidence.json。

本书可用结论与边界：
- Qwen3.6-35B-A3B Ascend文和旧Qwen3-8B文章的生成文本、请求id、created、usage全部复用；最终响应model仍Qwen3-8B。两张启动/吞吐图字节完全相同，SHA5ecaf9932190/fb67703d44c3。因此21—30token/s图不能证明新35B运行。原文字已全部读完，本地diff仅辅助证据，未执行模型。
- MindIE三关键配置原图已看：单卡/worldSize1、总序列8192、输入8192、maxIterTimes512，对应正文512token finish_reason=length中途截断。配置并发200不等达到并发吞吐；shm512g不等模型内存要求。
- SGLang启30000但Python写3000；原图成功说明作者某请求成功，不证明文中脚本完全一致。think在content而reasoning_tokens0，解析字段不能直接当真实思考token计数。max_running3186为配置，不是并发压测结果。
- AMD教程区分pip Torch2.11与容器2.10值得借鉴；后续7.1.0/准备7.13-preview存在版本漂移，latest不可当复现锁。Qwen3.5原始curl把SDK extra_body原样嵌入JSON，协议疑点留固定版本核查；本批未做外部产品审计。
- llama.cpp Qwen3.5下载HF/blob页面且UD-Q4_K_XL命名，加载另一q4_k_m文件；Gemmactx命令8192但结果写4096。Ollama eval_duration解码时间、curl墙钟端到端、llama timings不能混为同一速度。
- Gemma4综述的PLE/KV共享/大小款音频支持是教程转述，未当原报告核实。Codeforces ELO比值不是能力倍数；有效/激活参数小也不意味着全权重内存小。图片输入示例不能证明音频/视频后端可用。
- 云平台文保留持久化目录、缓存、检查点校验的教学观察；MuJoCo与UI/活动内容不进入本书、不扩外部调查。

self-llm优先正文/Notebook队列当前清空，但其余配套源码、图片仍未全读；全部分组P1尚56项，多为译文/Agent项目NB。无上游执行、GPU/API或网站改动。继续相关Agent Notebook与配套代码、翻译差异。

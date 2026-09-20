# Systems / apps 第七批交接

日期：2026-09-19。新增61份实际全文记录，其中22篇独立正文、36份代码/配置/指南，1篇上游未完成草稿与2篇仅标题提纲（后两者为non_tutorial），不是61篇完整教程。累计330份记录、125篇独立正文。2645份已下载文件SHA256通过。没有执行上游脚本、训练、API或性能测量。

## 阅读范围

systems-batch07-code01/02/03/04.jsonl覆盖旅行与研究前端三个主要Vue组件、赛博小镇后端、Godot核心脚本和CodeReview教学Notebook/代码；agents15/16.jsonl覆盖赛博小镇与毕业项目；deploy01/02/03.jsonl覆盖量化、蒸馏、剪枝、LoRA草稿、模型保存格式、张量并行、推理指标与缓存/分页/FlashAttention。

Hello Agents第一至十六章主线正文现已读完，不能据此称整个仓库读完：社区案例、若干辅助源码、图片和外链仍在队列。第15章真实源码具有停止/取消与NPC→玩家嵌套关系数据，不能沿用正文的旧实现批评；但记忆检索缺玩家过滤、共享历史未清理、API缺玩家标识、同步调用阻塞异步路由等问题需要原创课程主动补齐。

## 影响课程的具体问题

- llm-deploy量化章节把SmoothQuant写成平滑正则/微调、GPTQ与QAT混用，CNN例子不实现LLM.int8。systems-quantization-crosscheck.md保留逐段与原论文摘要映射，摘要核对不计全文。
- LoRA草稿把原权重低秩分解与低秩增量更新混淆，DoRA解释也不符摘要。chapter4_1尚含未画图标记，4_2/4_3只有目录，均不计完整独立教程。
- checkpoint扩展名不能证明保存了优化器/RNG/数据进度；ONNX checker通过也不能证明数值、任务或动态形状等价。
- KV cache存的是逐层激活，减少计算却增加存储；PagedAttention的4%不是单请求碎片上界；语义相似前缀不能共享KV。
- FlashAttention chapter10_3第13行Q/K/V形状错误，第39行在线softmax合并遗漏第二块缩放；原创课程须以两块小矩阵验证。其计算量仍是密集注意力的二次量级，主要减少HBM读写。
- TTFT/TPOT总时延应TTFT+(N−1)TPOT，单请求token/latency不能冒充系统并发TPS。历史H100实验不能作现行硬件保证。

## 未完成与下一步

2673条续读队列仍存，图片像素与PDF/外链正文未完成。下一批接续llm-deploy部署框架、性能优化与相关Notebook，再进入llm-universe和start-mllm主要正文。所有实际范围、具体观察和疑点以逐篇JSONL为准。

# Systems reading checkpoint 39

新增20条：11篇独立全文、1份27单元NB、1辅助README、1重复源码映射、6张日志图实际审读。累计1157记录/430独立全文；2775下载SHA全过，队列1884（P1=197/P2=1179/P3=508）。全部研究仍未完。

路径：systems-batch39-self01..02.jsonl；systems-kimivl-code-map.json保存全文代码diff和SHA。范围：Kimi-K2.5 vLLM/SGLang、Kimi-VL应用/README/后端映射、Llama3全部4MD+NB、Llama3.1前4MD。

对本书的价值：
- 系统与资源：Kimi SGLang原图81398MiB实际79.4902GiB，正文81.4G口径不准；各TP加载8714–8748秒非整体ready，安静期P2P/专家排列为作者推断无trace。dtypeBF16不证明所有实际量化权重BF16，模型总参数与8卡72.33G需原quantconfig验证。当前只读图，不伪装本机测量。
- 工具调用：vLLM例用eval模型输出，schema int/str/float非JSONschema标准型；SGLang例JSON+白名单更接近课程需要，但仍只取首工具、无调用时失败。天气是作者API日志，不替其重请求。
- 输出评测：SGLang模型自述200万字、Radix非连续前缀与draft/target共享KV、5–10倍等均未有实验支撑，不作系统原理来源；vLLM日志存在glm不存在404。
- 模板与历史：Llama3 LangChain _call不传history，默认[]持续append user且无assistant，跨实例共享；Web版显式sessionhistory有所不同。EOT encode首token、缺BOS和generation header必须原tokenizer核查。Llama3.1换applytemplate后仍要核二次tokenize是否重复BOS。
- 多模态：Kimi-VL当前image请求只发当前user，持久history不代表多轮视觉记忆；灰图fallback会让模型回答错误替代输入。课程只取模型输入/状态/错误处理知识，不移入UI教程。
- 训练实验：Llama3 NB只有608/699步及60行loss，保存/重载单元没输出，无TrainOutput，不计已完成训练。代码/root/autodl-tmp而保存config/root/model是静态旧状态疑点。

未执行上游、模型、依赖安装、API/GPU。下一批Llama3.1 LoRA NB、o1-like和GGUF，再Llama4等剩余模型。未读界面图和外部框架固定源码继续留队列，不把逐图日志审查扩展为无关UI审计。

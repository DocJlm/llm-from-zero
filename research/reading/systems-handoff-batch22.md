# 第22批：小模型部署与微调正文

2026-09-19，self-llm固定提交 e0fe14a35123f5cab6d32cb9e716b571bf0994cf。20份记录保存 systems-batch22-self01–07.jsonl：17篇独立完整正文、2份完整Notebook、1篇图片为主体暂partial。累计810条、268篇独立完整正文、2734已下载文件SHA均通过；刷新脚本已修正为只计full_text_read独立文章，避免partial计数。

覆盖基础环境4篇、gpt-oss部署/压测/本地工具/LoRA/DPO5篇、MiniCPM5三文一Notebook、Phi3四文一Notebook、Qwen3.5两部署文。静态阅读，不安装或调用模型。

- DPO天气示例把无地点和信息依据的“明天晴朗”设chosen，把不知道设rejected，会教错偏好标准；LoRA篇变量和数据collator、callback顺序也有具体问题。
- MiniCPM5微调明确generation prompt和完整对话think占位差异，解码input与labels的检查点可借鉴；仍需有效label/截断/验证集检查。Notebook无输出，checkpoint-702与网页placeholder有差异。
- Phi3网页缺少实际get_peft_model等步骤且eos_toke拼错，Notebook补足；其融合qkv_proj/gate_up_proj并未被七项Llama target_modules命中。静态参数算术32×8×[(3072+3072)+(8192+3072)]=4456448，正好等上游打印数，支持只注入o_proj/down_proj。不是整个LoRA失败。
- Phi3 API接受history却不使用，LangChain适配器忽略stop/kwargs，Notebook加载cell含无关生成输出，不能当干净顺序运行证据。
- MiniCPM5/Qwen3.5的curl把SDK extra_body当JSON包裹。已定点查官方vLLM Extra Parameters与chat_template_kwargs字段，记录 systems-vllm-request-crosscheck.md；仅文档核对，不声称复现原版本未知字段行为。
- Qwen3.5安装段把NVLIB/TLIB作为未持久化变量写进bashrc，不保证新shell永久可用；CUDA混合wheel、SGLang关闭图像参数仍待固定实现核查。
- 日志加载时间/编译/warmup和采样吞吐分开；不能直接比较vLLM闲时均值6.3与SGLang解码窗口87.62，更不能把它们称本次实测。

继续第23批Qwen3.5 LoRA及Notebook、Qwen3和Phi4剩余主要教学正文。截图、PDF、外链的缺口仍真实保留。

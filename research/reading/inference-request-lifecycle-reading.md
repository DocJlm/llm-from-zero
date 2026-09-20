# 1301 请求生命周期：实际阅读台账

2026-09-21。状态：本轮有限研究已封版，等待根任务接收。以实际文件范围为准；下载完整源码不等于审过全部调用链。此轮不执行任何模型、分词器、生成器或 Lab。

## 先复用已有课程与结果

全文读取：`research/curriculum-inference.md`；现行 0505 `docs/zh-cn/course/05-text-language/sampling.md` 1–283；1002 `docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md` 1–369；`research/reading/language-generation-handoff.md`、`language-generation-primary.md`、`sft-template-primary-reading.md`；`research/manifests/language-generation-primary.json`；Lab23 README。`language-generation-source-records.jsonl` 仅检索相应条目，没有另称全文。

- 0505 已讲自回归与温度/top-k/top-p；1301 应把这些放回完整请求链，避免重推采样算法。
- 1002 已讲消息模板、控制 token、generation prompt 与监督 mask；1301 复用推理输入一侧，不重讲 SFT 标签构造。
- Lab23 `language_generation.py` 92–148 完整读取 `model_logits` 和 `generate`。只有手写条件表与七个完整可见词符，不是训练出的 LM，也不覆盖 byte-level 解码。
- 已保存 `validation/default/report.json`：只读提取 `sampling` 的 base/greedy/filtered/truncated 四份摘要，以及 greedy 的完整四步 trace；本次没有重读或重算所有 PPL/窗口数组。首次尝试整份输出出现截断，不能记作报告全文审读。已有 23 项检查是旧交接的验证结果，本轮未重跑。

## Transformers 固定来源

全部采用 v4.57.6 / `753d61104116eefc8ffc977327b441ee0c8d599f`。本轮路径均在 `.references/inference-request-lifecycle/`，固定原始 URL、字节、SHA 在 `inference-request-lifecycle-sources.json`。下列行号为该快照一基闭区间。

| 文件 | 实际实读范围 | 具体收获与采用边界 |
|---|---|---|
| `chat_templating.md` | 全文 1–227，正文、全部代码与文档自带输出；无图 | messages 是序列化之前的应用结构；模板与模型训练协议配套；`tokenize=True` 避免额外特殊符号；新助手头与继续旧消息互斥。不执行上游权重下载例子，不把文档示例输出当本项目结果。 |
| `llm_tutorial.md` | 全文 1–311，全部代码、表格与示例输出；无图 | 输入 IDs/attention_mask、返回含提示、长度参数、配置继承、左补齐。量化/部署资源链接仅入口未跟读；不采用其中低温必适合思考等任务效果建议，也不把安装大依赖作为1301前提。 |
| `tokenization_utils_base.py` | 完整 `apply_chat_template` 1547–1722、`get_chat_template` 1780–1832、`decode` 4034–4069 | 先选模板、render，再调用 tokenizer 且 `add_special_tokens=False`；默认返回 IDs，`return_dict=True` 才有命名字段；decode 选项传给具体实现。其余 tokenizer 分词/截断内部未审。 |
| `chat_template_utils.py` | 374–565：完整 `_render_with_assistant_indices`、`_compile_jinja_template`、`render_jinja_template`（含嵌套函数） | 模板变量、特殊符号、工具 schema 是渲染输入；continue 是以标记定位并截尾，不是简单删除所有 EOS。未审 Jinja 引擎或 callable→schema 的完整辅助实现；正文采用字典 schema 边界。 |
| `generation_utils.py` | 132–179：完整 mode 映射与 `GenerateDecoderOnlyOutput`；完整 `_get_stopping_criteria` 1311–1347、`_validate_generation_mode` 1508–1552、`_prepare_generated_length` 1648–1702、`_prepare_generation_config` 1704–1809、`_extract_generation_mode_kwargs` 2201–2231、含装饰器的 `generate` 2233–2583、`_has_unfinished_sequences` 2585–2601、`_sample` 2688–2878 | 单路 greedy/sample 同走 `_sample`；参数解析不等于神经网络前向；append→stream→stop 的实际次序；`generate` 有 no_grad 而无 eval 调用。读到其他模式分支的入口不等于读过其实现。 |
| `stopping_criteria.py` | 全文 1–520，包括完整 StopStringCriteria 类与所有辅助方法 | 三种停止判定以及逐行 OR；字符串匹配预处理/末 token 重叠；并非查一串固定 token IDs，也不删 stop 文本。MaxTime/Confidence/validate 也实际读到，但非1301展开主题。共享 docstring 写 `(B,1)`；采用类实际返回 `(B,)`，笔记按实现讲，不照抄形状。 |
| `streamers.py` | 1–230，完整 BaseStreamer、TextStreamer、TextIteratorStreamer，含类示例和全部方法 | 单 batch；提示过滤；缓存解码；换行/CJK/最后空格启发式；正常 end 冲刷；队列可能返回空串，timeout 不等于自动传播生成线程异常。AsyncTextIteratorStreamer 233–318 未读、不采用。 |
| `tokenization_gpt2.py` | 36–60 完整 bytes_to_unicode；75–185 类说明、完整 `__init__`、vocab_size/get_vocab；285–296 ID 映射末段与完整 `_convert_id_to_token`、`convert_tokens_to_string`；187–200 仅顺带看到 BPE 开头 | GPT-2 慢 tokenizer 将 token 符号恢复为 bytes 后统一 UTF-8 decode，默认 errors=replace。仅以此证明“单个 ID 解码不必可拼接”；没有取 GPT-2 词表或模型，未完整读 BPE、fast/Rust 后端，不推广所有 tokenizer 实现。 |

旧 0505 已读 `_sample`、EOS/长度等，本轮是为了串联请求流程重新读；StopStringCriteria、streamer 与 generate 入口为这次补足。旧 1002 已读模板入口，本轮重读采用函数；没有把同段重复计作全项目新增阅读量。

## Unicode 与 PyTorch

- RFC 3629 固定 RFC 文本：只读 §3–4，175–297 行，包含 UTF-8 编码位格式表、解码规则、合法字节语法。未读余节或所引 Unicode 标准，不称全文；用来说明字节块结束不等于码点结束。不是网络服务实现审计。
- PyTorch 2.8 固定 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`：由本任务下的 `torch_mode_source` 子代理限定补读，主研究者全文接收其 `inference-request-lifecycle-pytorch-mode.md`。真实函数行号、字节与结论保留在该笔记；主研究者不冒称自己重新通读了那两份源码。
- 该子代理重读已有 autograd.rst 166–336；新增源码完整读 train/eval、no_grad、inference_mode 与相邻辅助入口。只到 Python/C++ 调用边界，不审 C++ 引擎；所有示例未执行。

## 获取异常与没有采用的入口

浏览工具请求固定 GitHub tree 失败；随后使用官方 raw commit 下载新源，原始字节已保存。浏览器工具另打开了官方 v4.57.1 generation utilities 入口，只看返回开头；它不是所采用版本，也不是全文阅读证据。之后所有采用的 Transformers 事实均以固定 v4.57.6 源码/文档核清。没有顺着浮动最新版或外链扩审。

## 执行与边界

新增模型/分词器调用、采样、训练、权重下载、服务、部署、性能计时、Lab 重跑全部为 0。仅标准库下载/读取/JSON、AST 边界定位与 SHA；纸面例子不冒充函数输出。

未审 beam/辅助/投机生成、custom_generate、cache 各实现、完整 prepare_inputs_for_generation、模型 forward、权重加载、TextGenerationPipeline、异步 streamer、HTTP/SSE、取消/异常完整协议或各家 tokenizer。1301 的主线明确限定单请求、decoder-only、普通单路生成；并发、TTFT、KV、服务接口分别交后续章。

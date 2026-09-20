# Qwen3 首发八型号：固定配置、参数账与模板核查

调查日期：2026-09-19。负责者：read_foundations。这里只完成“首发2025系列的八个命名仓库”的配置/模型卡/分词模板子任务，不代表 Qwen 全家族或 Qwen3 后续版本调查完成。

已先阅读 root 的 `qwen3-primary.md` 作为任务背景。那份35页技术报告的完整阅读属于 root；我没有因此把报告登记为本人已全文读完。

## 版本与获取范围

以下是调查时各首发命名仓库的当前提交，提交日期均为2025-07-26。它们不是首发当天文件的复原，也不是后来带2507后缀的版本。模板历史包含2025-05更新，因此不要写成“2025-04发布当天模板完全如此”。

| 型号 | 固定提交 |
|---|---|
| Qwen3-0.6B | `c1899de289a04d12100db370d81485cdf75e47ca` |
| Qwen3-1.7B | `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` |
| Qwen3-4B | `1cfa9a7208912126459214e8b04321603b3df60c` |
| Qwen3-8B | `b968826d9c46dd6066d109eabc6255188de91218` |
| Qwen3-14B | `40c069824f4251a91eefaf281ebe4c544efd3e18` |
| Qwen3-32B | `9216db5781bf21249d130ec9da846c4624c16137` |
| Qwen3-30B-A3B | `ad44e777bcd18fa416d9da3bd8f70d33ebb85d39` |
| Qwen3-235B-A22B | `8efa61729e24bd65b1d152b5ab5409052aa80e65` |

精确文件 URL、SHA256、字节数及仓库提交历史在 `research/manifests/qwen3-initial-files.json`；获取脚本为 `qwen3-config-acquire.py`。原始文件保存在 `.references/huggingface/Qwen/qwen3-initial/{型号}/{提交}/`。获取清单里的初始 `acquired_not_read` 是采集时状态；后续实际阅读范围见本记录和 `qwen3-config-reading.jsonl`，不能拿采集标记冒充全文阅读。

每库仅获取 README.md、config.json、generation_config.json、tokenizer_config.json；0.6B另外获取约11.4MB tokenizer.json。没有下载任何 safetensors、bin、模型权重分片或加载模型权重。没有运行模型生成。

其余七库只对 tokenizer.json 做 HEAD 元数据核查，见 `qwen3-initial-tokenizer-heads.json`：八库的 `X-Linked-ETag` 相同，且等于已下载0.6B文件的实际 SHA256：
`aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`；`X-Linked-Size` 均为11,422,654。这是基于内容摘要的重复文件映射，不是亲自浏览七份完整词表。

## 实际读到哪里

- 0.6B README全文（含所有代码、思考软硬开关、工具示例、采样建议、历史处理和引用）。
- 其余七份README：将型号名替换为0.6B后，与已全文读版本做完整diff并读完所有差异。差异包括规模、层/头数、是否声明Base、MoE、长上下文段落和235B示例的 `--tp 8`。共享内容按去重映射处理，不报成七份新的独立教程全文。
- 八份config.json均全文逐字段核对；八份generation_config.json内容相同，首份全文阅读，其余按SHA去重。
- 八份tokenizer_config.json字节相同：首份全部字段、26条added token设置、全部Jinja模板已阅读，其余按SHA去重。
- tokenizer.json：读取并核对normalizer、pretokenizer、postprocessor、decoder、BPE选项、26条added token；程序核对全词表ID连续性与条目/merge计数。没有逐项阅读151,643个词表条目或151,387条merge，状态是部分结构阅读加程序检查。
- 模型卡中的外链、YaRN原论文、Qwen-Agent、服务器部署和付费端点没有顺便登记已读或已运行。模型卡能力宣传不当成独立评测。

## 配置表：不能用 hidden_size 除头数替代 head_dim

以下所有型号 `head_dim=128`、`vocab_size=151936`。I列对Dense是MLP中间宽度，对MoE是**单个专家**中间宽度。

| 型号 | L层数 | d隐藏宽度 | Q头 | KV头 | Q投影宽度 | I | 绑定输入输出 |
|---|---:|---:|---:|---:|---:|---:|---|
| 0.6B | 28 | 1024 | 16 | 8 | 2048 | 3072 | 是 |
| 1.7B | 28 | 2048 | 16 | 8 | 2048 | 6144 | 是 |
| 4B | 36 | 2560 | 32 | 8 | 4096 | 9728 | 是 |
| 8B | 36 | 4096 | 32 | 8 | 4096 | 12288 | 否 |
| 14B | 40 | 5120 | 40 | 8 | 5120 | 17408 | 否 |
| 32B | 64 | 5120 | 64 | 8 | 8192 | 25600 | 否 |
| 30B-A3B | 48 | 2048 | 32 | 4 | 4096 | 768 | 否 |
| 235B-A22B | 94 | 4096 | 64 | 4 | 8192 | 1536 | 否 |

MoE两库配置均为128专家、每token选8，`decoder_sparse_step=1`、`mlp_only_layers=[]`，因此全部层走专家MLP。配置另有 `intermediate_size=6144/12288`，但这两个值不是本配置每个专家实际使用的I；最小源码确认传入的是 `moe_intermediate_size=768/1536`。

在PyTorch布局下，以0.6B为例：

- Q矩阵为(2048,1024)，K/V各为(1024,1024)，O为(1024,2048)。
- 展开Q后是16头×128；最终O映射回隐藏宽度1024。
- Q/K的RMSNorm各只有128个缩放参数；参数沿头共享，不能再乘Q头数或KV头数。

八库都无attention bias、使用silu门控MLP、RoPE theta为1,000,000、RMSNorm eps为1e-6。当前config中 `rope_scaling=null`、`use_sliding_window=false`。不要根据 `max_window_layers` 这个仍存在的字段推断已经启用了滑动窗口。

### 四个“长度/词表”数字分别是什么

1. 模型卡把原生上下文写为32,768；4B及更大型号的卡说明YaRN扩展到131,072。0.6B/1.7B卡没有同样的长文段，不能只因分词器上限相同就给小型号追加相同质量承诺。
2. 所有config的 `max_position_embeddings=40960`。含长文说明的卡明确解释为32768输出加8192典型提示的配置分配；不是又一次独立长上下文质量实测。
3. tokenizer_config的 `model_max_length=131072` 是分词器元数据，不自动启用YaRN或证明模型能在该长度保持质量。
4. 词表基础BPE为151,643；加入26条后 `len(tokenizer)=151669`；权重矩阵分配151,936行，额外267行没有词表字符串。不能把权重行数、基础BPE长度和含added token的长度混用。

当前HEAD元数据支持八库使用同一tokenizer文件；本批只在0.6B本地真实加载执行。

## 参数账与条件资源估算

计数使用配置及已读的Transformers实现，不使用HF页面自动显示的粗略模型大小。令L为层数，d为隐藏宽度，h=128，q/kv为头数，V=151936：

- 输入/输出表：绑定时 `Vd`；不绑定时 `2Vd`。
- 每层Attention四个投影：`2dh(q+kv)`。
- 每层两条残差流RMSNorm加Q/K Norm：`2d+2h`。
- Dense MLP：`3dI`。
- MoE：路由器 `dE`，全部专家 `3dIE`；选中k个专家路径为 `3dIk`。
- 总数在上述L层之外再加末尾RMSNorm的d个参数；无输出bias。

`qwen3-config-probe.py` 对八库分别在meta设备构造一个真实DecoderLayer、枚举shape和参数数目，验证每层公式；对0.6B还构造完整meta模型，验证共享Parameter与总数596,049,920。meta只有结构，没有权重数值存储，不是加载或运行真实模型。

| 型号 | 按结构计的总参数 | 排除输入/输出表后 | 选中专家路径口径* |
|---|---:|---:|---:|
| 0.6B | 596,049,920 | 440,467,456 | Dense同总数 |
| 1.7B | 1,720,574,976 | 1,409,410,048 | Dense同总数 |
| 4B | 4,022,468,096 | 3,633,511,936 | Dense同总数 |
| 8B | 8,190,735,360 | 6,946,075,648 | Dense同总数 |
| 14B | 14,768,307,200 | 13,212,482,560 | Dense同总数 |
| 32B | 32,762,123,264 | 31,206,298,624 | Dense同总数 |
| 30B-A3B | 30,532,122,624 | 29,909,792,768 | 3,353,032,704 |
| 235B-A22B | 235,093,634,560 | 233,848,974,848 | 22,190,763,520 |

*本列只把专家部分从128份换为8份，仍保留完整输入/输出表、路由、Attention和Norm参数。它是明确约定的可复算计数，不是一次token真实读写了每个表元素、也不是FLOPs。模型卡的3.3B、22B属于粗略激活规模标签；不能把本列的所有个位数字说成作者披露的官方激活参数精确值。尤其输入查表一次只取一行，输出头却为所有候选计算，这些读写/计算口径不能由参数账直接代替。

以下全为**公式估算**，单位GiB=$2^{30}$字节，不是实测设备最低要求：

| 型号 | BF16权重2P | 理想4bit权重P/2 | 条件训练状态16P | BF16 KV，B=1/T=32768 |
|---|---:|---:|---:|---:|
| 0.6B | 1.110 | 0.278 | 8.882 | 3.500 |
| 1.7B | 3.205 | 0.801 | 25.639 | 3.500 |
| 4B | 7.492 | 1.873 | 59.939 | 4.500 |
| 8B | 15.256 | 3.814 | 122.051 | 4.500 |
| 14B | 27.508 | 6.877 | 220.065 | 5.000 |
| 32B | 61.024 | 15.256 | 488.194 | 8.000 |
| 30B-A3B | 56.871 | 14.218 | 454.964 | 3.000 |
| 235B-A22B | 437.896 | 109.474 | 3503.168 | 5.875 |

条件：

- BF16权重假设每个独立参数仅2字节；未计激活、KV、临时算子区、通信、CUDA上下文和分配器。共享权重按一份算，检查点如何序列化重复键没有下载权重核对。
- 理想4bit仅P/2，未计scale、zero-point、分组信息、未量化层及反量化工作区。不能据此保证0.6B只需0.278GiB就能跑。
- 16P只表示“一份BF16参数2B + 一份BF16梯度2B + FP32主权重4B + 两份FP32动量8B”的特定训练状态账，忽略全部激活/缓冲；不同优化器、实际梯度dtype、分片/offload会改变它。不是AdamW所有框架的固定显存公式，也不是全量预训练任务的完整预算。
- KV公式为 `2 × L × B × T × kv_heads × head_dim × 2字节`，分别计K和V，采用压缩GQA头数，不人为复制到Q头数。假设所有层缓存完整T，不量化、不分页额外开销、无滑动窗口。批量/并发乘B；实际实现可能有额外开销或复制。
- 小模型的长上下文KV可超过权重内存。MoE只激活8/128专家也仍需安排全部专家权重；不能将3.3B代替30.5B去算常驻BF16权重。

## 0.6B真实分词与模板实验

固定本地软件：Python3.12.10、Torch2.8.0+cpu、Transformers4.57.6、tokenizers0.22.2、Jinja2 3.1.6。仅 `AutoTokenizer.from_pretrained(本地目录,local_files_only=True,trust_remote_code=False)`；没有模型 `from_pretrained` 或生成调用。

实际示例：

| 文本 | 编号 |
|---|---|
| 我在学 AI。 | [104786,47764,15235,1773] |
| AI AI | [15469,15235] |
| é | [963] |
| e + U+0301 | [963] |
| ＡI（全角A） | [133054,40] |
| 🙂 | [145080] |
| /think | [20439,766] |
| /no_think | [33100,5854,766] |
| <think> | [151667] |
| </think> | [151668] |

normalizer是NFC：组合前后的é编码一致，decode恢复的是规范化é，不保证原始码点串逐字往返。全角A没有被NFC变成普通A。这里不把Lab20的“无规范化字节可逆”误套到Qwen。

added token不全等于special token：26条added中，think/tool/FIM等12条在配置中 `special=false`；实际 `skip_special_tokens=True` 解码151667/151668仍保留思考标签。角色边界151644/151645被列为special；普通词`user`本身没有特殊边界能力。词表里存在vision相关保留标记也不能证明这些文本型号本身实现了视觉编码器。

tokenizer的BOS为None、PAD为151643（endoftext）、EOS为151645（im_end）；模型config另有bos_token_id=151643，generation_config的停止ID列表为[151645,151643]。这些字段用于不同层面，不能据config有bos就声称tokenizer会在每段自动加它。meta模型的 `padding_idx=None`，不能因为分词器有PAD就宣称Embedding自动冻结同一行。

### 思考开关的真正序列化差别

统一输入 `[{"role":"user","content":"1+1 等于多少？"}]`，`add_generation_prompt=True`：

```text
默认/True末尾：
<|im_start|>assistant\n

False末尾：
<|im_start|>assistant\n<think>\n\n</think>\n\n
```

False把**空思考段作为已提供的提示前缀**，因此不要把“生成的新token中不输出思考块”误读为“送给模型的整个文本里绝无think标签”。本批只证明模板实际输出，不保证一个生成模型任何时候都无法再输出这些字符串。

软开关 `/think` / `/no_think` 原样留在user/system正文；Jinja没有解析它们来选择分支。所谓遵循最后一次软指令属于模型卡描述的模型行为，本批无权重实验不能验证服从率。硬False与软文本同时出现时，仍实际补空思考段；模型卡称硬开关优先。

当 `add_generation_prompt=False`，本例设置True/False得到相同结果：硬开关分支只位于生成前缀里，不是一个脱离模板位置的全局推理引擎设置。

### 历史与角色

八库模板的抽取内容SHA256相同：
`a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8`。

实际14组模板探针核对：

- system/user/assistant以 `<|im_start|>角色\n内容<|im_end|>\n` 包装；有工具声明时模板会创建或扩展system内容。
- 先从末尾寻找最后一个真正user query，排除正文恰好完整包在 `<tool_response>...</tool_response>` 的user消息。
- 该query之前assistant内容里的思考或独立`reasoning_content`被去掉，最终答案保留。
- 最后query之后的assistant属于当前轮的延续；最后assistant或带非空reasoning的中间assistant可保留think块。故“历史思考全部无条件删除”不准确。
- 工具调用写成assistant里的`<tool_call>` JSON；连续role=tool消息包在同一个user角色块中的多个`<tool_response>`内，不输出`<|im_start|>tool`。

模型卡的“历史只保留最终答案”是概括性建议；实际固定模板还照顾同轮多步工具流程。完整输入、kwargs、渲染文字与tokenIDs均在 `qwen3-config-report.json`。本批的工具只是数据字段，没有执行函数或联网调用。

## 最小官方实现核查

已读本地Transformers4.57.6以下完整定义，不表示读完整个库或所有内核：

- Qwen3Attention的init/forward；Qwen3MLP全类；Qwen3DecoderLayer、Qwen3Model、Qwen3ForCausalLM的init；Qwen3RMSNorm全类。
- Qwen3MoeAttention init；Qwen3MoeMLP与Qwen3MoeSparseMoeBlock全类；Qwen3MoeDecoderLayer、Qwen3MoeModel、Qwen3MoeForCausalLM init。

这些内容足以核对投影形状、QK Norm、共享表、MLP、路由top-k再归一化及专家层选择；不把公开HF推理实现当Qwen全部训练系统源码。

文件SHA：

- `modeling_qwen3.py`：`4b95c371fd26d40c69083dab36ac1eafd8cf82b415a0bb827275097c5ad2305b`。
- `modeling_qwen3_moe.py`：`3dd2f97c21f20ff86ea245acf6ecdd8fcd6b55a2cac82b5c5de86cdf02447eff`。

模型config记录transformers_version=4.51.0；本批实际运行的是固定本地4.57.6，不能把后者的行为声称为前者逐字实现。

## 复验与未完成范围

在仓库根目录：

```text
.venv/Scripts/python.exe -B -X utf8 research/reading/qwen3-config-probe.py
```

默认不写文件。若要保存新报告加 `--output 一个不存在的新JSON路径`；已有报告拒绝覆盖。不要重跑采集脚本来自动切到最新分支，本次已有manifest会复用锁定提交。

实际完成8组meta层shape/参数核查、0.6B完整meta绑权参数核查、14组真实模板和11条文本编码；断言验证NFC、真实特殊标记集合、词表空行、软硬开关与多轮保留规则。没有模型forward、GPU测量或语言能力测试。

未完成：权重内容/序列化是否保存重复绑定张量，训练数据配方，YaRN论文/部署条件，后续2507/Next/3.5等家族研究，真实生成的思考服从率与工具能力，以及全部报告独立复读。没有任何一点因此被登记为“Qwen家族已完成”。

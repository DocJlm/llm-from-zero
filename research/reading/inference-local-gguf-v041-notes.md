# 1309：固定版本的 GGUF 与 Qwen3 转换源码阅读

日期：2026-09-21。状态：本章所需规范、调用链和参数的有限源码阅读完成；不是 llama.cpp、GGUF 库或全部模型架构通读。主线采用官方固定 Q8_0 产物；下面的本地原始模型→F16→Q4_K_M 只供深入延伸。

本次只取得官方 API JSON、源码、规范和许可文字，检查文件身份并人工阅读。没有下载模型权重、GGUF、二进制或规范中的图片；没有安装依赖、import 上游模块、运行 help/dry-run、转换、量化、推理、校验工具或任何 Lab。记录中的命令是设计，不是执行日志。

## 1. 先把“版本”分清

- llama.cpp 的发布标签是 `v0.4.1`。GitHub API 返回的 annotated tag 对象是 `29aaf1c27faa48292357cea2120d94114a545006`，它指向提交 `b29c606e28a01b1bc8c1351026a0fa6e616bf6c4`，tagger 日期为 `2026-09-14T18:27:23Z`。递归树返回 3962 项，`truncated=false`。先查看树，才定位到这一版的 `conversion/qwen.py`；没有套用旧版本把所有转换类放在入口脚本中的布局。[发布页](https://github.com/ggml-org/llama.cpp/releases/tag/v0.4.1)、[标签 API](https://api.github.com/repos/ggml-org/llama.cpp/git/ref/tags/v0.4.1)、[tag 对象](https://api.github.com/repos/ggml-org/llama.cpp/git/tags/29aaf1c27faa48292357cea2120d94114a545006)
- 规范采用 ggml 的 `v0.24.0`，annotated tag `5947ba589ef9ec1205d055fb1a8624b66974b0c3` 指向 `456172ec733a135778adcd32d00e576a58232e45`。这是独立固定的规范来源，不把它冒充为 llama.cpp 仓库中的文件。[固定规范](https://github.com/ggml-org/ggml/blob/456172ec733a135778adcd32d00e576a58232e45/docs/gguf.md)
- GGUF 文件头的结构版本是 **3**；`general.quantization_version` 在本版代码中是 **2**；文件级方案 `MOSTLY_Q4_K_M` 的枚举值是 **15**；单个张量类型 `Q4_K` 的枚举值是 **12**。它们是四个不同字段，不能互换。`gguf-py` 包自己的版本又是 `0.19.0`。[常量](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/constants.py#L1-L12)、[类型与方案枚举](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/constants.py#L5650-L5727)、[量化版本定义](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/ggml/include/ggml.h#L219-L220)

所有缓存文件的字节数、SHA-256、实际阅读范围另存 manifest。23 份 llama.cpp 源文件均将原始字节重新计算 Git blob SHA-1，与固定提交树对应项核对；没有运行源码来判断身份。API JSON 是定位材料，不记作教程正文通读。

## 2. 一个权重文件并不能把模型说明白

本例的转换器需要已经完整放在本地的模型目录。各类文件回答的问题不同：

| 输入 | 作用 | 教材应说明的边界 |
|---|---|---|
| `config.json` | 指明模型架构以及层数、隐藏维度、FFN、注意力头、KV 头、RoPE、归一化参数等 | 修改标签不能把一种计算过程变成另一种；配置必须与权重形状、实际模型一致 |
| `tokenizer.json` 与 `tokenizer_config.json` | 词表、BPE 合并规则、预处理相关信息、特殊 token 与聊天模板等 | token ID 必须与 Embedding/输出对应；模板本身不训练新能力 |
| `model*.safetensors` 或兼容的 PyTorch 权重，以及存在时的索引 JSON | 保存张量数值；分片索引说明张量属于哪个文件 | 下载一个分片或只改扩展名都不等于完整模型 |
| README、许可、来源信息 | 解释模型身份、使用条件；有些信息参与 GGUF 一般元数据整理 | 工具的 MIT 许可不能代替模型许可；本次不代替模型产物代理核查权重许可证 |

`ModelBase.index_tensors` 会列出 Safetensors，找不到时再找 PyTorch 权重，处理分片索引并检查缺失的张量。`load_hparams` 读取配置；模型架构从配置的 `architectures` 等字段识别，再查注册的转换类。此处只读这些函数，不加载目录或权重。[输入文件与索引](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L216-L305)、[配置读取](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L1199-L1234)、[架构识别](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L2794-L2822)

## 3. 这一版 Qwen3 的实际调用链

入口 `convert_hf_to_gguf.py` 已全文读至第 312 行。`main` 读取配置与架构，`get_model_class` 按注册表导入 `conversion.qwen`，建立模型对象，再调用 `write`。`--outtype f16` 对应 `MOSTLY_F16`；入口的选项没有 `q4_k_m`。[入口参数](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/convert_hf_to_gguf.py#L48-L176)、[入口主流程](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/convert_hf_to_gguf.py#L179-L312)、[类定位函数](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/__init__.py#L385-L393)

继承关系是 `Qwen3Model → Qwen2Model → TextModel → ModelBase`。`Qwen3Model` 的第 159–255 行完整阅读；普通 `Qwen3ForCausalLM` 沿父类处理词表和参数。该类还包含 InternS1 及 reranker 特殊分支，不能把其中固定 yes/no 输出和重排模板写成所有 Qwen3 的默认行为。[Qwen2 父类](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/qwen.py#L48-L73)、[完整 Qwen3 类](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/qwen.py#L159-L255)

`TextModel.set_gguf_parameters` 把配置变成 GGUF 元数据：

| HF 配置含义 | GGUF 中的对应信息 |
|---|---|
| `num_hidden_layers` | `qwen3.block_count` |
| `max_position_embeddings` | `qwen3.context_length`；不能据此声称运行时已经分配这么长的 KV cache |
| `hidden_size`、`intermediate_size` | `qwen3.embedding_length`、`qwen3.feed_forward_length` |
| `num_attention_heads`、`num_key_value_heads` | `qwen3.attention.head_count`、`qwen3.attention.head_count_kv` |
| `head_dim` | 本分支将其写入 key/value head 长度；不能不看配置就用 hidden_size 除头数替代 |
| `rms_norm_eps`、RoPE 参数 | 归一化 epsilon、RoPE 基频及可选缩放信息 |
| 输出类型 | `general.file_type` |

精确依据是父类初始化与完整参数函数；`head_count_kv` 在这里来自 **KV 头数**，规范第 465 行的 “heads per group” 措辞不宜照搬成另一种 GQA 数量。[TextModel 初始化](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L1269-L1305)、[完整参数写入函数](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L1362-L1474)

### 词表、特殊 token 与模板

Qwen2 父类先尝试 SentencePiece；缺少 `tokenizer.model` 会抛出 `FileNotFoundError`，再走 `_set_vocab_gpt2`。这不是让 Qwen3 使用 GPT-2 模型：`tokenizer.ggml.model="gpt2"` 是这条 BPE 存储/处理路线的标识。`get_vocab_base` 按 ID 整理词表、附加 token 类型及空位；预分词标识还通过固定探针文本编码结果的哈希匹配已知规则，匹配不到会报错。本次没有执行探针，不能声称已实测本例 tokenizer 的哈希或逐 token 等价。[词表整理](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L1509-L1551)、[完整预分词识别函数](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L1557-L1882)、[BPE 写入函数](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L1886-L1895)、[SentencePiece 文件边界](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L2003-L2030)

完整阅读 `SpecialVocab` 第 50–370 行：它从 tokenizer JSON 取合并规则，必要时退回 `merges.txt`；从 tokenizer 配置及 config 取特殊 token ID/添加标记。模板优先用 `tokenizer_config.json` 中已有的 `chat_template` 键，备用材料包括 `chat_template.jinja` 或 `chat_template.json`。这条路径若没有 tokenizer_config 文件会提前返回；已有键值为 null 时也不能擅自解释为一定改用备用文件。`add_to_gguf` 再把这些信息交给 writer。[完整 SpecialVocab](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/vocab.py#L50-L370)、[模板读取优先级](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/vocab.py#L315-L356)

writer 的 `add_chat_template` 把字符串写入 `tokenizer.chat_template`；若有多个命名模板，则保存命名列表和对应键，默认模板仍有标准键。这里**保存模板文字，不是在执行 Jinja 或生成回答**。[模板存储完整函数](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/gguf_writer.py#L1265-L1296)

### 张量名字与布局

转换不是给压缩包换后缀。映射表按模型架构和层号建立允许的名字，再保留 `.weight` 等后缀。例如 `model.embed_tokens.weight → token_embd.weight`，`model.layers.0.self_attn.q_proj.weight → blk.0.attn_q.weight`；Q/K norm 也有对应名字。`map_tensor_name` 对无法映射的名称报错。[映射构造与查找](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/tensor_mapping.py#L2835-L2894)、[目标名称](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/constants.py#L1404-L1448)、[不可映射时的边界](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L624-L628)

`prepare_tensors` 处理名字、形状和类型后把数组交给 writer。本例普通 Qwen3 沿默认张量处理；没有把其他架构的 Q/K 重排、专家融合或可选 QKV 融合强加到它身上。writer 在张量目录里**倒序记录维度**，并写入对应数据；这不等于把所有矩阵都做了一次数学转置。[完整张量准备函数](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L911-L1118)、[张量目录写入](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/gguf_writer.py#L254-L275)、[张量数据写入](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/gguf_writer.py#L442-L492)

## 4. GGUF 文件里具体装了什么

规范和 writer 能相互核对：文件先写 `GGUF` magic、结构版本、张量数与元数据项数；随后是有类型的键值；再写张量目录，其中含名称、维数、各维长度、类型与相对数据区的偏移；最后是对齐后的张量字节。默认对齐 32 字节，不能把所有空隙都当作权重。字符串有字节长度前缀，不依赖末尾 NUL；计数在规范与 writer 中用 uint64。`gguf.h` 开头关于计数的 int64 注释不宜压过实际 `_pack("Q")` 和规范定义。[规范结构](https://github.com/ggml-org/ggml/blob/456172ec733a135778adcd32d00e576a58232e45/docs/gguf.md#L142-L356)、[文件头与 KV 实现](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/gguf_writer.py#L214-L275)

元数据能包含架构、层数、tokenizer、模板和来源，但不是一份任意 PyTorch 程序的可执行计算图。规范把“在文件中携带计算图”列为未来扩展；开发文档也把 HF→GGUF 转换与运行时架构/图实现列为不同工作。因此，前文自建字符模型的 checkpoint 不能只改名为 `.gguf` 就交给 llama.cpp。需要逐项对应计算结构、归一化与位置方法、词表 ID、张量名称/形状/布局，以及运行时支持。通用 writer 能写出合法示例 GGUF，不保证它是可运行模型；官方 Python README 也明确这一点。[计算图边界](https://github.com/ggml-org/ggml/blob/456172ec733a135778adcd32d00e576a58232e45/docs/gguf.md#L712-L716)、[新增模型的两部分工作](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/docs/development/HOWTO-add-model.md#L1-L124)、[writer 使用说明](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/README.md)

## 5. F16 转换与 Q4_K_M 量化的区别

第一步选 `--outtype f16`，主要把高维权重以 F16 存入 GGUF。该函数将 1D/标量及 `_norm.weight` 强制为 F32，所以文件级 `MOSTLY_F16` 不承诺每个张量都恰好 16 位。若原始权重是 BF16，改为 F16 涉及浮点格式转换，不能称为逐位原样复制。[类型处理](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L986-L1096)

第二步由 `llama-quantize` 把已有高精度 GGUF 变成 Q4_K_M。CLI 的 `Q4_K` 别名也指向 Q4_K_M；教材应写完整名字减少歧义。核心先确定默认 Q4_K 张量类型，再按张量类别和层位置选择：部分 Attention V 与 FFN down 使用 Q6_K，输出张量或绑定的 Embedding 也有更高精度策略。符合条件的二维/三维 weight 才参与量化；norm 等有排除条件。即便加 `--pure` 也不能越过这些排除条件说“每一个参数都变成相同低位类型”。形状不满足 block 大小时还存在类型回退。[CLI 类型表](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/tools/quantize/quantize.cpp#L1-L81)、[允许量化的完整判断](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/src/llama-quant.cpp#L287-L364)、[混合类型完整选择与回退](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/src/llama-quant.cpp#L370-L739)

Q4_K 单个 super-block 包含 256 个权重：128 字节放 4-bit 码，12 字节放打包的尺度/最小值信息，再有两个 2 字节 half，共 144 字节，即 **4.5 bit/weight**。这只是 Q4_K 块的存储账；整个 Q4_K_M 文件还有其他精度张量、词表、模板、目录与对齐。不能用“总参数量×4/8”给出精确文件大小，更不能把它当作运行内存。[块结构](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/ggml/src/ggml-common.h#L323-L338)、[Python 块大小常量](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/gguf/constants.py#L5845-L5865)

量化核心先复制输入元数据，再写当前量化版本和文件方案，输出过程中更新各张量类型。注意转换器在 F16 阶段也写 `general.quantization_version=2`，因此“找到这个键”不是“已经变成低位量化”的充分证据。要查看实际张量类型，不能只看文件名或单个元数据键。[F16 阶段也写量化版本](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L1123-L1168)、[量化元数据](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/src/llama-quant.cpp#L983-L997)、[更新张量目录](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/src/llama-quant.cpp#L1329-L1337)

## 6. 可用于延伸节的命令设计

前提是另外取得并核实完整的固定模型快照、许可和全部分片；此阅读任务没有取得它们。以下从固定 llama.cpp 源码根目录出发，`/abs/...` 是需要读者替换的绝对路径，量化可执行文件的实际位置由平台构建步骤提供，不猜测 Windows 的单配置/多配置输出目录。

```text
# 在独立 Python 环境中；仅为设计，没有安装
python -m pip install -r requirements/requirements-convert_hf_to_gguf.txt

# 输入是完整本地模型目录，输出使用新文件名
python convert_hf_to_gguf.py /abs/models/Qwen3-0.6B-fixed --outfile /abs/artifacts/Qwen3-0.6B-F16.gguf --outtype f16

# 用构建所得的 llama-quantize 可执行文件替换下方绝对路径
/abs/build/bin/llama-quantize /abs/artifacts/Qwen3-0.6B-F16.gguf /abs/artifacts/Qwen3-0.6B-Q4_K_M.gguf Q4_K_M
```

CLI 要求可选 flag 在位置参数前；本设计不使用 remote、重新量化已有低位文件、强制统一类型或手动张量覆盖。可选的第四个位置参数是线程数；未指定时交给工具选择，不能据此预写耗时。CLI 会拒绝输入输出是同一路径，但本次没有完整审计任意已存在输出的覆盖行为，所以设计明确要求新输出名。`prepare_imatrix` 的空文件路径不会加载校准文件；本设计采用官方 README 展示的无 imatrix Q4_K_M 路线，不声称这种选择对所有量化方案或任务都最好。[使用说明](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/tools/quantize/README.md)、[完整 CLI 主流程](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/tools/quantize/quantize.cpp#L395-L668)、[imatrix 准备函数](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/tools/quantize/quantize.cpp#L263-L303)

根 `pyproject.toml` 声明 Python `>=3.10,<3.15`；本地 `gguf-py` 要求 `>=3.10`。转换 requirements 包含另一份 requirements，要求 `torch==2.11.0`、`transformers==4.57.6`、`numpy~=2.2.6`，并对 sentencepiece、protobuf、gguf 使用范围。根项目依赖声明与 requirements 并不完全等价，不能混成一份假锁文件。入口默认把同提交的本地 `gguf-py` 放到 import 路径前面；环境变量 `NO_LOCAL_GGUF` 会改变这一行为。没有解析或安装传递依赖、检查全部平台 wheel，也没有声称上面范围内任意 Python/OS 组合均已实测。[入口本地包选择](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/convert_hf_to_gguf.py#L10-L16)、[根项目声明](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/pyproject.toml)、[转换 requirements](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/requirements/requirements-convert_hf_to_gguf.txt)、[被包含的 requirements](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/requirements/requirements-convert_legacy_llama.txt)

## 7. 最容易误讲的五处，以及本次没得到的结果

1. **“GGUF 就是 4 位模型”**：GGUF 是容器，里面可以是 F32/F16/BF16 或多种量化张量；两步命令的工作不同。
2. **“Q4_K_M 每个参数正好 4 bit”**：单 Q4_K 块已有额外尺度成本，M 又包含混合精度，文件还有元数据和对齐。
3. **“把 checkpoint 后缀换掉就能运行”**：转换类、词表、名字/布局、模型计算图支持必须对应；通用 writer 不会自动实现任意 PyTorch 模型。
4. **“能读模板就说明一定与原始聊天行为一致”**：此处只确认读取和存储逻辑，未执行模板、分词或比较生成；特殊分支、模板优先级和运行时支持仍有条件。
5. **“文件大小就是所需内存，官方 README 速度就是这台设备速度”**：本版核心有 mmap 和分块缓冲路径，仍需模型、上下文、KV、计算缓冲及平台的实际条件。README 的示例/基准不直接支持 Qwen3 的性能数字，更不能预写本章实测。

本次没有产出 F16/Q4_K_M 文件，所以它们的实际大小、哈希、张量类型分布、转换峰值内存、量化质量、耗时和推理速度都没有本次实测值；不要填成预期日志。主线官方 Q8_0 产物的身份由单独模型产物记录负责。未展开 `Metadata.load` 的来源推断内部实现、完整反量化分支、量化 kernel、全部模型 graph、各硬件 backend、完整依赖解析；它们不在本次所需结论的证据范围。

llama.cpp、gguf-py 与此规范仓库的 MIT 许可均全文阅读 21 行。复制或大量复用相应软件文字/代码需保留要求的许可与版权说明；上游原件只留 `.references/`，不提交。许可范围不能自动转移到模型权重。[llama.cpp 许可](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/LICENSE)、[gguf-py 许可](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/gguf-py/LICENSE)、[规范仓库许可](https://github.com/ggml-org/ggml/blob/456172ec733a135778adcd32d00e576a58232e45/LICENSE)

配套清单：`research/manifests/inference-local-gguf-v041.json`。逐范围记录：`research/reading/inference-local-gguf-v041-reading.jsonl`。每条区分完整文件、完整必要函数、局部行范围和目录定位；下载量不作为通读量。

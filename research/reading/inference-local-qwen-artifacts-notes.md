# 1309：一个原模型与一个官方 GGUF 的文件身份

状态：本次限定资料补读完成。2026-09-21（北京时间）核取；只取得 HF API 和四个小文本文件，未取得任何权重、GGUF 或其 Range 字节。可供 1309 作者采用，尚不是转换、加载或推理验收。

本批沿用学习助手此前采用的 `Qwen/Qwen3-0.6B`，不是对当前模型做新的推荐。原模型固定为 `c1899de289a04d12100db370d81485cdf75e47ca`；只选择官方 `Qwen/Qwen3-0.6B-GGUF` 的一份 `Q8_0` 产物，不扩展其他社区发布或其他引擎。

## 1. 可以确定哪一个文件，不能确定哪一条转换链

| 角色 | 仓库及固定 revision | 实际文件名 | API 报告的文件字节数 | API 报告的 LFS 内容 SHA-256 |
|---|---|---|---:|---|
| 原模型权重 | `Qwen/Qwen3-0.6B` / `c1899de289a04d12100db370d81485cdf75e47ca` | `model.safetensors` | 1,503,300,328 | `f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b` |
| 唯一选定的官方 GGUF | `Qwen/Qwen3-0.6B-GGUF` / `23749fefcc72300e3a2ad315e1317431b06b590a` | `Qwen3-0.6B-Q8_0.gguf` | 639,446,688 | `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031` |

这两项是官方 API 所报告的远端文件身份，不是对本地下载权重独立计算的哈希。两种文件本体本次均未下载。若以后读者取得文件，需对实际字节核对大小与 SHA；不能用本次 API 核对替代那一步。

固定 API 的 `siblings[].blobId` 是 Git blob 对象身份，与 `lfs.sha256` 不是一个概念。原权重的 Git blob 为 `a0458bbfda764d86cf930900d5f0f933933da9a3`、LFS pointerSize 为 135；GGUF 对应 `11bf194c8059f3b03e4454376ac67813a1e0eb52`、pointerSize 为 134。文件大小应取内容的 `size`，不能拿指针的百余字节作下载量。

两份固定查询入口：

- [原模型固定 API](https://huggingface.co/api/models/Qwen/Qwen3-0.6B/revision/c1899de289a04d12100db370d81485cdf75e47ca?blobs=true)
- [GGUF 固定 API](https://huggingface.co/api/models/Qwen/Qwen3-0.6B-GGUF/revision/23749fefcc72300e3a2ad315e1317431b06b590a?blobs=true)

GGUF 先从官方 Qwen 名下的仓库页面确认存在，再查询默认 revision，得到 `23749f…`，随后以该完整 revision 重新查询并取得小文本。两份 GGUF API 响应本次字节完全相同，但后续复查不能依赖不带 revision 的入口继续相同。API 中下载量、点赞、关联 Spaces 等服务字段也会变化，保存响应身份不等于这些字段成为仓库永久内容。

**转换链尚未闭合。** GGUF 固定 README 第 5 行只有 `base_model: Qwen/Qwen3-0.6B`。完整模型卡、`params`、文件清单及本次 API 都没有给出确切原模型 revision、原权重 SHA、转换器 commit、转换命令、量化工具版本或转换日志。因此不能写成“由 `c1899de…` 的原权重转换得到”。官方发布者和基座名称提供来源关系，但不是这一条精确转换记录。

## 2. 固定 GGUF 仓库究竟发布了什么

本次完整 `siblings` 清单只有五项：

| 文件 | 字节 | Git blob |
|---|---:|---|
| `.gitattributes` | 1,808 | `e1d1e4f56dfb09e2f8179b74589e7533dff34072` |
| `LICENSE` | 11,544 | `6f9739bb281a3d2ade8fb5f6dd6dde597a739c80` |
| `Qwen3-0.6B-Q8_0.gguf` | 639,446,688 | `11bf194c8059f3b03e4454376ac67813a1e0eb52` |
| `README.md` | 6,236 | `249fd4077b71e5870ffd09f9627982065925ceef` |
| `params` | 270 | `b79a3bdde8373ca566bd404904abbd5270d7825d` |

`.gitattributes` 第 36–40 行分别声明了 Q4_K_M、Q5_0、Q5_K_M、Q6_K、Q8_0 名称的 LFS 规则。这是文件匹配规则，不是发布清单。固定 API 只有 Q8_0 实际文件，所以不能由这些规则声称本仓库此提交提供了 Q4 或其他四种文件。也不能从 HF 页面累计 `usedStorage` 推导本次应下载的大小；它不是这一个文件的字节长度。

README 第 35 行写 `Quantization: q8_0`，与文件名一致。本批没有读取 GGUF header 或 tensor 清单，不能证明每个 tensor 的实际类型、哪些部分保留更高精度，也不能仅用名称推出运行时内存峰值、精度损失或速度。

## 3. 模板有公开文本，仍要分别记录它的来源

GGUF 仓库没有单独的 `tokenizer_config.json` 或 `.jinja` 文件；但固定 API 响应确实提供了 `gguf.chat_template` 完整字符串，并非所有模板信息都未知。已按 API 解码后的 UTF-8 原字符串保存，未追加换行：

| 文本来源 | 字节 / 行 | SHA-256 |
|---|---:|---|
| 原模型固定 API 的 `config.tokenizer_config.chat_template` | 4,168 / 89 | `a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8` |
| GGUF 固定 API 的 `gguf.chat_template` | 4,100 / 85 | `57f1fd00f0013a2be96aa79b857391f27e23df5b5f847072b524c897e24d0361` |

原模型 API 模板与此前缓存的固定原模型 `tokenizer_config.json` 中 `chat_template` 字符串逐字节相同。GGUF API 模板与它不同。这里只做文本提取、散列和差异阅读，没有运行 Jinja、tokenizer 或模型。

实际差异包括：寻找末次用户请求时，原模板检查字符串并用 `startswith/endswith` 判定工具响应边界，GGUF API 模板使用包含判断；原模板会把非字符串 content 归为空字符串，并对 reasoning_content 作字符串类型判断，GGUF API 模板在相关分支直接使用 content，并检查 reasoning_content 已定义且非空值。两份都包含消息角色标记、工具格式、历史 reasoning 处理与 `enable_thinking` / `add_generation_prompt` 分支，但这种结构相似不证明对所有输入产生相同 token。

准确的教学表述是“这份 API 返回了哪份模板，文件身份是什么”。不能将 API 元数据当成本次已独立读过 GGUF 内嵌 header；也未确认固定 llama.cpp 版本选择了哪份模板、如何解释所有分支，或消息最终得到哪些 token。后续采用预制文件时，应记录实际引擎报告或采用的模板来源；采用自行转换路线时，应从锁定基座的 tokenizer 配置保存模板身份，并核转换产物中的模板，不能静默替换成另一份看起来类似的文本。

README 第 64 行的 `/think`、`/no_think` 是模型卡描述的提示控制；第 93–94 行的 `enable_thinking` 是另一层模板参数描述。模型卡并未在这里给出所有引擎的等价开关。不能自动把一条提示文本当作模板布尔参数，也不能保证软提示会严格约束输出。示例回复只是上游卡片的示例，不是本书运行结果。

两份 API 模板的末尾都明确含有 `enable_thinking is defined and enable_thinking is false` 分支：在添加 assistant 生成前缀时接上空的 `<think>…</think>` 文本。这是已经读到的模板结构，不是本次执行结果，也不等于已核 llama.cpp 的确切关闭参数。1309 拟采用非思考请求时，应由固定 CLI 接口研究说明怎样传递对应控制、怎样保存实际请求参数；不能仅凭模型卡说“支持非思考”便假定引擎默认关闭 thinking。

## 4. 上下文、停止与参数值要留在各自的位置

固定资料有以下不同层次：

| 来源 | 实际字段或文字 | 可以采用的含义 |
|---|---|---|
| GGUF README 第 34 行 | Context Length: 32,768 | 模型卡概览的能力表述 |
| 原模型固定 `config.json` | `max_position_embeddings=40960`，`rope_scaling=null` | 原配置字段值；不是本批验证过的有效质量范围 |
| GGUF 固定 API | `gguf.context_length=40960` | 服务端报告的 GGUF 元数据，未独立解析文件 |
| GGUF `params` | `num_ctx=40960`，`num_predict=32768` | 这份发布小文本的运行参数值，适用引擎语义还需核对应接口 |
| GGUF README 第 49、97 行 | 示例 `-c 40960 -n 32768`；另建议高难评测最大输出 38,912 | 作者示范或建议，不是初学者 CPU 的必选预算，也不是吞吐测试 |

不能把 32,768 和 40,960 混写成一个经本书确认的“最大可用长度”；更不能由参数可设置就推出该长度下质量、内存和速度都合格。1309 的练习可先规定短提示、有限最大输出和显式停止条件，具体选值由实现接口与课程任务决定，无须照搬卡里的长输出示例。

`params` 全部 14 行已读。其 stop 列表为 `<|im_start|>` 与 `<|im_end|>`；其余为 temperature 0.6、min_p 0、repeat_penalty 1.0、presence_penalty 1.5、top_k 20、top_p 0.95、上述输出与上下文值。这份 JSON 不包含 chat template，也未写软件版本，不能把它直接叫作所有 llama.cpp 版本都会自动读取的配置。

固定模型卡第 93–95 行分别建议：thinking 用 temperature 0.6、top_p 0.95、top_k 20、min_p 0、presence_penalty 1.5；non-thinking 用 temperature 0.7、top_p 0.8、top_k 20、min_p 0、presence_penalty 1.5。`params` 的温度和 top_p 对应卡中的前一组，不能无说明地充当非思考推荐配置。作者还说量化模型可在 0–2 间调整 presence_penalty，较高值可能引起语言混用或降低表现；这些是作者建议，未给出这份 Q8_0 在本书固定引擎上的独立质量验证。若正文采用非思考组，应保留参数来源，同时将最大输出量和停止条件单独规定；改变采样参数本身不负责关闭 thinking。

原模型固定 `generation_config.json` 为 `eos_token_id=[151645,151643]`、`pad_token_id=151643`、`bos_token_id=151643`、do_sample 为 true、temperature 0.6、top_k 20、top_p 0.95。原 API 的 tokenizer 元数据则报告 EOS `<|im_end|>`、PAD `<|endoftext|>`、BOS null；GGUF API 报告 BOS `<|endoftext|>`、EOS `<|im_end|>`。分别记录字段，不能以其中一项替代整套引擎的停止规则或自行宣布它们冲突。按 token ID、特殊 token 文字和 stop string 停止的层次不同，后续由 CLI 接口研究衔接。

原 API 还报告 `safetensors.parameters.BF16=751632384`；GGUF API 的 `gguf.total=596049920`。本次未读 safetensors header、tensor 清单或权重，不将前一个聚合值改称独立模型参数数。原配置有 `tie_word_embeddings=true`，已有课程的参数计数有其独立范围；不在这次产物盘点中推断这两个服务字段差异的全部原因。文件内容大小则直接以第 1 节的 LFS 元数据为准，不能用“0.6B × 两字节”替代文件真实大小。

## 5. 许可与软件版本：已知部分和未核部分

GGUF `LICENSE` 第 1–202 行已全文阅读，含 Apache License 2.0 正文第 1–9 节和附录，Copyright 2025 Alibaba Cloud。README frontmatter 也标 apache-2.0。第 4 节包含再分发时附许可、保留相关标识、修改说明及有 NOTICE 时的条件；第 6 节不把商标使用一般授权给接收者，第 7–8 节列明无担保及责任范围。本书若将来发布转换产物，需保留原许可和修改来源记录；本次只做资料身份盘点，没有发布模型文件。

此前原模型许可副本 `labs/24-qwen3/LICENSE-Qwen3-configs.txt` 的字节 SHA 本次重新核到 `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e`，11,343 字节，版权行是 2024。本次只复核其身份和版权行，没有把它记作第二份全文许可新阅读，也不把这两个许可文本当字节相同。GGUF 固定五文件清单没有独立 NOTICE，结论限定在此提交的清单。

GGUF README 第 45 行写跟随“最新” llama.cpp，第 49 行给出未固定版本的 `./llama-cli -hf …:Q8_0 --jinja …` 示例；并未固定转换器或运行引擎版本。模型卡中的 `-hf` 名称没有固定到本次 revision，不能以它代替第 1 节的不可变产物身份。本次不检查这条历史示例与本书拟固定的 llama.cpp v0.4.1 是否兼容，不读取转换源码，不补造兼容命令；该接口由平行任务核查。

HF 网页“Use this model”等界面还会动态生成安装或服务片段。页面入口已浏览核存在，但这些界面片段不能混入固定 README 作者原文，更不能冒称已经运行。

## 6. 1309 可以采用的一条明确路径

**预制产物路径：** 只选择上表这一份官方 Q8_0，将原模型关系写成“发布者标记基座为 Qwen/Qwen3-0.6B；未提供精确转换来源提交”。读者实际取得文件后核文件 SHA，记录引擎版本、模板选择、上下文、停止和生成参数，再完成后续章节设计的最小读者任务。此时能复现的是固定预制文件输入，不能声称复现了从 `c1899de…` 到此文件的转换过程。本批没有进行这一步下载或加载。

**若课程要讲清从原始权重到 GGUF 的链条：** 应让读者从 `c1899de…` 的原模型及同提交配置、tokenizer、许可出发，先核各文件身份；由专门接口研究确认固定转换器 commit、Qwen3 支持、依赖与对应参数。再记录转换中间精度、最终 Q8_0 类型、所保留或改写的模板/特殊 token、实际命令、工具输出及产物 SHA，最后按既定同请求协议检查加载与输出。这里是完整来源记录需要满足的设计条件，不是已经执行的教程命令，也不承诺自行转换会得到官方发布文件的同一 SHA。

本批不另选第二份 GGUF，不因缺少精确派生 revision 而扩读所有社区文件。需要 CPU、Apple Metal、GPU 设计差异的是运行后端；同一文件身份不自动证明所有后端/版本兼容，也不证明能在某个内存预算下完成请求。

## 7. 实际读取、检查和没有做的事

本次全文读取 GGUF README 117 行、LICENSE 202 行、params 14 行、`.gitattributes` 40 行；完整查看两份固定 API 的字段与所有 siblings，并阅读其中两份模板文本、做静态字符串差异对照。API 附带的外链、Spaces、上游博客和仓库没有沿链接展开；它们的名字出现不等于读过正文。

原模型复用既有固定缓存，重新核 README/config/generation_config/tokenizer_config 的字节身份；实际重读 config 30 行、generation_config 13 行及模板相关字符串。原 README 本次只核身份，其此前全文阅读归原台账，不记成本次再次全文阅读。tokenizer_config 整文件经标准库 JSON 解析以取出 chat_template，解析不算全部 token 配置教学内容重读；tokenizer.json 本次未读、未取、未执行。

实际检查只有：安全限定的小文本获取；JSON 读取；本地 bytes/SHA-256；四个已取得 GGUF 小文本的 Git blob SHA-1 与 API 一致；原模板字符串相等、派生模板字符串不同；两个 GGUF API 响应字节相同；清单与实际缓存身份核对。无源码、Jinja、tokenizer、转换器、模型、Lab、采样、推理或性能执行；没有权重/GGUF GET、HEAD、Range 或 LFS 内容获取。

下载和文件元数据不证明模型质量、速度、内存峰值、软件兼容性、模板运行语义或精确转换来源。已下载小文本与 API 共 7 次响应，另有 2 份获取日志和 2 份从 API 字符串解码的模板文本；`.references/` 只作上游缓存，不提交。

## 8. 交接文件与停写边界

- `research/manifests/inference-local-qwen-artifacts.json`：取得的 URL/时间/字节/SHA、继承文件身份、完整原权重与 GGUF 文件元数据、模板来源、已知与未知项及本记录/台账身份。清单不包含自己的 SHA，避免循环。
- `research/reading/inference-local-qwen-artifacts-reading.jsonl`：逐项实际阅读范围，区分全文、身份复用与小范围重读。
- 本文：可采用的产物路径及未闭合转换条件。

本批完成后停止，不触碰已封模型/课程/实验、不写 docs、不执行 Git，不下载实际产物。向主任务交接的是研究完成和固定文件身份，后续本地运行章及引擎接口验收尚待各自任务完成。

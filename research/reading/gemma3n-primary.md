# Gemma 3n：官方页面、图表与实现证据

实际检查日期：2026-09-20（Asia/Shanghai；网页快照时间保存为 UTC 2026-09-19）。本记录是有界资料研究，不是 Gemma 全家族完成声明。未下载权重，未运行 Gemma 推理、训练、音视频模型或 GPU。

先全文读了 root 的 `gemma1-primary.md`、`gemma2-primary.md`、`gemma3-primary.md`、`gemma4-primary.md` 用于前后衔接；它们是协作记录，不计作本代理亲自读过相应论文。3n 本轮的直接阅读逐条登记在 `gemma3n-reading.jsonl`，文件和图片 SHA 在同前缀 manifest。

## 一手入口与实际范围

| 来源 | 版本或快照 | 本次实际阅读 |
|---|---|---|
| [官方概览](https://ai.google.dev/gemma/docs/gemma-3n) | overview.html/txt；页面标记最后更新 2025-11-01 | 全部正文，参数图实际查看 |
| [发布技术博客](https://developers.googleblog.com/en/introducing-gemma-3n-developer-guide/) | 2025-06-26 发布；developer-guide.html/txt | 全部正文，5 幅图片实际查看，含装饰头图 |
| [官方模型卡](https://ai.google.dev/gemma/docs/gemma-3n/model_card) | model-card.html/txt | 全部正文及所有 HTML 评测表；没有把链接中的论文当已读 |
| [版本发布页](https://ai.google.dev/gemma/docs/releases) | releases.html/txt | 全部发布记录；链接目标除另记者未读 |
| 四个 google/Gemma 3n HF 模型库 | 下表固定 commit | E2B-it README 全文；另外三份经完整 diff 阅读差异，其余映射为重复 |
| [MatFormer Lab](https://github.com/google-gemini/gemma-cookbook/blob/3c2935f537ecb667ad8444490e13f1edcfef993c/Gemma/%5BGemma_3n%5DMatFormer_Lab.ipynb) | 3c2935f537ecb667ad8444490e13f1edcfef993c | 全部 40 个 cell 的教学文字和源码；未执行下载、登录、上传、载入权重；未将旧输出认作本轮实测 |
| [官方切片配置](https://huggingface.co/datasets/google/gemma3n-slicing-configs/tree/cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e) | cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e | README、全部 16 行配置 CSV；README 链接图实际查看 |
| google-deepmind/gemma JAX 3n 目录 | 0513283af5afffa27390b6ede2facc35d0f16e08 | README、_gemma3n、_config、_layers、_modules、_transformer 六文件全文；未读本目录测试 |
| Hugging Face Transformers 3n 集成 | c587bc884db2c2e31fc2b8102314656b17aa07b1 | config/processor/audio feature extractor 全文；modeling 与 cache_utils 选定类，确切行范围见台账 |
| Transformers v4.53.0 历史构造器 | 67ddc82fbc7e52c6f42a395b4a6d278c55b77a39 | 仅 TextAttention、TextModel、ConditionalGeneration 构造及输出头绑定声明；其余未读 |

HF 模型库固定版本：

| 模型 | commit | 公开 API 的 safetensors 参数数（BF16） |
|---|---|---:|
| google/gemma-3n-E2B | c0ad2723802bade99f427667a609a03ae17a6a66 | 5,439,438,272 |
| google/gemma-3n-E4B | af70430f84ea4d7ac191aaa2bd8e14d2a5e8f6ee | 7,849,978,192 |
| google/gemma-3n-E2B-it | 5e092ebca197cdcd8d8b195040accf22693501bc | 5,439,438,272 |
| google/gemma-3n-E4B-it | c1221e9c62e34a43ab7ffacd1be0ea71f126ef10 | 7,849,978,192 |

README 可公开读取；各库的 config.json、generation_config.json、processor_config.json、preprocessor_config.json、chat_template.jinja 文件 resolve 请求均返回 401，本轮没有取得这些文件。另读取的是无需认证的 **公开模型 API 元数据**，其 `sha` 与固定版本相同，并公开 safetensors 计数和 IT Jinja 字符串；这不等于取得完整模型配置或分词器。API 响应原件已保存，字段阅读范围单列。

### 是否有 Gemma 3n 技术报告

官方概览、博客、模型卡、Notebook 的引用指向网页、MatFormer 等组成技术，模型卡的 citation URL 就是 Gemma 3n 官方文档。本轮在上述入口及限定 Google/DeepMind/arXiv 的检索中，没有确认独立的 Gemma 3n 技术报告。只能写“本轮未确认”，不能证明永远不存在。

已直接核对 [arXiv:2506.16392](https://arxiv.org/abs/2506.16392) 的标题、作者与摘要页：它是 State-Space Kolmogorov Arnold Networks for Interpretable Nonlinear System Identification，不是 Gemma 3n。没有阅读或引用其 PDF。MatFormer 对应 2310.07707；AltUp 2301.13310、LAuReL 2411.07501、USM 2303.01037 是后续原文研究入口，本轮没有声称通读这些论文。

## 总参数、有效参数与内存不能只用一个 B

实际查看 `images/overview-0.png` 和 `images/developer-guide-4.jpg`：E2B 图列总加载 5.44B，文本 1.91B、视觉 0.30B、音频 0.68B、标为 PLE 的部分 2.55B；条件是跳过未用模态并把相关表放到快速存储。它说明部署布局，不是总权重从模型中消失。

博客正文把 raw 总数粗称 5B/8B；四份 HF README 开头称 E2 6B、E4 8B。博客 Arena 图脚注又写 E4 总量 7B、内存中 4B。Notebook cell 37 的三个注释数值为：总数 5,976,833,408；text 4,456,156,768；排除 embedding 的 text 1,905,495,648。应保存各自原始位置，不把粗略数统一改为某一个值。

本轮从已读源码形状独立计数，得到了能精确对齐的部分：

| 项目 | E2，30 层、FFN 8192 | E4，35 层、FFN 16384 |
|---|---:|---:|
| 主输入 embedding，262400×2048 | 537,395,200 | 537,395,200 |
| PLE lookup 单表，262144×L×256 | 2,013,265,920 | 2,348,810,240 |
| 两张 embedding 合计 | 2,550,661,120 | 2,886,205,440 |
| 所有层均保留 K/V 参数时的 core | 1,905,495,648 | 3,980,491,248 |
| 同条件 text 总数 | 4,456,156,768 | 6,866,696,688 |
| 当前集成删去共享层闲置 K/V 后的 core | 1,884,521,568 | 3,949,030,128 |

最后两种构造需区分：当前 Transformers Attention 构造器只为前 20 层创建 K/V 和 K norm；共享的 10/15 层各少 `2×2048×2×256+256=2,097,408` 个参数。历史构造形式得到的 E2 text/core 与 Notebook 注释完全一致，但这不证明 Notebook 注释是重新运行后得到的。共享层的 Q、输出投影和 FFN 仍存在。

为避免把推断写成源码历史，另固定 v4.53.0：`modeling_gemma3n.py` L1264–1300 的 TextAttention 构造器确实为所有层创建 K/V/k_norm，再决定是否共享；L1517–1572 的 TextModel 构造包含两张 embedding。历史版本通过 `git ls-remote` 的 peeled tag 固定（GitHub REST 当时限流403）；只读上述部分，未声称通读旧版文件。当前与历史输出头都声明绑定，依然不能据此单独解释 Notebook 的完整计数差异。

**图中的 2.55B 与两张 embedding 的合计对得上，不能把它原样称为 PLE lookup 单表大小。** PLE lookup 单表约 2.013B。主词表在当前集成多模态 text config 为 262400 行；JAX text-only 配置写 262144，不能混用两份配置后还声称精确计数。当前 Transformers 默认 final_logit_softcapping=30，而已读 JAX 配置为 None，也不应默认二者完全相同。

公开 HF safetensors 总数扣除历史 text 数，两尺寸均剩 983,281,504；这和约 0.30B+0.68B 的图示接近，但本轮未逐张量计完音频/视觉/适配器，不将余数擅自精确拆分。Notebook 总数比 API E2 存储统计大 537,395,136，距主 embedding 数相差 64。可能涉及权重绑定、计数入口或运行版本，但缺完整配置和张量清单，**没有判定原因**。

如果只把 API BF16 元素按每个 2 字节计算，E2/E4 权重载荷约为 **10.132/14.622 GiB**。这既不是激活参数，也不是实际峰值内存；不包括 KV、激活、量化元数据、框架与临时工作区。博客“2GB/3GB 级”部署说法缺少足够精度、量化、上下文、后端条件，不能充当通用运行门槛或本轮测量。

## MatFormer：按训练过的嵌套结构切，不是剪任何模型都行

博客图 `developer-guide-2.jpg` 表示 E4 为 7 个五层 block（35 层）、8×FFN，E2 为 6 个 block（30 层）、4×FFN。官方切片 CSV 和 Notebook 明确：E2 跳过原始 **0 起始层 20–24**，FFN 宽度从 16384 取前 8192；保留的层重新编号。不是“删掉最后五层”。

在 PyTorch 权重布局里，gate/up `[I,D]` 截前 I' 行，down `[D,I]` 截前 I' 列；PLE 和 per-layer projection 必须一起按保留层重排。Notebook 还保护 18/19 两个 KV 来源层，更新共享层数与稀疏激活配置。示意图的“跳过 block 5”与 0 起始 20–24 一致。

CSV 的 16 个方案都有完整层数、FFN 列表、跳过层和 **预训练模型 MMLU** 数。它不是 IT 模型卡的 MMLU 0-shot 表。CSV 为 E2 50.90%、E4 62.30%；某些中间尺寸为 63.40%。图横轴是 **effective B**、纵轴 MMLU 5-shot，不是总参数或所有任务综合能力。没有误差条或本轮复评，不能推断所有小模型都更优。最后一条方案名含 E3.79B，但参数字段写 3.74；保留原始标签/字段，读取具体配置计算，不用名称替代数值。

Notebook 声称已选配置较优，不等于搜索覆盖所有配置；源码 `safe_string_to_list` 使用 eval，课程原创实现应采用限制表达式解析，不能复制其“safe”名称当安全保证。Notebook 本轮只阅读，未执行权重下载和发布。旧仓已提示迁移到 google-gemma/cookbook，后续实践需另锁维护中的 Notebook，不能把旧示例安装命令当现行锁定环境。

本轮 `gemma3n-evidence.py` 用小矩阵验证了“前缀 FFN = 原 FFN 末尾隐藏分量置零后的结果”，这是代数等价；未证明随机剪裁就有 MatFormer 的质量。博客明确首发实现尚不支持每次请求任意动态切换 E2/E4；不能把架构潜力写成已可调用接口。

## PLE、AltUp 与跨层 KV

令 token t 的主表示为 x，PLE 单表 `E[t,l,:]` 大小 P=256。已读 JAX 和 Transformers 表明：将 x 投影到 `[L,P]`，归一化；查 token/layer 的表向量并乘 sqrt(P)；两路合并后乘 1/sqrt(2)。每层再用当前隐藏表示产生 GELU gate，与该层输入逐元素乘，投影回 D 并归一化。因此可复用的是 token-ID 相关的表项，不能把依赖 x 的投影、层门控及数据搬运也当成免费缓存。

AltUp 保留 4 路表示，预测其变化、只让 active 路进入主要 Attention/FFN，再用 innovation（实际 active 输出减预测 active）修正各路。它不等于 4 个独立大 Transformer，也不是 MoE token 路由。LAuReL 是秩 64 的两段投影残差增强；仅读实现，不据此声称复现原论文实验。前十层 Gaussian top-k 用均值/总体标准差及正态分位数设置阈值，再 ReLU；**0.95 是分布假设下目标，不保证实际恰好 95% 元素为零**。

注意力为 D=2048、Q=8 头、KV=2 头、head_dim=256，每组四个 Q 头共享一个 KV 头。四局部一全局，局部窗口 512；局部 RoPE base 10000，全局 1000000。Q/K 归一化后源码 attention scaling=1，不能自动补上 1/sqrt(256)。

前 20 层各有自己的 K/V；后续局部层读第 18 层，全局层读第 19 层（均 0 起始）。新层仍使用自己的 Q 和自己的隐藏表示。`shared_kv_states` 传的是本次 forward 需要的 K/V，包括预填充时可能长于窗口的中间结果，不能只拿持久缓存的尾部去替换整段 prefill 所需状态。

在 B=1、T=32768、KV 两头、每头 256、每元素 2 字节条件下，若用 16 个局部来源×512+4 个全局来源×32768，K/V **逻辑账**为 272 MiB。当前 DynamicSlidingWindowLayer 保留 W−1=511 个位置，逻辑张量元素约 271.969 MiB。共享层本身不再创建 cache layer。无共享、仍四局部一全局的同条件对照为 E2 408 MiB/E4 476 MiB。

这些数字不是分配器内存。已读 DynamicSlidingWindowLayer 用切片 view 保留尾部，可能仍引用较大 backing storage；prefill 的 concat/full states、mask、位置和激活另算。本轮 CPU 玩具例中 view 的 numel 为 224 字节但底层 storage 为 1024 字节，clone 才为 224。已读 JAX `init_cache` 又为每层分配相同 cache_length，若设 32768，则仅 K/V 初始化账 E2 为 1.875 GiB、E4 为 2.1875 GiB；后续编译、别名与内存复用未测。不能用架构的理想逻辑账替代某实现的实测峰值。

## 音频、视觉与角色格式

博客给 MobileNet-V5-300M 图像编码器，256/512/768 三种方形输入分辨率；模型卡称每张图 256 个软 token。当前 Transformers VisionConfig 指向 timm 的 `mobilenetv5_300m_enc`，get_image_features 把空间输出重排为 `[B,256,2048]`，经缩放、归一化和投影并入语言模型。JAX3n README 明确当前只支持 text generation，却留有 SigLiP 路径；不可用它的占位视觉配置说明正式 3n 的视觉编码器。本轮未读 timm 的完整 MobileNet-V5 实现，也未进行图像编码。

音频是 USM 思路的 encoder。feature extractor 默认 16kHz、32ms 帧、10ms hop、128 个 mel 通道；最大 480000 样本即 30 秒。两次时间 stride 2，随后 reduction 4，合计约 160ms/输出向量，即 6.25/s。边界帧长、padding 和 mask 会影响精确长度，不能直接向下取整 `秒×6.25` 作为所有输入的有效长度。AudioConfig 的隐藏维度 1536，12 个 Conformer block，局部 chunk=12、left=13、right=0；这些是公开类默认值，不是未取得的 HF config.json 原件。

Processor 为每段音频预留 188 个 placeholder；模型把短音频编码补到 188，再经音频投影并入文本位置。因此短片段“有效音频向量”与实际占用的 prompt 槽位要分开。视频是图像帧等输入的处理路线，不能由视频支持推断模型生成视频。本轮没有读完整视频帧采样实现。

公开 HF API 两个 IT 模板相同。本轮 Jinja 实际字符串渲染确认：assistant 输出成 model；user/assistant 轮次交替；首个 system 内容合并到首个 user 文本，未另建 system turn；图像/音频产生 `<image_soft_token>`/`<audio_soft_token>`，后由 Processor 展开。模板本身未出现 video item 分支，不据此否定高层视频预处理，也不假装验证过它。没有载入 tokenizer 或模型；字符串成功不证明 token ID、语义服从或生成能力。

## 训练与评测证据的界限

模型卡公开约 11T token、多模态/网页/代码/数学和 140+ 语言，数据截止 June 2024，TPUv4p/v5p/v5e、JAX/Pathways。未公开可完整复现的逐阶段混合比例、模型各阶段 token 分配、嵌套损失权重、优化器配置、芯片数量时长、细分成本或完整后训练配方。不可套 Gemma2/3 的蒸馏/RL 配方补空白。

已读评测表需一起保留 PT/IT、n-shot、指标和精度（卡片称 float32）。较大的 E4 也并非每项更高：GPQA Diamond E2 24.8/E4 23.7，ECLeKTic 2.5/1.9。LiveCodeBench v5 表为 18.6/25.7，另一未标版本的附加表为 13.2/13.2，不拼成同一实验。Arena 图为 **2025-06-25、style control removed** 的截面，E4 1303，图给 95% CI +6/−8；不称现在排名。安全评测多为英文且主要定性描述，不能据“过滤隐私数据”写绝对隐私保证。

## 后续模型入口，未扩大成本轮全读声明

发布记录确认需要家族覆盖表跟进 Gemma4/12B Unified/MTP（root 已另行研究）、TranslateGemma、MedGemma1.5、Gemma Scope2、FunctionGemma、T5Gemma2、VaultGemma、EmbeddingGemma、270M 与更早分支。这里只读发布列表，未读这些分支全部模型卡、论文或实现。

另外已打开并固定 [DiffusionGemma 概览](https://ai.google.dev/gemma/docs/diffusiongemma) 全文：它是基于 Gemma4 26B A4B 的实验分支，按 token block 迭代去噪；这是自回归之外路线的后续研究入口。当前只读取概览，不把搜索结果中的模型卡数值或实现速度当已核结论，也不把它并入 3n。发布列表不是唯一发现入口，仍须逐分支补原始报告与代码。关于量化后内存和推理性能的概览宣传需另核配置/实现后再采用。

## 可转化为原创实验的内容

`gemma3n-evidence.py/json` 已真实跑 CPU 算术、16 行切片计数、PLE 查表等价、FFN 前缀等价、KV 来源与逻辑字节、storage view 反例、4 个模板行为检查。程序默认只打印，可选 output 用独占创建拒绝覆盖。实验不是 Gemma 小模型训练，更未复现 MMLU、端侧速度或音视频能力。

后续成文优先做三件事：用两张 embedding 账说明有效参数；用四局部一全局的 25 层小示意说明 18/19 来源；用原创小矩阵和同输入比较完整/前缀 FFN。若延展训练，必须实现共同训练目标并与单独训练的小网络对照，不能只切随机矩阵就宣称复现 MatFormer。

尚未完成：独立 3n 技术报告未确认；受限的实际配置/分词器文件未取得；音频全部内部层、timm 视觉源码及测试未通读；四篇组成技术原论文未通读；没有模型实测/权重逐张量清点；Notebook 总数差异尚未完全解释。这些不影响已核对的具体形状和算术，但限制了“全模型精确复现”的说法。

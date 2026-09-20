# Gemma 4 专题作者回读记录

2026-09-20。此文件补充根代理的 `gemma4-primary.md`，不覆盖原研究，不把原研究的全文范围记为本人的回读。设计已获根代理批准：`model-gemma-4`/115、`paper-gemma-4`/119、`lab-gemma-4`/117。

## 原报告：17 页文字和全部图表

来源 `2607.02770v2`，PDF SHA `b20b25f18d76217d0c49c89f9ed1ffe3cf1912cd8ce710e1a325977653c7bfa6`。本次分批实际读取 p1—4、16，p5—8，p9—15、17 的逐页文字；实际查看 PNG p2、3、4、5、6、7、8、16、17，覆盖 Figure 1—2、Algorithm 1、Table 1—12。p9—12 的参考文献与 p13—15 的贡献者名单已看到，不能算成引用论文全文。未对没有图表的其余页面另行做图像检查。

| 物理页 | 具体理解、可教内容与证据边界 |
|---|---|
| 1 | 五种尺寸并非同一架构等比例缩放。thinking 增加测试时生成，QAT 改数值表示，MTP 改解码调度，KV 改保存方式；这些分别影响不同成本。报告首页为 2026-06-19，arXiv v2 为 2026-07-24，日期不能混为首次发布。 |
| 2 | Table 1 分开列 audio/vision/embedder/einsums/drafter；E2 的 PLE 是 2340M，普通 embedder 是 400M。3.8B active 与 einsums 的 2.8B active 统计边界不同。K=V 在 E2/E4 明确例外；它们采用跨层共享。Table 2 给 TPU 数与分片，未给训练时长。ViT 是 16 像素小 patch；E2/E4 音频仍是 Mel 和 12 层 Conformer。 |
| 3 | 12B 是 48×48×3 原始像素与 640 点原始波形的投影。没有额外音频位置编码不是整个 decoder NoPE。Table 3 是 text-only、32k、int8 KV；表头 Gb 与 bf16 数量级不合，不能当作精确资源指南直接复制。Figure 1 显示 drafter 各步仍有依赖，并读主干的 local/global 预填充 KV。预训练只交代数据领域、Jan 2025 截止与过滤方向。 |
| 4 | 150M 视觉编码器 400→200MB 包含编译开销；44% 延迟比较还换了更新硬件。音频 390→87MB 是盘上大小。四层 drafter 为三局一全，独立 embedding；d×262000→d×4096 只是一处矩阵乘法。Table 4 为 Jun19 Arena 历史快照，有 CI；不改称当前排名。 |
| 5 | Table 5 默认 thinking，但 Gemma3 27B 标 non-thinking。E2 的 AIME37.5>20.8，而 MMLU-Pro60.0<67.6，任务间并不一致；不能概括“E2全面等于27B”。§3 说 post-training 类似3、增加思考，但没有公开足够的奖励/损失/预算重建训练。PT `<eos>` 与 IT `<turn|>` 区分明确。 |
| 6 | Table 6 为 1120 vision tokens，Table12 是280；Gemma3 另有 Pan&Scan 与 non-thinking 条件。E4 Infographic70.0 低于 Gemma3 的70.6，正文“所有视觉评测等于或更好”不能机械照写。OmniDoc 是越低越好。安全部分只有方向性叙述，缺少样本分母与数值区间。 |
| 7 | Table7 的 FLEURS 混用 WER 与韩/日/中 CER，AVG 不是所有语言统一 word-error 总量。E4 阿语.162 比 E2 .143、更比3n E4 .101差。Table8 的12B ASR只有10语种、翻译6语种，不能直接混入Table7的12/7语种平均。390→87MB是编码器磁盘，不是整个运行内存。 |
| 8 | Table9 without thinking。RULER accuracy、LOFT recall、GraphWalks F1、MTOB chrF问的问题不同。12B kgv→eng 从half37.3到full32.9说明更长输入并不保证更好。安全测试声明没有外部filter，但未给足够独立复算统计。 |
| 9—12 | p9接结论，随后参考文献。部分引用可作为后续p-RoPE/QKV设计研究入口，本轮不把书目当已读论文。结论中QAT/MTP“compute/memory”概括不能代替前文实际流程。 |
| 13—15 | 贡献者名单；记录为非教学正文，不以名单数量增加教程阅读成果。 |
| 16 | Figure2明确是72个16×16 patch先经过视觉encoder，表示再3×3池化到8token。它描述带encoder路线；12B Unified代码采用原始像素重排。Algorithm1尺寸向下对齐到48倍数，572×1024→96×192只用8/10预算，比例有舍入变化；极端长图原伪代码可能得零边，实际processor有保护。Table10是ViT尺寸。 |
| 17 | Table11的`[BOS]`是token标识，caption明确不能把该字符串分词。工具语法和当前固定template有版本关系。Table12比Table6显示细字/文档更依赖高token预算：12B Infographic58.7→88.4、OmniDoc.408→.164；E2 MATH-Vision53.0→52.4说明不是每行单调提升。 |

## 模型卡、配置与模板

实际阅读全文：缓存 `arxiv-2607.02770v2/model-card.txt`、`releases.txt`。卡把 E2 写2.3B effective/5.1B including embeddings、E4写4.5B/8B；12写11.95B、31写30.7B、26写25.2B total/3.8B active。不能把卡的“quick lookup”推广到整张 tied output embedding 的词表输出投影。卡 CoVoST E2/E4 为33.47/35.54，与报告35.4/38.2不同；卡12B均值附排除中文标记，原报告还缺Hindi等列，未找到足以把差异解释成同一条件的数据。

实际完整读取五份固定 `config.json`：E2 `3e22461...`、E4 `ee0ef602...`、12 `707f0a3...`、26 `4d7ae498...`、31 `842da379...`，完整 revision 见设计与既有 manifests。全文读取五份 `generation_config.json`。它们都推荐 temp1/topk64/topp.95；这是生成配置，不证明所有评测用了它。generation 的 stop IDs 包含50，语义本轮未知；12额外 suppress EOA258883/EOI258882。

完整读取 E2 和12 两份 `chat_template.jinja`；首次合并输出截断 E2 的工具响应部分，随后补读 E2 L261—305、L301—EOF，补齐缺口。12 的完整输出未截断。对其它3份核 SHA：E4 与E2一致；26、31与12一致，按重复映射而非另记全文。模板注释发布2026-07-09；12/26/31非thinking会在新生成前放空thought块，E2/E4不放。工具参数要求mapping，tool结果可接同一model turn；历史thought默认剥离、preserve条件另设。模板只规定格式，不证明agent任务成功。

官方release说明首四尺寸2026-03-31、MTP四尺寸2026-04-16、12B Unified2026-06-03。未进一步读取所有历史发布链接。

## JAX 固定源码的实际范围

固定 `google-deepmind/gemma` revision `0513283af5afffa27390b6ede2facc35d0f16e08`，并非外层workspace Git HEAD。

- `_gemma4.py` 全文：E2/E4不K=V；31/26只global启用。E2共享层FFN6144→12288，E4不加倍。26专家704、共享2112。默认 `text_only=True` 会去掉媒体encoder。这份入口没有12B Unified类。
- `_modules.py` 全文（分段L1—201、202—425、426—665、666—EOF）：PLE查表与输入投影相加/√2，每层在FFN残差后由GELU门控注入、最后skip_scale；主embedding还用于decode。Attention K/V共用的是投影输出，K scaled RMS、V unscaled RMS，再只旋转K。全K/fullV仍写缓存；共享层接来源KV，仍存在额外原投影计算TODO。
- `_layers.py` 全文：RMS eps1e−6，scale直接乘、初始化ones；不同于某些用1+weight表示的实现。无需把JAX rsqrt和PyTorch双精度公式说成逐位一致。
- `_config.py` 全文：共享区间以最后unshared global/local层作来源；cache初始化每层都按同一 `cache_length` 分配完整K/V，local窗口不自动缩短分配。
- `_moe.py` 全文：router用未做FFNnorm的输入经自己的RMS、1/√D和可学scale；softmax/top-k选中项再归一化，有每专家scale。`MoE`广播所有专家再掩码；`MoERagged`按专家排序、ragged dot和还原。两条路径的数学输出目标与执行成本分开。
- `gm/math/_positional_embeddings.py` 全文：两半配对，部分旋转仍以完整head_dim作指数分母，未旋转角由inf timescale给零角；Lab用相同数学配对，自己实现并用显式旋转矩阵核验。
- `_transformer.py` 部分：L109—200、350—436。读取block装配、每层来源cache、逐层forward及cache调用；没有全文读取媒体混合/整个框架。实际采用的共享路径由已读config/modules共同补足。后续若正文使用额外方法，再记录实际范围。

## Unified 固定源码的实际范围

固定 HF revision `c587bc884db2c2e31fc2b8102314656b17aa07b1`，不等同于当前本地已安装Transformers版本；实验不导入该库。

- `image_processing_gemma4_unified.py` 全文：小patch变大patch是按坐标重排像素；重排完成后才pad，坐标−1。processor缩放长宽、原始像素rescale、原始patchify、merge、pad到budget。支持70/140/280/560/1120。长宽舍入保护与原Algorithm1范围不同。
- `feature_extraction_gemma4_unified.py` L28—EOF：完整类/方法；文件顶端imports未单列通读。最后不完整帧仍mask true；batch额外padding的mask由父类pad提供。未运行父类或整库。
- `modeling_gemma4_unified.py` L764—875、912—980、1022—1085、1131—1161：两个完整embedder、block-ID辅助、get_image_features、部分placeholder helper、媒体scatter范围、完整get_audio_features。视觉链为LN→biasedLinear→LN→二维位置→LN→无scale RMS→无biasLinear；最后完整输入模块49922304参数。padding位置仅使位置项为零，不能保证完整embedding为零；真正进入序列前按有效coords筛选并核placeholder数。音频640→3840无额外downsample。没有重读完整文本decoder与生成框架。
- `processing_gemma4_unified.py` L161—296：图像数校验结尾、image/video/audio替换、token数计算。音频placeholder数用有效mask.sum；`_compute_audio_num_tokens`形参sampling_rate明确unused，不代表重采样。

## 本轮验证边界

本次实际读根代理 `gemma4-evidence.py`、`gemma4-unified-evidence.py/json`，未运行会覆盖旧结果的脚本。后续 Lab40 为原创输入、原创实现、独立oracle与实际结果；原先65/26检查数不计入Lab40。报告知识不构成完整预训练、后训练、QAT配方公开；不以未运行整模型的CPU算术回答真实质量或GPU速度。

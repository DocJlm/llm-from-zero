# Gemma 4：技术报告、模型卡与实现核对

维护记录，2026-09-20。正文撰写前的一手材料阅读，不等于已完成 Gemma 家族专题。

## 版本与实际范围

- 技术报告固定 arXiv `2607.02770v2`（2026-07-24），PDF 页首日期为 2026-06-19。SHA256 `b20b25f18d76217d0c49c89f9ed1ffe3cf1912cd8ce710e1a325977653c7bfa6`。正文、参考条目、贡献名单、附录共 17 页提取文字全部读完；实际查看原页图像 2–8、16–17（9 页），其他页没有额外图像复核。读参考目录不算读完被引用论文。
- Google 模型卡 `https://ai.google.dev/gemma/docs/core/model_card_4` 的已保存正文 19,165 字符全部读完；版本见 `research/manifests/gemma4-primary.json`，不把网站导航算正文。
- 同一快照 releases 页面 2,126 字符全部读完。Gemma 4 四尺寸 2026-03-31、MTP 2026-04-16、12B Unified 2026-06-03；不能把 arXiv 上传日当所有模型首次发布日期。
- 已全文读 JAX 仓库 Gemma4 `_gemma4.py`、`_config.py`、`_modules.py`、`_layers.py`、`_moe.py`、`_transformer.py`、共享math `_positional_embeddings.py`、vision `_preprocessing.py`、`_images.py`，共9文件。仓库快照提交 `0513283af5afffa27390b6ede2facc35d0f16e08` 来自既有 manifest，而非目录上的父仓库 Git HEAD。其他视觉/音频模块仍未全文读。
- 五个官方 IT 仓库的 config、generation config、chat template 已按 HF revision 保存到 `research/manifests/gemma4-configs.json`。五份config和五份generation config全文已读；模板先读完整E2B，再读完整E2B→12B差分。SHA确认E4B模板等同E2B，31B/26B等同12B，共2种模板而非5份独立教材。
- Unified另固定Transformers `c587bc884db2c2e31fc2b8102314656b17aa07b1`，全文读configuration、modeling、processing、image_processing、feature_extraction五文件；不是全框架通读。见`gemma4-unified.json`。未因生成文件头声明而将未读的modular源文件标成已读。
- 未下载模型权重，未运行 Gemma 推理、预训练、QAT 或 MTP 性能测试。

## 逐页观察

### 第 1 页：几种节省发生在不同地方

思考输出增加测试时计算；local/global 混合减少历史缓存；QAT 降低权重及部分激活精度；MTP 用小模型先提出候选再验证。不能把它们共同写成“模型变小了”。12B 的 encoder-free 是输入投影方式变化，并非直接用字符分词器编码 RGB。Apache 2.0 是本代报告的发布说明，不能外推到所有历史 Gemma 权重。

### 第 2 页：有效大小、模态编码器和缓存共享

表 1 把音频、视觉、Embedder、Einsums、Drafter 分开。E2B embedding 为 400M＋2,340M，后者是 PLE；矩阵运算部分 1,870M，另有音频 305M、视觉 150M、drafter 76M。名称 E2B ≠磁盘只存 2.3B 权重。E4B 同理（670M＋2,820M、3,940M）。26B 的 24,500M/2,800M 是表中 Einsums 总/激活栏，还需看 embedding 与模态模块，不能当全模型总/激活量。

RMS pre/post norm、QK norm；E2B 4:1 local/global，其余 5:1。**全局 K=V 排除 E2B/E4B**，卡片概述省略此例外，写作优先明确。全局 p-RoPE 0.25，theta=1M；局部普通 RoPE theta=10k。E2B/E4B 的跨层缓存共享比例 20/35、18/42 与同一层 K=V 是两件事。37.5% global KV 节省需要核对实际存储表示，不能直接当总推理显存节省。

表 2 的 TPU 数据/序列/副本划分乘积对应芯片数：E2B 16×8×32=4096；E4B/26B 16×16×24=6144；12B v4 12288；31B v6e 10240。无训练步数/时长/利用率/价格，不能据芯片数编造预算。

视觉 150M/550M ViT、patch16、轴向 2D RoPE＋绝对位置、非因果视觉注意力。音频小模型 305M 两卷积＋12 Conformer，与 680M 前代相比。语音 40ms 连续表示，不用 VQ 离散码。

### 第 3 页：12B 原始输入与内存口径

12B 单个 RGB patch 是 48×48×3=6912 个数，经约 35M 参数投影并加二维位置、LayerNorm。音频 16kHz×0.04s=640 样本，直接线性投影；“无额外音频位置编码”不是 LLM 本身无位置。其他模型的视觉/音频编码器预训练时冻结，12B 不沿用这两个编码器。

表 3 明确 text-only、32k context、int8 KV。caption 写 `Gb`，bf16 31B=64.0 的数量级更接近 GB 而非 gigabit；暂标单位疑点，不能照写成精确通用内存。MoE `52.0/7.6` 与 `16.2/2.8` 不能解释为所有权重只占激活子集大小；E2B/E4B 又排除了 PLE 等口径，需实际 runtime 核实。量化 mixed int2/int4 W、int8 A 与 Q4_0 是不同方案；未公开足够 QAT 超参。

训练数据来源为网页/代码/图像/部分模型音频，截止 2025-01；未给 token 总量、配比、去重阈值、学习率计划。分词 262k SentencePiece，数字拆分、空白保留和字节编码；确切 vocab_size 待 config。

图 1 MTP 用上一时点主模型末层激活和候选 token embedding，经 concat/down-proj；4 层 drafter 交叉读取主模型已 prefill 的 local/global KV。不是一次并行输出任意多 token。

### 第 4 页：排行榜时点与 MTP 条件

Arena 表格是 **2026-06-19** 历史快照，含 95% CI，不是当前排行榜，也不是所有人类任务都胜出。31B 1451±8、26B 1438±8 等不能和另一日期榜单混比较。

视觉量化声称 forward 内存含编译开销 400→200MB；与前代比较延迟低 44% 又使用 newer hardware，无法隔离纯模型/量化收益。音频磁盘 390→87MB 约少 77.7%，不是所有运行时内存都少同样比例。

MTP 宽256用于E2B/E4B，宽1024用于26B/31B，3local＋1global、独立embedder；这里没有说明12B drafter宽度。小模型词表投影改用候选token簇 top-k，末矩阵 d×262000→d×4096，是某算子的缩减，不能直接换算整模型速度。无本报告接受率曲线、完整速度对照或硬件条件。

### 第 5 页：thinking 与 non-thinking 不同预算

表 5 除明确标识外是 thinking；Gemma3 27B 是 non-thinking，不能归因差异全部来自参数架构。E2B AIME2026高于27B，但MMLUPro60<67.6、GPQA43.4接近42.4，任务差异比“十倍小一样强”更有教学价值。Tau2分任务不完全随模型尺寸单调。

JAX/Pathways/GSPMD/XLA、优化器状态分片与故障重配是系统层描述，不包含完整可复训配方。PT EOS 与 IT `<turn|>` 不同；不能给不同训练类型统一追加一个结束字符串。

### 第 6 页：视觉分辨率也是评测条件

表 6 使用上限1120视觉token，Gemma3用Pan&Scan且不思考；附录280另有表。OmniDocBench编辑距离越低越好，其余多数分数越高越好；表格必须标方向。安全部分描述开发评估流程，无细分样本量/攻击成功率数表，不可写出未经披露的百分比。

### 第 7 页：语音平均值不能混口径

表 7 CoVoST 的7语言平均为35.4/38.2，提示“先转写后翻译”；ASR英等WER与中日韩CER混列，AVG不是“每百个词有几个错”的统一解释。E4B阿拉伯语0.162比E2B0.143更高、比前代E4B0.101也更高，平均改善不等于每个语言改善。12B表8列10个ASR语言（无中文/印地语），翻译6个方向（无中文）。不能把模型卡的音频值直接当同一表。

### 第 8 页：更长不是总更好

表9全部 **without thinking**。RULER32k→128k、LOFT、GraphWalks、MTOB衡量不同能力。E4B在MTOB eng→kgv半本37.8低于Gemma3的41，正文“E4B outperforming”不应写成所有条目。12B MTOB kgv→eng半本37.3、整本32.9，也说明增加上下文可能变差。需保留任务、方向、长度和指标，不能仅标256k就承诺检索/推理都可靠。

### 第 9–12 页：结论与参考范围

结尾第9页将QAT/compute与MTP/memory表述和前文侧重点交换，教程按实际机制解释即可。参考条目逐条读过，没有将所有被引用论文标成已读。需后续独立读Gemma1/2/3/3n、p-RoPE、QKV共享、EAGLE与推测采样来源；报告“类似Gemma3”不能替代完整后训练说明。

### 第 13–15 页：贡献名单

全文已读，属于署名贡献信息，非教学正文，不增加独立技术教程计数。

### 第 16 页：尺寸算法可手算，边界须说明

550M ViT width1152/MLP4304/16heads/27layers；150M width768/3072/12heads/16layers。图2示例原572×1024，p16、pool3、budget10，目标96×192、72个原patch合8个soft token。以同一缩放因子求理想高宽，再各向下取48倍数，所以并非精确保持宽高比，也不是耗满预算。

算法1只给floor，没有细长图片的最低一块保护：H/W比小于1/N时可能得到0高。后续对照实际processor；不能把论文简短伪码冒充生产代码完整边界处理。图注“closest match”也不等于搜索了全部离散高宽组合的全局最优。

### 第 17 页：控制 token 与分辨率消融

Table11 `[BOS]` 是说明性标记，必须添加ID或tokenizer选项，不能编码字面字符串。system/user/model、think、thought/channel、function declaration/call各有控制token；例子不是标准JSON函数调用，需template核查。图例包含上轮thought，但模型卡更明确正常多轮去掉历史思考、工具调用轮保留，应记录来源层级与更新差异，不手拼通用模板。

280→1120通常改善细字表格：12B Infographic58.7→88.4、OmniDoc .408→.164。E2B MATH-Vision53.0→52.4反而小降，不能宣称多视觉token所有任务都更好。注意1120是最大预算，不等于所有宽高图都输出1120。

## 模型卡的补充与保留疑点

- 名义E2B有效2.3B/含embedding5.1B，E4B4.5B/8B；12B11.95B，31B30.7B，26B总25.2B/活跃3.8B。报告表1采用四舍五入和部件口径，后续以配置/张量计数解释，不强行把每项拼成相同总数。
- E2B35层/512局部窗口/128k，E4B42层同窗口；12B48层、31B60层、26B30层均1024窗口/256k。MoE128路由专家选8＋一个共享分支；共享分支大小未必等于一个路由专家。
- 所有输出是文本，图像/视频/音频是输入能力；视频由帧处理。音频仅E2B/E4B/12B，30s；视频60s按1fps。不能写成原生音视频生成模型。
- 网页推荐温度1/top_p .95/top_k64，是推荐采样配置，不等于每个报告评测都用这套。正常多轮去除历史思考，工具轮例外；API assistant role与serialized model角色区分。
- 模型卡CoVoST E2B33.47/E4B35.54与报告表735.4/38.2不一致；12B38.5*排除中文的集合也不同。待查评测集合/版本，绝不任选有利数字合并。
- 页面概述“140语言支持”与具体“35+开箱语言、140+预训练语言”不是同一能力承诺。预训练存在不保证每种语言同质表现。
- 预训练token数、优化器与调度细节、thinking数据构建和RL算法/预算、各阶段数据占比、完整QAT校准与速度条件均仍未知。

## 面向课程的用法

先让读者分别计算“需存哪些参数”和“每步用哪些参数”，再看PLE/MoE命名；用8个视觉token的手算连接像素、patch、pool和LLM上下文；以不同分辨率的同模型表理解评测控制变量。全文解释以机制与可复算例子为中心，不把报告缺陷清单搬成教程。

## 配置与代码逐文件核对

五个HF revision及SHA见`gemma4-configs.json`，已读全部15个选定文件，重复模板与generation config按字节映射。统一词表实际262144，输入/输出词嵌入绑定。名称与尺寸如下：

| 型号 | width | 层数/local/full | query heads | local KV heads/d | global KV heads/d | PLE |
|---|---:|---|---:|---|---|---|
| E2B | 1536 | 35/28/7 | 8 | 1/256 | 1/512 | 每层256；后20层共享前面缓存 |
| E4B | 2560 | 42/35/7 | 8 | 2/256 | 2/512 | 每层256；后18层共享前面缓存 |
| 12B | 3840 | 48/40/8 | 16 | 8/256 | 1/512 | 无 |
| 26B-A4B | 2816 | 30/25/5 | 16 | 8/256 | 2/512 | 无 |
| 31B | 5376 | 60/50/10 | 32 | 16/256 | 4/512 | 无 |

head维度不是简单width/query_heads，因此不套用普通GPT的4d² attention参数公式。小模型audio_config的output_proj_dims1536（E4B也如此）是模态模块接口，不能直接当LLM宽度。

- `_gemma4.py`：E2B共享层的FFN从基础6144加倍为12288；E4B不加倍。26B共享dense FFN宽2112，是路由专家704的3倍，“一共享专家”不等于相同宽度。四个类默认text_only=True，构造时可去掉模态模块。此固定JAX入口没有12B Unified类，不能借31B的视觉代码说明12B真实输入投影实现。
- `_config.py`：E2B独立缓存源是0–14，后续global读14、local读13；E4B独立源0–23，后续global读23、local读22。共享的是末尾对应类型的已计算KV，而非所有层都读取第一层。init_cache当前给每层分配相同cache_length的完整K/V数组；未在这里实现local ring大小缩减或partial-RoPE压缩分配。
- `_modules.py` Embedder：主表[V,D]乘√D；PLE表[V,L,256]，E2B **2,348,810,240** 项、E4B **2,818,572,288** 项；另一份[D,L,256]将当前输入投影/RMSNorm后与查表值相加除√2。block里GELU门控逐层输入，经投影/RMSNorm残差加回，不只是将静态表直接加到每层输入。
- 同文件Attention：K=V只代表同一原始线性投影；K使用带学习scale的RMSNorm并做p-RoPE，V用无scale的RMSNorm且不旋转。**最终K/V数组通常不同**。若另设计压缩表示，可存无旋转V加K的旋转坐标，其他K坐标由scale×V重建；比例(1+.25)/2=.625，即37.5%是这种全局缓存表示的条件算术。当前参考Attention仍显式返回完整`k`与`v`数组，不能宣称运行此源码自动达到报告节省。
- 同文件mask：`_create_sliding_mask`本身是左右邻域，另与调用方因果/图像双向mask组合。不能仅复制局部mask到语言模型就认为已防未来泄漏。GQA分组乘法与单KV广播不同路径；该参考QK norm后点积没有另写1/√d，应按源码解释，不机械补一项。
- `_layers.py`：RMSNorm mean-square+1e-6、可学习scale；ClippedEinsum有输入/输出边界参数，默认±inf不是默认有限裁剪，QAT/权重需实际提供有限值。Einsum支持w_scale和shared-scope字典兼容。
- `_moe.py`：router另对未经过FFN norm的残差输入归一化，再乘1/√D及router_scale；softmax后approx_max_k，选中权重归一化；每专家另有输出scale。dense演示路径将所有专家结果mask回来，实际Block使用MoERagged按专家排序ragged_dot再恢复顺序；“只激活8”描述实际稀疏路径，不意味着任何示例实现都只计算8。
- `_transformer.py`：各block依次取当次new_cache中的源层缓存，E2B共享层FFN加宽在_get_hidden_dim生效。全局mask始终因果，26B/31B的滑动层可让同图像区域双向，仍受局部window约束。终端logits softcap30；return_last_only减少词表投影位置数，不省掉前面的整段encoder/backbone。text_only默认和图文分支要分清，未运行模型。
- `_positional_embeddings.py`：p=.25只旋转前一半坐标的前四分之一及后一半对应位置；频率指数分母仍是完整head_dim，不能换成rotated_dim。未旋转角度用infinite timescale得到0，保持坐标。
- vision `_preprocessing.py`：实际get_target_dimensions补了论文伪码未展示的0边保护。1×10000、10 soft-token预算返回48×480，而非0×长边；原572×1024返回96×192/8token。预处理RGB/PIL bicubic再缩放0–1；`_images.py`另有JAX路径先float再resize，不能假定两库插值字节完全相同。
- `_images.py`：patch按行优先展开，坐标(x,y)；factorized_posemb分别查x/y相加，padding=-1为零，其余越界位置显式NaN。这里只读实现，不执行图像编辑或多模态模型。

### 模板与生成设置

模板头标Published2026-07-09，是冻结仓库的更新后模板，不能称首次发布时就完全如此。小模型与其他三个模板仅差一个空行和disabled thinking时的空thought前缀。

模板添加bos_token，assistant序列化为model。enable_thinking在第一个system turn最前加think。默认清除旧普通回答思考；最新user之后的reasoning保留，旧工具轮只有preserve_thinking且tool_calls时保留单独reasoning字段。content内thought由strip_thinking去掉，不能将各种上游消息字段等同。工具调用参数必须mapping或None，JSON字符串会明确报错要求先反序列化；序列化用特殊引号标记而非JSON。tool_call_id用于将返回消息映射到函数名，工具往返可处于同一model turn。

generation_config除模型顶层EOS[1,106]外还列停止ID50；本批没有读tokenizer ID映射，**不猜50的名字**。12B另suppress258883/258882。模板CPU演示使用符号`<BOS_ID_2>`，只验证格式，未声称实际tokenization已运行。

## 已执行证据与仍需补齐

`gemma4-evidence.py/json`65项小检查通过，其中包含15个固定HF文件SHA（不把65项全叫算法测试）、shape/PLE算术、原始helper的AST抽取与NumPy后端复算、Jinja实际渲染。原始helper函数先校验既有仓库SHA；只移除注解/装饰器，不导入JAX/Flax模型。

实际结果：PLE两大表数目；两种sharing索引；p-RoPE手算一致/非旋转位置不变；K=V原投影≠最终KV、理想缓存压缩重建；滑动mask单独会读未来；resize标准和细长图边界；思考前缀、历史清理、工具往返、字符串arguments拒绝。NumPy替代不能证明JAX编译、缓存分配、生成循环、设备速度或整模型正确性。

主模型训练/后训练仍无完整可复训配方。Gemma历史版本与Gemini家族不能用本代报告代替调查。

## Unified：从原始patch/波形到语言模型

五份选定Transformers源码全文已读，含所有方法及声明。对应HF实际config为3840宽、48层；不能用配置类默认2304宽/30层当12B规格。

- `configuration_gemma4_unified.py`：视觉patch先16再3×3合成48；mm_embed_dim3840、位置表1120×2×3840、output_proj_dims3840。音频640个原始样点一帧，16kHz下40ms。EOS/EOI/EOA不同：本次源码确认258882结束图像、258883结束音频；generation停止ID50仍未查明。per_layer_config为full层改512 head_dim/1 KV head，local8 KV heads。最后层强制全局；普通类默认值与实际发布config区分。
- `modeling_gemma4_unified.py`：视觉完整输入链为LayerNorm(6912)→有偏置Linear(6912,3840)→LayerNorm→加二维分解位置表→LayerNorm→无scale RMSNorm→无偏置Linear(3840,3840)。不是只有一个矩阵，也没有视觉自注意力编码器。音频是无scale RMSNorm(640)→Linear(640,3840)。图像padding的(-1,-1)使位置项为零，但其他变换可产生非零；`get_image_features`按有效坐标剔除padding，之后核对placeholder数再scatter。
- 同文件文本主干：K=V只在全局、归一化/旋转后不等于最终同一数组，attention显式scaling1.0；局部与全局位置参数各自创建。layer_scalar是buffer，不能当可训练参数计数。视觉块双向只叠加局部mask，global因果；generation首轮之后清掉mm_token_type_ids避免重复叠加。这里只读相关生成调用，没有执行整个GenerationMixin/缓存框架。
- `image_processing_gemma4_unified.py`：16像素patch按坐标重新排列，再拼成48像素RGB，不是对9个patch求均值；raw维度6912。先merge真实patch，再pad到预算并置坐标-1；极细图的0尺寸保护与JAX辅助函数一致。支持70/140/280/560/1120预算，预算不一定全部用满。程序接受的图像类型转换/resize依赖完整TorchvisionBackend，本批未执行。
- `feature_extraction_gemma4_unified.py`：原波形分640；最后不足一帧补零仍是有效帧，批次额外补出的帧由mask排除。没有mel谱/Conformer；641样点输出2帧、30秒16kHz输出750帧。源码此方法要求一维样本，教程明确传一维NumPy数组；不拿注解中list[float]承诺替代实际入口验证。未运行父类padding/音频加载或重采样。
- `processing_gemma4_unified.py`：实际音频占位符数来自有效mask.sum，而非注释里遗留SSCP卷积叙述；`_compute_audio_num_tokens`不使用sampling_rate参数，因此该辅助函数不会自动重采样。audio_seq_length的“最大上限”不能仅凭属性说明断言此方法会截断；此函数实际只ceil(len/640)。图像按真实num_soft_tokens展开，视频按时间戳逐帧；缺fps警告fallback24是输入元数据假设，不是模型每次采24fps。

### 35M应按模块边界解释

读取实现后用`meta`设备只建立上述视觉/音频输入层形状，不分配权重存储；逐张量计数：patch大矩阵26,542,080，二维位置表8,601,600，加偏置/LayerNorm合计 **35,176,704**；其后另有3840²输出投影 **14,745,600**。这份实现的整个视觉输入模块共 **49,922,304** 参数，音频投影 **2,457,600**。

因此报告约35M可与“视觉输入层、不含后续模态投影”的量级对应，但报告没有提供张量级统计边界，仍标为**对照实现的解释**；不能把约35M说成6912×3840单矩阵的精确参数数目，也不能忽略剩余投影。此前仅从配置猜“加位置表”的推测已被源码拆解替换。

`gemma4-unified-evidence.py/json`已实际通过26项有界检查：3文件SHA+config SHA、meta参数数、源视觉输入层缩小forward与独立公式、原始patch拼接与直接大patch完全相同、坐标padding、两种resize、音频尾帧/长度及视觉mask块编号。源RMSNorm即使输入float64仍内部float32，独立表达按同一边界比较。没有完整模型、实际图片/语音推理、tokenizer、GPU性能或训练复现。

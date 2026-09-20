# Gemma 3：长上下文、多模态与蒸馏

2026-09-20，root。https://arxiv.org/pdf/2503.19786v1 ，SHA `b2793d288d6672f8d6a03f65370bb4a48d607f54937a22fc7d9f727435795305`。全部25页文字（含附录、参考与贡献名单）读完，原页图2–9、20–25实际查看。报告页头3月12，arXiv v1为2025-03-25，不混作发布时间。未运行权重、性能基准或原训练。

## 逐页观察

- p1：1/4/12/27B，主要增图像、多语言和长上下文。所有规模蒸馏；初始摘要128K有例外，必须看下页1B32K。固定256视觉向量不等于每图只能看到256像素。
- p2：1B纯文本；4/12/27共享冻结SigLIP，896²输入。图1收据算术36.5×1.18=43.07只是单个展示，不是OCR准确率。局部5:全局1，QK norm代替softcap；全局RoPE1M、局部10k。P&S按需加非重叠裁剪，每裁剪仍走视觉编码，不是零代价放大。表1嵌入/非嵌入/视觉417M各自边界保留。
- p3：2T/4T/12T/14T，含图文，不等于纯文本token。262k新词表与p2表注256k有口径差异，代码262144。教师概率加权采样256候选、未采样置零重归一化；不是top256、也不是只有256项词表，是否有放回未公开。QAT约5000步，原非量化概率作目标；不是无训练PTQ。表3权重/加KV、32768上下文、声明KV8bit，但具体实现未提供且不直接吻合简单紧凑缓存公式，保留原条件不许诺某卡可装。视觉预计算只省语言模型训练中的重复编码，预计算本身要算力/存储。
- p4：BOND/WARM/WARP改进版＋教师蒸馏，奖励有人类偏好、代码执行、数学答案；不能等同直接照搬所引算法的全部配置。BOS为ID而非字符串“[BOS]”；PT终止eos、IT回合end_of_turn，模板在训练推理一致。
- p5：Arena为3月8初步结果，Elo与视觉无关；正文405B值1257与表1269不一致、Qwen2.5-70B与表72B不一致，课程不照抄这些误写。跨厂牌设置不同不拿表一锤定音。
- p6：IT表6各项并非都随尺寸单调，FACTS12B75.8>27B74.9。图2雷达经过归一化为简化展示，具体分母回附录。图3文本2B/9B局全比例对验证指标影响小，不推出任意长文任务等价。探针已参与开发仍有污染风险。
- p7：图4/5比例顺序有1:3与3:1文字混用，按legend L:G读，勿抄反。图5/6为2B文本架构比较，不是正式所有规模实测显存。32K训练后升128K，RoPE缩放8不是上下文长度4倍的机械倒数。图7纵轴写average perplexity但数值0.5–0.7低于标准PPL下界1，未解释口径；只讲趋势不把它标作标准PPL数值或擅改为NLL。
- p8：小教师短训练更好、大教师长训练更好是此控制实验，不推广固定最佳教师比率。视觉896/14=64格，4×4平均池化到16×16=256；池化压的是视觉编码后的向量。表7短计划2B对照，不能冒充发布4B/27B。表8caption为PT/val/4-shot，正文又称IT存在矛盾，保留待核，不把表8和最终IT表16直接并列。P&S增多个视野，显存/输入长度须计入。
- p9：50前缀+50后缀、精确/10%编辑距离；近似比精确平均约24倍不代表24%人口/数据。PII没有检出限制于被抽样并判记忆的输出与检测阈值，不是全模型无泄漏。ShieldGemma2为专用分支入口，未读该分支报告。
- p10：安全政策和作者采用简化assurance的判断，不把更大模型测试当数学保证；高风险能力方法没有在此复现。
- p11：讨论与参考开始，承认硬件与能力取舍；本文参考目录不当原始论文已读证据。
- p12：Unimax/图像/任务评测等文献入口，未逐篇展开。
- p13：长上下文RULER、QAT、图像和推理任务参考，后续需按自身资料状态处理。
- p14：WARM/WARP、PaliGemma及多模态参考；当前只读条目。
- p15：BOND、数据效率和推理评测参考；不据题名补训练公式。
- p16：参考结束；图像编码来源SigLIP需另读原始方法，不说已全文。
- p17–19：完整贡献/支持名单，无额外实验。
- p20：PT在HellaSwag/GPQA/HumanEval等未全面优于旧27B；图像表11 val且无P&S。1B不具图像分支。指标COCO CIDEr可>100，不能一律当准确率百分比。
- p21：PaliGemma比较是各任务fine-tune后迁移成绩，分辨率还不同于某些任务；不是原始聊天开箱能力。多语言平均不等于140语言各自保证。内部N2C作者生成数据仍不自动构成所有泄漏已排除。
- p22：RULER在128K低于32K，12B PT128K80.7而IT57.1，后训练可损失某些长文分数。表16默认test、P&S开，勿混PT表11val；27B有TextVQA低于12B。视频16均匀帧/0-shot，无音频输出或连续视频全理解承诺。
- p23：IT附表18 LiveCodeBench/HiddenMath与主表6数值不同，协议/数据版本未完全解释，分别保留不混。IFEval非尺寸单调；不只摘最好的benchmark。
- p24：PT文本scoring vs sampling、shot、CoT、字符长度归一化分别列出；char-length不是按token平均，和训练NLL不能混。
- p25：视觉ANLS/CIDEr/accuracy不同指标；“3-shot text only”指示例条件，不推出主测试不输入图像。IT MMLU0shot采样与PT5shot评分不同，PT→IT数值差不全由模型改变。LiveCodeBench8次样本平均不是pass@8。

## 固定JAX源码（7份全文）

commit `0513283af5afffa27390b6ede2facc35d0f16e08`，`gemma/gm/nn/{_config,_gemma,_modules,_layers,_transformer}.py`与`vision/{_vision,_vision_utils}.py`全部读完。这是当前实现，不冒称发布时完整训练源。

- `_modules`：文本embedding乘sqrt(d)、输出绑定查表矩阵。Q/K norm在RoPE前，Q乘配置比例；GQA按KV×每KV的Q重排，MQA广播与MHA另一分支。softcap在加mask之前；若先把mask的负无穷压到有限值，会漏未来概率，是适合小实验的反例。sliding helper自身双向，必须与传入因果mask相交。
- FFN gating张量有明确大小2×hidden_dim，GeGLU乘积后宽hidden_dim，再回投；Gemma2报告FFN维数为两路合计，与每路代码不能混。Block输出为x+post_attn_norm(attn(pre_attn_norm(x)))，再加post_ffw_norm(MLP(pre_ffw_norm(...)))；post在残差支路内，不是把残差和再归一化。
- `_layers`：RMSNorm学习量初始化0再乘1+scale；eps1e-6。没有说低精度输入一定上转float32，该实现以实际jnp dtype为准。
- `_config`：全L都分配同cache_length，局部理论省缓存依赖部署后端；27B Q标度用embed_dim//num_heads。`_gemma`可配置text_only移去vision，3的270M也在当前源码但不在2025-03报告，需要独立发布日期/模型卡后再写演进。
- `_transformer`：默认bf16参数但视觉模块/投影保留float32；return_last_only只在block全部前向后缩最终词表投影。图像占位扩展、位置/attention mask由Input/helper生成，传入显式数组者需含视觉位置。没有读Input/helpers全文，不能推断全部padding/视觉双向策略。sum(mask)-1选末token依赖布局，未来需要检查padding约定，暂不宣称完整bug。
- `_vision`：896→4096patch→ViT→4×4平均池化→256向量，默认stop_gradient，再RMS+投影。旧initialize_vision_tokens把图像放开头、repeat按axis0；未证明主路径调用，不把旧辅助函数当整个产品行为。padding与start/end检查是辅助方法。_image.py只读前30行，未算全文。
- `_vision_utils`：patch14，宽1152、27层、16头、FFN4304，学习4096位置；LayerNorm/pre残差、非门控GELU两层。无CLS/池化head在实际ViTModel末尾执行；MAPHead定义存在不等于当前模型调用。learn位置与可选sin/cos区分。图像预处理/完整P&S仍需另外阅读。

## 后续实验

用小张量核softcap和mask顺序、GQA与重复KV一致性、残差支路归一化、蒸馏梯度和采样监督分布、条件缓存账以及视觉空间池化。必要配置/源码核验完成前不作设备速度或发布模型复现承诺。

后续补核：官方历史PyTorch8份配置/实现/预处理全文已读，另README和LICENSE，共10文件。P&S、图像placeholder和同图双向mask的实际代码已核；JAX Input/helpers未因此变成全文已读。9语言配置与视觉参数meta计数、空间池化、RMS、GQA/softcap/mask及98mask布尔项实际检查通过，详见`gemma-history-pytorch-primary.md`。蒸馏实验与完整模型仍未运行。

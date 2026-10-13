# 1604：BLIP-2早期实现、依赖与修订核查

2026-10-13。依据论文给出的官方LAVIS仓库，固定 [`5ee63d688ba4cebff63acee04adaef2dee9af207`](https://github.com/salesforce/LAVIS/tree/5ee63d688ba4cebff63acee04adaef2dee9af207)，2023-01-31 03:16:48 UTC，选择规则是2023-02-01之前最后提交。它是初期公开实现，不声称精确对应ICML正式版所有实验。后续修正单独记录，不用新文件静默覆盖旧快照。

## 实际读过什么

14个文件全文：项目README84行、BSD许可14、requirements28、blip2公共类211、阶段一包装393、OPT包装264、T5包装260、四份模型配置36/42/42/42、两份训练配置59/63、BaseModel247。工具块`db5c5b`、`7e487a`、`e38d90`、`9c1315`。

两份限定阅读：`Qformer.py`1216行中的1–277、378–591、677–1130，共945行（`68335b`、`185db1`、`eac347`）；`eva_vit.py`442行中的1–19、183–442，共279行（`9c1315`、`a45f8c`）。未读段不记为全文，符号搜索也不升级阅读范围。总计16个固定文件，全部长度/Git blob/SHA核过；并不是整个LAVIS或483文件目录通读。

另外实际读了后续提交API里的4份选定文件patch：2023-02-01修正阶段一文字长度变量1份；2023-02-08修正冻结、样本字段和新增T5问答的3份。只算patch阅读，不声称后续整文件/全部提交读完。原始API响应与采集sidecar在`.references/multimodal-blip2/code-history-v1/`，清单另存`research/manifests/multimodal-blip2-code-history-v1.json`。

没有安装LAVIS、下载基础/发布权重、调用tokenizer、导入上游模块、跑训练或分布式。以下是代码结构与版本证据，不能标成已验证运行。唯一Datawhale全文新增0。

## 输入与查询聚合

- `blip2.py:29–50`创建BERT uncased tokenizer并增加DEC，初始化BERT-base Q-Former；query_tokens是1×Nq×hidden的独立Parameter，用batch expand复用同一组参数，不是为每张图保存一组新的模型参数。
- 该初期`init_vision_encoder`只调用EVA ViT-g创建器，不能因为论文比较过ViT-L，就说这个函数能按任意视觉型号切换。EVA构造器为patch14、宽1408、39层；forward返回整个位置序列，包括CLS，没有LLaVA中的`[:,1:]`。224输入下是1+16²=257个位置，外接视觉LayerNorm后才送Q-Former。这个257×1408与论文举例的CLIP-L 257×1024是不同视觉塔。
- `eva_vit.py`从输入尺寸构造位置嵌入，并在加载时插值patch位置、保留额外位置；patch embedding要求实际尺寸等于构造尺寸。不能由查询固定32就推断同一实例可以无条件吃任意高宽。
- `Qformer.py:127–133`中cross-attention的Q来自hidden宽，K/V来自视觉encoder_width。每偶数编号层有cross-attention；先全序列共享self-attention，再仅对query部分做视觉cross-attention，query/text各走独立FFN后拼回。`blip2_qformer.py`把新增_query FFN从对应普通FFN复制初始化。
- Q-Former文字加词/位置嵌入，query直接作为嵌入拼在前面，再共同做LN/dropout；不要给query额外虚构一个从词表查出的词ID。视觉位置已经由视觉塔编码，查询序号也不等于一一对应原patch坐标。

## 三个目标在代码里怎样形成

阶段一包装83–249行实际有三次用途不同的调用。

1. ITC分别运行query-only和text-only的BERT前向，没有把图文拼一起后再假定相互隔离。输出各自投影到256维并L2归一化；查询与文字CLS做相似度，跨查询取max，再除以可学习温度初值0.07。两个方向交叉熵平均，label_smoothing=.1。分数max不是对查询做softmax加权平均。
2. ITM根据ITC分布采样困难负例，将正配对、负图配正文字、正图配负文字拼成3B，B正/2B负；屏蔽本批对应对角后按概率抽取，不是总挑argmax。只按对应位置排除的规则不能自动解决同图多描述、重复图等假负例。图文一起进入双向BERT，取前Nq位置，经两类线性头后平均logits，再算交叉熵。
3. ITG把首文字标记换DEC，padding label设−100，使用前面query-only输出的逐层缓存作为前缀。文字前向能看查询缓存和因果允许的文字，query计算本身没有接触目标文字。不是把ITM融合后的、已看完整文字的query缓存拿来生成。`BertLMHeadModel:1072–1082`shift一位、label_smoothing=.1，默认mean；reduction=none分支随后按样本求和，不能混作相同分母。

`Qformer.py:713–802`明确文字因果mask含对角；在联合query/text解码时补query→text的零块和所有行→query的可见块。缓存路径不再重算query行，文字仍可见前缀。padding mask、因果mask、视觉cross-attention mask、labels忽略是四个相关但不相同的对象。

本版用−10000作为不可见logit加项；不将这个有限负数视为任何极端logit/精度下都等于数学负无穷。原创机制实验应明确合法数值范围和全屏蔽行策略。

分布式ITC的`concat_all_gather`与ITM的`all_gather_with_grad`不同：后者有自定义backward和all_reduce。阶段一还直接调用dist.get_rank，rank×本地batch作为标签偏移；不能把这段代码当成无需初始化即可单CPU运行、可自动处理不同rank批长的通用合同。这里没有跑DDP，不声称远端梯度已实测。

## 接入OPT和T5的不同合同

两个生成包装都移除了Q-Former的文字词嵌入、文字位置嵌入、原文字FFN和语言预测头，保留query FFN及注意力。因此它们只向Q-Former传query和视觉特征，文字提示在后面进入LLM；也解释了阶段一188M与生成阶段约103–108M可训练参数的口径不同。未实例化精确参数计数，不用这些近似表值假装测量。

OPT前向：文字加换行，经独立OPT tokenizer处理；视觉查询投影后与文字嵌入串接；视觉标签为−100，文字pad为−100，有固定prompt时再屏蔽其位置。LLM参数requires_grad=False，但前向并未整体no_grad，保持向上游投影/查询的梯度路径。生成调用自定义OPT的`query_embeds`接口，停止标记取换行token的首ID，不能直接用现代Transformers标准入口替代。其内部OPT模型文件本批未读，精确shift/缓存实现留待真实协议采用时核查。

T5前向：分别取`text_input`和`text_output`；视觉查询+输入文字送encoder，输出文字变成decoder labels且padding为−100。本文件不负责随机切出前缀/后缀，所以不能凭这里说已核完整论文切分算法。T5权重冻结并转BF16，FC保持独立参数。当前原始路径有`max_txt_len`与`max_text_length`名称不一致，属于静态问题，不伪造执行异常。生成路径从prompt取文字，不依赖该训练字段；两者不能混判为全文件都已运行正常或全部不可用。

在本次已读包装中，视觉塔之外的`ln_vision`、query与FC没有一并冻住。冻结模块清单应逐参数核，不能只统计名字里有Qformer的参数。`eval()`切模式、`requires_grad=False`冻权重、`no_grad()`停止记录该段计算图，三者分开。

## 冻结遗漏与后续官方修正

初期三个包装的`freeze_vit`分支只做eval和替换train方法，没有设置视觉参数requires_grad。补读EVA构造/加载和BaseModel后，也未在所读调用链找到弥补该分支的冻结操作。不能仅根据日志“freeze vision encoder”宣称它落实了论文冻结范围。

[2023-02-08官方提交0e9a3ecf](https://github.com/salesforce/LAVIS/commit/0e9a3ecfa5dc668761ce6c0e3cf827578e8593c4)的三份patch实际读过（`3192eb`）：均在eval之前加入遍历视觉参数并置requires_grad=False，同时阶段一取样从text改成text_input。这个修订直接确认了冻结路径的变更；不依赖猜测。patch相对其父提交`2b6c6caf223e1a9a5139842d3191cad4166466b8`，不是相对本次初期快照的完整diff。

另读[2023-02-01提交6491de0f](https://github.com/salesforce/LAVIS/commit/6491de0fe8e01bf438aab9f175466eff16dc3bf8)的单一patch（`ec5ec5`），修正阶段一max_text_length→max_txt_len。不能把这条修正自动推广到T5同名问题，后者需要自己的版本证据。

2月8日T5 patch还新增predict_answers与可选词形还原：问题文字仍只在Q-Former之后进入T5，默认length_penalty−1；名词/动词按spaCy lemma后处理。它是零样本问答路径，不是论文Figure7“问题也进Q-Former”的有监督VQA微调实现；二者须分别寻找来源。没有把patch中给出的安装/下载建议当成执行命令。

本批不安装旧环境去把早期代码修成另一项目。1604原创实验会显式实现和验证冻结合同；真实模型协议若采用LAVIS，必须另选并固定含必要修正的完整版本，检查依赖、样本字段与权重。当前源码研究不等于运行接收。

## 检索、配置与采用边界

- `blip2.py:148–196`先按query最大相似度选k，再将正类ITM平均logit与原相似度相加重排。不能概括成只用匹配概率重排，更不能把原始和跨设备归约后的分数当作已校准概率。k不能无说明超过候选数。
- stage1示例训练YAML只列COCO和VG，max_epoch10、warmup5000、batch100，和论文129M/250k等不是同一方案；也没有据此重建全部预训练成本。早期caption训练有站内数据路径，仅作历史字符串记录，不在本机执行。
- caption FlanT5模型配置明确freeze_vit=False、364分辨率、FP32视觉；预训练配置freeze_vit=True、224、FP16。这支持阶段差异，但没有取得Figure7对应VQA微调的完整配置，仍保留其雪花图标与正文冲突。
- requirements里Transformers>=4.25、Torch>=1.10等没有精确上限，代码又包含本地改造的OPT/T5类；源码SHA不等于整个可复现环境已经固定。README推理例把注册名写成blip_t5，实际类为blip2_t5；示例中的CPU设备分支也不是完整CPU可运行证明。
- 根许可是BSD3Clause，EVA文件另列EVA/BEIT/timm/DeiT/DINO来源，Q-Former注明基于旧HuggingFace BERT。这里只保留原创阅读解释和身份记录，不提交快照或把项目许可泛化到基础模型/数据。

本批足以支持Q-Former机制、阶段输入和历史实现差异的写作。仍待：Flamingo一手阅读；完整原创实验输入/对照与数值检查；真实checkpoint/processor与实际采用运行版本；T5预训练切分数据路径；Figure7有监督VQA的具体实现；正文与浏览器/独立审阅。所有未执行项保持未执行。

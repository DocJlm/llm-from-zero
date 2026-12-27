---
{
  "id": "model-hunyuan-hy4",
  "title": "Hy4 preview：一长串材料，哪些位置值得反复看",
  "description": "区分压缩KV、稀疏选址与四流残差，沿固定源码核对Hy4的结构与协议。",
  "kind": "model",
  "part": "稀疏专家与长上下文",
  "order": 146,
  "sourceChecked": "2026-10-24",
  "prerequisites": [
    {
      "id": "course-causal-attention",
      "title": "亲手算一次因果 Attention：Q、K、V 与不能偷看的位置",
      "link": "/zh-cn/course/06-transformer/causal-attention"
    },
    {
      "id": "course-latent-attention",
      "title": "把历史存成一份小表示：逐步拆开 MLA",
      "link": "/zh-cn/course/09-modern-architectures/latent-attention"
    }
  ],
  "related": [
    "paper-hunyuan-hy4",
    "lab-index-reuse",
    "model-hunyuan-hy3",
    "lab-rule-drafts"
  ],
  "sources": [
    {
      "title": "Hy4 preview固定发布说明",
      "url": "https://github.com/Tencent-Hunyuan/Hy4-preview/tree/509799be8cc7bfeb63353e7322b2daddf7f73a28",
      "version": "2026-08-28发布材料；中英卡、采用图与提示文本分别登记"
    },
    {
      "title": "Hy4官方发布文章",
      "url": "https://hy.tencent.com/research/hy4-preview",
      "version": "发布正文和采用图表；科学案例是作者报告"
    },
    {
      "title": "Hy4 BF16固定配置与模板",
      "url": "https://huggingface.co/tencent/Hy4-preview/tree/705d81ee51566a186d645b74c974d642ef2828fe",
      "version": "主模型、词表、模板与MTP计数范围分开"
    },
    {
      "title": "Hy4 FP8固定配置与模板",
      "url": "https://huggingface.co/tencent/Hy4-preview-FP8/tree/4215ec29de873a998e849cee902654490c7ff4d1",
      "version": "MXFP8与排除项；模板末尾重试条件有差异"
    },
    {
      "title": "Transformers固定Hy4实现",
      "url": "https://github.com/huggingface/transformers/blob/50e35cc0ca18ec19b80653690de553e6decf74f5/src/transformers/models/hy_v4/modeling_hy_v4.py",
      "version": "主干全读，缓存/损失/映射按采用范围；小张量CPU适配不等于原生完整框架"
    },
    {
      "title": "IndexCache原报告",
      "url": "https://arxiv.org/abs/2603.12201v1",
      "version": "沿用既有完整阅读；区分训练无关与训练感知的索引复用"
    }
  ],
  "family": "Hunyuan",
  "versions": [
    "Hy4-preview 2026-08"
  ],
  "navTitle": "混元Hy4选址与四流"
}
---

# Hy4 preview：一长串材料，哪些位置值得反复看

从[因果Attention](/zh-cn/course/06-transformer/causal-attention)与[MLA主线](/zh-cn/course/09-modern-architectures/latent-attention)进入本组：[Hy4专题](/zh-cn/models/hunyuan-hy4)、[原文带读](/zh-cn/papers/hunyuan-hy4)、[Lab149](/zh-cn/labs/index-reuse)。



## 1. 从一份跨册档案开始

档案写着“包裹P7放在箱T2里”，另一页说“T2在柜C4”，第三页才给出“C4的封条是蓝色”。问P7的封条颜色，模型要把三处记录连起来。旁边还有另一分册的P7，以及许多颜色相同、箱号相近的干扰项。仅找与问题最像的一句话，并不能完成这条链。

当档案变长，问题不只是能否把文字放进输入窗口。每层都把全部旧位置再比较一遍会有计算开销；若只读少数位置，又可能漏掉中间那一环。甚至第一次挑对了，后续层也未必需要完全相同的位置：一层找到箱号，另一层才知道该找哪个柜号。

2026年8月28日发布的Hy4 preview把这个问题带到了混元语言模型的主架构中。它采用稀疏注意力、跨层索引复用和四路残差信息流。先前的[Hy3专题](/zh-cn/models/hunyuan-hy3)解释了GQA与MTP；这次应重新区分“保存什么”“选哪些位置”“怎样在层间传递表示”。相关身份以[固定官方仓库](https://github.com/Tencent-Hunyuan/Hy4-preview/tree/509799be8cc7bfeb63353e7322b2daddf7f73a28)为准。

## 2. 770B、49B和额外的一层各算什么

官方主骨干是78层、隐藏宽6144。首层为Dense前馈，中间宽18432；其余77层有256个路由专家和1个共享专家，每个位置选8个路由专家，专家中间宽2048。770B是主骨干总参数，49B是作者所述每词元激活量级；额外的一层原生MTP另列10B总参数、0.7B激活参数，不能在两处重复相加。

把门控前馈的三块主矩阵单独拿出来，一个专家是：

$$
P_{\mathrm{expert}}=3\times6144\times2048=37\,748\,736.
$$

因此77层的全部专家主矩阵合计747,009,736,704个参数；改为每层8个路由加1个共享，则这些被选中专家的主矩阵合计26,159,874,048个参数。这两个数都不是全模型计数，还缺注意力、路由、词表、残差连接、归一化等。49B也不是“770B乘8/256”：所有词元仍要经过共享部分。

继续按固定源的实际矩阵形状清点，在仅表示形状、不分配大权重数据的meta设备上，主模型共有769,907,389,085个可训练参数，约769.91B；独立公式求和得到相同结果。另有19,712个路由选择偏置缓冲元素，MTP未计入。12条发布名称映射后，BF16索引的1979个主状态名与构造完全对应。这个结果核了采用源的结构和名称，不是读取发布权重张量后的普查，也不是运行770B模型。

发布的BF16与FP8是两种检查点身份。固定FP8配置采用ModelOpt的MXFP8量化描述，并列出339个排除模块，包含词表、路由、残差相关投影、索引权重等。不能把整个模型粗算成一参数一字节，更不能由配置中的dtype字段推断所有实际张量的存储类型。[BF16配置](https://huggingface.co/tencent/Hy4-preview/blob/705d81ee51566a186d645b74c974d642ef2828fe/config.json)与[FP8配置](https://huggingface.co/tencent/Hy4-preview-FP8/blob/4215ec29de873a998e849cee902654490c7ff4d1/config.json)应分别保存版本。

## 3. 压缩表示和稀疏选址解决不同问题

MLA先把查询和键值表示放到较紧凑的中间空间。Hy4配置给出查询压缩维2048、KV压缩维512，查询键每头有192维非旋转部分和64维旋转部分，共256维；值每头256维，查询头数64。拼接后的查询和值宽度都是16384，再投回隐藏宽6144。

因此既不能用6144除64得到96后直接作为有效头维，也不能把另一个`head_dim=64`字段覆盖这组显式MLA尺寸。固定HF配置类在初始化后将head_dim设成旋转部分的64，把KV头数强制设为查询头数；发布JSON中的KV头数8不是这条展开路径最终使用的分组数。配置类的默认34层/隐藏2816也不能替代检查点中的78层/6144。

稀疏选址发生在另一个层面。把当前查询编号为t，索引器为候选旧位置打分，选出至多k个位置，主注意力再在允许的位置集合内计算。示意为：

$$
I_t=\operatorname{TopK}_{j\le t}s(t,j),\qquad
o_t=\sum_{j\in I_t}\operatorname{softmax}_{j\in I_t}(a_{tj})v_j.
$$

这只表达“先选址、再读值”的结构。固定实现的索引键先做LayerNorm；每头点积先过ReLU，再乘有符号的头权重及两个缩放因子，跨头求和。头权重并没有做softplus。配置为32索引头、每头128维、top-k 2048；代码按总缓存长取k，短有效前缀可能带入被屏蔽的占位索引，主注意力必须再次合并因果与padding掩码。不能把返回索引里的每个编号都当成可读证据。[采用实现](https://github.com/huggingface/transformers/blob/50e35cc0ca18ec19b80653690de553e6decf74f5/src/transformers/models/hy_v4/modeling_hy_v4.py)的eager路径已用小张量检查。

主注意力还有一个无对应值向量的sink。它的logit参与分母，实际位置权重因此不再要求加起来等于1：

$$
p_{tj}=\frac{\exp(a_{tj})}{\exp(s_h)+\sum_{u\in I_t}\exp(a_{tu})}.
$$

读值之后再乘逐元素sigmoid门，最后经输出投影。把sink丢掉后重新归一化，或把门移到softmax之前，都改变了计算。

MLA减少某种缓存表示的维度，稀疏注意力减少每次参与主读取的位置数，二者不能互相代替。稀疏读取也不自动意味着可以丢弃所有未选位置：后面的查询仍可能需要它们。

## 4. 21次计算索引，57层复用索引

固定配置的`indexer_types`有78项。编号从0开始，完整索引器F位于0、1、5、9、…、77，共21层；其余57层标为共享S。这不是每四层机械重复一次的整齐26%模板：开头有相邻两个F，所有主层都应按实际列表计数。

按IndexCache的基本机制，S层接收最近F层选出的**位置编号**，同时仍使用本层的主注意力投影和表示。若第5层挑出位置3、9、18，第6层沿用这三个位置，不等于第6层直接复用第5层的注意力输出，也不等于它们的键和值相同。该方法的论文带读与既有阅读记录可从[原文带读](/zh-cn/papers/hunyuan-hy4)继续。

索引计算层数从78到21，不能直接宣称总延迟减少73.1%。主注意力、专家、通信、投影与读取仍存在；位置集合复用还可能改变质量。流水线并行若把S层放在一个阶段的开头，该阶段需要收到上游选址，或明确改为重新计算，不能假定阶段开始时缓存自然存在。

若某实现为每主层每位置保存512维压缩KV及64维旋转键，一个序列的条件估算为：

$$
M_{\mathrm{mainKV}}=B\,T\,78\,(512+64)\,b.
$$

取B=1、T=1,048,576、每元素b=2字节，得到87.75GiB。采用代码先写压缩latent和旋转键，再为注意力展开全部历史K/V，因此这个公式对应缓存存储范围，仍不是总分配量。未含索引缓存、MTP、临时展开、权重及训练激活，也没有假定并行能理想均分。更不能再乘21/78，把少算索引错误地当成少存主KV。HF eager还会计算完整分数矩阵再掩码；选址稀疏不等于该参考路径已经有稀疏内核的速度。

先把每条记录缩成一张卡，观察同一份位置清单在不同层读出不同结果。

<Hy4IndexPathLab />

## 5. 四路残差怎样理解到合适的深度

普通残差可以理解为一条笔记：子层读它，再把新结果加回去。多路残差则保留多份可交互的表示，子层选择如何读取这些表示、怎样把结果写回。多出几路信息通路不表示多出四套完整模型，也不表示能把最终答案简单投票。

官方发布称identity Hyper-Connections，固定HF文档写Independent Hyper-Connections；这里按实际算子解释。把四路表示拼起来，用其整体逆RMS缩放线性混合，得到两组门的输入g。固定实现计算：

$$
a_m=\sigma(s_a g^{\mathrm{pre}}_m+b^{\mathrm{pre}}_m)+\varepsilon,
\qquad \beta_m=\gamma\sigma(s_b g^{\mathrm{post}}_m+b^{\mathrm{post}}_m)+\varepsilon.
$$

gamma为2，epsilon为1e-6。读入与写回为：

$$
z=\sum_m a_m x^{(m)},\qquad x'^{(m)}=x^{(m)}+\beta_m f(\operatorname{RMSNorm}(z)).
$$

这里a不是softmax，也不除以所有a的和；其总和可以大于1。恒等的是保留原四路的旁路，不是所有门都固定为1。最终汇合也有动态sigmoid门，并非简单平均。门计算和残差加法在FP32完成后转回输入dtype。

初始化两scale为0.01，pre偏置为−log3，post偏置为0；混合项恰好为0时，a约1/4、beta约1，随后随输入变化。最初四路来自相同词嵌入，随机门参数便可打破后续写回的对称。这组公式以固定HF实现为依据，独立iHC文章未作为本节的公式来源。[Lab149](/zh-cn/labs/index-reuse)已按[完整设计](/zh-cn/labs/index-reuse#full-design)实现主四流构造；若另设softmax读入对照，应单独定义其归一化和变量。默认六层/FSS-FSS为311365参数；162项核心合同之后，完整训练/生成恢复、独立评分与实际读隔离也已接通。六步训练的12请求正确0、合法协议0；完整状态恢复成功不等于模型学会档案推理。交互的指定矩阵与所有参数组合见[独立计算对照](/labs/149-index-reuse/interactive-reference.json)。

下面的标量例子保留动态读门、写门和恒等旁路，逐个改变偏置观察变化。

<Hy4FourStreamsLab />

## 6. 上下文变长后，工具消息更需要准确关联

固定模板默认`high`，也接受`no_think`；`low`或显式空值会报错。无工具时，旧轮推理文本默认不保留；存在工具时默认保留。`no_think`优先级更高，即使显式要求保留，也把历史推理块留空。输入历史的`reasoning`非空时优先于`reasoning_content`。这些是模板处理规则，不能当作模型理解能力的成绩。

一次助手并发发出A、B、C三个调用，返回C、A、B，固定模板会在ID完整且唯一匹配时重新排成A、B、C。缺ID、响应ID含混或数量不等时，则整组保留原顺序。更危险的反例是助手调用ID为A、A，而回复为A、B：实际渲染会重复A回复、漏掉B。因此调用方必须在渲染前验证调用ID唯一、响应恰好一一对应，不能把模板中的重排当成完整协议验证器。

此前240组组合与50个边界已核。对真实tokenizer.json的加载检查，进一步检查24个协议词元边界、16段文本往返和32种模板输入，其中16成功、16按预期拒绝非法effort；重复ID反例也在实际分词封装中重现。使用现有PreTrainedTokenizerFast兼容加载器，并非原生5.x TokenizersBackend或服务运行；服务是否先解析参数、验证ID仍需查采用路径。

词表有120000个基础条目，加上832个附加条目后为120832。附加条目与special标志也要分开：think和部分tool标记的special字段为false，不能把附加词元数直接当成跳过special时删除的词元数。新版结束标记单独编码为120025；旧EOS拼写不必仍是一个词元。用户文字中的特殊拼写也会被识别为结构ID，因此原创实验必须把普通正文与程序注入的边界分开编码，不能靠“它来自用户”来假定安全分隔。

两变体在重试末尾还有一行差异：`reasoning_toolcall_retry`下，BF16模板关闭最后一条助手消息，FP8模板保持未闭合。不能仅因主要权重架构一致，就假定量化版的消息文本和停止边界也完全一样。

## 7. 评测表里最容易丢掉的条件

作者附录的46行中，Hy4列都高于同表Hy3列。但同表注明旧模型结果可能随脚手架、裁判和反作弊设置更新，不能把它接到旧发布表上当成一条训练曲线。GDPval-AA V2是Elo，HorizonMath是pass@4，其他任务还有不同判分规则；把46个原始数直接求平均没有共同单位。

Terminal-Bench 2.1使用Claude Code、最高500轮与12小时、16CPU/32GB；这和旧Hy3文档中的另一脚手架与4小时条件不同。SkillsBench明确为79个纯文本任务，不能用它证明图像能力。SWE-Marathon重复运行直到取得8个有效成功运行分数，仍需知道失败与重试分母。表中斜线和星号保留了外部报告与作者复测身份，不能择高或平均后隐藏差异。

163位专家、203项任务、四分制均分2.99，以及两组胜平负比例，分别是人数、任务量、评分和配对结果，不能互相代入置信区间。官方工程与科学案例包含完整长提示、工具和资源条件，是研究线索；本书不把精选展示、作者吞吐报告或未读证明外链改写成独立复现结果。原始条件见[官方附录](https://github.com/Tencent-Hunyuan/Hy4-preview/blob/509799be8cc7bfeb63353e7322b2daddf7f73a28/assets/benchmark-appendix.jpg)。

继续到[混元文字视觉](/zh-cn/models/hunyuan-ocr)，把语言序列之外的像素、空间坐标和可见证据接进来；[Lab150](/zh-cn/labs/faithful-cells)保留独立真值和失败输出。

## 8. 自查：能够把对象分开，才算读懂

<details><summary>1. 主骨干770B是否已经包含另列的10B MTP？</summary>官方规格明确主骨干不含额外MTP。计总量时分别列出，并进一步核共享项；不能把候选词元数当MTP层数。</details>

<details><summary>2. 隐藏宽6144和64个查询头为什么不能推出每头96维？</summary>配置另有显式的MLA头形状：QK为192+64=256，V为256；投影后的拼接宽可以大于隐藏宽。</details>

<details><summary>3. S层复用的是上一F层的什么？</summary>稀疏位置索引。主注意力的本层表示、键值和输出不能据此当成共享。</details>

<details><summary>4. 为什么87.75GiB不能再乘21/78？</summary>该条件公式估主KV存储，而21/78是完整索引器层数比例；两者统计对象不同。</details>

<details><summary>5. 工具回复已经按ID重排，还要检查什么？</summary>调用ID和回复ID应唯一且一一对应，数量完整。重复调用ID反例已经能导致固定模板重复一条、遗漏另一条。</details>

<details><summary>6. 46项全部高于旧列，为什么不能归因于IndexCache？</summary>架构、规模、训练、数据和评测条件一起变化，没有隔离该方法的消融；各任务还不共用一个分数单位。</details>

接着读[原文与配置带读](/zh-cn/papers/hunyuan-hy4)，再按[Lab149完整设计](/zh-cn/labs/index-reuse#full-design)把选址、读值和多流更新拆成可验证的小问题。

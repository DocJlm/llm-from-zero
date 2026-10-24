---
{
  "id": "paper-hunyuan-hy4",
  "title": "带读Hy4 preview：从一张总表走到可核查的计算对象",
  "description": "把模型卡、MLA配置、索引复用、四流算子与评测脚注放回各自证据范围。",
  "kind": "paper",
  "part": "架构与系统",
  "order": 150,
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
    "model-hunyuan-hy4",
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
      "url": "https://arxiv.org/abs/2603.12201",
      "version": "沿用既有完整阅读；区分训练无关与训练感知的索引复用"
    }
  ],
  "originalTitle": "Hy4 preview release materials and adopted implementation",
  "originalUrl": "https://hy.tencent.com/research/hy4-preview"
}
---

# 带读Hy4 preview：从一张总表走到可核查的计算对象

从[因果Attention](/zh-cn/course/06-transformer/causal-attention)与[MLA主线](/zh-cn/course/09-modern-architectures/latent-attention)进入本组：[Hy4专题](/zh-cn/models/hunyuan-hy4)、[原文带读](/zh-cn/papers/hunyuan-hy4)、[Lab149](/zh-cn/labs/index-reuse)。



## 1. 先问每份材料能回答什么

假设你要解释Hy4为何能处理更长材料。发布文章能告诉你作者采用了哪些方法、展示哪些任务；配置能给出层数、投影维度和索引器布置；模板能说明消息怎么组成；评测附录才能告诉你某个分数在什么条件下得到。没有一份材料可以单独替代其他三份。

本篇使用固定[GitHub发布仓库](https://github.com/Tencent-Hunyuan/Hy4-preview/tree/509799be8cc7bfeb63353e7322b2daddf7f73a28)、[BF16检查点](https://huggingface.co/tencent/Hy4-preview/tree/705d81ee51566a186d645b74c974d642ef2828fe)、[FP8检查点](https://huggingface.co/tencent/Hy4-preview-FP8/tree/4215ec29de873a998e849cee902654490c7ff4d1)及[官方发布文章](https://hy.tencent.com/research/hy4-preview)。中英文README完整阅读；HF卡按基底与全部差异去重；官方文章包括嵌入提示文字。图表阅读单列，视频与证明链接没有被“整页已读”顺带认证。

读者可先用[模型专题](/zh-cn/models/hunyuan-hy4)里的包裹、箱、柜三步例子画出所需证据位置，再检验每份材料是否真的回答了某一步。不要从“长上下文”直接跳到“任意远处信息都能被可靠使用”。

## 2. 把模型卡的量级拆成配置字段

第一张手写表只需四列：对象、尺寸、计数范围、待核内容。主层78、专家256选8加共享、隐藏6144、四路残差，属于不同对象。主骨干770B/49B与额外MTP10B/0.7B分别登记。MLA的查询压缩2048、KV压缩512，与每头的QK256、V256也分别写，不能只留一个模糊的“维度”。

第二张表沿实际层序数完整索引器。配置数组长度78，完整F有21个，共享S有57个；三个数组的长度应一致，不能因为看到尾部F，就把它当作第79个MTP条目。

$$
r_F=\frac{21}{78}=\frac7{26}\approx0.2692.
$$

这只是索引器层数比例。总计算还要分解为索引评分、稀疏主注意力、投影、专家和其他部分；总缓存要另列压缩KV、索引器键、被选位置、临时激活。即使两张表都出现“缓存”，也不能混成同一个量。

FP8排除项有339个且无重复；也应逐项核对，不能只记一个总数。排除词表、路由或门控的影响取决于它们实际张量尺寸；排除模块数比例也不是FP8参数比例。

## 3. 读DSA和IndexCache时，追踪位置集合

Hy4引用[DeepSeek V3.2报告](https://arxiv.org/abs/2512.02556)说明DSA路线，引用[IndexCache](https://arxiv.org/abs/2603.12201)说明索引复用。引用关系说明技术来源，不证明两个模型的训练配方、门控、缓存实现和并行约束相同。

IndexCache既有带读中，F层产生位置集合，后续S层使用最近F的集合；训练无关布置与训练感知的蒸馏目标要区分。若讨论后者，还应说明教师注意力分布停止梯度，以及跨层目标如何聚合，不能只留下“复制索引”四个字。该论文已有完整阅读记录，此处沿用已有阅读，继续追踪Hy4中的具体计算对象。

可以做一个更小的反例：第一层对查询“P7”打分，最重要的是包裹记录；读到箱T2之后，另一层需要T2记录。若所有后层一直复用第一层的位置，关键箱记录可能进不了读取集合。重复选址可以修正它，也会增加工作量。这解释为何需要比较不同F/S布置与质量，而不是只计算删掉几个索引器。

固定HF实现的索引器forward带no_grad，没有把论文训练感知KL自动接进本类。它在总缓存长内取top-k，再由主注意力合并有效掩码；并列顺序由torch.topk决定，没有额外稳定顺序承诺。三层F/S/F小配置已检查完整与分块计算、压缩缓存恢复及未来扰动不影响前缀。这是实际原函数体加显式CPU适配，不是完整5.x框架或GPU内核运行。

把每一层所需的位置与实际沿用的位置并排核对，再回到论文中的质量与效率消融。

<Hy4IndexPathLab />

## 4. 四路信息不是四倍模型

沿固定modeling文件的HyperConnection、DecoderLayer、HyperHead三处读：第一处把四路拼接后的线性混合乘逆RMS，产生读写两组sigmoid门；第二处读入加权和并把子层输出经写门加回四路恒等旁路；第三处用另一组动态门汇合。门参数与残差运算保持FP32。对照[专题公式](/zh-cn/models/hunyuan-hy4)，逐对象追踪比只看iHC缩写更准确。

尤其要把“恒等连接”与“所有门都等于1”分开。pre门为sigmoid加epsilon，不按总和归一化；把偏置调大，实际检查可得到读入系数总和大于1。初始化pre偏置−log3、scale0.01只是让四流起点接近均分。mHC的Sinkhorn混合矩阵没有出现在这条恒等旁路里。HF文档Independent与官方identity的名称差异保留。

源码版本本身仍要分清。配置写`transformers_version=5.16.2`，此前标签查询未成功解析；本次采用固定主分支50e35cc0，完整读配置、generated/modeling与modular实现、专用测试和使用页，缓存只读相关类与方法。配置归一化和消息加载器版本各自说明；已有旧库支持词表加载，不等于它原生支持Hy4模型。

采用源码阶段的66项核心CPU检查直接执行固定算子体，另有符号级来源范围；不会把去掉框架装饰器、替换缓存外层后的执行称为原生框架全测。上游专用测试中packed padding-free与部分assisted decoding明确跳过，没有本书替它们制造的通过记录。HF实现忽略MTP权重，也不能因权重索引含MTP名称就宣称运行了MTP。

用下面的受控标量例子检查：如果读门各自增加，读入总和会不会仍然等于1？

<Hy4FourStreamsLab />

## 5. 沿一条消息追踪模板，而不是只看聊天示例

拿两条调用A、B和两条回复B、A，逐步执行模板：合并连续工具消息，收集上一助手轮ID，验证每个ID只匹配一条回复，再按调用顺序输出。ID并不作为普通正文保留在最终工具回复串里，因此排序之前的错误关联尤其重要。

固定模板检查重放三条回复的全部六种排列，两种模板都得到同一顺序。又加入缺ID、重复响应ID、缺调用ID、数量不等、插入system消息等反例。合法输入的成功不能覆盖非法输入：重复调用ID A、A与回复A、B会渲染A两次。这个结果只针对固定模板和该反例，不宣称整个服务一定允许该输入。

再比较推理保存与重试：默认high；no_think覆盖历史保留；`reasoning`优先于`reasoning_content`；延迟加载工具只在引用到名字后出现，外层wrapper的defer标记不等同于内层function标记。非文本内容映射被字符串化，也不构成真实图像输入支持。

BF16与FP8模板差异只有一行，却位于末尾助手消息的关闭条件。真实分词也已核：两份tokenizer.json同字节，基础120000条加832附加条目；24边界、16往返和32模板输入用兼容加载器实际运行，重试末尾是否为120025的差异仍在。服务解析与完整生成停止继续单列，不能由词表检查替代。

## 6. 先读脚注，再看哪根柱子最高

官方主图只有12个面板，附录有46行8列。斜线两侧通常保留原报告与作者自测差异，星号说明自测身份；主图采用哪一个值，需要对照标签，而不是自动拿斜线左边。所有原始单元格应保留，展示时才选择清楚说明的口径。

Terminal2.1的脚手架、12小时和资源配额，SWE-Marathon的有效运行收集条件，MCP-Atlas裁判更新，Toolathlon内建脚手架与部分MCP重实现，都会改变测量对象。OfficeQA和BioMystery还对不同模型采用不同编码代理。标题“最高推理档”有脚注限定：Claude的五项推理评测使用high，其余三项max，并报告若干截断比例。

表头中的DeepSeek版本尾号0813与ProgramBench脚注0803不一致，本书保留冲突，不能猜成笔误后悄悄改掉。类似地，正文中没有提供失败重试原始计数时，不能从最终均值反推出完整运行成本。

专家盲测也应先分对象：163人、203任务并不直接给出各对比的独立样本量，均分2.99/4不等于74.75%胜率。两组胜平负分别相加为100%，只证明所报比例自洽，不提供统计显著性。详细条件沿用[评测条件表](/labs/149-index-reuse/references/benchmark-conditions.json)，逐行值沿用[转录表](/labs/149-index-reuse/references/benchmarks-transcribed.json)。

## 7. 展示案例能产生问题，不能替代复现

官方文章中的工程任务常带有很长的资产结构、接口约束和验收条件。一段案例同时涉及模型、工具、环境和提示，不能把它缩写成“一句话完成某工程”后，与另一条短提示当作等条件对比。嵌入Prompt里的操作要求也是原文样例，并不会变成本书需要执行的命令。

科学案例中的吞吐提升、分子模拟步时与量子控制泄漏等属于作者报告。譬如48.2%降到4.8%，绝对减少43.4个百分点，相对减少约90.0%；这两个描述不能交换。几何下界0.380799提高到0.41104，与猜想值0.41986仍有差距：

$$
\frac{0.41986-0.41104}{0.41986}\approx2.10\%.
$$

这些算术可以核验，科学结论还需要问题定义、代码、数据、证明和复现实验。完整证明外链未读时不能确认其证明有效；视频未看时不报告画面达标。发布时的API价目是历史事件字段，不应当作当前报价或训练硬件成本。

[Lab149](/zh-cn/labs/index-reuse)因此另造一个有公开生成规则和独立解释器的档案检索任务，测量哪些位置被选中、是否漏掉中间证据、缓存恢复是否精确。它不模仿官方游戏或科学展示，也不承诺复现770B模型成绩。

## 8. 自查与动手读法

<details><summary>1. 为什么README、配置、模板、评测附录要分别读？</summary>它们分别提供发布主张、结构尺寸、消息序列化和测量条件；任何一类都不能替代其他类。</details>

<details><summary>2. 21/78为什么不是端到端加速比？</summary>只统计完整索引器的层数。主读取、专家、投影、通信等不随它按同一比例变化。</details>

<details><summary>3. 找到了hy_v4源码路径，可以记为源码读完或模型运行成功吗？</summary>不可以。目录发现、实际阅读、抽取合同和完整运行分别记录。</details>

<details><summary>4. 模板只有一行差异，为什么值得核对？</summary>它改变重试时末尾助手消息是否关闭，可能影响续写前缀与停止边界。</details>

<details><summary>5. 怎样处理表头0813与脚注0803冲突？</summary>保留两处原文及来源位置，列为身份不确定项，不能无证据合并。</details>

<details><summary>6. 算对泄漏下降和下界差距，可以宣称科学复现吗？</summary>不能。算术只检验数字关系，复现还要采用方法、数据和实际运行或证明核验。</details>

下一步到[Lab149](/zh-cn/labs/index-reuse)逐条检查生成恢复与失败评分，再按[完整实验设计](/zh-cn/labs/index-reuse#full-design)比较四组模型。

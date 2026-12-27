---
{
  "id": "model-hunyuan-turbos",
  "title": "混元TurboS：少存一些历史，何时还要多算几步",
  "description": "从状态摘要、局部卷积与自主输出预算，核对混合架构、参数与评测口径。",
  "kind": "model",
  "part": "稀疏专家与长上下文",
  "order": 143,
  "sourceChecked": "2026-12-27",
  "prerequisites": [
    {
      "id": "course-linear-attention-state",
      "title": "不逐条保存历史，怎样继续读：线性注意力与状态更新",
      "link": "/zh-cn/course/09-modern-architectures/linear-attention-and-state"
    },
    {
      "id": "course-selective-state-spaces",
      "title": "从两个数的记忆讲起：选择性状态空间与 Mamba",
      "link": "/zh-cn/course/09-modern-architectures/selective-state-spaces"
    }
  ],
  "related": [
    "model-hunyuan-t1",
    "paper-hunyuan-turbos",
    "lab-state-budget",
    "lab-mode-boundaries",
    "model-hunyuan-a13b"
  ],
  "sources": [
    {
      "title": "TurboS固定GitHub报告",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan-TurboS/blob/870eadc2fd55b8426fbe7cef79bebc0e998552e8/Hunyuan-Turbos_Report.pdf",
      "version": "26页文字及10原页/README配图已读；其他PDF按全文基底与全部差异映射"
    },
    {
      "title": "TurboS arXiv v3",
      "url": "https://arxiv.org/abs/2505.15431v3",
      "version": "版本提交日期与PDF页眉分开；文本对齐不重复计全文"
    },
    {
      "title": "T1固定中英文发布说明",
      "url": "https://github.com/Tencent/llm.hunyuan.T1/tree/c5652457d8e4d8dd3003a731fa5f5c6c6a3c021e",
      "version": "全文及当前链接图已读；不是HY2.0完整技术报告"
    },
    {
      "title": "Mamba2论文与固定实现",
      "url": "https://github.com/state-spaces/mamba/tree/e9594ce1c732d97440f0332fdc43170a2294dbfa",
      "version": "沿用Mamba2 v1全文及v2.2.2历史阅读；本次采用类/SSD与有界接口，不是全GPU内核复现"
    },
    {
      "title": "腾讯云旧公告入口（已跳转至迁移指南）",
      "url": "https://cloud.tencent.com/document/product/1729/131925",
      "version": "原公告 2026-05-20，现页核对 T1 和 TurboS 参数限制，历史日期见 Lab147 的事件记录"
    }
  ],
  "family": "Hunyuan",
  "versions": [
    "TurboS 2025",
    "TurboS-20250416"
  ],
  "navTitle": "混元TurboS状态与预算"
}
---

# 混元TurboS：少存一些历史，何时还要多算几步

沿[选择性状态主线](/zh-cn/course/09-modern-architectures/selective-state-spaces)和[模式边界Lab146](/zh-cn/labs/mode-boundaries)进入本组：[TurboS专题](/zh-cn/models/hunyuan-turbos)、[T1专题](/zh-cn/models/hunyuan-t1)、[原文带读](/zh-cn/papers/hunyuan-turbos)、[Lab147](/zh-cn/labs/state-budget)。


## 1. 先问两件不同的事

有一串仓库记录：“苹果入库3箱”“又入库2箱”“出库1箱”。如果只问还剩多少，可以读一条更新一次余量。如果问第二条记录是谁写的，只有最终余量就不够了；不同历史可能得到同一个余量。

注意力缓存保留历史的键和值，让后续位置重新选择要读什么。状态模型则不断更新固定形状的记忆。二者各有信息保存方式，不能把“少存一些数”直接解释为“什么历史都能完整回忆”。

另一个问题是回答要写多长。“3+2等于多少”未必需要一大段推导；一段含多次更正和条件分支的记录，可能需要展开检查。保存历史的架构和分配输出预算的策略是两件事：混合状态层不自动使模型知道什么时候该多算。

TurboS把这两个问题放在同一模型中研究。先沿[状态更新主线](/zh-cn/course/09-modern-architectures/linear-attention-and-state)理解记忆，再沿[Lab146](/zh-cn/labs/mode-boundaries)理解模式、生成边界和评分分母，才能看清这份报告究竟公开了什么。

## 2. “128层”不是128个完整Transformer块

固定报告把Attention、Mamba2和FFN分别计作一层：7个注意力、57个Mamba、64个FFN，合128。报告名义总参数560B、激活56B；表1明确每个MoE层有1个共享专家、32个专用专家，选择其中2个专用专家。不能把简介中的“32个专家”理解为共享专家也算在这32个里面。

这里有一处必须保留的未知。报告又说模型交错采用AMF与MF块；A、M、F分别表示上述三类层。如果AMF有x个、MF有y个，那么：

$$
N_A=x,\qquad N_M=x+y,\qquad N_F=x+y.
$$

这两种块的任意拼接都满足M与F相等，无法直接得到57与64。7个AMF加50个MF只有121个构件，还少7个F。也许实际还使用其他原子块或计数规则，但当前固定报告没有把完整顺序公开；本书不会替作者补出一份“原模型配置”。

所固定的TurboS与TurboS3仓库都是报告和图片类材料，没有可直接加载的完整模型源码或权重清单。TurboS3内仍是TurboS标题的旧报告，不能只按仓库名讲成第三代新结构。

## 3. 一份小状态怎样跨过很长的记录

先用一个标量说明状态传递。每一步把旧值缩小，再加入新信息：

$$
h_t=a_t h_{t-1}+b_t.
$$

这不是TurboS完整Mamba2方程，而是解释状态组合的原创简化。把一段记录合并后，总能写成`段尾状态 = α × 段前状态 + β`。α记住这一段对旧状态总共保留多少，β记住这一段自身写入多少。

前后两段分别为`(α₁,β₁)`和`(α₂,β₂)`，接起来得到：

$$
(\alpha_2\alpha_1,\ \alpha_2\beta_1+\beta_2).
$$

因此可以先各算各段从零开始的贡献，再把较早贡献乘上后续衰减、合并起来。结合律允许改变计算的括号，**不允许交换记录顺序**。可复算的原创检查用5461条短序列精确核对逐步、分段及贡献合并；这些是分数算术结果，不是神经网络日志。

这也解释回退为什么棘手。若某一步a=0，新状态完全不保留旧状态。仅凭当前状态无法反推出过去；生成分支要回到旧位置时，需要该位置的快照或从更早检查点重算，不能只像KV那样裁掉数组尾部。

公开Mamba2构造还包含一段短卷积：门、写入内容、B/C和时间间隔来自同一输入，但x/B/C先经过局部卷积。这样，跨词元要保留的不只有SSM矩阵，还包括最近的投影历史。Lab147独立实现这些公开构造，不把它冒充TurboS闭源配置。

下面把卷积历史缩成一格q，把矩阵状态缩成一个h。先选“只恢复摘要”，再改为“两份状态都恢复”，看同一段后缀为什么得到不同结果。

<StateCarryLab />

## 4. 固定大小的状态，也怕反复舍入

纸上每一步都能保留任意多位小数，机器里的数不能。让状态从0开始，每步执行`0.999 × h + 0.001`。它应慢慢接近1。只改变每一步保存状态的精度，8192步后，原创标量计算得到：FP32约0.99972427，FP16约0.75585938，教学BF16转换约0.25。

这里保持相同更新式，FP16用标准库半精度转换，BF16先转FP32再按最近偶数保留相应位数；不是GPU内核性能测量。这个算例说明小更新可能被舍入吞掉，不能证明所有模型都会停在这些值。

TurboS报告另述其部署采用FP32 Mamba状态，并报告相对原FP16/BF16状态方案减少一部分长推理中的重复输出。那是作者的另一组模型对照；本书的标量例子没有复现其35%至45%的词元减少。

状态精度、权重精度、KV精度可以不同。写“INT8推理”时仍要问：量化的是哪些矩阵，长期累积的状态是否仍用FP32？

精确重置又是另一类边界。简明SSD示例有前缀和相减，直接把清零写成log衰减负无穷可能产生NaN。Lab147用有限乘积或显式重置处理这一点；独立样本开始时同时清SSM与卷积。同一道题中的两份账本仍需相互比较，不能因为账本ID变化就抹掉历史。

## 5. 模型怎样学会选择短答和长答

报告的方法先训练短答模型。对训练问题，短答正确就留下；短答失败时，把问题和失败回答交给T1继续处理，再将失败与成功轨迹组织成教师训练样本。这个过程使用训练参考答案判断成功，不能在正式评测时偷偷读标准答案，再替模型选择最有利的模式。

原文还描述按难度调整奖励、同样正确时偏好较短路径，以及后续两阶段强化学习。但具体重试上限、难度阈值、长度惩罚函数和全部奖励组合并未完整给出。“重试到正确”为止也不是一个天然有限的工程方案。

Lab147当前用独立解释器给训练数据打规则标签：历史、首错和跨账本题采用trace教师，其余采用short；自主模式的第一个SHORT/TRACE必须由模型自己生成。完整扩展设计给教师重试设最多3次，RL候选也全部记账；当前CPU流程没有把这两项扩展伪称已运行。

模式选择、协议闭合、答案正确和证书有效分别检查。拖动下面的输出片段，观察“选了short”与“已经有一个可以评分的答案”之间还差什么。

<AdaptiveBudgetLab />

这与[Dense/A13B的模式控制](/zh-cn/models/hunyuan-dense)相连：传一个参数、模板补一个空块、模型自主生成较短回答，是三个不同层次的证据。

## 6. 少输出一半词元，是否就是便宜一半

报告表5在6000题、每题重复5次的混合任务上，列出TurboS平均1207.8个输出词元，另两个对照分别为2283.5和2979.2。对应比值约52.89%和40.54%。这首先是输出词元数量之比。

若模型分词方式不同，一样长的文字可以有不同词元数。若输入价格、输出价格、缓存命中、硬件或延迟不同，账单也不会只随这一列数按比例变化。报告同时引用另一个Arena集合上的分数，不能据此证明这6000题上有严格相同的答案质量。

更完整的实验要保留每题答案、实际输入与输出长度、终止原因、质量指标和计时条件。即使输出不能解析，也留在原来的问题集合里。短到丢了答案的输出，不应被当成效率胜利。

## 7. 缓存、参数和排行榜各自算清

混合模型仍有注意力层，因此不能笼统说整个网络的预填充都变成线性复杂度。逐层KV仍随历史长度增长，SSM状态在固定形状下不随已读长度增长；卷积历史、检查点、临时工作区另算。

报告给出隐藏宽度5120、64个查询头和8个KV头，但没有完整公开SSM投影头维。只有在额外假设注意力每头80维时，7层、单序列、256K、BF16 KV才算出4.375GiB。SSM状态还需要另一组明确维度；不能把H除以头数自动当成所有模块的真实头维。

名义560B权重按每参数2字节约1.12TB十进制。56B激活参数不是把全部权重存储除以10的许可证。

评价也要写清口径。固定报告表4的23项数值，把两个十分制指标转成百分制后等权平均，得到78.69；原表写77.9。权重或聚合过程未充分公开时，保留两个数及各自定义，不能擅改原表。附录历史榜单的Rank UB为7、StyleCtrl为13，不能把两列混成“稳居第7”。

原创Lab147采用隐藏64、S/A/S/S混合和740996参数，另有纯注意力、纯状态与两种Dense控制。6次更新与2+4恢复的完整状态一致，但相同160输出上限的18请求全部未形成合法协议、全部未答对。短诊断验证了恢复与评分路径，没有验证解题能力；[原始评分](/labs/147-state-budget/score-v2/results.json)也保留这些失败。

继续看[Hy3专题](/zh-cn/models/hunyuan-hy3)：新模型要重新读取GQA与MoE配置；沿[Lab148](/zh-cn/labs/rule-drafts)核单层MTP的候选验证与缓存回退。

## 8. 六个自查问题

<details><summary>1. 128层可以直接当成128个注意力块吗？</summary>
不可以。报告按A、M、F各算一层；所列注意力构件只有7个，完整排列仍有未解决的计数问题。
</details>

<details><summary>2. 仿射段可以并行计算，为什么不能把后段换到前面？</summary>
结合律只允许改变括号。后段的衰减会乘到前段贡献上，交换顺序会改变结果。
</details>

<details><summary>3. 保存最后一个状态，就一定能回退一个词元吗？</summary>
不能。更新可能不可逆，舍入也会丢信息。要保存旧状态或从检查点重算。
</details>

<details><summary>4. 标量精度例子能证明原模型减少了多少重复吗？</summary>
不能。它只展示舍入机制；原模型效果须有原任务、内核、权重和完整测量条件。
</details>

<details><summary>5. 训练中能用参考答案选择教师轨迹，测试时为什么不能？</summary>
测试标签应只供独立评分。用它决定模式或重试终止会把答案信息泄漏进推理流程。
</details>

<details><summary>6. TurboS3仓库存在，是否就证明第三代架构已公开？</summary>
不能。固定文件仍介绍TurboS，且PDF与图像相对链接有缺失；要以实际发布物和版本身份判断。
</details>

读到历史接口名 `hunyuan-turbos-latest` 时，可对照[腾讯云迁移指南](https://cloud.tencent.com/document/product/1823/131382)中不再支持的参数，或看 [T1 专题](./hunyuan-t1#platform-dates)怎样区分模型与平台的停服安排。

来源：[固定TurboS报告](https://github.com/Tencent-Hunyuan/Hunyuan-TurboS/blob/870eadc2fd55b8426fbe7cef79bebc0e998552e8/Hunyuan-Turbos_Report.pdf)、[arXiv v3](https://arxiv.org/abs/2505.15431v3)、[Mamba2固定源码](https://github.com/state-spaces/mamba/tree/e9594ce1c732d97440f0332fdc43170a2294dbfa)。[表格核算](/labs/147-state-budget/references/report-arithmetic.json)与[标量/资源计算](/labs/147-state-budget/references/state-budget-reference.json)保留各自输入和口径。

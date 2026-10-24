---
{
  "id": "model-hunyuan-a13b",
  "title": "Hunyuan-A13B：专家选得更多，回答也要更长吗",
  "description": "沿64选8、训练阶段和快慢模式，分清参数、预算与评测分母。",
  "kind": "model",
  "part": "稀疏专家与长上下文",
  "order": 142,
  "sourceChecked": "2026-10-24",
  "prerequisites": [
    {
      "id": "course-mixture-of-experts",
      "title": "MoE路由、容量与参数账",
      "link": "/zh-cn/course/09-modern-architectures/mixture-of-experts"
    },
    {
      "id": "course-causal-attention",
      "title": "因果注意力与历史缓存",
      "link": "/zh-cn/course/06-transformer/causal-attention"
    }
  ],
  "related": [
    "model-hunyuan-dense",
    "paper-hunyuan-a13b",
    "lab-mode-boundaries",
    "model-hunyuan-large"
  ],
  "sources": [
    {
      "title": "0124固定发布仓库",
      "url": "https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-7B-0124/tree/e79ba85e925e2d6ee7c8ffe4ca3228979af37645",
      "version": "一月发布与后续修改分开；未下载原模型权重"
    },
    {
      "title": "七月Dense固定发布仓库",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan-7B/tree/49c25a00ec7e9cd57b9914408eecad9754c77462",
      "version": "采用README、模板、分词与语言代码；14个当前/历史配置独立固定"
    },
    {
      "title": "A13B固定技术报告与源码",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan-A13B/tree/2798f3c8b6a69e0ce93950b0d2417203cf950fa0",
      "version": "GitHub报告14页全文/6原页；采用源码通读与已读基底差异映射"
    },
    {
      "title": "A13B arXiv v1",
      "url": "https://arxiv.org/abs/2609.27284v1",
      "version": "14页与GitHub版对齐，实际读全部10差异块及2原页；不重复计全文"
    },
    {
      "title": "Transformers 4.57.3原生混元实现",
      "url": "https://github.com/huggingface/transformers/tree/v4.57.3/src/transformers/models",
      "version": "采用hunyuan_v1_dense/hunyuan_v1_moe代码与相关位置/分词接口；非完整框架通读"
    }
  ],
  "family": "Hunyuan",
  "versions": [
    "A13B 2025"
  ],
  "navTitle": "混元A13B多专家与模式"
}
---

# Hunyuan-A13B：专家选得更多，回答也要更长吗

先读[MoE主线](/zh-cn/course/09-modern-architectures/mixture-of-experts)与[因果注意力](/zh-cn/course/06-transformer/causal-attention)。本组互链：[Dense版本](/zh-cn/models/hunyuan-dense)、[A13B专题](/zh-cn/models/hunyuan-a13b)、[原文带读](/zh-cn/papers/hunyuan-a13b)、[Lab146](/zh-cn/labs/mode-boundaries)。



## 1. 64位专家中选择8位，是什么意思

把一个词元送入专家层时，A13B会使用一个共享前馈网络，并从64个路由前馈网络中选择8个。共享专家每次都参与，路由专家随输入选择。这里的“专家”是参数矩阵，不能凭名字断言其中某一个专门负责数学。

这与Large的一个共享加16选1不同。A13B报告的总参数约80B，每个词元激活约13B；32层、隐藏宽度4096、32查询头、8KV头，每个专家中间宽3072。更细的专家与更多选中分支改变了派发、加权和通信，不能只把Large的专家总数改成64而保留Top1算法。

本次检查的配置中，64个路由专家和Top8在各层都明确列出。以前二手教程里出现的“64/8”与“16/1”矛盾，可以用这一手范围消解；这不意味着同篇教程的部署命令、Notebook输出和每张截图也已重新验证。

当前A13B指令配置同时给出原生模型类型和远程代码映射。两条入口的源码规则却不同：本次固定的Transformers原生MoE先取TopK，再把选中的概率归一化，只处理被选中的行；旧远程适配器则把每专家容量设成：

$$
C=\max\left(K,\left\lfloor KN/E\right\rfloor\right).
$$

N是本次调用全部词元数，E是专家数。令E=4、K=2，三个词元都偏向同两位专家，容量只有2，第三个词元的两条路由被丢弃；把同样前三个词元放进八个词元的一组，容量变成4，它又被保留。注意力用了因果掩码，也不能消除前馈层这种组内依赖。`moe_drop_tokens=False`没有改变这段函数的行为。

随机小配置的旧远程路径，整段与逐步计算最大logit差约0.00485；原生无容量丢弃路径的对应差异在数值容差内。这个对照检查的是实现规则，不是在比较两个已训练模型的准确率，也不能直接据此推断原服务采用哪条路径。

## 2. 20T训练材料是怎样进入模型的

报告把预训练分为三段。基础训练处理20T词元，固定4096长度；学习率先预热，再在13.5T范围内余弦下降到`3e-5`，随后保持。快速退火另用300B词元，长度增到8192，学习率从`3e-5`降到`8e-6`。长文阶段再扩到32K和256K。

因此“20T”不是一句可以替代整个训练过程的总量说明。还要区分基础段、退火段与没有在这里给出完整词元量的长文段；不能为凑一个总数自行补上后两段用量。长文训练采用与TurboS相同路线的NTK-aware位置设置，报告列出alpha=50和1000；这些值的实际含义已沿对应源码检查。原生实现超过初始位置字段后会切到另一套factor公式，短配置已复现整段与缓存结果差异；详见[Dense专题的位置边界](/zh-cn/models/hunyuan-dense#position-boundary)。

数据管线包括去重、过滤、抽取和再处理；报告特别提到取得250B高质量STEM词元，并加入知识标签与多维难度分级。可以用一个简单例子理解目的：同一道题“每米3元，买4米”若单位、题意或答案转录错了，更多重复样本不会自动纠正它。报告的质量描述也不能替代开放的逐样本审核结果。

## 3. 为什么后训练要经过四段

流程图依次是推理SFT、推理RL、通用SFT、通用RL。第一段学习有可核对步骤的数学、代码、逻辑与科学示例；第二段根据最终答案或代码运行结果强化。后两段再加入写作、知识、对话、复杂指令和工具等更宽的任务。

推理RL使用150K样本，数学、代码、逻辑、科学比例2:2:1:1；报告说10%与SFT重合，其余为新样本。它排除了选择、判断与证明类题目，以减少猜中答案或难以明确判定的情况。这是该训练阶段的选择，并不意味着模型不能回答这些题型。

奖励也分两类：轻量语言模型判断最终答案是否与参考一致，代码则送入多语言沙箱。前者可以处理单位、同义表述与格式差异，却仍可能误判；后者的结论取决于测试覆盖。报告描述了36种语言与高并发CPU沙箱，这些是作者系统配置，不是本书已复现的服务。

通用RL另外引入生成式奖励模型与任务规则。把参考答案当语义锚点、检查输出长度、检查工具参数，是不同的测量操作，不能统一简化成“裁判说好就是正确”。报告没有公开足以原样重建全部数据和服务的材料。

## 4. 快慢模式是一种输出约定，不是正确性开关

同一个问题可以直接写“5”，也可以先写“先算2+3，得到5”。慢模式允许更长的中间文字，快模式保留空的think块再给答案。用户可用控制标签选择；报告说默认慢模式。

报告第7页的快模式例子实际印成两个起始think标签，第二个缺少结束斜杠；正文提到的`/no_think`则含下划线，文本抽取有时会丢失。原文错误和提取错误要分开，不能把其中一个顺手修掉后声称原文如此。

当前A13B指令模板还有另一层问题：其固定chat template不引用`enable_thinking`。在所用Transformers4.57.3模板引擎中，true和false生成相同的输入文字。README所述参数不能仅凭名称就算有效；真实服务是否另加模式前缀或采用其他模板，还需要继续核查。文字指令`/no_think`仍作为用户内容进入模板，是否被模型遵守是另一项实验。

Lab146把模式指令、可信预填前缀、新生成部分和解析状态分别保存；不对完整“题目加答案”的文本直接取第一个`answer`标签。

原生和旧远程语言模型的普通损失入口都只是有效目标词元的交叉熵。旧门控虽然算出均衡项，模型路径却没有把它加入最终损失；原生MoE也没有在这里返回并加入辅助项。TopK=8仍可从回答损失得到路由梯度，但不能据此声称均衡目标已接入。Lab146把辅助系数、有效词元分母和梯度证据明确写出，作为原创实验规则。

<ModeBoundaryLab />

## 5. 总参数、选中参数和KV是三笔账 {#parameter-and-cache}

80B参数按每参数2字节，仅权重名义上约160GB十进制。13B激活不等于完整模型只要26GB，因为不同词元可能选择不同专家，所有必要权重仍需存放或按明确方案调入。

GQA把32个查询头对应到8个KV头；本次固定配置未启用CLA。逐层KV的估算为：

$$
M_{\mathrm{KV}}=2BT\cdot32\cdot8\cdot128\cdot s.
$$

单序列、262144位置、BF16时为32GiB。这反而大于Large在理想GQA+两层共享假设下的20GiB，原因包括头维及共享规则不同。参数更少、KV更少、单词元计算更少、吞吐更高，不能当作同一句话。

报告还给出FP8、INT8、INT4等部署方向。它使用“lossless”描述部分量化支持，但没有由此证明每个输入输出逐位不变。README的量化表本身就包含分数下降、持平和上升。应区分权重、激活与KV各用什么精度，以及校准数据、内核、卡数和任务分布。

<HeadGeometryLab />

## 6. 沿表格看优势，也保留反例

报告称基础模型相对Large在14项中赢12项。按表2逐行数，实际为11项：MMLU是88.17对88.40，CMATH是91.17对91.30，GSM8K是91.83对92.80；后三个比较均不是A13B更高。CMATH行还把91.17加粗，但它并非这一行的最大值。

相对Qwen3-A22B的比较有两项缺值，只能用12项作分母，其中A13B更高7项，与文字陈述吻合。不能把缺值当0，或者在不说明分母的情况下统一写成7/14。

慢模式和快模式的20个共同任务也不全同向：AIME2024分别87.3和30.6，但ComplexFuncBench快模式为74.0、高于慢模式61.2，C3-Bench也为65.4对63.5。表3的ArtifactsBench与表4的McEval是不同任务，不能硬配成一对。原表没有提供匹配的逐题token预算及延迟，不能直接做成本收益或因果解释。

## 7. 长文和吞吐还欠哪些条件

报告长文比较中，A13B在PenguinScrolls、LongBench-v2和FRAMES分别为87.7、55.0和81.1。不同基准分别强调现实长文任务、深理解与检索整合，不能把它们平均成一个未经定义的“长文能力值”。

RULER的QA子任务列到64K–128K，A13B这一档为73.9。模型声称支持256K，不代表这张表已测完256K。表里的Avg也不能全部由四个显示值等权平均复算；聚合权重未给出时，应保留原Avg并另写自己的计算方式，而不是悄悄改数。

吞吐表在不同batch/输出长度下列190.84至1981.99 tokens/s，却没有在这张表旁交代GPU型号、卡数和具体后端设置。它能提供作者报告的观察，不能直接用来承诺某台设备的速度或计算购买成本。原创实验需要同时记录有效输出、格式失败、上下文长度和完整计时条件。

继续看[TurboS状态与预算](/zh-cn/models/hunyuan-turbos)和[T1底座与奖励](/zh-cn/models/hunyuan-t1)：固定模式指令之后，另问模型怎样自主选择以及状态怎样跨生成保存。


继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。

## 8. 六个自查问题

<details><summary>1. A13B可以沿用Large的Top1门控说明吗？</summary>
不可以。A13B是64选8另加共享专家，选中权重怎样归一、行怎样派发和通信量都需要重新检查。
</details>

<details><summary>2. 20T是否已经包含报告全部训练阶段？</summary>
不能这样假定。20T属于基础段，退火另列300B，长文段用量没有在上述说明中完整给出。
</details>

<details><summary>3. 慢模式分数更高，就证明同样成本下更好吗？</summary>
缺少匹配的token、延迟和逐题数据时不能。还存在快模式更高的任务，应分别保留两套结果。
</details>

<details><summary>4. 表2相对Qwen3为什么用12作分母？</summary>
有两项没有Qwen3数值；只对双方都有数的12项比较，不能把缺失当成0。
</details>

<details><summary>5. 比Large少很多参数，为什么理想KV还可能更大？</summary>
KV看层数、KV头数、头维和共享方式。当前A13B不启用CLA，头维也与Large不同，不能按参数比例缩放缓存。
</details>

<details><summary>6. 传入一个模式参数，第一项检查是什么？</summary>
先比较实际序列化输入，再核模型输出。参数被模板忽略、前缀被追加和模型真正遵守，是不同层次。
</details>

来源：[固定GitHub报告](https://github.com/Tencent-Hunyuan/Hunyuan-A13B/blob/2798f3c8b6a69e0ce93950b0d2417203cf950fa0/report/Hunyuan_A13B_Technical_Report.pdf)、[arXiv v1](https://arxiv.org/abs/2609.27284v1)、[固定发布仓库](https://github.com/Tencent-Hunyuan/Hunyuan-A13B/tree/2798f3c8b6a69e0ce93950b0d2417203cf950fa0)。[固定身份与形状](/labs/146-mode-boundaries/source-contracts.json)和[原创运行摘要](/labs/146-mode-boundaries/execution-summary.json)可分别核对；没有加载原模型权重。


配套实验：[Lab146](/zh-cn/labs/mode-boundaries)与[完整训练设计](/zh-cn/labs/mode-boundaries#full-design)。当前原创模型732544参数，最长连续6更新；6题两模式共12请求，143生成词元，正确与可解析均0。训练6与2+4恢复、生成中途恢复、独立评分及读文件隔离各有实际证据，不能将短检查当完整训练或原模型成绩。

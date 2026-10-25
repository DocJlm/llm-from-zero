---
{
  "id": "model-hunyuan-mt",
  "title": "混元翻译模型：译得顺，还要译得对",
  "description": "从多候选融合、学生前缀蒸馏到语言组教师，分开检查忠实性、约束和存储成本。",
  "kind": "model",
  "part": "翻译与专用模型",
  "order": 153,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "model-hunyuan-dense",
      "title": "混元稠密基座",
      "link": "/zh-cn/models/hunyuan-dense"
    },
    {
      "id": "course-small-sft-training",
      "title": "完成一次可恢复SFT",
      "link": "/zh-cn/course/10-finetuning/small-sft-training"
    }
  ],
  "related": [
    "paper-hunyuan-mt1",
    "paper-hy-mt15",
    "paper-hy-mt2",
    "lab-reservation-translation",
    "model-hunyuan-dense",
    "course-small-sft-training",
    "course-inference-quantization-methods",
    "course-designing-task-evaluation",
    "resource-memory-ledger"
  ],
  "sources": [
    {
      "title": "Hunyuan-MT v2",
      "url": "https://arxiv.org/abs/2509.05209v2",
      "version": "固定报告版本，三阶段奖励及候选融合范围分列"
    },
    {
      "title": "HY-MT1.5 v1",
      "url": "https://arxiv.org/abs/2512.24092v1",
      "version": "固定报告版本，训练路径、反向KL与原表范围"
    },
    {
      "title": "Hy-MT2 v2",
      "url": "https://arxiv.org/abs/2605.22064v2",
      "version": "固定报告版本，语言组教师、两方向KL与量化"
    },
    {
      "title": "WMT25官方总结",
      "url": "https://aclanthology.org/2025.wmt-1.22/",
      "version": "采用官方自动榜、人评、方向和领先簇口径"
    },
    {
      "title": "Shy-hunyuan-MT比赛系统",
      "url": "https://aclanthology.org/2025.wmt-1.36/",
      "version": "比赛设置与公开技术报告分开"
    },
    {
      "title": "Hy-MT2固定源码",
      "url": "https://github.com/Tencent-Hunyuan/Hy-MT2/tree/ff1903ecaa724e10951a23c16817a2413c752b35",
      "version": "实际采用范围：评分、SFT目标mask、模板及配置；不称完整FCPT实现"
    }
  ],
  "family": "Hunyuan",
  "versions": [
    "Hunyuan-MT",
    "HY-MT1.5",
    "Hy-MT2"
  ],
  "navTitle": "混元翻译"
}
---

# 混元翻译模型：译得顺，还要译得对

## 1. 一句通知里，哪些东西不能变

英文通知说：“Your reservation expires in 8 hours. Do not confirm it twice.” 译成“您的预约将在8小时后失效，请勿重复确认”，意思基本保住了。若写成“8个工作小时”，句子仍然自然，却增加了原文没有的条件；若漏掉“勿”，操作含义就反了。这是本页原创例句，不是任何模型的实测输出。

实际翻译还会带程序占位符：`Your reservation {booking_id} expires in 8 hours.` 页面先把 `{booking_id}` 替换成真实编号。把变量翻成中文，即使读起来顺，程序也可能找不到它。于是我们需要同时问：事实是否忠实、句子是否可读、用户给定的词和格式是否保留。

混元翻译系列可以沿这三个问题阅读。通用基座提供语言能力，专门的数据、训练反馈和部署方法决定它在翻译任务上怎样取舍。[混元稠密基座专题](/zh-cn/models/hunyuan-dense)解释基座；这里把注意力放在翻译方法。

## 2. 先把三个版本放回各自的问题

| 版本 | 主要做法 | 阅读时容易混淆的地方 |
| --- | --- | --- |
| Hunyuan-MT，2025年9月 | 7B生成译文，另一个Chimera-7B综合多候选 | 融合还要读原文，不是多数投票 |
| HY-MT1.5，2025年12月 | 7B教师帮助1.8B学生，加入细分评价与约束能力 | 学生蒸馏不等于每次推理都调用教师 |
| Hy-MT2，2026年5月 | 语言组教师先分别强化，再教统一学生；增加30B-A3B | 教师分工不等于MoE专家路由 |

三代对应不同报告与仓库。论文称支持33种主要语言，公开语言表还列有少数语言和方言等补充条目；语言名称、书写变体、翻译方向应按清单理解。33种语言两两互译可形成33×32=1056个有向方向，“33语言”绝不是“33方向”。

## 3. 多找几份译文，为什么还要训练融合器

假设四份候选把上面的时间译对了，但其中两份漏了否定；另一份保住否定，却把预约写成订单。融合器需要回到源句，判断哪部分有依据，再生成完整译文。仅选出现次数最多的短语会继承共同错误，按词拼接还可能破坏主谓关系。

Hunyuan-MT先经过通用预训练、翻译继续预训练、监督微调和翻译强化学习，再训练多候选融合模型。质量评价、术语对齐和重复惩罚承担不同职责。公开报告对基础译者与融合阶段列出的奖励项不同，不能复制成一份完全相同的配方。

多候选的成本也必须算进来。教学例子中，六份候选各生成40个token，融合再生成42个，共282个输出token；单次译文只有42个。实际耗时还受并行、输入长度、缓存和硬件影响，282/42不是可直接套用的时延倍数。[一代报告带读](/zh-cn/papers/hunyuan-mt1)继续讨论这种训练与推理的区别。

## 4. 让小模型在自己容易走错的地方学习

1.5让1.8B学生先生成文本，再请7B教师评价学生实际到达的前缀。若训练只看教师提供的正确句子，学生可能从没学过“已经选错一个词以后怎样继续”。在学生自己的生成路径上学习，称为on-policy蒸馏。

Hy-MT2进一步按语言组培养教师：先结合多来源参考指导各组学生，再以翻译错误和约束反馈强化，最后按训练样本选择相应教师，教一个统一学生。这里的“语言组”是作者组织训练的分支，不宜当成严格语言学分类。

教师分工发生在训练阶段。30B-A3B中的专家选择发生在模型内部的计算过程中；两者解决不同层次的问题。阅读[1.5带读](/zh-cn/papers/hy-mt15)和[Hy-MT2带读](/zh-cn/papers/hy-mt2)时，要继续区分学生访问哪些前缀，以及在这些前缀上怎样比较概率分布。

## 5. 把榜单上的一句话拆开

早期资料中的“31个方向中30个第一”对应WMT25自动排名。主办方最终报告指出：人类评审的全体最佳为Gemini2.5Pro，在16个人评方向中14个进入领先簇；Shy-hunyuan-MT在受限组中有11个方向进入领先簇。受限组、自动榜、人评榜和领先簇不是同一个结论。[WMT25官方报告，§7](https://aclanthology.org/2025.wmt-1.22/)

同一模型还可能在不同指标上各有强弱。Hy-MT2的主表中，7B在WMT子集的XCOMET高于30B-A3B，而后者GEMBA更高。自动评价器给分、模型是否遵从约束、人工是否发现严重错译，应该分列。一个0.80的自动分数也不意味着80%的句子完全正确。

跨版本比较前再看分母：1.5报告写WMT的13方向子集，2报告写12方向；2的Flores主表把“XX↔XX”说明为全部方向平均，包含中外和英外。不能把三列当互斥集合再平均，也不能自动把不同表连成进步曲线。

## 6. 小文件怎样变成实际可用的模型

量化减少权重所用的位数，但模型文件还包含尺度、未量化张量等。1.8B参数若每个恰用1.25bit，理想权重载荷为：

$$
1.8\times10^9\times\frac{1.25}{8}=281250000\ \text{bytes}.
$$

这是载荷算式，不是完整文件或运行内存。Hy-MT2作者报告约440MB及Apple A15上相对旧版4bit的1.5倍加速；换设备、后端、输入长度后需要重新测量。30B-A3B每token激活约3B参数，也不能据此只预算3B权重的驻留空间。

质量检查同样不能省略：Hy-MT2表5里，7B的IFMTBench从BF16的83.14下降到Q4的75.11。翻译大意看起来还行时，占位符和复合约束可能先出问题。[量化方法主线](/zh-cn/course/13-inference-deployment/quantization-methods)解释位宽和误差的关系。

## 7. 用小实验拆开三种能力

配套实验设计采用原创预约通知，固定数字、否定、条件、专名、术语和占位符。先用可检查的有限表达做训练与评分，再引入未见过的组合；训练样例与测试样例按内容结构和词表划分。

每条输出都分别检查语义、术语和结构，再报告联合通过率。 如果评价服务失败，要保留“尚未判定”，给出总分上下界与未决数量；不能把它删掉后宣布完整成绩，也不能把未知直接说成翻译错误。复制原文、数字正确但否定相反、变量正确但换了主体、只输出空对象，都作为明确负对照。缺失、超时和解析失败占据原来的测试分母。候选融合与单次生成分别报告生成预算；量化前后使用同一批输入，单列约束错误。

[Lab156：预约通知翻译](/zh-cn/labs/reservation-translation)已经实现数据、独立语义评分、教师/学生短训练、四候选融合、真实int4/int8打包及恢复队列。当前六种FP32/量化条件均为0/16严格联合通过；这证明流程和误差检查可运行，不证明翻译能力或量化无损。完整CPU三seed与GPU扩展给出设计，未填作实测。

<TranslationContractLab />

下面用一份假想矩阵逐项算文件预算。它与Lab156实测包的数字分开，帮助解释为何位宽不能直接替代运行内存。

<TranslationPackedLab />

## 8. 带着这些问题继续读

<details class="check-question"><summary>1. 译文很流畅，为什么仍可能不合格？</summary>流畅只说明表达自然。数字、否定、时间单位或条件被改变，就损害源句事实；程序占位符被改还会破坏下游使用。</details>

<details class="check-question"><summary>2. 六份译文都同意一个错误，融合会自动纠正吗？</summary>不会。候选一致不等于有证据，融合器仍须对照源句。共同偏差和错误参考会让多候选同向犯错。</details>

<details class="check-question"><summary>3. 语言组教师和MoE专家是一回事吗？</summary>前者描述训练时由哪个教师给监督，后者描述模型内部一次计算选择哪些专家。最终统一学生不必保留全部教师。</details>

<details class="check-question"><summary>4. 自动排名第一能否直接改写成人类译者更认可？</summary>不能。评价对象、指标、人评方向、推理设置和统计范围都可能不同，须核对应证据。</details>

<details class="check-question"><summary>5. 1.25bit×参数量就是运行内存吗？</summary>只是理想权重载荷；尺度、其他张量、缓存、激活和运行器还会占空间。</details>

<details class="check-question"><summary>6. 两模型分别有50%语义通过和50%结构通过，联合一定50%吗？</summary>不一定。四条中两类通过各两条而交集仅一条时，联合只有25%；必须按同一条输出逐项取交集。</details>

来源：[Hunyuan-MT v2](https://arxiv.org/abs/2509.05209v2)、[HY-MT1.5 v1](https://arxiv.org/abs/2512.24092v1)、[Hy-MT2 v2](https://arxiv.org/abs/2605.22064v2)。本页为原创解释，保留各报告的评测范围，未重印上游图表。

继续阅读：[混元翻译专题](/zh-cn/models/hunyuan-mt)、[Hunyuan-MT带读](/zh-cn/papers/hunyuan-mt1)、[HY-MT1.5带读](/zh-cn/papers/hy-mt15)、[Hy-MT2带读](/zh-cn/papers/hy-mt2)与[预约通知实验](/zh-cn/labs/reservation-translation)。还可对照[可恢复SFT](/zh-cn/course/10-finetuning/small-sft-training)、[量化方法](/zh-cn/course/13-inference-deployment/quantization-methods)和[内存账本](/zh-cn/resources/memory-ledger)。

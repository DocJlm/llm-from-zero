---
{
  "id": "paper-hunyuan-mt1",
  "title": "Hunyuan-MT带读：多份译文怎样合成一份",
  "description": "沿数据、翻译强化学习和Chimera融合理解一代模型，并核对WMT25自动与人评范围。",
  "kind": "paper",
  "part": "翻译与专用模型",
  "order": 167,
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
    "model-hunyuan-mt",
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
      "title": "WMT25官方总结",
      "url": "https://aclanthology.org/2025.wmt-1.22/",
      "version": "采用官方自动榜、人评、方向和领先簇口径"
    },
    {
      "title": "Shy-hunyuan-MT比赛系统",
      "url": "https://aclanthology.org/2025.wmt-1.36/",
      "version": "比赛设置与公开技术报告分开"
    }
  ],
  "originalTitle": "Hunyuan-MT Technical Report",
  "originalUrl": "https://arxiv.org/abs/2509.05209v2"
}
---

# Hunyuan-MT带读：多份译文怎样合成一份

## 1. 从一个漏掉否定的候选开始

源句“Only members may renew the pass; guests may not.”包含两个主体和两种权限。候选甲把members译成“会员”，却漏掉后半句；候选乙保住“访客不可以”，却把renew理解成购买。我们希望把两份的优点结合起来，但最终必须保住“只有会员可以续期，访客不可以”的整体关系。这是本书构造的例子。

一代[Hunyuan-MT技术报告v2](https://arxiv.org/abs/2509.05209v2)讨论两个7B模型：基础译者与Chimera融合器。阅读时先找输入输出：基础译者吃源文，融合器吃源文和多份候选，再生成一份译文。它们不是把几个网络的权重平均，也不是简单地把每个位置得票最多的词拼起来。

## 2. 数据如何走到专门的译者

报告的通用多语预训练、翻译继续预训练、监督微调、翻译RL和融合RL各有作用。预训练学习语言和知识；继续预训练增加单语与平行语料；监督微调告诉模型“遇到翻译请求该输出什么”；强化学习根据整段输出的质量调整偏好。

文中1.3T是剔除中文和英文后的多语部分，覆盖112种语言与方言，不能写成总训练token数。数据质量维度、行业和主题分类也不是翻译方向。单语材料能改善目标语表达，平行材料提供跨语言对应；两者并非互相替代。

继续预训练保留一部分原有数据，减少专门化后遗忘。SFT第一阶段约300万对，第二阶段约26.8万对高质量材料。报告提到Flores开发集和历年WMT材料，但没有完整逐条去重清单；既不能仅凭同名就断言污染，也不能宣布已证明与所有评测完全独立。

## 3. 奖励为什么不只看句子相似

“访客可以续期”和“访客不可以续期”大部分字相同，权限却相反。只数重合词不够。报告为翻译RL列出XCOMET-XXL、基于DeepSeek-V3的评价、术语对齐信号和重复惩罚，分别覆盖质量、指定词与退化输出。

组相对优化的直觉是：对同一源句采样多份答案，比较它们的奖励。若奖励为0.2、0.5、0.8，中间一份接近组均值，另两份分别低于和高于均值。一个常见的组内标准化写法为：

$$
A_i=\frac{r_i-\bar r}{s_r}.
$$

这只解释相对优势，不是完整优化器。实现还需要概率比裁剪、参考策略约束，以及组内标准差为零时的明确定义。教师或评分器若漏检否定，优化只会强化它所偏爱的输出，因此训练奖励和最终独立验收应分开。

## 4. Chimera学的是怎样使用候选

报告称这种融合为weak-to-strong：单份候选有局限，多份可提供互补信息，融合模型学习利用它们。弱与强在这里描述信息整合后可能达到的效果，不代表数学上保证最终结果永远更好。

想像三份候选都把“续期”误写成“新购”。投票毫无帮助，融合器必须从源文renew寻找依据。如果正确候选只是少数，按多数表决甚至会主动抹掉它。训练时应保留这种冲突，测试时也应报告“候选里已有正确答案”和“所有候选都错”的不同难度。

技术报告给出六候选提示示例；比赛系统论文描述五候选及多种采样设置。数字分别归属于自己的文档。融合训练列出的奖励也不完全照搬基础译者的术语项，不能把两个阶段混成同一实现。

## 5. 报告表格能支持什么结论

表4中，基础译者到Chimera在多个Flores分组上提高；但不同指标可以不同意。Mandarin-minority的XCOMET从0.6082变成0.6089，而Kiwi从0.4162变成0.4417。二者不能直接相加，更不能把0.4417说成44.17%的句子正确。

报告其他表格也有边界：表6把经过MT-CPT的混元与另一个模型家族比较，并非同一混元加与不加CPT的控制实验。因此不能把差距完全归因于某一数据配比。人工挑战集的平均分也未给出完整权重，例如两方向3.258和3.155的简单平均为3.2065，表中Avg为3.189；保留其报告值并说明聚合方式信息不全。

关于思维链，讨论部分说的是不同奖励设计的不同结果：只奖励最终译文时没有明显收益，奖励过程与译文时报告改善。不能删去条件写成“翻译不需要推理”。

## 6. 比赛提交系统与公开模型要分开

[Shy-hunyuan-MT比赛论文](https://aclanthology.org/2025.wmt-1.36/)描述CPT、SFT、GRPO和候选融合，其奖励含BLEU、XCOMET与DeepSeek评价，公开技术报告的奖励叙述则有不同。共享仓库入口不能证明所有checkpoint与比赛组合逐字节相同。

比赛论文正文声称31方向全为AutoRank1，表2却列Bhojpuri为11.5，其余30方向为1。采用表格并对照[官方总结](https://aclanthology.org/2025.wmt-1.22/)才能避免传播“全部第一”。AutoRank是经缩放的连续自动聚合分，低为好；11.5不是“第十一名半”。

官方人评另给名次范围。例如英译爱沙尼亚，Shy人评分70.3、范围5–6，自动分却为1。官方提出训练指标可能与偏差相关，这是解释假设，不能升级为已证明的因果或违规结论。受限组中的强表现与全体人评中的差距可以同时成立。

### 同一份译文，怎么会有两个名次范围 {#estonian-ranks}

找一张纸，分三行记下 Shy-hunyuan-MT 在英译爱沙尼亚语方向的结果。先在[官方总结的受限组表](https://aclanthology.org/2025.wmt-1.22.pdf#page=19)找到系统名，再看[全体系统表](https://aclanthology.org/2025.wmt-1.22.pdf#page=20)，最后到[附录 D](https://aclanthology.org/2025.wmt-1.22.pdf#page=47)核对领域分数。读 PDF 时沿横向看同一行，左边是名次范围，右边才是分数。

| 比较范围 | 人评分 | 人评名次范围 |
|---|---:|---:|
| 受限组 | 70.3 | 2–3 |
| 全体系统 | 70.3 | 5–6 |
| 附录的全体系统明细 | 70.3 | 5–6 |

分数没动，前面多了几位参评者。再看全体系统表里的 Algharb，它是 70.4，也落在 5–6。相差 0.1 分，能排出显示顺序，却不能据此断言哪个系统可靠地更好。报告用同一批片段作配对检验，按与相邻系统能否区分来界定名次范围。

再做一遍加法。附录给出文学、新闻、社交、口语四项，分别是 71.3、73.8、69.3、65.2。各算一票得到 69.9，为什么总表是 70.3？[人评方法](https://aclanthology.org/2025.wmt-1.22.pdf#page=18)把片段放在一起求平均，片段多的领域自然分量更重。要从四个领域分数精确还原总分，还缺各自计入的片段数与未舍入的分数。

## 7. 给融合做一个公平的对照

比较单次生成、五份取一、五份融合时，不能只记最终文本长度。应记录所有候选与融合输入输出token、各阶段耗时、硬件、并发，以及最终联合通过率。允许候选并行也须记总计算量；训练过的融合器和手写规则分别标注。

测试集按源句内容结构划分，防止只换编号就把同一模板放进训练和测试。先放入可判定负例：否定反转、实体交换、数字变动、漏分句、全候选同错。然后再研究生成模型能否从源句纠正候选，避免用知道答案的选择器伪装成融合模型。

回到[家族专题](/zh-cn/models/hunyuan-mt)比较后续路线，或进入[原创实验协议](/zh-cn/labs/reservation-translation)查看固定分母和候选预算。

在[Lab156](/zh-cn/labs/reservation-translation)中，四个提供者和F都有独立计数，规则选择不读真值；真实短模型尚未建立融合收益。先用手写反例观察：格式门全部通过，仍可能漏掉否定错误。

<TranslationContractLab />

## 8. 阅读检查

<details class="check-question"><summary>1. 融合器为什么仍然需要原文？</summary>候选可能共同出错，只有原文提供事实依据；一致性不能代替忠实性。</details>

<details class="check-question"><summary>2. 1.3T能否标为一代总训练量？</summary>不能。报告把它用于剔除中英文后的多语部分，不能改变统计范围。</details>

<details class="check-question"><summary>3. 组内所有奖励相同，标准化优势怎样算？</summary>直接公式会遇到零标准差。实现必须声明跳过或稳定化约定，不能声称论文已提供未写出的规则。</details>

<details class="check-question"><summary>4. 与另一基座比较能隔离CPT收益吗？</summary>不能。基座、数据和训练可能一起改变，需要同基座受控对照才能隔离CPT贡献。</details>

<details class="check-question"><summary>5. AutoRank1为什么可以对应人评5–6？</summary>自动评价器与人类评价不同，取样和统计也不同；自动第一不保证人评第一。</details>

<details class="check-question"><summary>6. “五候选”和“六候选”哪一个才正确？</summary>比赛文与技术报告示例各自描述不同设置，引用时写清来源；它们不是不带版本的统一常数。</details>

继续阅读：[混元翻译专题](/zh-cn/models/hunyuan-mt)、[Hunyuan-MT带读](/zh-cn/papers/hunyuan-mt1)、[HY-MT1.5带读](/zh-cn/papers/hy-mt15)、[Hy-MT2带读](/zh-cn/papers/hy-mt2)与[预约通知实验](/zh-cn/labs/reservation-translation)。还可对照[可恢复SFT](/zh-cn/course/10-finetuning/small-sft-training)、[量化方法](/zh-cn/course/13-inference-deployment/quantization-methods)和[内存账本](/zh-cn/resources/memory-ledger)。

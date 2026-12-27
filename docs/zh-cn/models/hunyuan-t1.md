---
{
  "id": "model-hunyuan-t1",
  "title": "混元T1：底座、奖励与输出预算怎样分开核对",
  "description": "区分预览与正式底座、后训练算力分母、自我评分与历史服务条件。",
  "kind": "model",
  "part": "推理与后训练",
  "order": 144,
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
    "model-hunyuan-turbos",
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
    "T1-Preview 2025-02",
    "T1 2025-03"
  ],
  "navTitle": "混元T1底座与奖励"
}
---

# 混元T1：底座、奖励与输出预算怎样分开核对

沿[选择性状态主线](/zh-cn/course/09-modern-architectures/selective-state-spaces)和[模式边界Lab146](/zh-cn/labs/mode-boundaries)进入本组：[TurboS专题](/zh-cn/models/hunyuan-turbos)、[T1专题](/zh-cn/models/hunyuan-t1)、[原文带读](/zh-cn/papers/hunyuan-turbos)、[Lab147](/zh-cn/labs/state-budget)。


## 1. 先把预览版和正式版分开

假设两次发布都叫“T1”，第一次使用中等规模底座，第二次改用TurboS。即使产品名称相近，也不能把第一次的训练和资源条件全部贴到第二次上。

固定官方说明写到：2025年2月中旬的T1-Preview使用中等规模混元底座；正式T1则基于TurboS快思考底座做大规模后训练。腾讯云的正式发布事件日期为2025年3月21日。

TurboS本身也有日期化版本。腾讯云记录2025年2月26日的固定版本，报告讨论的评测身份却是TurboS-20250416。这里有模型系列、某次产品发布、某份训练底座和具体评测版本四个层次；不能看到同一个名字就把它们合并。

## 2. 强化学习占96.7%，分母是什么

发布说明把96.7%限定在**后训练阶段的算力投入**。它没有说整个模型从预训练开始的96.7%都用于强化学习，也没有给出可以直接换算成GPU小时的完整资源账。

用一个人为数字例子：若预训练用了900份算力、后训练用了100份，而后训练其中96.7份用于强化学习，那么强化学习占全程9.67%，不是96.7%。这个例子只解释分母，不是腾讯的训练成本。

原文还提到课程学习、逐步增加上下文、数据回放、阶段性策略重置，以及早期T1-Preview评分与奖励模型结合。但“稳定性提高50%以上”缺少明确的稳定性定义和完整统计条件，不能把它改写成训练损失减少一半。

## 3. 看见自我评分，要继续问评分依据

一个模型给自己的回答打分，可以提供反馈，却不自动得到真值。算术题有明确参考答案，代码可以运行测试，开放写作则可能依赖人工偏好。它们的错误方式不同。

例如“1米”和“100厘米”应当算同一个量；机械字符串不相同，不代表答案不同。反过来，模型裁判若忽略了单位，可能把“1厘米”也判对。发布说明中的统一奖励系统，需要在这些具体边界上理解。

本书的原创整数实验先用独立规则解释器计分，再研究策略是否能学会利用反馈。生成进程不能读取答案；从生成记录中复算评分时也不能重新采样，避免结果在复核中发生变化。

先用可判定的账本题分开“协议闭合”“答案正确”“证书正确”。自主模式的第一个结构标记也算输出；即使选了短答，答案仍可能错。下面的正确片段是受控夹具，不是模型实测成绩。

<AdaptiveBudgetLab />

## 4. 图表中的“相当”，并不要求每行都赢

T1发布说明链接的表格包含14个任务。按固定图像逐行核对，与DeepSeek-R1比较为4项较高、2项持平、8项较低。这个计数只是逐行关系，不是新的综合排名。

其中MMLU-PRO为87.2对84.0，DROP F1为93.1对92.2；GPQA Diamond为69.3对71.5，MATH-500为96.2对97.3，LiveCodeBench为64.9对65.9。CEval与CMMLU分别同为91.8和90.0。保留这些行，比重复一句“全面领先”更能解释模型的具体表现。

原注释说明，对照数值有的来自各家官方结果，有的来自混元内部平台。这不是完全统一环境、提示、采样和预算的严格控制实验。图像存放在外部仓库，读取时固定了commit和SHA；这证明现在读到的内容身份，不证明图像从2025年发布当天起从未更改。

## 5. 解码更快和回答更短，可以同时变化

正式T1沿用TurboS混合架构，因此要同时考虑注意力历史、递推状态和专家权重。发布说明中的“两倍解码速度”没有在同段给出完整硬件、batch、输入长度和比较模型身份，不能拿来承诺某台设备的速度。

即使每词元生成更快，一条回答若变长，总等待仍可能更久。反过来，短答若漏掉关键约束，节省的时间未必有价值。把总延迟分成排队、输入处理和逐词元生成，才能讨论用户实际等待。

完整对照应固定同一问题集合，保存正确率、协议失败、输出长度、终止原因、首词元时间和完成时间。只比较“每秒词元”会遗漏回答长短，只比较“总词元”又会遗漏每步成本。

输出预算与缓存恢复也不能合并成一件事。混合模型保存SSM、卷积和注意力KV；只有位置计数不能撤销已覆盖的状态。下面的简化把这种差异压成两格记忆，随后可在[Lab147](/zh-cn/labs/state-budget#training-recovery)核对真实训练和生成恢复。

<StateCarryLab />

## 6. HY2.0的接口日期，不是完整架构说明

腾讯云产品动态把HY2.0 Think与Instruct分别列在2025年11月9日和11月11日，说明底座从TurboS升级为混元2.0。由此能知道“底座变了”，不能继续把TurboS的7/57/64构件数当成HY2.0配置。

另一份官方ADP模型介绍分别列出输入和输出限制：T1最大输入32K、输出64K；TurboS最新项为32K与16K；HY2.0 Think为128K与64K，Instruct为128K与16K。这些是特定服务的历史接口条件，既不等于任意后端的最大长度，也不证明在最大长度上质量不下降。

技术说明里的“支持长上下文”、服务设置中的输入上限，以及一次请求实际包含多少内容，需要分别记录。不能挑最大的数字替另外两项作保证。

## 7. 发布资料留下来，服务仍可能下线

### 同一条实验记录里，哪一天对应哪个名字 {#platform-dates}

如果在一份旧实验记录里看到 `hunyuan-t1-latest`，把它填进今天的平台就能重跑吗？先查清楚两件事。这个名字当时属于哪个平台？换了平台以后，同一个名字还被支持吗？

腾讯云在 2026 年 5 月 20 日更新的《旧版本模型下线迁移公告》里，列了两项安排。名单内的旧版本计划从北京时间 6 月 22 日零时停止接入，原混元大模型平台计划在 9 月 30 日整体停服。前一个日期针对一批模型，后一个日期针对平台。[实验资料里的事件记录](/labs/147-state-budget/references/lineage-review.json)保留了这两个日期和当时公告的文件摘要。这里说的是公告安排，单凭这份记录无法测出服务最后一次成功响应的时刻。

[原公告入口](https://cloud.tencent.com/document/product/1729/131925)复查时已转到 [TokenHub 迁移指南](https://cloud.tencent.com/document/product/1823/131382)。在“涉及范围”里可以找到 `hunyuan-t1-latest` 和 `hunyuan-turbos-latest`，两者都列在新平台不再支持的名字中。这份指南能用来核对迁移时的名称限制。若研究历史日期，请对照前面的事件记录。把请求改成另一个模型参数，就换了实验对象。

因此本书继续研究这些历史方法，但不会让读者把旧README中的API入口当成当前保证可用的实验条件。Lab147使用原创数据与小模型，默认不购买服务、不租GPU。

后续Hy3等版本另行核对。当前找到的HY2.0转载技术数字还需要追到可固定的一手原文；这部分保留未知，不以转载补齐完整模型。

Lab147的当前数据共6144题、18432模式样本，按完整世界划分；它使用固定规则教师，未调用T1。连续6更新与2+4恢复精确，真实18次生成却都没有完成合法协议。工程恢复正确与学生已经学会推理，是两种不同证据。

## 8. 六个自查问题

<details><summary>1. T1-Preview和正式T1能视作同一底座吗？</summary>
不能。官方说明分别写中等规模底座和TurboS底座，必须分版本讨论。
</details>

<details><summary>2. 后训练96.7%用于RL，能推得全程比例吗？</summary>
不能。还需要预训练与后训练的共同计量单位和各自投入。
</details>

<details><summary>3. 自我评分为什么仍需要外部核查？</summary>
模型可能一致地偏爱错误答案。可判真任务用独立规则或执行结果，开放任务再报告偏好和裁判误差。
</details>

<details><summary>4. 与R1逐行4胜2平8负，能直接生成综合能力排名吗？</summary>
不能。任务的重要性、规模与评测条件不同；这个计数只描述该表的逐行关系。
</details>

<details><summary>5. 最大输入128K和最大输出64K是否等于模型能准确处理192K？</summary>
不能。服务配额、上下文约束和质量是不同性质，不能只相加就宣称能力。
</details>

<details><summary>6. 研究一份旧报告，是否必须调用已经下线的API？</summary>
不必。可以保留历史证据并设计原创可复算实验，但不能把自己的实验叫原服务复现。
</details>

来源：[T1固定发布说明](https://github.com/Tencent/llm.hunyuan.T1/tree/c5652457d8e4d8dd3003a731fa5f5c6c6a3c021e)、[正式发布事件](https://cloud.tencent.com/product/events/detail/6702)、[官方产品动态](https://cloud.tencent.com/document/product/1729/97765)、[ADP模型介绍](https://cloud.tencent.com/document/product/1759/112876)、[旧公告入口，现跳转至迁移指南](https://cloud.tencent.com/document/product/1729/131925)。[事件与来源范围](/labs/147-state-budget/references/lineage-review.json)保留历史接口条件和仍未知的技术部分。

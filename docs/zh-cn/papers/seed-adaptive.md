---
{
  "id": "paper-seed-adaptive",
  "title": "Seed1.6与1.8资料带读：把预算、工具和验收放回原位置",
  "description": "对照技术文章、模型卡图表与案例附录，保留版本、单位和完成范围。",
  "kind": "paper",
  "part": "Seed与推理训练",
  "originalTitle": "Seed1.6 系列模型技术介绍",
  "originalUrl": "https://seed.bytedance.com/zh/blog/seed1-6-%E7%B3%BB%E5%88%97%E6%A8%A1%E5%9E%8B%E6%8A%80%E6%9C%AF%E4%BB%8B%E7%BB%8D",
  "order": 172,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "model-seed-adaptive",
      "title": "Seed1.6与1.8专题",
      "link": "/zh-cn/models/seed-adaptive"
    }
  ],
  "related": [
    "model-seed-adaptive",
    "lab-belief-query",
    "model-seed-oss",
    "course-limited-tools",
    "course-writing-research-reports",
    "paper-seed-2x-evidence"
  ],
  "sources": [
    {
      "title": "Seed1.6中文技术介绍",
      "url": "https://seed.bytedance.com/zh/blog/seed1-6-%E7%B3%BB%E5%88%97%E6%A8%A1%E5%9E%8B%E6%8A%80%E6%9C%AF%E4%BB%8B%E7%BB%8D",
      "version": "2025-06-25文章；中英正文与不同图表已对照，视为同一作品"
    },
    {
      "title": "Seed1.8模型卡",
      "url": "https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/research/Seed-1.8-Modelcard.pdf",
      "version": "固定SHA79bcbf9c开头版本；48页文字/23页原图已读，模型卡不是完整训练配方"
    },
    {
      "title": "Seed1.8发布说明",
      "url": "https://seed.bytedance.com/en/blog/official-release-of-seed1-8-a-generalized-agentic-model",
      "version": "2025-12-18发布文章正文已读，嵌入图片未另计阅读"
    },
    {
      "title": "LiveCodeBench Pro v1",
      "url": "https://arxiv.org/html/2506.11928v1#S7.SS2",
      "version": "仅元信息/摘要/表头及7.2指标定义选段，不计全文阅读"
    }
  ]
}
---

# Seed1.6与1.8资料带读：把预算、工具和验收放回原位置

## 1. 先把一句“完成了”拆开

设一份实验介绍说：“模型完成了程序修复。”你还需要知道它写了文件、做了语法检查、跑了单元测试，还是在完整环境中通过了原任务。若只留下第一句话，读者很容易把不同程度的证据当成同一个结果。

这次带读将Seed1.6技术博客与Seed1.8模型卡放在一起：前者介绍自适应思考与训练脉络，后者大幅展开工具、视觉与实际任务的评测。它们提供的材料类型和细节程度不同。本篇不把发布博客称作完整训练论文，也不从评测成绩反推未公开实现。

读者可同时打开[模型专题](/zh-cn/models/seed-adaptive)，先理解要解决的问题，再回来看哪些结论已经有直接证据、哪些仍只有概括性描述。

## 2. 固定文件，不把日期拼成单一事件

网页发布、目录登记、PDF生成与论文提交可能发生在不同日期。Seed1.8发布博客注明2025年12月18日，模型卡页眉标的是12月17日的提交信息。不能仅因相差一天便判一份材料错误，也不能把页眉中的`submit/…`当作正式arXiv论文编号。

更可靠的记录是一组信息：完整URL、抓取日期、文件摘要、所读页码与图表位置。后续页面变了，就保存新版本并描述差异。原文件的下载或文字提取完成，只说明材料已经可用，还不说明正文和图表已读。

对于有中英文版本的资料，先建立对应关系，再比较具体内容。一次翻译或排版差异可能改变表格标签，不能把两个版本当两份独立实验；反过来，也不能因为标题相同就假定每个单元格都相同。

## 3. 训练方法读到哪里，公式就写到哪里

Seed1.6的介绍将预训练阶段、后训练的RFT/RL迭代和Adaptive CoT分开。它说明了鼓励恰当思考、抑制过度思考的方向，却没有公开足以逐项重建的奖励公式、系数、采样过程和全部训练配置。

因此，看到“惩罚过度思考”时，可以提出一个原创研究问题：如果自己定义“答对奖励减去长度成本”，策略会怎样变化？但不能把自己写的线性惩罚公式反过来标成Seed配方。定义、推导、实验设置与来源报告分别标明，才能让读者复查。

同样，parallel decoding的曲线说明作者报告了随并行预算变化的结果，却没有自动公开候选如何交流、如何选择与如何计费。读到并行条数，不等于读到了完整算法。需要实现时，要先明确自己的选择器能看见什么，尤其不能让它偷看测试真值。

## 4. 一张表不能只读最右边

先读列名与脚注，再读分数。工具是否可用、是否带字幕、数据子集、采样次数和指标方向都可能改变比较对象。Seed1.8中有Pass@1、多次响应平均、best-of-5、误差和评级，不能把它们加在一起求“平均准确率”。

例如，评级1930不是1930%的成功率。被引LiveCodeBench Pro原文明确把Pass@1与Elo Rating分列；模型卡的概括性表注不足以覆盖每个特殊行。对于没有明确单位的行，应继续追到原基准定义，而不是自动截到100或除以某个常数。

### 同一页里，哪两个成绩对不上 {#search-table}

把[Seed1.8 模型卡第 7 页](https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/research/Seed-1.8-Modelcard.pdf#page=7)摊开，先用纸挡住表格下的文字，只抄表 4 最右侧 Seed1.8 一列里通用搜索的五行。再挡住表格，从下方的 Agentic Search 段落重新抄一遍。注意正文先讲 GAIA，顺序已经变了，要按任务名配对。

| 任务 | 表 4 | 下方正文 | 正文减表格 |
|---|---:|---:|---:|
| BrowseComp-en | 67.6 | 67.6 | 0 |
| BrowseComp-zh | 81.3 | 78.5 | −2.8 |
| GAIA | 87.4 | 93.2 | +5.8 |
| WideSearch | 63.8 | 63.8 | 0 |
| HLE 纯文本 | 40.9 | 40.9 | 0 |

这两处差异方向相反。若每次都选较高值，得到的组合连原表和原段落都无法逐项对应。再找脚注。表里的全量集说明标在另一列的 HLE 数值上，五次中取最佳的说明标在 WorldTravel 上。它们都没有解释这两处差异。

引用表 4 时，保留这一列原值，同时注明下方段落的另一组读数。若要判断哪组适合和其他版本比较，还需要作者给出相应的题集、工具条件、运行记录或勘误。仅凭这一页，不能确认这两行究竟为何不同。

## 5. 从图中核算一个小问题

Seed1.6中英文高考表的同一位置出现了不同科目标签。把中文表的语数外与对应理科或文科科目相加，可以核回其总分；按英文表所印标签相加则不一致。这个检查能发现标签问题，却不能证明题目、评分与每份模型回答都已经独立核验。

中文正文说高清图重测后“近30分”的提升，648到676相差28；英文用了更确定的“额外30”。保留措辞区别，比为了让英文整数加法成立而擅改原分数更妥当。

比较条件也要留下：听力满分假定、某个模型仅接收文本、其他模型接收图文，以及开放题的人工评分过程。它们提醒我们，考试分数只是该次设置下的报告，不能自动换成人类考生同条件排名或任意任务的可靠性。

## 6. 顺着案例读到附录末页

模型卡正文展示旅行、专家问答、科研、软件、GUI与视频任务。它们有助于理解任务长什么样，但精选案例没有提供全体失败分布。图中的几个步骤，也不能代替一百多步原始运行日志。

旅行例的附录给出了时间、费用与引用文件名。费用能否加总正确是一项检查，底层菜单、票价、场地约束是否支持选择则是另一项。文件名看起来合理，不意味着文件内容已经被验证，更不意味着真实订单已经建立。

科学软件例在最后一页明确说明：缺少配置好的Cactus构建环境，完整执行受阻，只做了部分编译尝试与文件检查。应据此描述实际证据，不能把正文的“解决了问题”扩写为完整测试通过。附录给的是轨迹摘要，也不能声称逐条工具日志已被复查。

## 7. 让采用记录变成实验约束

把上述观察转成[原创盒子实验](/zh-cn/labs/belief-query)中的约束：先列清可见信息，再定义动作和观察，最后以独立规则判断答案有没有足够支持。语法合法、答案碰巧正确、证据充分、预算合规和状态提交成功分别记录。

在有限盒子任务中，核验器可以枚举所有仍与观察相容的世界。如果其中有合格也有不合格，就不能把一个肯定答案当作已经获得证明。此时继续内部计算与查询一个新值的效果不同，可以精确检查，不需要以昂贵模型调用制造“真实感”。

神经训练与GPU扩展仍需要完整的数据、损失、采样、恢复和评测设计。所有候选轨迹的成本都要计算，未知项保持空值；训练/验证/测试分工见[研究报告主线](/zh-cn/course/17-independent-research/writing-research-reports)。小算例只能支持它实际检查的机制，不能冒充Seed能力复现。

<div id="belief-workbench"></div>

<SeedBeliefEvidenceLab />

上面的三盒子交互只显示可见区间对应的可能世界。完整5632题、查询收费与预算截断在[信息查询实验](/zh-cn/labs/belief-query)中独立复查。

## 8. 阅读检查

<details class="check-question"><summary>1. 发布日期和PDF页眉相差一天，说明一定有错吗？</summary>不一定。它们可能记录不同事件，应先分别保存日期的来源与含义。</details>

<details class="check-question"><summary>2. 为什么不能把1930与80%的行一起平均？</summary>它们可能属于评级与成功率，单位和计算规则不同，未经定义的平均没有清楚含义。</details>

<details class="check-question"><summary>3. 正文与表格分数不同，应当取哪一个？</summary>先查版本、子集与评测条件；未能对齐时保留两个位置和未知原因，不能擅取高值。</details>

<details class="check-question"><summary>4. 修好了中英文标签，就算复现了高考成绩吗？</summary>不是。标签与加总核对不覆盖逐题输入、模型运行、评分和质检。</details>

<details class="check-question"><summary>5. 案例附录写完整执行受阻，能报道为全部测试通过吗？</summary>不能。应分别说明已写代码、做过的局部检查与尚未执行的完整验证。</details>

<details class="check-question"><summary>6. 猜中的答案和有依据的答案为何要分开？</summary>相同观察可能对应相反真值。猜中一次不证明系统已取得区分它们的信息，证据充分性需另核。</details>

来源：[Seed1.6中文原文](https://seed.bytedance.com/zh/blog/seed1-6-%E7%B3%BB%E5%88%97%E6%A8%A1%E5%9E%8B%E6%8A%80%E6%9C%AF%E4%BB%8B%E7%BB%8D)、[英文对应页](https://seed.bytedance.com/en/blog/introduction-to-techniques-used-in-seed1-6)、[Seed1.8模型卡](https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/research/Seed-1.8-Modelcard.pdf)、[LiveCodeBench Pro的指标定义](https://arxiv.org/html/2506.11928v1#S7.SS2)。后者仅采用指标定义选段，不作为全文带读。

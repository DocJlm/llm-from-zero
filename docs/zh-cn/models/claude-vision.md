---
id: model-claude-vision
title: Claude 3 到 3.5 Sonnet，两张视觉成绩表怎样读
description: 从图表问答和文档问答的两种分数，区分模型版本、图像输入、提示条件和读数证据，再用换行配色的归还册数图检查同值错行。
kind: model
part: 多模态理解与评测
order: 373
family: Claude
versions:
  - Claude 3 Opus、Sonnet、Haiku，2024 年 3 月家族发布
  - Claude 3.5 Sonnet，2024 年 6 月首版
sourceChecked: 2026-12-10
prerequisites:
  - id: course-image-resolution-and-documents
    title: 图片中的小字和表格
    link: /zh-cn/course/16-multimodal/image-resolution-and-documents
related:
  - model-claude-constitutional
  - paper-chartqa
  - lab-shelf-chart
  - course-visual-evidence-evaluation
sources:
  - title: Introducing the next generation of Claude
    url: https://www.anthropic.com/news/claude-3-family
    version: 2024-03-04，三种型号、视觉段落与五行成绩表
  - title: Introducing Claude 3.5 Sonnet
    url: https://www.anthropic.com/news/claude-3-5-sonnet
    version: 2024-06-20，首版 Sonnet 的视觉段落与比较表
  - title: ChartQA
    url: https://aclanthology.org/2022.findings-acl.177/
    version: Findings of ACL 2022，第 5.1 节的数值与非数值判分
---

# Claude 3 到 3.5 Sonnet，两张视觉成绩表怎样读

拿到一张图书归还量的截图，请助手读出晚班的数字。它答“20 册”。你查了表，的确是 20。现在把早班那根条加长四册，晚班不动，再问一遍。如果答案跟着变成 24，原先那次命中的含义就值得重新判断了。

这个小问题能帮我们读懂 Claude 家族的一段变化。2022 年的[原则训练研究](./claude-constitutional)关心怎样从批评和偏好产生训练信号。2024 年 3 月的 Claude 3 家族发布则展示了模型怎样接受照片、图表、技术示意图等视觉输入，以及在指定题集怎样作答。读者能核查公开输入类型、任务和分数。视觉编码器用了多少层、怎样连接语言模型、训练图文数据来自哪些配比，还要有相应的技术资料才能作答。[Claude 3 家族发布](https://www.anthropic.com/news/claude-3-family)

同名型号也有更新。这里读的是六月首版。想知道十月更新后，工作目录变动怎样影响代码编辑，可以接着看[Claude 的工具和修复评测](./claude-repairs#tools)。

## 同一家族哪一款更会读图？ {#march-vision}

先遮住三月视觉表的总印象，只看图表问答一行。Claude 3 Opus、Sonnet、Haiku 依次为 80.8%、81.1%、81.7%。最高的是 Haiku。再往上看 MathVista，三者分别为 50.5%、47.9%、46.4%，顺序反过来。图中的数字针对不同任务，“买了更大的型号，各项就一定更高”无法从这张表推出。三款模型的公开产品定位也没有给出每个型号的精确参数量。

还要看数字下面的小字。图表问答的三个 Claude 格都标了 0-shot CoT，即提示里没有给解好的示例，并采用分步作答设置。同行 GPT-4V 的格子标 4-shot CoT，示例数量已经不同。仅凭两根柱之间的距离分不出多少变化来自模型、多少来自示例。[三月发布的视觉表](https://www.anthropic.com/news/claude-3-family)

## 六月多出的十个百分点是哪一行？ {#june-chart-score}

对照六月首发 Claude 3.5 Sonnet 的视觉表。图表问答这一行，3.5 Sonnet 为 90.8%，同表的 3 Opus 为 80.8%。这十个百分点属于测试集上的**宽松准确率**，两格均标 0-shot CoT。ChartQA 论文说明，数值答案允许相对于金标的小幅误差。这有助于处理从图上读取数值的误差，但读错相邻的条形也可能落进容差。下一行文档视觉问答采用 ANLS，3.5 Sonnet 为 95.2%，3 Opus 为 89.3%。ANLS 衡量回答字符串与参考答案的接近程度。两个任务的计分单位不同，把它们平均需要先说明这个新平均数想衡量什么。[六月视觉表](https://www.anthropic.com/news/claude-3-5-sonnet) · [ChartQA 的判分说明](https://aclanthology.org/2022.findings-acl.177.pdf#page=7)

这里比较的对象有完整名字。3.5 Sonnet 和 3 Opus 是六月表中的两列；要和三月的 3 Sonnet 比，则要跨发布表找同一行，并检查输入、提示与判分条件。公开的汇总分没有逐题答案或所指图形。即使知道有一万次作答，也不能仅凭两列均分数出“有多少题由错变对，又有多少由对变错”。

## 把可能抄错的那根条单独改掉 {#wrong-bar}

在[归还册数图练习](../labs/shelf-chart#change-one-bar)中，先保留两班都是 20 册，选择“按早班图例取数”。读数完全正确，标出的点却落在早班条上。接着只给早班加四册；问题仍问晚班。若读数变成 24，便能具体指出这种读法依赖了哪一根条。

做自己的对照时，可以固定问题、坐标尺度和晚班金标，只改早班条；也可以反过来只改晚班。再交换条形顺序和图例配色，观察原来的读法是否跟得上。应保存原图、修改项、回答及引用位置。一次分数的涨跌不够区分读错行、算错数或只抄到相同数字。更多例子见[ChartQA 论文与两张原始图的带读](../papers/chartqa)。

## 同样多答对十题，最多会改错几道旧题？ {#changed-answers}

现在另出一套一百题的小测验。旧版答对 80 题，新版答对 90 题。两版回答的是同一百题，判分方法也相同。新版一定只把十道错题改对了吗？

<details class="check-question"><summary>把两份答卷按题号放在一起</summary>

先看一种排法。原来答对的 80 道全部保住，又从 20 道错题里改对 10 道。再看另一种排法。原来的 20 道错题全部改对，可原先答对的又错了 10 道。新版仍然是 90 分。

若有 $x$ 道从对变错，就要有 $10+x$ 道从错变对。原先只有 20 道错题，所以 $x$ 最小是 0，最大是 10。确定实际值要对两版的逐题判分取交集。这里的一百题是为了手算设定的，不能回填成 Claude 的逐题记录。

</details>

**换一个分母。** 假如一幅图有五行问题，另一幅只有一行，答对哪一幅对总成绩的影响更大？

<details class="check-question"><summary>先说明是抽一条记录还是抽一幅图</summary>

若抽一条记录，前一幅图出现的机会是后一幅的五倍。若先等概率抽图再随机抽该图的一题，两图各占一半。再问这五行的题干是否不同。去[ChartQA 的五行练习](../papers/chartqa#identical-rows)找那组内容相同的记录，试算三种平均。即便改变平均方法，也仍要单独核对答案指向哪根条形。

</details>

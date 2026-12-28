---
{
  "id": "paper-hunyuan-turbos",
  "title": "带读TurboS：一份状态、一段输出和一个分母",
  "description": "从架构计数、分段状态、教师标签与表格分母，读清公开方法和未知部分。",
  "kind": "paper",
  "part": "架构与系统",
  "order": 148,
  "sourceChecked": "2026-10-24",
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
    "model-hunyuan-t1",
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
      "title": "官方历史发布与旧平台下线",
      "url": "https://cloud.tencent.com/document/product/1729/131925",
      "version": "范围限定所列旧语言模型与原平台；不推断所有腾讯产品状态"
    }
  ],
  "originalTitle": "Hunyuan-TurboS: Advancing Large Language Models through Mamba-Transformer Synergy and Adaptive Chain-of-Thought",
  "originalUrl": "https://arxiv.org/abs/2505.15431v3"
}
---

# 带读TurboS：一份状态、一段输出和一个分母

沿[选择性状态主线](/zh-cn/course/09-modern-architectures/selective-state-spaces)和[模式边界Lab146](/zh-cn/labs/mode-boundaries)进入本组：[TurboS专题](/zh-cn/models/hunyuan-turbos)、[T1专题](/zh-cn/models/hunyuan-t1)、[原文带读](/zh-cn/papers/hunyuan-turbos)、[Lab147](/zh-cn/labs/state-budget)。


## 1. 从文件身份开始，不从排行榜开始

当前固定GitHub主PDF有26页，页眉日期是2025年5月22日。arXiv提交记录分别是5月21日、5月22日、7月4日；对应PDF页眉又出现5月23日、6月12日、7月8日。提交事件、页眉文字和仓库版本不是同一个时间戳。

与主PDF相比，arXiv v2的提取文本只多了水印并更换页眉；v3还调整了一处作者姓名顺序。v1另有标题编号、措辞与作者排版变化。名为TurboS3的仓库保留25页旧版，摘要含top8，少了最后的榜单附录。旧版本也有阅读价值，但不是一篇自动新增的模型技术报告。

文件不同字节不一定意味着方法不同；文本相同也不能证明全部图像和模型权重相同。这里对齐的是实际读取的文本与指定原页，没有下载任何原模型权重。

## 2. 先给“层”找一个可以计数的单位

翻到架构段，先在纸上写A、M、F三列。报告分别列7、57、64，总和128；再问每个原子块包含什么。AMF和MF都包含一个M和一个F，单用这两种原子块无法使后两列不同。

这是一个比“它用了混合架构”更具体的阅读检查。它不要求先复现560B模型，只要求把文字变成可核算的约束。当前能支持的结论是“报告公开了组成数量与块类型，但不足以唯一重建顺序”，而不是替作者选择一种猜测。

同理，表1的32个专用专家必须加上共享专家再计总数。报告的名义参数量与作者的实际统计口径之间，还可能涉及共享参数、投影和取整；没有完整配置时，不靠补齐公式制造一个精确复现结论。

## 3. 图4里的箭头如何变成算式

图4上半部分是顺序传递：后一段等前一段送来状态。下半部分把各段的衰减与局部贡献分开处理。先用一个可手算的例子：第一段把状态加1，第二段把状态减半再减1。从0出发，结果为-0.5。

先分别从0计算，两段局部结果是1和-1，直接相加却得0。缺少的是第二段对第一段结果的减半。两段拼接的正确式子是：

$$
h_{\mathrm{end}}=\alpha_2\alpha_1h_0+\alpha_2\beta_1+\beta_2.
$$

更多段就是把每一段的局部贡献乘上后面所有段的衰减，再求和。图中的通信负责让参与方拿到必要因子并归并贡献；它不表示所有层、所有张量都能忽略依赖直接相加。

本书以分数算术验证这个恒等式；真正多卡实现还要检查边界状态、梯度、通信次数、文档重置、padding和注意力位置。算术通过不能代替NCCL或GPU实测。

先看[选择性状态主线](/zh-cn/course/09-modern-architectures/selective-state-spaces)，再把递推放回完整块：局部卷积也有历史，跨块不能只传一个SSM末状态。下面的两格记忆把这件事放大成可手算的差异；它不是图4的多卡运行结果。

<StateCarryLab />

简明SSD接口还要求块长整除、入口状态多一个块轴；中间组数的B/C需明确展开。生产内核、简明算法和逐步备用路径并非同一个接口。Lab147的有限乘积实现支持精确零、尾块和padding，并对全部输入梯度及完整卷积参考作了独立检查。

## 4. 教师知道答案，学生推理时不能也知道

自适应教师构造会先检查短答是否正确，失败则延长轨迹。这是一种训练数据选择过程。它利用参考答案，决定该把什么轨迹展示给学生；不是部署时可以免费调用的完美难度检测器。

如果测试代码也按参考答案决定重试，就把“模型会自己发现错误”变成了“评分器告诉模型错了”。二者可能产生很不同的成绩。应明确哪些文件只供训练构造或最终评分，生成进程实际不得读取它们。

还要给“直到正确”加工程边界。未规定最大尝试次数时，困难样本可能无限重试；只留下成功题会改变数据分布。原创实验要同时保存尝试数、失败轨迹、拒收原因以及最终入选与未入选的数量。

Lab147已经用审计子进程封锁实际答案文件，再执行训练和生成；评分阶段才读取答案并独立复算。这里的模式标签来自规则，不是T1教师的真实轨迹。下面只重放受控片段，先把模式、答案与预算的分母分清。

<AdaptiveBudgetLab />

## 5. 先判断对错，再讨论相对优势

报告提到组内归一化，以及对坏回答获得正优势的修正。先看一组人为给定的奖励：0.1、0.2、0.3。减去组均值以后，最后一个是正值，但三个回答仍可能全都不合格。

相对较好不等于达到了绝对标准。均值中心化的非平凡组必有正有负；如果额外要求所有不合格回答都不能得到正优势，就必须公开额外门控、重标定或损失处理规则。仅写“做了归一化”解释不了全部约束。

报告列出token级目标、K3截断、正优势样本的BON项和动态丢弃零优势样本，但没有给足全部联合公式。其GRPO英文展开也与被引方法的标准名称不同。带读要区分方法原理、作者增加的规则以及仍不能重建的部分。

Lab147的RL扩展设计采用公开写明的原创奖励和预算规则；当前CPU版完成SFT与生成，不称RL已经实现。所有候选消耗都记账，包括奖励相同、格式错误和最终没进入更新的候选；不把采样浪费从成本分母中消失。

## 6. 表格先对行，再算平均

PDF提取工具把表2和表4的部分数字排到相邻标签前面。原页核对后，表2有25个基准，表4有23个；二者不能拼成同一个评测集合。

表4两个十分制指标先乘10，再对23项等权平均：

$$
\bar s=\frac1{23}\sum_{j=1}^{23}\widetilde{s}_j.
$$

TurboS得到约78.69，原表AVG为77.9；各模型的差异也不全是同一个舍入误差。原文没有充分定义全部权重，正确做法是保存原数值、自己的明确算式和仍未知的聚合口径，不能把自己的78.69改名成“原论文成绩”。

逐行看也有反例：指令版HumanEval为89，低于表中六个对照；预训练版MGSM和CRUX-O也并非最佳。平均分与优势描述应当容纳这些事实。

## 7. 把时间、成本和统计不确定性补回去

表3是2025年5月18日的榜单快照，不是今天的实时排名。附录还区分Rank UB与StyleCtrl。1356分和相邻模型的差值，不足以单独证明一个稳定、通用的能力领先；还需要榜单统计规则、数据分布和不确定性。

### 52.8% 从哪里来 {#output-ratio}

[表 5 和第 4.2.3 节](https://arxiv.org/pdf/2505.15431v3#page=16)把 6000 道题分成 30% 的 STEM 题与 70% 的通用题，每个请求重复五次。按此设计，每个模型有 1800 道 STEM 题和 4200 道通用题，全部做完是 30,000 次请求。重复测量没有把题库扩到三万道不同的题。

表里给的是平均输出词元数。以 TurboS 的 1207.8 除以 DeepSeek-R1 的 2283.5，换算成百分数约为 **52.8925%**。若四舍五入到一位小数，得到 52.9%，正文却写 52.8%。换成 Qwen3-235B-A22B 的 2979.2 作分母，约为 40.5411%，保留一位得到 40.5%。

能否用“表里的均值已经取过一位小数”解释第一处差别？假定这两个均值都按最近一位小数显示。把分子往小处取、分母往大处取，下界仍是 $1207.75/2283.55$，约 52.889%。往相反方向取，上界约 52.896%。整个范围四舍五入都得到 52.9%。直接截去后面的小数可以得到 52.8%，但原文没有确认用了这种规则。

表 5 的输出长度与表 3 的 Arena 人类偏好来自不同任务集合。若要问“在同样的正确率下省多少”，还得把同题的答案质量与用量配起来。若要估算账单，还需要输入、输出等各项实际计价规则。

读系统段还要分开三组比较：相对旧Turbo的1.8倍加速、相对其他模型的较短输出、同混合架构下状态精度变化。它们的基线、分母和计量单位都不同。完整实验设计应逐项记录，而不是把百分比堆在一起。

[Lab147](/zh-cn/labs/state-budget)保存两种实际预算的所有失败：相同160上限输出1818词元，short32/trace160输出1377词元，两者都是0/18正确。共享随机流会随预算改变，不能把这两个总数当作单题同随机数的纯预算因果效应。完整设计把请求级独立随机流、完整学习和多卡条件另列出来。

## 8. 六个自查问题

<details><summary>1. PDF页眉比arXiv提交晚，就说明模型晚些才发布吗？</summary>
不能。页眉、稿件提交和模型发布是不同事件，要分别引用原始记录。
</details>

<details><summary>2. AMF与MF交错能否独自生成7A、57M、64F？</summary>
不能。这两种块中M与F总是同数；实际顺序或额外块仍需更多公开材料。
</details>

<details><summary>3. 为什么两段从零开始的局部状态不能直接相加？</summary>
前段贡献还要经过后段衰减。漏乘衰减就改变了原递推。
</details>

<details><summary>4. 组内最高奖励一定表示答案合格吗？</summary>
不一定。整组都差时，相对最高仍可不合格。相对优势和绝对质量需要分开定义。
</details>

<details><summary>5. 78.69与原AVG不同，是不是应该直接把原表改掉？</summary>
不应该。先公布等权算法和差异；原聚合权重未知，不能把另一个口径当作原文修正。
</details>

<details><summary>6. 一份官方报告可以让所有后续同家族型号共享这些结论吗？</summary>
不能。发布日期、底座、后训练和服务限制可能改变；每个采用版本分别固定证据。
</details>

来源：[固定GitHub报告](https://github.com/Tencent-Hunyuan/Hunyuan-TurboS/blob/870eadc2fd55b8426fbe7cef79bebc0e998552e8/Hunyuan-Turbos_Report.pdf)、[arXiv v3及版本历史](https://arxiv.org/abs/2505.15431v3)。[版本映射](/labs/147-state-budget/references/version-review.json)、[逐行转录](/labs/147-state-budget/references/tables-transcribed.json)和[明确口径的算术](/labs/147-state-budget/references/report-arithmetic.json)可分别核对。

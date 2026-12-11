---
{
  "id": "paper-seed-2x-evidence",
  "title": "Seed 2.x资料带读：把分数接回实际交付",
  "description": "对照固定模型卡与指标原文，核评分单位、版本差异和交付证据。",
  "kind": "paper",
  "part": "Seed与推理训练",
  "originalTitle": "Seed2.0 Model Card: Towards Intelligence Frontier for Real-World Complexity",
  "originalUrl": "https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2/0214/Seed2.0%20Model%20Card.pdf",
  "order": 173,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "model-seed-adaptive",
      "title": "Seed1.6与1.8专题",
      "link": "/zh-cn/models/seed-adaptive"
    }
  ],
  "related": [
    "model-seed-2x-agents",
    "model-seed-adaptive",
    "paper-seed-adaptive",
    "lab-belief-query",
    "course-writing-research-reports"
  ],
  "sources": [
    {
      "title": "Seed 2.0 Model Card",
      "url": "https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2/0214/Seed2.0%20Model%20Card.pdf",
      "version": "固定SHA2e565474开头版本；78页正文/附录、54页原图核读"
    },
    {
      "title": "Seed 2.1 Model Card",
      "url": "https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2.1/Seed2_1_Model_Card.pdf",
      "version": "固定SHA36e99909开头版本；73页正文/附录、52页原图核读；微型附件与完整外部代码未逐项审计"
    },
    {
      "title": "Workspace-Bench v1",
      "url": "https://arxiv.org/html/2605.03596v1#S4.SS5",
      "version": "§4.4–4.5/§5.1–5.2开头/附录A.1；仅指标选段，不计全文阅读"
    },
    {
      "title": "ProgramBench v1",
      "url": "https://arxiv.org/html/2605.03546v1#S3",
      "version": "§2.4/§3/表2；仅指标选段，不计全文阅读"
    },
    {
      "title": "ClawEval v1",
      "url": "https://arxiv.org/html/2604.06132v1#S3.SS3",
      "version": "§3.3–4.2；仅指标选段，不计全文阅读"
    }
  ]
}
---

# Seed 2.x资料带读：把分数接回实际交付

## 1. 先给一句结论找证据

“助手已经完成了表格分析。”这句话可能对应一段自述、一个保存的文件、一张渲染截图，或者经过独立重算的工作簿。它们都可以是证据，但支持的范围不一样。

这次读Seed 2.0与2.1模型卡，不从榜单第一名开始，而是追问：输入是什么、工具允许做什么、结果在哪、怎样判断通过、失败是否留在分母里。读完后，你应该能把一句含糊的能力结论改写成可复查的说明。模型与系统的关系可先读[模型专题](/zh-cn/models/seed-2x-agents)。

本篇采用2.0卡78页与2.1卡73页的固定版本。正文、附录说明和相关图表已对照；图中的微型附件、完整外部代码和内部视频不等于已经逐项核验。模型卡是评估与案例材料，不能因此称为完整公开训练论文。

## 2. 让版本与阅读位置留在结论旁边

| 原始材料 | 本篇重点查看的位置 | 用来回答什么 |
| --- | --- | --- |
| 2.0模型卡 | pp5–7评测设置，pp11–16推理/视觉/视频/代理表及说明 | 一次、多个候选、子集与工具条件是否相同 |
| 2.1模型卡 | pp9–13通用与多模态/GUI表，p19编码表 | 每行究竟以任务、评分项还是测试为单位 |
| 2.1模型卡 | pp29–36研发循环，pp50–73附录表与案例 | 质量门、已有结果、仍在运行和展示材料如何对应 |

同一官网可能更新网页而保留PDF。2.0落地页后来的日期版本与原卡不是天然同一实验；同一品牌下的Pro、Lite、Mini、Turbo、Code也不能互换。材料中若注明外部报告与自测取较高值，或过滤了某些终端任务，就把这一规则一并说明。

版本锁定可以用完整URL、获取时间和文件摘要表达。摘要能证明你后来查看的仍是同一串字节，却不能证明其中内容真实，也不能证明你读过它。标题、下载、提取、阅读、执行、验收是不同动作。

本书采用的两份PDF摘要分别以`2e565474`与`36e99909`开头。若来源后来修订，应建立新版本并重新核采用位置，不静默覆盖旧结论。

## 3. 一个@符号后面，可能是不同东西

Workspace-Bench将评分项通过比例与任务完成率分开。设第$i$项工作通过$p_i$项检查，共$n_i$项检查，则把全部检查合并的比例为：

$$
R_{\rm rubric}=\frac{\sum_i p_i}{\sum_i n_i}.
$$

如果先算每项工作完成比例，再让$N$项工作等权，则是：

$$
R_{\rm task\ mean}=\frac{1}{N}\sum_i\frac{p_i}{n_i}.
$$

检查多的任务在第一式中占更大权重，第二式中每项任务等权。再给出门槛$\tau$，统计达到门槛的任务比例：

$$
R_{\ge\tau}=\frac{1}{N}\sum_i\mathbf{1}\!\left[\frac{p_i}{n_i}\ge\tau\right].
$$

$\mathbf{1}[\cdot]$表示条件成立记1，否则记0。Workspace报告中的Pass@30、Pass@70等采用评分项比例门槛，并不是“尝试30次或70次”。反之，另一些代码评测里的pass@k确实涉及多个候选。必须读当前来源的定义。

<SeedMetricLedgerLab />

本例26/40=65%与任务等权61.25%都算对了。只改门槛会改变达标任务数，没有改变任何原始输出。评分项本身是否覆盖真正需求，还需要另外检查；给容易通过的格式项多加几行，也能改变总体比例。

## 4. 将程序、尝试与评分项分别登记

2.1卡p19给ProgramBench三元组：完全解决比例、几乎解决比例、平均测试通过率。追到原论文§3和表2，前两项都是任务百分比；“几乎解决”采用至少95%测试通过。于是0/1/50.3不能读成“0个完成、1个接近、50.3%程序完成”。这份自测是否采用原论文同样200项任务还需另外确认，不能仅从1%反推某两个具体程序。

ClawEval采用另一层结构：同一任务执行三次，按复合分数是否达标，分别统计至少一次与三次皆过。数学定义中前者看最大值，后者看最小值。它的平均分还混合完成与恢复，再乘安全项；它不等于纯粹的代码测试通过率。

本书的简单二元例子把三种分母摆到台面：任务、任务内检查、任务的重复尝试。注册时应分别给它们身份。丢失一次尝试应记录missing，超时应记录timeout，而不是删掉一行，让三次要求变成两次要求。

对一个固定候选池事后计算“至少有一次正确”，也不保证真实选择器能找出正确答案。Seed 2.0的Putnam-200采用带Lean/Python等工具的多轮Pass@8，不能改写成一次自然语言回答的成功率。工具、尝试数和最后选择方法必须与分数同时出现。

用[证据核对表](/zh-cn/labs/evidence-reading#_5-对照参考判断时检查理由)审一个极端例子。一个程序过了五项检查，另一个程序只接受了一项检查且失败。按检查项汇总有六分之五通过，按程序全过计只有二分之一。选哪行作结论，取决于原问题在问哪一种成功。

## 5. 总分对齐，还没证明评分器对齐

假设四项任务的参照判断是“成、成、败、败”，新评分器给“败、败、成、成”。两者总分都是50%，逐题一致率却是0。因此总分相差不到几个百分点，只能支持总分接近，不能支持每题判断相同。

2.1卡的评测接入案例把总体对齐作为检查之一。采用这类流程时，还需核任务ID、输出版本、检查项、判定理由和失败分布。若某类漏判与另一类误判恰好抵消，只盯平均数会漏掉问题。

数据筛选也要区分选择门槛和留出实绩。卡p32图19写精度门槛至少95%，三组最终验证精度却显示94.8%、94.1%、94.5%。所读材料没有充分说明门槛应用在哪一阶段，不能据此宣称最终验证全部达门，也不能自行修改表值。

修复有依据的评分bug是合理工作，但要保留旧版、修改原因和重评范围。若一边看测试结果一边改规则，测试集便参与了选择。要检查规则能否推广，需要独立留出；“验证分数提高”不能直接当成训练或模型能力提高。

## 6. 从正文走到图、图注和可见产物

对照几处具体位置，可以练习控制结论的强度：

| 位置 | 实际看见的材料 | 合适的表述 |
| --- | --- | --- |
| 2.1 p13 | 28.2步到24.2步，文字称减少16% | 按所列数计算约减少14.18%；差异未对齐，且动作数不等于时间 |
| 2.1 p35图22 | 基础设施任务执行一个多月、600多轮，仍在运行 | 来源报告长期执行，尚没有终局基准，不称完整交付已验收 |
| 2.1 p36图23 | 最终1.36ms，相对PyTorch约5.90倍，相对FA3为1.00倍 | 这是来源中的单负载比较，不说比FA3快5.9倍或全模型快5.9倍 |
| 2.1 p58/60 | 航空表格与法律图注、法律材料与运营图注错配 | 按实际图像描述并保留图注差异，不凭标题推断结果 |
| 2.1 p61图29 | 说明称零公式错误，结果截图多处含`Err:502` | 展示与描述不一致；不知道是中间截图、兼容问题还是成品错误 |

这些检查没有替代完整工作簿重算或真实GPU测量。它们揭示了某句概括不能由当前展示直接推出，也说明为什么读图不能只看标题。另有VideoSimpleQA表格76.4与同页正文75.5的差异；原因不明时保留两个位置，别挑好看的数字。

静态网页例还要看原始要求。2.1附录明确允许把后端、登录、支付等用前端模拟。展示成功界面可支持“原型呈现成功态”，无法证明真实服务已连接。这是任务范围差异，不是看到mock就判作品失败。

## 7. 亲手留下可复查的计分记录

下载[交付分数伴随包](/labs/seed-delivery/seed-delivery-companion-v2.zip)，解压后运行：

```sh
python -B run.py --out my-result/report.json
```

它实际计算六组作者反例：重复一致性、评分项权重、95%测试门槛、总分对齐、开发集挑优和安全门。输入、代码、说明、许可及参考报告都在包中；报告保存分子、分母和文件摘要。程序只用标准库，不执行陌生代码、真实业务动作或模型调用。

先检查`repeated.stable`与`repeated.variable`：单次均值相同，三次全过不同。再看`incomplete`，缺失和超时没有从9个注册槽中消失。最后看`alignment`，总分相同而逐题一致为0。机械结果不自动决定你的中文结论是否恰当，练习时仍应写出任务范围与替代解释。

要把这个习惯带入真实研究，先固定任务集合与材料分组，再决定模型、工具、重复次数、停止规则和评分版本。训练/开发/测试的用途分开；报告所有注册任务的结果与成本；保留失败、无输出和修改历史。完整研究写作继续见[研究报告主线](/zh-cn/course/17-independent-research/writing-research-reports)，具体训练扩展可接[信息查询实验](/zh-cn/labs/belief-query)。

## 8. 阅读检查

<details class="check-question"><summary>1. SHA一致能证明模型卡的实验结论正确吗？</summary>不能。它只证明字节一致，不证明阅读、模型运行或结论真实性。</details>

<details class="check-question"><summary>2. Workspace的Pass@70是试70次吗？</summary>不是。这里表示任务达到70%评分项比例的门槛，分母是任务数。</details>

<details class="check-question"><summary>3. ProgramBench的平均测试通过率能当整程序成功率吗？</summary>不能。测试项与程序是不同统计单位，全测试通过还需满足相应协议。</details>

<details class="check-question"><summary>4. 两个评分器总分相同，逐题一致率最低能有多低？</summary>本页四题反例为0。只检查总分会漏掉完全相反的逐题判定。</details>

<details class="check-question"><summary>5. 截图出现Err:502，能直接断言最终原工作簿必定错误吗？</summary>不能。可以确认截图与零错误描述冲突，但未取得原文件、版本和重算环境，原因仍未知。</details>

<details class="check-question"><summary>6. 工具少调用四次，就能报告延迟下降相同比例吗？</summary>不能。调用粒度、耗时、并发、失败与模型计算可能不同；需实际时间及同条件比较。</details>

来源：[Seed 2.0模型卡](https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2/0214/Seed2.0%20Model%20Card.pdf)、[Seed 2.1模型卡](https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2.1/Seed2_1_Model_Card.pdf)、[Workspace指标§4.5](https://arxiv.org/html/2605.03596v1#S4.SS5)、[ProgramBench指标§3](https://arxiv.org/html/2605.03546v1#S3)、[ClawEval计分§3.3–4.2](https://arxiv.org/html/2604.06132v1#S3.SS3)。后三篇只采用指定指标选段，不计全文带读。

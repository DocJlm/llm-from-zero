---
{
  "id": "paper-hy-mt15",
  "title": "HY-MT1.5带读：老师为什么要看学生自己的答案",
  "description": "用前缀分布和反向KL理解1.8B学生，并检查量化、速度和翻译约束。",
  "kind": "paper",
  "part": "翻译与专用模型",
  "order": 168,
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
    "paper-hunyuan-mt1",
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
      "title": "HY-MT1.5 v1",
      "url": "https://arxiv.org/abs/2512.24092v1",
      "version": "固定报告版本，训练路径、反向KL与原表范围"
    },
    {
      "title": "Hy-MT2固定源码",
      "url": "https://github.com/Tencent-Hunyuan/Hy-MT2/tree/ff1903ecaa724e10951a23c16817a2413c752b35",
      "version": "实际采用范围：评分、SFT目标mask、模板及配置；不称完整FCPT实现"
    }
  ],
  "originalTitle": "HY-MT1.5 Technical Report",
  "originalUrl": "https://arxiv.org/abs/2512.24092v1"
}
---

# HY-MT1.5带读：老师为什么要看学生自己的答案

## 1. 只背标准答案，没练过走错路以后

学生每次练习都看到“请勿重复确认”的正确前缀，可能从没处理过自己先写出“请确认”时该怎么办。生成时前面的词由学生自己决定，后面的预测却要承受前面错误的影响。这种训练路径与实际生成路径的差异，是理解on-policy蒸馏的起点。

[HY-MT1.5报告v1](https://arxiv.org/abs/2512.24092v1)让训练完成的7B模型帮助1.8B学生。教师不只给一份固定参考答案，还在学生自己生成的路径上提供分布信号。最终小模型单独生成时，并不需要每一步都请7B教师陪同。

## 2. 按图3顺序把五步走完

报告图3先画翻译继续预训练、监督微调、强化学习，得到1.8B-preview和7B。随后以7B为教师做on-policy蒸馏，最后再强化学习，得到最终1.8B。文中说四类方法，是把两次RL归入同类；执行顺序有五步。

这个顺序说明教师也先经历翻译训练。不能把一个未调整的通用7B直接代入，并宣称复现了报告。大约100万条单语样本覆盖目标语言范围，但完整数据、温度、优化器等细节并未在报告中给全。

从[一代带读](/zh-cn/papers/hunyuan-mt1)过来还要注意：一代Chimera在推理时综合多候选，1.5这一步主要是在训练时转移能力；两种方法可以互补，却不是同一个操作。

## 3. 反向KL究竟反在哪里

固定一个前缀，设教师下一token分布为T，学生为S。1.5采用的方向是：

$$
D_{\mathrm{KL}}(S\Vert T)=\sum_v S(v)\log\frac{S(v)}{T(v)}.
$$

求和遍历词表候选v；每项以学生概率作权重。教师几乎不给某个token概率，而学生却经常选择它，这项代价会变大。教师分布不是必须被学生逐字复制的一条字符串，而是多个可能续写的相对概率。

用三个教学候选演示：T=(0.49,0.49,0.02)，S=(0.98,0.01,0.01)。自然对数下，KL(S‖T)约0.6334，KL(T‖S)约1.5812。二者不相等，因为一个主要关注学生常去哪里，另一个更重视教师赋予概率而学生忽略的地方。这个有限例子说明方向有影响，不能证明哪一种在所有神经网络中更好。

拖动学生分布，分别查看两个方向的代价。这里只算一个固定前缀的三候选概率，不运行模型，也不把滑块当训练过程。

<TranslationKlLab />

## 4. 前缀从哪里来，和KL怎么算，是两层问题

假设学生有25%的概率走到一个错误前缀，而教师参考句从不经过那里。只用教师前缀训练，那个状态拿不到相应监督；让学生生成再由教师查看，就能覆盖它。这里的25%是本书构造的分布，不是模型实测。

“on-policy”回答训练访问哪些状态，“KL方向”回答在状态上怎样比较下一token分布。不能因为样本由学生生成，就认定任意on-policy方法必然使用反向KL。后续Hy-MT2的第一阶段明确使用正向KL，最终跨组蒸馏又使用反向KL。

实现还须明确教师看到的是哪段学生前缀、哪些token参与损失、padding是否排除、教师是否冻结，以及采样后何时更新学生。报告公式给出思路，完整工程选择需要另外核源码。 后续Hy-MT2公开SFT代码提供了一个具体检查点：稠密入口将助手分隔符也列为预测目标，MoE入口从它后一个位置开始；两者都把补齐位置设为−100。截断可能删掉全部目标，因此训练前还须确认有效目标不为零。这是后续版本源码观察，不倒填成1.5已经公开的蒸馏实现。

## 5. 五种评价维度怎样帮助翻译

1.5把评价拆成准确、流畅、一致、文化适切与可读性。对于预约通知，准确要查8小时和否定，术语一致要查pass是否始终按项目词表译作“通行证”，可读性则关心读者能否顺畅理解。

这些维度可能冲突：把一句话润色得热情，不能额外许诺“随时可退款”；为了更自然，也不能改写程序变量。报告没有公开每个维度所有细则与权重，不应自己补一套数字后称为原论文的奖励。

术语、背景消歧和格式保留的展示是精选案例。判断一整个系统是否可靠，需要分开统计约束通过与源意保持。标签数量没变还不够：标签可能换了位置、错了嵌套，或包住了不该包住的文字。

## 6. 把“约九成”和“0.18秒”还原成条件

报告用“约90%/95%”概括相对大模型的自动分数水平。它不是人类正确率，也不是第90百分位。WMT25表采用13方向子集的自动评价，不等于原比赛31方向的人评排名。

表1里1.8B与7B在该WMT子集XCOMET分别为0.5308和0.6159：差0.0851，换成百分制是8.51分；相对前者提高约16.03%。这些说法不能互换成“正确率提高16个百分点”。

速度实验为顺序翻译100条、平均50token的中文，作者报告1.8B平均0.18秒、7B为0.45秒。完整硬件、后端与网络计时边界没有一起列出，因此无法据此承诺另一设备同样快。观察质量—延迟图时，还要看坐标刻度和是否使用同一评价子集。

## 7. 量化要比较同一条输出的损失

报告的FP8在Flores中外分组XCOMET为0.8379，略高于原版0.8361，但英外和XX↔XX分组有下降。少量涨跌不支持“FP8必然无损”。Int4在第三组从0.7840降到0.7336，降幅0.0504，说明不同精度存在质量代价。

报告讨论了更低位宽QAT，2bit权重在该版本中仍是计划发布。后来出现的新仓库或新权重，不能倒填为论文当时已经完成的实验。FP8/PTQ与QAT的机制可接[量化主线](/zh-cn/course/13-inference-deployment/quantization-methods)阅读。

配套[原创实验](/zh-cn/labs/reservation-translation)已分别实现参考监督、教师前缀和学生前缀路径。诊断教师验证仍0/8，未达到90%门槛，因此短运行只能检查机制，不能比较蒸馏收益；数字、否定、术语与占位符错误分别统计。任何量化比较都固定输入与解码预算，不以漂亮文件大小取代质量检查。

## 8. 阅读检查

<details class="check-question"><summary>1. 小模型蒸馏后，推理时必须保留大教师吗？</summary>不必。教师提供训练信号，最终学生可以独立生成；这是训练成本与推理成本的区别。</details>

<details class="check-question"><summary>2. 为什么只看老师的正确前缀可能不够？</summary>学生会访问不同甚至错误的前缀，固定参考训练可能未覆盖这些状态。</details>

<details class="check-question"><summary>3. KL(S‖T)和KL(T‖S)能随意互换吗？</summary>不能。各自用不同概率加权，上面的三候选算例得到0.6334与1.5812。</details>

<details class="check-question"><summary>4. on-policy是否就等于反向KL？</summary>不是。前者描述访问状态的分布，后者描述比较输出概率的目标函数。</details>

<details class="check-question"><summary>5. 0.5308到0.6159是提高多少？</summary>原始分差0.0851、百分制分差8.51、相对分数提高约16.03%；它不是翻译正确率的变化。</details>

<details class="check-question"><summary>6. 一个量化分组略有提高，能证明整体无损吗？</summary>不能。还须查看其他方向、约束错误和重复实验，且文件与运行内存需另测。</details>

继续阅读：[混元翻译专题](/zh-cn/models/hunyuan-mt)、[Hunyuan-MT带读](/zh-cn/papers/hunyuan-mt1)、[HY-MT1.5带读](/zh-cn/papers/hy-mt15)、[Hy-MT2带读](/zh-cn/papers/hy-mt2)与[预约通知实验](/zh-cn/labs/reservation-translation)。还可对照[可恢复SFT](/zh-cn/course/10-finetuning/small-sft-training)、[量化方法](/zh-cn/course/13-inference-deployment/quantization-methods)和[内存账本](/zh-cn/resources/memory-ledger)。

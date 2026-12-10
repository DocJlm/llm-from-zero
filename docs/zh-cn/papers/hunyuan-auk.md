---
{
  "id": "paper-hunyuan-auk",
  "title": "读AuK：该改的改了，其余保住了吗",
  "description": "沿数据构造、两条条件路径、覆盖式撤除、偏好训练与任务分流拆解语音编辑。",
  "kind": "paper",
  "part": "声音生成与选择性修改",
  "order": 158,
  "sourceChecked": "2026-10-25",
  "prerequisites": [
    {
      "id": "course-audio-inputs",
      "title": "声音输入",
      "link": "/zh-cn/course/16-multimodal/audio-inputs"
    },
    {
      "id": "course-flow-matching",
      "title": "Flow Matching",
      "link": "/zh-cn/course/16-multimodal/flow-matching"
    }
  ],
  "related": [
    "model-hunyuan-audio",
    "paper-hunyuan-foley",
    "lab-beat-preservation",
    "course-speech-generation-dialogue",
    "course-video-time-evidence",
    "model-hunyuan-video",
    "lab-reference-voice"
  ],
  "sources": [
    {
      "title": "HunyuanVideo-Foley报告v1",
      "url": "https://arxiv.org/abs/2508.16930v1",
      "version": "12页；配声条件、表示对齐与评测"
    },
    {
      "title": "Foley固定源码",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley/tree/df7b005b5023df2a9b73e1d66dd51d452799884e",
      "version": "采用的配置、插值、同步与采样路径"
    },
    {
      "title": "AuK报告v1",
      "url": "https://arxiv.org/abs/2609.08936v1",
      "version": "31页；语音生成、编辑与蒸馏"
    },
    {
      "title": "AuK固定源码",
      "url": "https://github.com/Tencent-Hunyuan/AuK/tree/370b4d922157289d33ca19dbd566c741e67146c0",
      "version": "采用的条件融合、CFG、分流、PE与保存路径"
    }
  ],
  "originalTitle": "AuK Technical Report: An Open-Source Foundational Model for Speech Generation and Editing",
  "originalUrl": "https://arxiv.org/abs/2609.08936v1"
}
---

# 读AuK：该改的改了，其余保住了吗


## 1. 一条指令里，既有改变也有保留

把“会议在周三”改成“会议在周四”，需要替换内容，同时保留其他词和声音特点。把语速改成1.5倍，需要缩短时间，却不该把词句或音高随意改掉。只去除背景噪声时，房间混响未必也应被去掉。

AuK把这些任务与文字生成语音放进统一框架。统一的是输入接口和条件生成模型，不是把所有任务都评成“听着自然”。第2节的数据构造和第7节的评测要成对阅读：每种任务允许改变什么，评分就必须核什么，还要核未被要求改变的部分。

## 2. 三十亿训练实例，不等于三十亿独立录音

报告的约30.3亿指令实例、195万有效小时含组合与合成。以声音克隆为例，同一说话人的n条不同语句可以构造n(n−1)个有方向的参考—目标组合。4条语句变12个组合，原始录音仍只有4条。

速度、音量、音高编辑也可从已有录音构造。作者列出的速度倍数是0.5、0.75、1.25、1.5、2；音量是正负5、10、15dB；音高是正负1、2、3个半音。把这些离散支持范围写清，才能理解为什么外部指令增强器会把自然语言映射到有限参数。

合成过程也有筛选，例如保持内容、峰值处理、语音识别过滤。筛选分数和真实任务成功不是同一件事；识别器没发现错词，不代表音色和情绪也合格。不同语句组合还应按说话人与原录音身份划分训练和测试，不能随机拆组合行后宣称没有泄漏。[第4—7页](https://arxiv.org/pdf/2609.08936v1)

## 3. 两个“流”在不同地方工作

音频VAE把24kHz单声道压到50Hz、64维表示。编码器产生均值与对数尺度，训练时的normalizing flow用于约束表示分布；生成器与解码器使用的是变换前的表示。这里的可逆密度变换，与后面生成噪声到音频的Flow Matching不是一个模块。公开VAE的标准化实际除以`sqrt(global_log_std)`，不能按变量名就改写成指数；其forward的KL写法也与报告密度差形式不同，不能把这份推理发布代码称为完整VAE训练复现。

生成器取噪声z0和目标表示z1，按报告方向在0到1之间形成带噪状态：

$$
z_t=(1-t)z_0+tz_1,\qquad v^*=z_1-z_0.
$$

训练让模型在条件下预测速度，采样再积分到数据端。正文实际采用logit-normal时间采样，不是架构示意图上写的均匀分布。公开代码先取有效帧，再对全部特征标量求mean；因此不同长样本按有效帧数贡献权重，不能称为逐句等权平均。

VAE解码器入口有3个潜在帧的前视，50Hz下为60毫秒。即使后续解码卷积具有因果性，也不能把这条包含多模态编码和扩散式采样的完整系统称为零前视流式模型。[第8—11页](https://arxiv.org/pdf/2609.08936v1)

## 4. 条件撤除有覆盖顺序

模型需要学习有完整条件、有部分条件、无条件时的行为。报告先以0.3概率撤除声学条件，再独立以0.2概率进入无条件分支；后者覆盖前一个决定。

$$
P(\text{完整})=0.7\times0.8=0.56,
$$
$$
P(\text{只撤声学})=0.3\times0.8=0.24.
$$

$$
P(\text{无条件})=0.20.
$$

不能把0.3和0.2当作互斥组直接相加。公开代码先编码完整语义输入，再抽取Python random的两个标量开关，整个batch共享分支；只撤声学时，语义表示保持不变，仍可含输入音频。它与不提供任何参考音频的纯文字任务不同。

报告说层融合权重无约束，公开`encode_text`实际对权重做softmax、乘可学习scale，并排除embedding层。初始logit全零给各Transformer层均匀权重；给所有logit同时加同一个数不改变融合结果。本文保留论文与实现的区别。[固定CFM实现](https://github.com/Tencent-Hunyuan/AuK/blob/370b4d922157289d33ca19dbd566c741e67146c0/src/auk/model/cfm_edit.py)

训练批次也有两个上限：每卡10000个潜在帧或24条语句，以先到者为准。256卡最多6144条，按帧上限计算约14.22小时音频；两项上限不一定同时填满。这不是每一步都恰好处理相同小时数。[第12页](https://arxiv.org/pdf/2609.08936v1)

## 5. 编辑偏好和生成奖励，为什么分开

编辑偏好数据给候选标0、1、2，分别表示失败、部分完成和成功。作者使用1>0、2>0、2>1三种关系，先在每种关系内部求平均，再按0.5、1、0.5加权，并让组之间等权。若直接把所有候选对摊平，候选多的组或关系会不知不觉占更多权重。

生成强化学习另设内容和声音身份奖励。报告用较严格的内容差错参与内容奖励，用另一套容错判断决定哪些候选可参与说话人奖励标准化。这是为了避免“音色很像”抵消“说错了内容”。指令风格还由专门训练的多模态评判器判断，不能把它当作客观真值。

第13页编辑偏好的更新数印作104，放大后仍是普通数字104。本书按原文保留，不擅自补成10的4次方。第14页生成强化学习的500次优化更新与每次rollout的500采样步则是两个明确不同的数量。[第12—14页](https://arxiv.org/pdf/2609.08936v1)

## 6. 分离任务为什么不参加同一套蒸馏

Flash先进行一致性初始化，再做分布匹配蒸馏。报告说，如果把后者一概用于分离任务，模型可能回到“听着合理但没分干净”的混合声音。因此分离样本走干净目标回归，并同时退出学生的DMD损失和fake-score模型的训练。

这不是简单降低分离任务的权重，而是改变样本流向。公式中分离样本对应的损失对为“学生回归、fake-score为0”；非分离样本才进入通常的两侧更新。教学实现应分别检查两条梯度路径。

报告采用500次初始化更新、2500次学生更新，每次学生更新对应5次fake-score更新，即后者12500次。公开启动脚本没有开启task_routing，学生初始化路径也为空；按默认执行会从teacher开始，而不是自动接上阶段一。编号快照仅含部署所需的EMA等字段，完整恢复状态另存model_last；其随机状态与批内位置仍不完整。

CFG数字还需先统一定义。推理写c+s(c−u)，初始化写u+g(c−u)，所以s=2与g=3在同一c/u上等价。例如同一分量c=3、u=1时，3+2×(3−1)=7，1+3×(3−1)也为7。这里c/u是同一状态与时刻下的条件/无条件预测，不是两段完整波形。不能只看到2和3不同就说引导强度改变。任务路由开启后，分离样本在DMD与fake损失中权重为0；实现仍计算相关前向，不能把“无损失贡献”说成“省掉所有计算”。[固定蒸馏实现](https://github.com/Tencent-Hunyuan/AuK/tree/370b4d922157289d33ca19dbd566c741e67146c0/src/auk/train/distill)

推理表中的32与4是NFE配置，作者在匹配硬件、时长和batch下报告4.5倍计时加速。NFE比为8，但不会自动变成端到端八倍。[第14—16页](https://arxiv.org/pdf/2609.08936v1)

## 7. 指令增强器与评测分母都在模型之外

Prompt Enhancer先识别任务、校验参数、保留用户指定文字，并估计输出时长。它是可选外部步骤；已经符合规范的指令可以绕过。语音克隆的核心接口不要求用户提供参考转写，不代表整个含PE流程绝不用语音识别。

报告用UTF-8字节数比例估算部分任务时长。“船停了”为9字节，“船又停了”为12字节，比为4/3；这只是报告公式的算例。公开PE进一步采用中英文不同字节权重、短文本修正和F5帧量化，内容编辑则按中文字符与英文词估计，不能把4/3当全部实现的实际结果。速度修改仍用输入时长除速度倍数，例如6秒调到1.5倍为4秒。

PE先round到50Hz，必要时用nextafter避免上层ceil多出一个位置；直接推理器则使用ceil。Flash还会覆盖传入的时间网格。采样seed在参考VAE随机采样之后才生效，因此一个同名seed也不能保证整条流程的参考潜在表示相同。

生成评测采用任务模板与时长估计、不启用额外PE，并报告三次均值；MMAE语音编辑启用PE，一些带星基线又只测试输入不超过10秒的子集。系统分数包含哪些外部处理、分母是哪些样本，都必须写在比较之前。

附录表10提供一个实际提醒：基础AuK中文速度RDE10.57高于Ming的6.36，中文音量RAE32.89高于14.90。内容识别与音色保留进步，不会自动带来目标控制更准确。MMAE的IFR、CR属于规则平均，EMR才看所有规则同时成功；基础版前两项较高，Flash的EMR却较高。[第16、18—20、29—31页](https://arxiv.org/pdf/2609.08936v1)

用下面的原创短音对照，把“指定部分达到目标”和“其他部分保留”分别观察。它使用Lab153规则文件和两个第6步小模型，不是AuK或MMAE测评；评分器读取实际WAV，全部适用条件共同决定严格成功。

<AudioEditEvidenceLab />

## 8. 六个练习

<details class="check-question"><summary>检查1：同一说话人4条不同录音可组成多少个有方向的参考—目标对？为何不能说多录了12条？</summary>

4×3=12个组合；同一原录音被复用，独立采集量没有随组合数增加。

</details>

<details class="check-question"><summary>检查2：50Hz表示的3帧前视是多少毫秒？能否据此直接声称完整系统延迟60毫秒？</summary>

3/50秒=60毫秒；这只是该前视窗口，完整延迟还包含编码、采样、解码及执行方式。

</details>

<details class="check-question"><summary>检查3：条件撤除后，完整、只撤声学、无条件的比例是多少？</summary>

0.56、0.24、0.20；总撤除覆盖前一次选择，不能重复计算交集。

</details>

<details class="check-question"><summary>检查4：三种关系各有不同数量的候选对，为什么先求关系均值？</summary>

使指定关系权重不被候选对数量改写。随后组等权，也不同于所有组的配对合并求平均。

</details>

<details class="check-question"><summary>检查5：分离样本退出DMD，只需要关闭学生侧损失吗？</summary>

不够。报告还将这些样本排除出fake-score训练，保留学生的干净目标回归。

</details>

<details class="check-question"><summary>检查6：WER下降而音量RAE上升，应该怎样报告？</summary>

分别报告内容保持改善与目标音量控制变差，不能只给一个“整体更好”标签。

</details>

继续阅读：[混元声音专题](/zh-cn/models/hunyuan-audio)、[Foley带读](/zh-cn/papers/hunyuan-foley)、[AuK带读](/zh-cn/papers/hunyuan-auk)与[敲对拍点实验](/zh-cn/labs/beat-preservation)。先备概念可接[声音输入](/zh-cn/course/16-multimodal/audio-inputs)、[语音生成与对话](/zh-cn/course/16-multimodal/speech-generation-dialogue)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

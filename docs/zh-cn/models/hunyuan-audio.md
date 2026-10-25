---
{
  "id": "model-hunyuan-audio",
  "title": "混元声音：对齐时刻，限定改动",
  "description": "区分视频配声与语音编辑，追踪音画时间、语义与声学条件、完整任务成功。",
  "kind": "model",
  "part": "声音生成与选择性修改",
  "order": 150,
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
    "paper-hunyuan-foley",
    "paper-hunyuan-auk",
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
  "family": "Hunyuan",
  "versions": [
    "HunyuanVideo-Foley",
    "AuK",
    "AuK-Flash"
  ],
  "navTitle": "混元声音"
}
---

# 混元声音：对齐时刻，限定改动


## 1. 三次敲击，为什么不能配一段“差不多”的声音

画面中，一根木棒在第1、3、5秒分别敲中桌面。文字只写“木棒敲桌子”，一段音色逼真的敲击声仍可能失败：响了四次、第二声提早、最后一声拖到画面结束以后。我们需要同时知道发生了什么、什么时候发生，以及哪些声音不该出现。

现在把任务改成：“保留风扇声，只把第二次敲击变轻。”它又多了一个要求：没有被点名的部分应保持。把全部背景去掉，可能让音频显得干净，却没有执行这条要求。

这两个问题分别帮助我们理解混元的Foley和AuK。前者根据已有视频与文字生成配声；后者根据指令与可选音频完成语音生成、内容修改、声音属性修改、增强或分离。它们都涉及声音，但输入、输出和成功条件不同。AuK不是视频生成器，也不能因为擅长语音编辑就当作Foley的升级版本。[Foley报告](https://arxiv.org/abs/2508.16930v1)、[AuK报告](https://arxiv.org/abs/2609.08936v1)

## 2. 先辨认模型，再谈共同技术

| 系统 | 给它什么 | 要它交出什么 | 固定资料中的区别 |
|---|---|---|---|
| HunyuanVideo-Foley | 已有视频、声音描述 | 与画面对应的声音 | 公开XL与XXL配置分别为12+24、18+36块；本文讨论的报告大模型对应后者的尺寸。 |
| AuK | 指令，按任务提供参考或待编辑音频 | 新语音或编辑结果 | 公开生成骨干10个双流、20个单流块，另依赖冻结的多模态编码器与音频VAE。 |
| AuK-Flash | 同一类任务输入 | 少步生成或编辑结果 | 与基础版共享模型结构规格，采用蒸馏训练；少步设置还取决于加载与推理参数。 |

名称相近不表示权重可以混用。Foley的Hugging Face XXL配置多了`use_mmaudio_singleblock`字段，但固定推理类没有读取它；字段出现不能证明结构实际改变。AuK的Base与Flash结构相同，推理器却按配置名称识别Flash并固定四步网格、关闭CFG。应把模型卡版本、配置、检查点和实际生效入口一起固定，不能只看文件名。

Foley的固定根许可是Tencent Hunyuan Community协议，AuK的固定根许可是MIT。上游依赖仍各有许可，不能用某个依赖的MIT标签覆盖整个系统。这里保留来源身份，后续如采用代码，要保留对应许可和修改说明。[Foley固定源码](https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley/tree/df7b005b5023df2a9b73e1d66dd51d452799884e)、[AuK固定源码](https://github.com/Tencent-Hunyuan/AuK/tree/370b4d922157289d33ca19dbd566c741e67146c0)

## 3. 先用秒数对齐不同计数

AuK的24kHz单声道波形，8秒有192000个采样值。VAE每480个采样对应一个潜在时间位置，因此潜在表示为50Hz，8秒约400个位置。每个位置64维，不是一个文字词，也不是一个离散音频编号。

$$
\frac{24000}{480}=50.
$$

$$
8\times50=400.
$$

Foley使用48kHz输出和50Hz、128维的音频潜在表示。同样8秒，波形每声道有384000个采样，潜在时间位置仍约400个。增加每个位置的维数和增加位置数是两种不同的变化。

若只存一份bf16潜在张量，AuK算例需要400×64×2=51200字节，Foley算例需要102400字节。这不是生成任务的显存需求：参数、条件编码、注意力中间值、解码器和工作缓冲还没有计入。[AuK第9—10、16页](https://arxiv.org/pdf/2609.08936v1)、[Foley第4—5页](https://arxiv.org/pdf/2508.16930v1)

把波形或潜在位置换回秒数，才能与视频帧比较。以下用原创Lab153的12fps画面和50Hz控制作手算；它不是Foley的RoPE实现。另一个0到1的生成时间表示从噪声走向目标的过程，也不是音频第几秒。

<AudioClockLab />

## 4. Foley怎样把“是什么”和“何时响”交给模型

一张桌子的画面可以帮助辨认声音来源，却未必足以判断敲击发生在哪一帧。Foley用SigLIP2提供视觉语义，用Synchformer提供更贴近音画同步的特征；文字经过CLAP文本编码器。三路条件承担的工作不同。

每个位置先表示成一串数，注意力再决定哪些位置的信息应该互相参考。在报告的双流块里，音频与视觉先共同做自注意力，再以音画表示查询文字特征。随后单流块主要处理音频。文本不是在第一个音画自注意力里简单追加的一串相同角色的token。

音画的时间长度可能不同。公开代码先把视觉Q/K按nearest-exact插值到音频长度，将两路Q/K交错后施加RoPE，再恢复视觉Q/K的原长度；V保持原长度，之后才拼起来做注意力。这是具体的张量处理，不是直接把物理秒时间戳交给RoPE。恢复形状也不保证下采样丢掉的信息恢复。

训练时还有ATST-Frame提供的表示对齐目标。它帮助中间音频表示接近预训练教师的特征，并不表示推理时也要生成一段真实音频再向教师要答案。[Foley图2—4](https://arxiv.org/pdf/2508.16930v1)

## 5. AuK为什么需要两条音频条件路径

“把‘星期三’改成‘星期四’，保留其余内容”需要理解原话和编辑指令，也需要知道原录音的声音特点。AuK把指令和可选音频交给冻结的Qwen2.5-Omni，形成语义条件。这里的“冻结”表示该训练阶段不更新编码器参数，不表示换输入后输出不变。同时用冻结VAE把参考或待编辑音频变成声学条件。后者与待生成的带噪潜在序列沿时间轴拼接。

语义编码器的多个层并非只取最后一层。报告写逐层归一化后用无约束标量融合；固定公开代码则排除embedding层，对层权重做softmax，再乘一个可学习scale。讲解应把两者分开：实际层数来自编码器配置，不能固定照抄图里的32。生成器逐步把噪声推向目标音频表示，最后由VAE解码成波形。

公开代码的“撤声学”分支只清零VAE参考，已编码的音频语义仍在；它不等同于没有输入音频的纯文字任务。

任务也决定哪些条件合法。纯文字描述声音不需要参考录音；声音克隆需要参考，但参考应来自同一声音的另一句内容；编辑任务则有明确待修改的输入。把训练目标冒充参考，会给模型不该提前得到的答案。[AuK第4、8、11页](https://arxiv.org/pdf/2609.08936v1)

## 6. 四个好分数，可能在回答四个不同问题

“声音像敲桌子”“敲击时刻正确”“没有多出声响”“背景没有被改掉”需要分别检查。Foley报告中的分布距离、语义相似、同步分与主观听评分不能直接相加。PC被作者按越低越好使用，是该评测设置下对复杂度的选择，不能推广为所有声音越简单越好。

AuK的语音编辑也如此。识别错误率低，表示字词较少出错；音色相似度高，表示相应说话人编码器认为声音接近；它们都不能单独证明“加快1.5倍”或“减小10dB”做到了目标幅度。附录表10里，AuK的部分字词、音色指标较好，但速度和音量目标误差仍高于对照。

还要区分平均通过与全部通过。四个输出在两个要求上都各有一半通过，可能有两个输出同时满足，也可能一个都没有。AuK的MMAE平均指令/保留分与全部规则成功率属于不同统计量，不能用前两项相乘猜第三项。[Foley表1—3](https://arxiv.org/pdf/2508.16930v1)、[AuK第19、30页](https://arxiv.org/pdf/2609.08936v1)

## 7. 把研究问题变成能检查的原创练习

[参考声音实验](/zh-cn/labs/reference-voice)讨论输入声音与目标内容隔离；[纸船转弯实验](/zh-cn/labs/turning-boat)讨论视频顺序。[Lab153：敲对拍点，保留背景](/zh-cn/labs/beat-preservation)进一步把原创圆点的三次触线与程序短音对应，再要求只改某一次声音，同时保住其他短音和背景。

完整数据包含768世界、6144请求，时间模板按训练/开发/测试隔离。生成指令明确提供类别和幅度；编辑只给原声音与动作。G和E推理目录物理分开，因为E的原声音正好等于同世界G的答案。

两组都是79524参数的小模型：timed保留条件时间，pooled先平均再广播。当前只训练到第6步，连续6步与2+4恢复的完整状态相同。64条主要输出协议全部通过，事件、时刻、幅度、背景与严格成功全部未通过。条件参与了计算、过程能够恢复，不等于模型已经学会配声或编辑。

规则答案和反例用于校准评分器，实际神经输出另行保存并读回。程序短音没有中文词句，不适合拿WER评分，也不能替代自然声音或真人语音质量评测。完整2000步、三个种子及CPU至八GPU已有设计，短程诊断没有提供完整学习结论。

## 8. 六个练习

<details class="check-question"><summary>检查1：视频与文字都写“敲桌子”，为什么仍要单独提供同步特征？</summary>

文字与静态语义没有完整的事件时刻；同步条件用于区分相同动作类别的时间安排，是否有效仍需对照。

</details>

<details class="check-question"><summary>检查2：8秒、50Hz、64维的潜在表示有多少标量？与24kHz波形有何不同？</summary>

400×64=25600个标量；波形为192000个单声道采样值。维度、时间频率与存储精度要分别说明。

</details>

<details class="check-question"><summary>检查3：同一声音的参考录音为什么应与目标句子不同？</summary>

否则参考编码可能带入目标内容。不同句子是必要隔离，仍不能单凭文件名保证没有泄漏。

</details>

<details class="check-question"><summary>检查4：字词全对、音色很像，却没有把语速改到1.5倍，算完整成功吗？</summary>

不算。内容、身份保留与操作幅度分别通过才满足这条要求。

</details>

<details class="check-question"><summary>检查5：每项要求各有50%通过，能推断全部要求有25%同时通过吗？</summary>

不能。相关性与每个输出的联合通过情况未知，直接相乘需要额外假设。

</details>

<details class="check-question"><summary>检查6：四步相对32步能否直接写成八倍端到端加速？</summary>

不能。NFE比为8，端到端还受条件编码、CFG组织、解码与实现影响；报告给出的匹配条件计时为4.5倍。

</details>

继续阅读：[混元声音专题](/zh-cn/models/hunyuan-audio)、[Foley带读](/zh-cn/papers/hunyuan-foley)、[AuK带读](/zh-cn/papers/hunyuan-auk)与[敲对拍点实验](/zh-cn/labs/beat-preservation)。先备概念可接[声音输入](/zh-cn/course/16-multimodal/audio-inputs)、[语音生成与对话](/zh-cn/course/16-multimodal/speech-generation-dialogue)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

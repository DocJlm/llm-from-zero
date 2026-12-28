---
{
  "id": "paper-hunyuan-foley",
  "title": "读HunyuanVideo-Foley：音色对了，时间也对了吗",
  "description": "从三路条件、交错RoPE与REPA读到数据筛选、表格方向和公开运行边界。",
  "kind": "paper",
  "part": "声音生成与选择性修改",
  "order": 157,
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
  "originalTitle": "HunyuanVideo-Foley: Multimodal Diffusion with Representation Alignment for High-Fidelity Foley Audio Generation",
  "originalUrl": "https://arxiv.org/abs/2508.16930v1"
}
---

# 读HunyuanVideo-Foley：音色对了，时间也对了吗


## 1. 从一个会失败的配声任务开始

想象一段短片：玻璃珠先碰到木板，停顿一下，再碰到金属盒。仅写“碰撞声”会丢掉材质，仅写“木板和金属碰撞声”仍会丢掉先后和停顿。生成结果需要在内容与时刻上都对应视频。

Foley把任务称为文字与视频条件下的声音生成。输入视频已经存在，目标是声音；不要把标题中的Video理解为模型同时生成新的画面。报告先给任务和架构，再说明数据、训练与评测。阅读时可一路问：这一步究竟解决声音内容、时间对应，还是听觉质量？

## 2. 三路条件各自补什么信息

第3页图2中，SigLIP2表示画面语义，CLAP文本编码器表示声音描述，Synchformer提供音画同步相关特征。音频则由DAC-VAE压缩到连续潜在表示。训练输入含真实目标加噪后的表示；生成时要从噪声出发，不能把真实目标的编码送入推理循环。

音画先共同注意，再查询文本，是图右侧最容易读错的地方。若把三种输入统称“拼一起做注意力”，就看不出模型为何保留两种注意力作用。前面的多模态块处理音画对应，后面的单模态块主要继续加工音频。

报告的大配置为18个多模态块、36个单模态块，宽1536、12头；每头维度为128。公开XL则是12+24块、宽1408、11头，每头同样128。层数和宽度变化，不能只靠名字中的XL/XXL猜测。[第3—5页](https://arxiv.org/pdf/2508.16930v1)

## 3. 交错RoPE具体改变哪些张量

公开`interleave_two_sequences`以音频长度N1为准：当视觉长度N2不同，先对视觉Q/K做nearest-exact插值到N1，再交错成2N1个位置。RoPE作用后，`decouple_interleaved_two_sequences`拆成两路，并把视觉Q/K插值回N2。V不走这条插值—旋转路径；注意力时仍用原长度的视觉V与音频V。

这比“统一到较长长度”更具体，二者在视觉较长时并不等价。先不加旋转，只检查重采样：音频2位置、视觉5位置，视觉值为100、101、102、103、104。先变2位置会选101、103，再变回5位置得到101、101、103、103、103。恢复了形状，却没有恢复所有原值。实际正常输入通常音频位置更多，但实现的定义仍应如实写。

Q表示当前位置要查询的信息，K用于匹配，V携带被混合的内容；旋转Q/K与重采样V不是同一个操作。位置编号也不是物理时间。声音50Hz、视觉8fps、同步视频25fps分别来自不同阶段。公开特征提取按16帧窗口、8帧步长处理同步画面，每窗口给8个特征；8秒200帧得到24个窗口、192个同步特征，不能直接把192当192个原视频帧。[固定位置/特征实现](https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley/tree/df7b005b5023df2a9b73e1d66dd51d452799884e/hunyuanvideo_foley)

下面用Lab153的12fps/50Hz规则画面说明坐标区别。Foley的视觉与同步输入另用8/25fps，不能把这个手算当成上游插值或质量复现。

<AudioClockLab />

## 4. REPA教的是中间表示，不是最终听感分

训练中，某层音频隐藏表示经过映射，与冻结ATST-Frame对真实音频提取的特征作对齐。按报告的负余弦形式，方向越接近，损失越小；余弦只比较方向，不是逐采样重建误差。

$$
\ell=-\frac{a^\top b}{\|a\|\,\|b\|}.
$$

例如a=(1,0)、b=(1,0)时损失为−1；把b换成(0,1)时为0。把a整体放大两倍，方向不变，结果仍为−1，所以它没有直接检查幅度是否正确。

两个零向量不能直接代入这个式子；实现中的数值保护、帧对齐、平均分母和损失系数都影响实际训练。报告给出机制，并不公开每个实现选择。也不能因为教师来自音频理解，就声称它直接保证无错词、无噪声或精确同步。

表6比较不同表示教师，部分指标各有取舍；ATST不是每列都第一。[表 7](https://arxiv.org/pdf/2508.16930v1#page=7)比较把对齐放在哪些模块和层。PC 一列越低越好，加粗的是第 12 层的 2.84。按表上显示的精度，第一行和第 16 层那行同为 2.74，并列最低。读者应先看指标方向和实际数字，再看字体。[第4、7页](https://arxiv.org/pdf/2508.16930v1)

## 5. 从原始视频到训练样本，哪些信息会丢掉

流水线先做场景切分、短片段切分、静音与有效带宽过滤，再使用质量与音画对应分筛选，最后检测语音/音乐、分类和生成描述。它试图去掉看不见声源、音轨不匹配或声音质量较差的片段；这也会改变训练数据分布。

主文写有效采样率高于32kHz的筛选，附录又用16kHz作为“高质量”标签门槛。两者可能处于不同数据流程，但原文没有把关系解释充分。本书不能自行补成同一个阈值，也不能仅凭文件容器标注48kHz就判断原录音带宽。

训练规格要分两阶段。DAC-VAE报告使用32块H20训练700000步；生成器为128块H20、有效batch2048、200000步。它们不是一个训练任务的总显存或总费用，步数乘卡数也得不到小时。完整教学实验可缩小模型与原创数据，不能把缩小版诊断冒充作者训练复现。[第5、10页](https://arxiv.org/pdf/2508.16930v1)

## 6. 用表格检查一句过强的宣传

README称各项指标领先，但第6页表格允许直接核查这个说法。按列方向逐项比较，Foley在Kling表的11项里有7项最优，在VGGSound表有4项，在MovieGen表的10项里有8项。这里仅统计表中列值，不是把不同指标当等权投票，也没有做显著性检验。

最清楚的反例是VGGSound的IS：Foley16.14，MMAudio21.00，方向为越大越好。正文附近写IS领先，与表值不符。MovieGen中Foley的CLAP为0.33，MMAudio为0.35；Foley仍可能在另一些维度更好，不能因此说它全面较差。

雷达图把量纲各异的分数放到同一张图上，图的面积受归一化方式影响。先回原表核指标、方向、数据集和缺项，再讨论模型取舍，比盯着最大多边形更有用。主观MOS的均值与离散程度也应一起看，均值更高不等于已经证明统计显著。[表1—3](https://arxiv.org/pdf/2508.16930v1)

### 同一段玻璃珠视频，先看哪一列 {#two-columns}

回到开头。两份配声都听得出玻璃珠落在木板上，但其中一份到珠子弹起时才响。要先查这个问题，在[表 2](https://arxiv.org/pdf/2508.16930v1#page=6)里可以先找 DeSync。它用同步模型估计音画错位，数值越低越好。若听着像木板、画面上却是金属盒，可以再看 IB。它比较视频和声音在同一表示空间里的方向，数值越高越好。

| VGGSound 测试集 | IB ↑ | DeSync ↓ |
|---|---:|---:|
| MMAudio | 0.33 | 0.47 |
| HunyuanVideo-Foley | 0.36 | 0.53 |

从第一行到第二行，两个数字都变大了。一列更好，一列更差。若只问“哪个模型把声音放得更准”，这里的 DeSync 支持第一行。如果问“音画内容更相符的是哪一行”，这里的 IB 支持第二行。

这张表汇总了许多样本。两个分数不在同一尺度，不能拿 0.03 的差去抵掉 0.06 的差。更不能据此断定某段玻璃珠视频晚响了 60 毫秒。要查这一条，得另记珠子触板的时刻、声音开始的时刻和二者使用的时钟。

## 7. 图中的路径与公开运行路径分别核

默认配置关闭`sync_modulation`、开启`add_sync_feat_to_audio`。源码先把同步特征投影并插值到音频长度，在首个双流块之前加到音频表示；单流块使用同步特征加时间表示作为调制条件。不能把图中另一条同步调制分支也说成同时启用。

还要留意普通helper：`modulate`对三维输入只保留二维shift/scale并扩维，传入已有三维的shift/scale时会将其设成None。有限张量反例已重现这种行为；单流块自己的显式广播路径不同。开关组合和helper的限制需要保留，不能静默修源码再称原版验证通过。

默认Euler的sigma从1降到0，模型读1000倍的sigma，更新直接是x加v乘负的步长。调度器不会自动替模型输出再变号。只为算清方向，取一维路径x(σ)=σ：σ从1降到0时，速度是+1，步长是负数，x仍从1走到0。换成t=1−σ后，同一条路径写成x(t)=1−t，速度变−1、步长为正；必须连同路径定义一起看符号。CFG使用u+s(c−u)，把两组条件拼成双倍batch，一次入口完成预测。标识`AUDIO_FRAME_RATE=75`的常量没有控制这个入口，生成长度实际读取YAML的50Hz。

HF额外字段和REPA层配置未被当前推理类读取，不能据此称推理计算了REPA损失。解码按B×1×T返回，而外层的`audio[:, :N]`切到声道轴；实际使用时须另核末轴样本数与容器时长。源码中的CPU选项也不消除同步编码的CUDA调用。[固定推理实现](https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley/blob/df7b005b5023df2a9b73e1d66dd51d452799884e/hunyuanvideo_foley/utils/model_utils.py)

第12页静态画面和频谱不等于实际听音。[Lab153](/zh-cn/labs/beat-preservation)把三次图形触线与程序短音对应，并检查指定修改和背景保留。两组第6步模型的64条主要输出严格成功为0；恢复与文件协议通过，并没有被写成声音质量通过。

## 8. 六个练习

<details class="check-question"><summary>检查1：为什么静态画面语义与同步特征不能互相替代？</summary>

语义帮助知道物体与动作，同步帮助定位变化时刻；二者各自贡献要通过对照验证。

</details>

<details class="check-question"><summary>检查2：XXL的1536维和12头对应多大的头维度？XL为什么也得到同样结果？</summary>

1536/12=128；1408/11也为128。相同头维度不表示总参数和计算量相同。

</details>

<details class="check-question"><summary>检查3：8秒48kHz波形与50Hz潜在序列分别有多少时间位置？</summary>

每声道384000个波形采样位置，约400个潜在时间位置。128是每个潜在位置的维数。

</details>

<details class="check-question"><summary>检查4：负余弦对齐能否保证输出音频逐点正确？</summary>

不能。它约束中间特征方向，与波形重建、同步和主观听感都不同。

</details>

<details class="check-question"><summary>检查5：VGGSound的IS16.14与21.00能支持哪一句有限结论？</summary>

在该表该数据集的IS列，MMAudio数值更高；不能据此概括全部任务或解释差异原因。

</details>

<details class="check-question"><summary>检查6：频谱图看起来有三条竖线，能否宣布三次敲击已听核通过？</summary>

不能。静态谱图不是音频播放，还缺坐标、完整时长和人听记录。

</details>

继续阅读：[混元声音专题](/zh-cn/models/hunyuan-audio)、[Foley带读](/zh-cn/papers/hunyuan-foley)、[AuK带读](/zh-cn/papers/hunyuan-auk)与[敲对拍点实验](/zh-cn/labs/beat-preservation)。先备概念可接[声音输入](/zh-cn/course/16-multimodal/audio-inputs)、[语音生成与对话](/zh-cn/course/16-multimodal/speech-generation-dialogue)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

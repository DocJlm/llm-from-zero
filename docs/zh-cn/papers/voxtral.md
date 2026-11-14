---
id: paper-voxtral
title: 带读 Voxtral，哪几种语言算进了平均数
description: 用图 2 拆开复述与续写，用表 5 重算识别排名，再从表 2 追踪 Mini 和 Small 的发布选择。
kind: paper
part: 语音理解与识别评测
originalTitle: Voxtral
originalUrl: https://arxiv.org/abs/2507.13264v1
order: 302
sourceChecked: 2026-11-14
prerequisites:
  - id: course-speech-recognition
    title: 从声音帧到一段转写
    link: /zh-cn/course/16-multimodal/speech-recognition
related: [model-voxtral, lab-chime-blocks, course-speech-recognition, course-audio-inputs]
sources:
  - title: Voxtral 正文、图与逐任务表
    url: https://arxiv.org/html/2507.13264v1
    version: arXiv v1
  - title: Mini 固定发布说明
    url: https://huggingface.co/mistralai/Voxtral-Mini-3B-2507/blob/3060fe34b35ba5d44202ce9ff3c097642914f8f3/README.md
    version: 2507
---

# 带读 Voxtral，哪几种语言算进了平均数

拿一张纸遮住论文表 5 的阿拉伯语列。把其余八列逐行求平均，Voxtral Small 的词错率比 Scribe 低。移开纸，把九列都算进去，两者次序互换。原来的每个数都没改，为什么两句话都能算对？读这篇报告时，可以把每个实验旁边都写上三件事：输入是什么，谁给答案打分，哪些样本算入平均。[表 5 与图 3](https://arxiv.org/html/2507.13264v1#A1.T5)

## 图 2 中的下一个字来自哪一段

想象广播先说“现在开门”，下一句是“请排队进场”。把第一段录音给模型，复述任务配的目标是“现在开门”，跨模态续写配的目标是“请排队进场”。图 2 的上排用同一个下标配声音和转写，下排把一段声音与后一段文字相接。训练时分别插入任务标记，否则两个不同目标面对的是同一个输入。[图 2](https://arxiv.org/html/2507.13264v1#S3.F2)

再翻图 9。只学转写的曲线在识别上表现好，在三样例 Llama QA 上得分很低。只学续写则在问答上有进展，但词错率曲线波动很大。横轴是训练推进的比例，左、中两图的错误率越低越好，右图问答准确率越高越好。作者选择等比例抽取两种训练模式。这个配比的证据来自所测任务与模型规模，换材料时仍需重新比较。[消融实验](https://arxiv.org/html/2507.13264v1#S5.F9)

## 图 3 怎样从表 5 里算出来

词错率（WER）把替换、删除和插入的词数相加，除以参考转写的词数。同一语言里的整批样本可先累加计数；跨语言再将各语言词错率等权平均，就是报告这里使用的宏平均。词数多的语言和词数少的语言在这第二次计算中各占一票。[转写评测主线](/zh-cn/course/16-multimodal/speech-recognition)

表 5 说明，因所有参评模型在阿语上的 WER 都超过 45%，图 3 的 Mozilla Common Voice 平均值排除了这一列。用表中印出的数算，Small 八语平均约 5.65%，Scribe 为 5.87%。加回阿语时，Small 是 $(8\times5.64875+61.97)/9\approx11.91$，Scribe 则约 10.44%。因此“Small 在这一组领先”需要同时交代数据集、八种语言和计分方向。只有公开到小数点后两位的语言级结果，无法复原每个说话人错了几个词。[图 3](https://arxiv.org/html/2507.13264v1#S4.F3) · [逐语言结果](https://arxiv.org/html/2507.13264v1#A1.T5)

## 表 2 为什么留下两个不同的发布选择

内部语音理解测试中，裁判拿到录音转写、提问、参考答案和候选回答。它既可以给“正确且有帮助”打 0 或 1，也可按 0 到 5 给质量分。作者将同一答案独立评审十次，表中列均值和标准差。十次打分反映裁判的变动，不会产生十份新的音频证据。若两段录音说的词一样但语气或音高不同，只给转写的裁判就缺少判断这类差异的依据。[评测设计与附录提示](https://arxiv.org/html/2507.13264v1#A1.SS4) · [同音长的提示音实验](/zh-cn/labs/chime-blocks)

再沿 Small 那三行读。监督微调版的理解质量均分是 4.16，在线偏好训练版为 4.38；英语短转写 WER 从 6.31% 升到 6.50%。两项指标的有利方向刚好相反。作者为 Small 保留监督微调版，为 Mini 选在线偏好训练版。看一个家族的对比图时，应把具体检查点和任务一并记下来。[表 2](https://arxiv.org/html/2507.13264v1#S5.T2) · [初代两种尺寸](/zh-cn/models/voxtral)

<details class="check-question"><summary>两种语言的参考词数不同，能从两个 WER 唯一还原总词错率吗？</summary>

还需要各语言的参考词数或完整错误计数。宏平均给语言相同权重，合并所有词计算则给每个参考词相同权重。

</details>

<details class="check-question"><summary>一段录音说完“现在开门”，复述与续写各应核哪个答案？</summary>

复述对照当前声音的转写，续写对照后续片段的文字。把两个目标混评会把做对任务的回答也记成错。

</details>

<details class="check-question"><summary>只有文字转写的裁判能核准先低后高的铃声吗？</summary>

如果转写只保存“叮、叮”，高低和顺序没有完整保留下来。评这类问题时要给裁判可验证的声学记录或直接听原音。

</details>

---
id: paper-voxtral-realtime
title: 带读 Voxtral Realtime，480 毫秒量的是哪段时间
description: 沿图 1 和表 3–8 复算四种延迟的任务宏平均，辨认日中字符错率、阿语排除项和离线参考线。
kind: paper
part: 语音识别与流式评测
originalTitle: Voxtral Realtime
originalUrl: https://arxiv.org/abs/2602.11298v1
order: 305
sourceChecked: 2026-11-14
prerequisites:
  - id: course-speech-recognition
    title: 从声音帧到一段转写
    link: /zh-cn/course/16-multimodal/speech-recognition
related: [model-voxtral-realtime, lab-stream-tail, paper-voxtral, course-speech-recognition]
sources:
  - title: 论文原图与逐语言表
    url: https://arxiv.org/html/2602.11298v1
    version: v1
  - title: vLLM 团队的异步服务说明
    url: https://blog.vllm.ai/2026/01/31/streaming-realtime.html
    version: 2026 年 1 月
---

# 带读 Voxtral Realtime，480 毫秒量的是哪段时间

有人看到图 1，告诉你“选 480 毫秒，半秒内电脑上就会出现完整句子”。先把图放大：横轴是给模型指定的等待时间，纵轴是识别错误率。图里没有采集话筒、排队、生成整句和绘制字幕的时钟记录。三条横线表示参考系统的错误率。尤其是离线系统，画一条横线只为比较准确性，无法从线上的横坐标读出它的反应时间。[论文图 1 与表 3](https://arxiv.org/html/2602.11298v1#S5.T3)

## 在附录中找回四个橙点

在表 7 找 Voxtral Realtime 的四行，延迟依次是 240、480、960、2400 毫秒。FLEURS 的宏平均错误率依次为 10.80%、8.72%、7.70%、6.73%。每一行都含十三种语言，日语、中文列使用字符错率，其他列使用词错率。先在每种语言按自己的单位计分，再给十三列相同权重。直接把字符、词和错误次数全部加在一起，会得到另一个量。[表 7 及其注释](https://arxiv.org/html/2602.11298v1#A1.T7)

图中 480 毫秒对应 8.72%，同一张表里 Whisper 为 8.23%，相差 $8.72-8.23=0.49$ 个百分点。960 毫秒降至 7.70%。数字反映这批题的平均表现。回到表 5 的英语短句分项就能找到反例：SPGISpeech 在 480 毫秒为 1.96%，到 960 毫秒变成 2.36%。整体改善不能保证你关心的那类录音也改善。[表 5](https://arxiv.org/html/2602.11298v1#A1.T5)

## 为什么下一张表又少算一列

表 8 的 Common Voice 也列出十三种语言，表注说明因阿语错误率很高，汇总时排除了该列。480 毫秒的阿语为 48.64%，其余十二列宏平均约 15.24%。把它放回来重算，可得约 17.81%。回答“这个系统的多语种表现怎样”时，应指明采用哪个语种集合、哪一类材料，以及是 CER 还是 WER。看不到逐句计数时，就不能从宏平均倒推某种语言错了几个词。[表 8](https://arxiv.org/html/2602.11298v1#A1.T8)

再看表 4。左侧多放一些静音主要改变启动时的预填充。由 16 个填充帧变到 32 个时，英语长句由 7.93% 降到 7.73%，而 Common Voice 从 15.12% 升到 15.24%。这是输入构造的对照。要测实际花了多少毫秒，需要记录原声时刻、收包、第一条非空字幕和最后确认时刻。[左填充对照](https://arxiv.org/html/2602.11298v1#S6.T4) · [动手核缓冲边界](/zh-cn/labs/stream-tail)

## 从图 5 看更新如何送回去

附录 A.2 中，先前的输出被当作下一次更新的输入。第一步需要一段足够长的声音，以及用来预填充的标记；后面复用缓存，每次送入新的音频和上一步标记。试着拿纸遮住图的最右边：在某个词还没有足够的声学证据时，系统可以发出等待标记，显示文本保持原样。要真正比较两种服务，还需说明“首字”“稳定字幕”和“整句确认”各自如何取时。[附录图 5](https://arxiv.org/html/2602.11298v1#A1.F5) · [模型怎样决定何时写字](/zh-cn/models/voxtral-realtime)

<details class="check-question"><summary>图中横向参考线是否表示其他系统在每个延迟都跑了一次？</summary>

没有这样的记录。表 3 将这些系统的目标延迟留空；各服务定义不同，离线系统也能一次看到完整录音。

</details>

<details class="check-question"><summary>表 7 和表 8 都有十三种语言，宏平均的分母各是多少？</summary>

FLEURS 为十三。Common Voice 排除阿语，为十二。两张表的日语和中文都按字符计错。

</details>

<details class="check-question"><summary>报“错误率下降 1.02”时，还缺什么单位和比较条件？</summary>

从 FLEURS 的 480 毫秒切换到 960 毫秒，8.72% 降到 7.70%，差为 1.02 个百分点。它是目标延迟变化下的跨语言宏平均差。

</details>

---
id: lab-stream-tail
title: 字幕末包实验，最后一个声音进窗了吗
description: 改变录音长度、目标延迟、发包和收尾方式，追踪 64 点尾部标记有多少进入了可读窗口。
kind: lab
part: 实时语音处理与延迟
order: 306
hardware: CPU；读者实验使用 Python 标准库。真实缓冲代码的复核和多卡实验设计见说明。
code: labs/170-stream-tail
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [model-voxtral-realtime, paper-voxtral-realtime, lab-chime-blocks, course-speech-recognition]
sources:
  - title: 固定版本的真实音频缓冲实现
    url: https://github.com/vllm-project/vllm/blob/89a77b10846fd96273cce78d86d2556ea582d26e/vllm/model_executor/models/voxtral_realtime.py
    version: v0.16.0
  - title: 原创脉冲与参考计数
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/170-stream-tail
    version: Lab170
---

<script setup>
import StreamTailLab from '../../.vitepress/theme/components/StreamTailLab.vue'
</script>

# 字幕末包实验，最后一个声音进窗了吗

你按下“结束录音”前，话筒录到了一个短促的尾音。假如只看“已上传”，很难判断它有没有被送到下一步。这里把最后 64 个采样点替换成一个已知方波，其他点全为零。先选 9000 点，再选 9001 点，目标延迟保持 480 毫秒。只多录了一个点，为什么方波反而少进去一个点？

<StreamTailLab />

## 第一个窗口怎样凑齐

以每秒 16000 个采样点计算，480 毫秒对应 7680 点。固定实现的第一个窗口还需一个 80 毫秒步（1280 点）和 2.5 毫秒前视（40 点），所以门槛为 $7680+1280+40=9000$。录音 8999 点时结束，第一窗还差一个点。到 9000 点，首窗刚好收下整个方波。选择 9001 点，方波随录音末尾往后移动一格，最后一个点落在窗外。[模型的声音时钟](/zh-cn/models/voxtral-realtime)

选 16001 点，切换三种发包方式。固定 320 点包、2048 点包或不等长包，会让首窗在不同的包结束时就绪。缓冲器按样本坐标取窗，已经读出的同一段原声仍然相同。“累计收到”用采样点计，不能直接当作服务器运行时间。[怎样读延迟数字](/zh-cn/papers/voxtral-realtime)

## 末窗是怎样结束的

首窗到 9000，下一窗右端到 10280。若录音有 9001 点，勾选“结束前用静音补齐末窗”，程序先送入 1279 个零，才送结束信号。现在两个窗口都齐，原录音的尾点也进了第二个窗口。第二窗开头与前一窗重叠；核覆盖时同一个点只算一次。比较时把合成静音数和原始点数分别记下，才知道多出来的一窗里有多少有效录音。

这个对照针对 vLLM v0.16.0 的音频生成器。文件客户端先发起会话，再追加数据，最后用 final 标明音频流结束。这个版本的生成器每次只交付凑齐的窗口，流结束时没有额外一次补尾读取。手工补零是本实验的可选条件。方波全部进窗之后，屏幕上是否已经出现完整末词，还需用真实语音和模型输出另行检验。[固定生成器](https://github.com/vllm-project/vllm/blob/89a77b10846fd96273cce78d86d2556ea582d26e/vllm/model_executor/models/voxtral_realtime.py)

## 下载后复算

[下载字幕末包 CPU 实验包](/labs/stream-tail/stream-tail.zip)。解压进入 stream-tail 目录，用 Python 3.10 或以上运行以下命令。输出中的每个窗口带原流起止位置、在哪一包后就绪，以及该窗口声音字节的校验值。

~~~sh
python -B check.py
python -B run.py --samples 9001 --delay 480 --packet uneven
python -B run.py --samples 9001 --delay 480 --packet uneven --extend
~~~

检查程序遍历全部 144 种组合，每组按样本重新构造尾部标记。单卡实验可把方波替换成有人工词尾时间的自然语音，保留首字和末词到达时间、转写及错词类型。多卡时按整条会话分配，合并前核同一录音的各个变体都在。包内 README 给出采集时刻、失败会话的分母和对照条件。

<details class="check-question"><summary>9001 个点已经交给缓冲器，为什么只看到 63 个方波点？</summary>

第一个窗口的右端不含下标 9000。方波共有 64 点，最后一个正好落在这个下标，下一窗口尚未就绪。

</details>

<details class="check-question"><summary>补 1279 个零之后，应把录音的有效长度改成 10280 吗？</summary>

原录音还是 9001 点。补零改变的是供缓冲读取的总长度，评分和有效时长仍按原始资料计算。

</details>

<details class="check-question"><summary>看见全部 64 个点进窗，可以说最后一个词已经转写正确吗？</summary>

这里只验证声音被送入了窗口。核末词还需要录音参考、真实模型生成和文字比对。

</details>

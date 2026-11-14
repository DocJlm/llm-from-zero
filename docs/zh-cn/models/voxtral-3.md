---
id: model-voxtral-3
title: Voxtral 3 怎样接住一句插话
description: 从包裹交接中的一句更正出发，分清转写、轮次检测、文字回答和语音播放，并追踪同一段字幕怎样被更新。
kind: model
part: Mistral 与多模态模型
family: Mistral / Voxtral
versions: ["voxtral-small-transcribe-3-0", "voxtral-mini-transcribe-3-0", "voxtral-mini-transcribe-realtime-3-0", "voxtral-mini-tts-3-0"]
order: 310
code: labs/172-speaker-assignment
sourceChecked: 2026-11-14
prerequisites:
  - id: course-speech-generation-dialogue
    title: 模型怎样发出声音并参与对话
    link: /zh-cn/course/16-multimodal/speech-generation-dialogue
related: [paper-voxtral-3, lab-speaker-assignment, model-voxtral-realtime, model-voxtral-tts, course-speech-recognition]
sources:
  - title: Voxtral 3 发布材料
    url: https://mistral.ai/news/voxtral-3/
    version: 2026-10-20
  - title: 会话与轮次配置
    url: https://docs.mistral.ai/studio/audio/voice-agents/configuration
    version: 核至 2026-11-14
  - title: Python SDK 会话实现
    url: https://github.com/mistralai/client-python/blob/d3da3bd3c63d0502449e1e765bc2d3c16d0d2f1d/src/mistralai/extra/voice_agents/session.py
    version: 固定 d3da3bd
---

# Voxtral 3 怎样接住一句插话

假设仓库里的语音助手正说“请把绿箱送到东门”，你听到“绿箱”时插话：“改送西门。”这一刻，文字模型可能已经写完了整句，合成器可能已经交出了后半句话，扬声器却只播了前半句。如果下一轮把整句都当成你听过的指示，助手就可能跳过最需要确认的地点。

## 谁在听，谁在回答

2026 年 10 月发布的 Voxtral 3 包含四个分别命名的模型。Small Transcribe 和 Mini Transcribe 可以处理一段录音，输出转写并区分发言人。Mini Transcribe Realtime 接收持续到达的声音，还能判断用户是否说完。Mini TTS 接受要朗读的内容并产生声音。四张模型卡在此次核查时都标为公开预览。比较结果时应记下具体型号和任务。[四种型号的发布说明](https://mistral.ai/news/voxtral-3/)

在发布方描述的语音会话里，实时模型听取用户，通用语言模型结合对话生成回应，语音合成模型把回应读出来。这样一来，即使字都听清了，仍可能把同事的话归给你；即使整句生成无误，也可能因为你插话而只播出一半。这两类错误可分别测试。[分人转写实验](/zh-cn/labs/speaker-assignment) · [语音会话流程](https://docs.mistral.ai/studio/audio/voice-agents/overview)

## 短暂停顿算不算说完

你说“改送……”时停顿了一下，再说“西门”。若一遇静音就接话，助手可能会问“改送哪里”，恰好盖住你本来要说的两个字。轮次检测要判断的是这段发言是否结束。实时转写的目标延迟控制识别愿意等待多少声学上下文；轮次检测的最短静音时间影响何时可以接话；允许插话则决定你能否在助手讲话时打断。三个设置分别影响不同的时刻。[会话配置](https://docs.mistral.ai/studio/audio/voice-agents/configuration) · [实时转写的延迟](/zh-cn/models/voxtral-realtime)

想验证一次插话，至少留下三份有时间顺序的记录：服务返回的字幕片段、客户端收到的声音块、播放设备请求输出的采样点。假设客户端使用 48 kHz 单声道 16 位 PCM，收到 1920 字节就相当于 $1920/(48000\times2)=0.02$ 秒声音。它能在缓冲区中等候；单靠“收到了 20 毫秒”还算不出听者实际听到了哪一个字。[SDK 音频接口](https://github.com/mistralai/client-python/blob/d3da3bd3c63d0502449e1e765bc2d3c16d0d2f1d/src/mistralai/extra/voice_agents/audio.py)

## 同一个字幕编号为什么出现两次

Python SDK 将同一片段的新文字作为整段更新。假设编号 7 先送来“请把绿箱”，后来还用编号 7 送来“请把绿箱送到”。屏幕应更新原来那一行。把两份文本简单拼接，会显示“请把绿箱请把绿箱送到”。若另一个编号已经出现，再收到编号 7 的更新，也应找到原编号的位置。段落的 final 字段表示这段字幕已定稿。会话里的助手字幕跟随服务端播放进度及中断调整，设备缓冲和现场听感还需要各自的证据。[固定 SDK 的事件说明](https://github.com/mistralai/client-python/blob/d3da3bd3c63d0502449e1e765bc2d3c16d0d2f1d/src/mistralai/extra/voice_agents/README.md)

用户更正地点时，可以等其新一轮发言结束，再确认“绿箱送西门”。若要判断系统究竟是听错了地点、标错了说话人，还是把热词表里的地点误抄进来，就要拆开看分数。[发布材料里的三种评分方法](/zh-cn/papers/voxtral-3)

<details class="check-question"><summary>客户端已经收到一句话的全部 PCM，可以推出用户已经听完吗？</summary>

还需要播放进度。声音可能仍在缓冲区中，输出也可能静音或中途停止。设备请求了数据也不能直接证明听者听清了哪些词。

</details>

<details class="check-question"><summary>字幕片段编号相同，第二条消息比第一条长，应怎样显示？</summary>

用第二条完整文本替换同一编号的那一行，保留它在会话中的位置。另起一行或直接拼接都会把部分内容重复记录。

</details>

<details class="check-question"><summary>两个人的发言文字全抄对了，还要查什么？</summary>

如果任务要求知道谁说了哪一句，就要对照发言人的归属。只核按时间排列的词序，发现不了把甲的一句记到乙名下的错误。

</details>

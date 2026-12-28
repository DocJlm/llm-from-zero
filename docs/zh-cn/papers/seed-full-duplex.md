---
id: paper-seed-full-duplex
title: Seeduplex与SeedRealtime带读：正在说话时，怎样继续听
description: 用环境声、用户犹豫、打断和指向物解释全双工，辨明音画时间、交互对象与评价尺度。
kind: paper
part: Seed与声音模型
order: 254
originalTitle: "Introducing Seed Full-Duplex Speech LLM: Attentive Listening, Robust Interference Suppression, Enabling More Natural Interaction"
originalUrl: https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction
sourceChecked: 2026-10-27
code: labs/106-speech-generation/seed-audio-v1
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [model-seed-audio, paper-seed-tts, paper-seed-asr, paper-clasi, paper-seed-liveinterpret, paper-seed-scene-audio]
sources:
  - title: "Seeduplex官方发布文"
    url: https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction
    version: 2026-04-09，全文文字及两静态图
  - title: "SeedRealtime官方发布文"
    url: https://seed.bytedance.com/en/blog/seedrealtime-audio-visual-full-duplex-llm-released-toward-omni-modal-natural-interaction
    version: 2026-08-05，全文文字；演示音视频另属媒体证据
---

<script setup>
import StopPlayback from '../../.vitepress/theme/components/StopPlayback.vue'
</script>

# Seeduplex与SeedRealtime带读：正在说话时，怎样继续听

## 1. 房间里有声音，不代表有人在叫机器

机器正在介绍“蓝杯放在桌上”，用户忽然说“等等”；与此同时电视里有人说“请继续”，旁边的人又对同伴说“把门关上”。一个始终开着麦克风的系统收到了三种声音，却不能把它们都当成同一人的新指令。

全双工要求输出期间仍持续接收输入，并根据语境决定继续说、停下来、等用户补充还是回答。仅仅把麦克风保持打开，只解决采集，没有解决理解与动作。

2026年4月Seeduplex发布文侧重声音干扰、端点与打断；8月SeedRealtime加入视觉和时间信息。这里带读公开机制和评价，不由产品名推断未公开的网络层数、码率或损失。

## 2. 先把四个判定拆开

| 观察 | 必须判断的问题 | 错判的后果 |
| --- | --- | --- |
| 背景电视在说话 | 是否在对机器发话 | 无人提问却突然回答 |
| 用户说“我想……嗯……” | 用户是否只是思考暂停 | 提前抢答，打断思路 |
| 用户完整说完请求 | 是否已经到回答时机 | 等待过长，感觉机器没听懂 |
| 用户在机器播放时说“等等” | 是否要求停止或修改 | 新输入进来了，旧声音仍继续播 |

误响应和误打断也不同：前者是本不该开始说却开始了，后者是本不该停止却停止了。两个比例即使都降低一半，也仍需要原始分母和场景定义才能理解绝对风险。

## 3. 语义端点比固定静音阈值多看什么

静音阈值只看一段时间没有明显声音。用户思考时会停，句末也会停；反过来，完成请求后可能立刻出现环境声。单看能量无法区分这些情况。

Seeduplex描述将声学与语义特征联合用于端点判断：话是否完整、语调是否结束、前文是否还在铺垫，都可以提供线索。这不是“任何静音都忽略”，而是把静音放回内容与交互上下文中。

实验应同时放入相同静音长度的不同语义片段。例如“请把蓝杯……”与“请把蓝杯留下。”都停半秒，合理行为可能不同。只用明显句末测试，会把端点能力看得过于简单。

## 4. 发现打断到真正静音，中间还有播放器

模型确认用户要打断后，服务器可能仍有已生成音频，网络可能仍有在途包，播放器还可能缓存了数百毫秒。只记录模型输出“stop”的时间，会漏掉用户实际仍听见声音的尾巴。

一个可复查事件表至少分开：输入到达、系统确认打断、取消后续生成、清理或截断缓存、实际最后播放帧。若取消只阻止新生成而不处理已排队声音，感知打断仍可能慢。

[声音对话主线](/zh-cn/course/16-multimodal/speech-generation-dialogue)已经介绍播放连续性；本组实验设计将其接到语义端点和误触发场景。事件时间来自同一时钟或明确的时钟映射，不能把服务端时间直接减客户端时间。

### 听到第一段安静，就能按下秒表吗 {#last-played-frame}

先按下方的“恢复示例”。假设你一开口就开始计时，系统在第 180 毫秒确认打断，立即停止生成。这时设备里有 40 毫秒无法撤回的旧声音，软件队列里还有 320 毫秒。另有一个旧包在确认后 100 毫秒到达，里面装着 60 毫秒的声音。只要播放器接收它，就把它排在待播内容之后。假如队列已空，就在到达时开始播放。

先猜最后一个声音会在哪一刻结束，再分别勾选两项策略。图中每格按 20 毫秒的一帧计算，横轴固定为一秒。这里只模拟同一时钟上的事件，不会播放声音。

<StopPlayback />

只清空软件队列时，设备在第 220 毫秒播完，旧包却在第 280 毫秒到达，又响到第 340 毫秒。若看到第一次静音就停表，会漏掉后面这段。反过来，只拒收旧包，原来排好的内容仍会播到第 540 毫秒。两项都做，旧回答才在第 220 毫秒结束。

这些时间是为分清两项操作而设的。若要核对[发布文的延迟变化](https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction)，还需知道作者的起点取在用户开口、收音完成还是系统检测到打断，终点又取在哪里。

## 5. 加入连续画面，会增加“对谁、何时”两个问题

用户指着两个杯子说“这个留着”。声音提供“这个”，画面提供手指与物体位置，时间说明指向发生在哪一刻。把一分钟前的画面配到当前声音，即使图像和转写分别正确，也可能绑定到错误杯子。

SeedRealtime公开说明联合理解音频、视觉和时间，识别互动对象与用户意图。连续视觉不像一句话有明显结束，主动提醒也不能只靠“看见某物”就触发：对象是否相关、用户当前在做什么、是否已经被提醒，都影响发话时机。

官方展示中的多人、主动协助和工具场景属于特定演示。可以从文字说明理解任务设计，不能由少量样例推出所有场景的可靠性，更不能补写未公开的融合层或采样频率。[音画时间实验](/zh-cn/labs/beat-preservation)提供身份与时间必须同时对应的基础。

## 6. “提升8%”先看看图中是什么尺度

Seeduplex行业比较图的Endpoint、Barge-in、Dialogue Fluency三项，全双工为87/94/77，半双工79/92/65。图示分数差是8/2/12。正文写Endpoint MOS增加8%、流畅MOS增加12%，但没有充分解释图上0—100刻度怎样从原始评分归一。

不能直接把79→87写成相对8%：若它是可作比值的量，相对增长应约10.13%。也不能直接称8个百分点，因为尚不清楚图示分数是否是百分率。稳妥做法是保留原始两数、图示分数差和原文表述，说明尺度未交代。

另一张与人类比较的图是不同评价语境：全双工81/94/44、半双工73/93/40、人类100/91/76。打断项略高于平均人类，不表示总体对话都超过人类；流畅度仍相差32个图示分数。也不能把两张图的87与81拼成时间退化趋势。

## 7. 毫秒差、相对下降和满意度属于不同证据

发布文称端点延迟约减少250ms、打断反应约减少300ms，过早回复减少40%，复杂干扰下误响应和误打断各减半。前两项是时间差，后三项是相对变化，没有基准率就不能推算现在每百次会错几次。

满意度使用“absolute 8.34%”措辞，但没有原始分数、样本量和完整量表说明。不能据此反推出满意人数。SeedRealtime称节奏问题减少一半，同样应连同提供方评价和未公开基准条件来读。

服务优化还提到推测解码、量化和稳定播放。这些技术能影响成本和延迟，却不构成精确资源账单；缺少测量配置时，本书不写出虚构GPU成本。

## 8. 一组怎样才算完整的对话实验

材料应分别覆盖针对机器的请求、背景对话、相同静音长度的未完句/完句、重叠发话、真正打断、误触发、声音与画面错位、对象指向变化。每项保留源事件、目标动作和允许等待，不能只测系统擅长的正常轮流说话。

评分分开给端点提前/过晚、误响应、误停止、打断到实际静音的时间、播放断裂和内容覆盖；一个均分不能代替全部。有关同传的部分再接[CLASI](/zh-cn/papers/clasi)和[LiveInterpret2](/zh-cn/papers/seed-liveinterpret)的稳定提交与SVIP。

[声音伴随包](/labs/seed-audio/seed-audio-v1.zip)附完整增量设计，明确哪些是原创事件回放、哪些需要真实模型或服务。音频参考和画面有身份与许可，新的试听需要真实材料与记录；已有其他实验的听核不能迁移给这组场景。

## 检查你能否解释这个例子

<details class="check-question">
<summary>麦克风一直开着，为什么仍可能不是有效的全双工？</summary>

采集只是第一步。还要在播放时理解输入，并正确判断对象、端点、干扰和打断，最终控制实际播放。

</details>

<details class="check-question">
<summary>两个请求都静音半秒，动作应该一样吗？</summary>

不一定。一个可能是未完句中的犹豫，另一个可能已完整结束。应结合内容、语调与上下文判断。

</details>

<details class="check-question">
<summary>模型立刻发出stop，用户仍听见半秒旧语音，测试成功了吗？</summary>

若目标是感知打断延迟，就还未证明成功。需要检查在途包、播放缓存和最后实际声音帧，不能只测模型事件。

</details>

<details class="check-question">
<summary>79到87能写“相对提升8%”吗？</summary>

不能。原始差为8；若量允许比值，相对变化约10.13%。来源归一尺度不清时，应保留原数，不擅自换成百分率或百分点。

</details>

<details class="check-question">
<summary>人类图打断94高于91，能说机器对话全面超过人吗？</summary>

不能。这只是该比较中一个维度；同图流畅度44低于人类76，而且评价样本与归一方法仍有范围限制。

</details>

<details class="check-question">
<summary>用户说“这个”时，为什么要记录画面时间？</summary>

指向对象会随时间改变。正确图像若对应错时刻，仍会造成指代错误；音画内容、身份与时间要同时匹配。

</details>

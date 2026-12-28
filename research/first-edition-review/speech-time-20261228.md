# 四份语音资料中的错误率、听评和打断时间

以私有作者 `a2618be4b82a4605cdbdcb0b7c1fe0fedb921cac` 复读四页和 24 道自查题。下列外部材料按指定段落、页次和图表回看，没有补记全文通读。新增内容以表、式和可操作的时间线呈现，没有制作、嵌入或分发旁白。

- [Seed-ASR](../../docs/zh-cn/papers/seed-asr.md)复核[报告第 6–7 页](https://arxiv.org/pdf/2407.04675v2#page=6)式 2、3。将目标里的错误数改为词错误率或加权词错误率。正文保留报告外层的候选数倒数。固定三个候选，算术基线令示例损失从 1/20 变为 −11/180，三个分数的导数保持 −0.03、0.01、0.02，中心差分另验两遍。
- [Seed-TTS](../../docs/zh-cn/papers/seed-tts.md)核[图 2 及邻文](https://arxiv.org/pdf/2406.02430v1#page=5)。15 秒是提示的平均时长。图示普通与困难两组按 7 比 3 加权，胜与负约为 35.84% 和 36.34%。假设需求改为 8 比 2，相应为 39.86% 和 31.86%。使用舍入比例的情景估算，无法还原逐人投票。
- [场景音频](../../docs/zh-cn/papers/seed-scene-audio.md)将[发布文](https://seed.bytedance.com/en/blog/from-speech-to-audio-creation-introducing-the-seed-audio-1-0-audio-creation-model)原图的总体和九个场景逐行对照包内数字。可用率严格超过 90% 的五项，加上正好 90% 的舞台剧才是六项。等权两列约 89.67% 和 36.56%，图示总体 91% 和 31%。缺分母，保留不同汇总的界限。
- [全双工](../../docs/zh-cn/papers/seed-full-duplex.md)核[发布文](https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction)里延迟缩短的措辞。未将 300 毫秒当成某次录音的绝对时间。新例另设确认点、设备内两帧、软件余量和迟到三帧。只清软件队列时，中间静音 60 毫秒，累计有声 280 毫秒，最后结束在第 340 毫秒。

[复算程序](speech-scores-20261228.py)逐项检查五份冻结来源的散列，再从 Git 对象读取 Seed Audio 教材包，分别核对存档、重跑和验证新结果。[输出](speech-scores-20261228.json)保留 16 项归档的校验信息。14 组、242 个数字是包中选定的检查范围。本次 summary.json、mechanisms.json 和 mechanisms.log 与包内文件相同。未运行模型、试听或调用服务。

## 时间线和浏览器复核

[组件](../../docs/.vitepress/theme/components/StopPlayback.vue)调用[分段算法](../../docs/.vitepress/theme/utils/stop-playback.mjs)。[独立的逐帧测试](../../tests/stop-playback.test.mjs)枚举 18 × 25 × 4 种设置，逐帧核段名、结束时刻、累计时长和中间空隙。seed-audio、stop-playback、paper-links、search-markdown 共 19 项通过。[四页渲染记录](speech-time-20261228-render.json)由[检查程序](paper-render-20261228.mjs)传入 `speech-time-20261228` 生成，另核[新增标题](speech-time-20261228-probes.json)、正文、站内链接目标和自查题计数。

[临时预览脚本](stop-preview-20261228.py)与[浏览器检查](stop-preview-20261228.js)只使用隔离文章与本地样式。最初用整数容器宽度计算预期值会引入取整误差，改取实际外框宽度并扣去边框。[第一份通过记录](stop-preview-first-20261228.json)对应较长的选项文字，320 宽大字号截图见末字单独换行。改短后[第二次检查](stop-preview-20261228.json)再核 48 种状态、8 组宽度与字号、键盘和触摸。人工查看 320 与 1280 宽两张截图，选项文字均在一行。预览退出后释放目录与截图，仅保留散列和测量值。上述检查不覆盖整站构建或实际设备的音频播放。

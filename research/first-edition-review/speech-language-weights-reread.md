# 哪些语言算一票，哪些词算一个单位

本轮对照 [MiniMax-Speech v1](https://arxiv.org/abs/2505.07916v1) 和[固定数据版本](https://huggingface.co/datasets/MiniMaxAI/TTS-Multilingual-Test-Set/tree/072144006475d33f8263481ab465c00747fe2c74)。已有[原始研究](../reading/minimax-speech-primary-v1.md)和[专题及 Lab143](../reading/minimax-speech-formal-v1.md)。新增带读在[论文区](../../docs/zh-cn/papers/minimax-speech.md)，从读表问题引入，另设三组原创错误数，供读者控制样本重复权重。读者可以在第 2 节操作交互，从第 3 节复算表 2，再从第 6 节回到 Lab143。

## 本次确实查了什么

- 重新查看原报告第 7 至 11 页的五份缓存渲染图，核对表 1 至 3 的列名、图 4 日期、脚注 3 的型号与第 3.4 节两种系统的条件。历史记录中的 20 页文本与九份原图核读仍属原批。本次未将引用文献、演示、声音或后续产品接口记为新增通读。
- 第 7 页的 Seed-TTS-eval 中英文比较，与第 9、10 页的 24 种语言比较有不同分母。图 4 的主观偏好排行榜也不能代替识别器给的 WER。第 8 页脚注限定到 Speech-02-HD。02-Turbo 使用不同架构，2.6 和 2.8 保留在模型专题的独立来源下。
- 用[固定输入脚本](./speech-language-weights.py)校验 36 个文件的长度和摘要。24 份测试文字按行、前缀和未归一化文字计数，均为 100 行。粤语两种前缀计数 62 和 38，葡语第 70 与 71 行文字相同。该快照的 README 标示 CC BY-SA 4.0，研究记录只存定位、计数和校验值，不随书分发数据或录音。不能据此判定原论文测试时使用的具体行序或推算删除重复行后的分数。
- 识别和说话人相似度来自论文原表。没有合成或识别语音、试听音频、调用付费服务或查询现时榜单。Lab114 材料 B 的人工听核仅适用于原先两段讲解。

## 两种方式复算

[文本路径](./speech-language-weights.json)用分数运算。表 2 的每行取 MiniMax 减 ElevenLabs，表 3 取零样本减单示例。对照网页 PDF 表注和本地固定文本，确认表 2 的词错率比较方向以及表 3 的中文参考说话人与七个目标语言。

[手录核对](./speech-language-weights-independent.py)按原图顺序录入两列差，以 0.001 为单位，分别累加与排序。再用固定文本解析值核每行两个差。24 行和 7 行共 62 个配对。中间两项是 +0.085 和 +0.178，配对差的中位数为 +0.1315。均值 −7.175958 是 24 个差等权，不能当成合并所有参考词后的差。两行删除检查一边用保留行求和，一边从总和减去删掉的行。完整的 276 组没有变号。它检验对整行缺失的敏感性，不代表置信区间。

## 复跑

从仓库根目录用 Python 标准库运行前两条命令，最后一条使用项目的 Node.js 环境。需要原固定资料缓存，程序只读这些输入。检验网页摘要与数字一致性时使用构建 c899992b2。

```text
python -B -X utf8 research/first-edition-review/speech-language-weights.py
python -B -X utf8 research/first-edition-review/speech-language-weights-independent.py
node --test tests/speech-weights.test.mjs
```

[练习](../../docs/.vitepress/theme/components/SpeechWeights.vue)只用原创数字。令丙组重复份数为 k。A 的合并错误数恒为 6，B 为 2+2k。每种语言等权时，丙组的分母和错误数一起扩大，语言内部比率不变。按词计时，B 在一份时占优，两份持平，三至五份落后。程序对整数范围和计分方法分别作输入检查，排序先比较未舍入的量。

## 页面回归

初次页面对应 c899992b2，生产 CSS 将第一个深色选择器编译成单独的 `.dark`，组件根上的浅色变量仍然生效。已保留[初版记录](./speech-language-weights-reader-before.json)及[窄屏深色截图](../../output/playwright/speech-language-weights/before-equal-320.png)。初版记录也含两种浅色截屏的摘要，仓库中的同名截图已更新，只有三张 320 的初版备份以 before 开头。

修复对应 427807876。组件在深色祖先下直接选择本地根，并缩短表头，另写明词数与编辑数的含义。逐张查看[新版九张截图](../../output/playwright/speech-language-weights)，再核对摘要。320 深色与 360、1280 浅色各跑十种组合、复位和大字平局，核验六道自查题、两条来源及专题、带读、实验之间的跳转。[浏览器记录](./speech-language-weights-reader.json)按 [W3C 的相对亮度定义](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)在三个截图状态各取六项文本配色。三种视口的最小对比度依次约 8.71、5.93、5.93。仅限这些不透明前景和实色背景的计算样式。没有据此推断整个网站的无障碍表现。

[测试](./speech-language-weights-test.json)通过 549 项。[构建](./speech-language-weights-build.json)有大分块警告。[站内核查](./speech-language-weights-links.json)覆盖 506 个目录页及 1,989 个来源条目，含 129 篇论文和博客带读。原三项独立带读缺口中 Speech 已有实际页面和两向入口，H3 和 Music3 仍须分开处理。

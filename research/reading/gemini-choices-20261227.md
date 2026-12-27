# 12 月的 Gemini 模型卡怎样接回课堂练习

2026-12-27。对照[入口、响应摘要及逐件范围](../manifests/gemini-choices-20261227.json)与[前次笔记](gemini-december-20261210.md)。此次只增核五张卡片、目录和四份方法说明的相关段落。选取部分 PDF 页面渲染核对。没有给整篇专题所涉文献重新计次。Google DeepMind 保留原作权利，临时源文件和页面渲染图已释放。目录中的日期、模型依赖及调用条件分列，未把目录顺序解释成替换关系。

## 哪一张表可以支持哪句话

- [目录](https://deepmind.google/models/model-cards/)与 [Helium 卡片](https://deepmind.google/models/model-cards/gemini-helium/)给出 12 月 18 日及从 4 Hydrogen 适配的关系。卡片把输入输出放在同一个 1M 窗口内，128K 是默认同步的生成限制。课堂举例把剩余位置固定为 20K，只演示两个约束取较小值。
- [Helium 方法第 2、3 页](https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf)说明单次作答的一般口径、推理设置选择以及 GraphWalks 的题数、范围和 BFS F1。表头回看网页，前两列是 Helium 和 Hydrogen，86.8 与 58.5 相差 28.3 个百分点。未见逐题向量、具体跨题汇总式或与此前 Carbon、Neon 表逐题对齐的清单。没有用两列反推答对题数、统计显著性、同预算因果效应。
- [Transcribe 卡片](https://deepmind.google/models/model-cards/gemini-transcribe-1/)中批量输入时长和说话人标注时长的限制分开写在概述与已知限制。取 40 分钟和恰好 15 分钟作反例。[方法第 2 页](https://storage.googleapis.com/deepmind-media/gemini/gemini_transcribe_1_model_evaluation.pdf)介绍 FLEURS、AA 词错率、Voice Arena 与 SVQ。页标题用 Transcribe 1，方法段却出现 3.5 命名。保留这个差别，未据此认定两个标识对应同一个检查点，未把词错率用作说话人指标。
- [12 月 2 日音频卡片](https://deepmind.google/models/model-cards/gemini-4-audio/)与 16 日的 [Live 1](https://deepmind.google/models/model-cards/gemini-live-1/) 和 [Live Duplex 1](https://deepmind.google/models/model-cards/gemini-live-duplex-1/)有相近的依赖描述。前者分别列举对话与翻译，后两张单列对话和连续双工。双工的已知限制特别说明语言优化范围。核查了 [Live 方法第 2 页](https://storage.googleapis.com/deepmind-media/gemini/gemini_live_1_model_evaluation.pdf)及 [Duplex 方法第 2 页](https://storage.googleapis.com/deepmind-media/gemini/gemini_live_duplex_1_model_evaluation.pdf)。前者列出部分评测采用高推理档、LiveAV 采用中档，后者说明默认中档并分列两套双工基准。轮次、插话、任务完成和首段声音等待各自需要证据，不能借一个名次回答全部问题。

## 原创算例的可复核范围

[专题](../../docs/zh-cn/models/gemini.md#graphwalks-f1)沿用[五节点图](gemini-december-20261210.py)，另设两题，顺序为第二层、第一层。按题内集合去重。网页交互用命中计数，[测试](../../tests/graph-layers.test.mjs)另用按位交集和对称差核验全部 1,024 种两题组合，另查重复节点、非法输入与空答。三个测试通过。两题的标准答案都有两个节点，未推广到标准答案和作答均为空的情形。

直接执行 [Lab42 新代码块](../../docs/zh-cn/labs/gemini.md#graph-score-check)，甲、乙、甲多填一错及第二题空白的逐题平均均为 1/2，整题数依次为 1、0、1、1，汇总为 4/7、1/2、1/2、2/3。原 Lab42 的 checks.py 通过 22 项，run_lab.py 输出可解析，临时目录已释放。按两种师生身份置换枚举，前后两段各自最多对两句，全局固定映射最多对四句中的两句。仅是四条等权发言的身份练习，未计算按时长加权的说话人分离错误率。

以上均未调用模型、运行官方 200 题、生成或播放任何新录音。两节主线分别接入[转写归属](../../docs/zh-cn/course/16-multimodal/speech-recognition.md#speaker-evidence)和[取消旧回答](../../docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md#cancel-speech)。

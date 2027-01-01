<h1 align="center">
  <a href="https://docjlm.github.io/llm-from-zero/"><img src=".github/assets/llm-from-zero.webp" width="100%" alt="零基础入门大模型 · LLM FROM ZERO"></a>
</h1>

<p align="center"><strong>从亲手调整一个参数，到训练出能续写中文的小语言模型。</strong></p>

<p align="center">
  <a href="https://docjlm.github.io/llm-from-zero/zh-cn/course/"><img src=".github/assets/course.svg" alt="系统课程 180 课"></a>
  <a href="https://docjlm.github.io/llm-from-zero/zh-cn/models/"><img src=".github/assets/models.svg" alt="模型专题 103 篇"></a>
  <a href="https://docjlm.github.io/llm-from-zero/zh-cn/papers/"><img src=".github/assets/papers.svg" alt="论文带读 152 篇"></a>
  <a href="https://docjlm.github.io/llm-from-zero/zh-cn/labs/"><img src=".github/assets/labs.svg" alt="配套实验 204 项"></a>
</p>

<p align="center">
  <strong><a href="https://docjlm.github.io/llm-from-zero/">📖 在线阅读</a></strong> ·
  <strong><a href="https://docjlm.github.io/llm-from-zero/zh-cn/course/01-understanding-models/model-parameters-training">🚀 从第一课开始</a></strong> ·
  <a href="https://docjlm.github.io/llm-from-zero/zh-cn/course/">课程目录</a> ·
  <a href="https://docjlm.github.io/llm-from-zero/zh-cn/labs/">实验手册</a> ·
  <a href="https://docjlm.github.io/llm-from-zero/zh-cn/reading">我的阅读与收藏</a>
</p>

## 🎯 项目介绍

**如果把“每盒装两支笔”这条规则藏起来，只给电脑看两行数据，它能自己学出来吗？**

《零基础入门大模型》从这个小问题讲起。你会看到电脑第一次猜错了多少，亲手改一个参数，再看它的预测怎样一步步接近答案。把“猜三盒有几支笔”换成“猜一句话接下来会出现什么”，我们就走到了语言模型的起点。

这套中文互动教程写给第一次接触编程和 AI 的读者。读前几课只需要浏览器和纸笔。接下来，我们一起写 Python、手算注意力、搭出 Transformer，用自己的学习笔记训练一个小模型。等它能续写几句话了，再换一批它从没见过的文本，检查它究竟学到了什么。

## 🚀 快速开始

### 第一次训练，打开网页就能做

一盒有 **2** 支笔，两盒有 **4** 支笔。先让模型猜每盒有 **0** 支。它要改几次，才能让三盒的预测值接近 6？

1. 打开[第一课的互动实验](https://docjlm.github.io/llm-from-zero/zh-cn/course/01-understanding-models/model-parameters-training#点几步-看看参数怎样改变)，保留默认设置。
2. 点四次 **训练一步**，记下模型对三盒笔的预测。再点一次，看看它改了多少。
3. 如果把两次预测都四舍五入到整支，你还能看出第五步有没有用吗？

<details>
<summary><strong>展开看答案，或用 Python 复算一遍</strong></summary>

第四步，模型估计每盒有 1.875 支，三盒就是 **5.625** 支。第五步，每盒的估计变成 1.9375 支，三盒就是 **5.8125** 支。两次取整都是 6，但第五步把预测与答案的距离从 0.375 缩小到了 0.1875。

下载[前四个实验的小包](https://docjlm.github.io/llm-from-zero/labs/first-four-labs/first-four-labs.zip)（约 32 KB），解压后进入 `first-four-labs` 文件夹，确认里面有 `labs`，再在这里打开终端。这个实验只用 Python 3.10 或更新版本的标准库，无需 GPU。若电脑上用 `python3` 启动 Python，请替换下面的 `python`。

```sh
python labs/01-one-parameter/train.py --steps 4 --rate 0.1 --input 3
python labs/01-one-parameter/train.py --steps 5 --rate 0.1 --input 3
```

两次运行都从同一个初始值开始。可以对照[逐行讲解](https://docjlm.github.io/llm-from-zero/zh-cn/labs/one-parameter)和[训练源码](labs/01-one-parameter/train.py)，找出程序在哪一行改了参数。

</details>

### 从哪里接着学？

- **没写过代码**　从[认识大模型](https://docjlm.github.io/llm-from-zero/zh-cn/course/01-understanding-models/model-parameters-training)读起。需要运行程序时，跟着[文件、路径与终端](https://docjlm.github.io/llm-from-zero/zh-cn/course/02-computer-python/files-paths-terminal)找到文件，再[安装 Python](https://docjlm.github.io/llm-from-zero/zh-cn/course/02-computer-python/python-install-environments)。
- **会 Python，想自己训练**　先[手算一次注意力](https://docjlm.github.io/llm-from-zero/zh-cn/course/06-transformer/causal-attention)，再[拼出微型解码器](https://docjlm.github.io/llm-from-zero/zh-cn/course/06-transformer/decoder-block)，最后[在 CPU 上跑完第一次训练](https://docjlm.github.io/llm-from-zero/zh-cn/course/07-first-training/from-documents-to-training)。
- **已经在做应用**　从[排查助手答错的原因](https://docjlm.github.io/llm-from-zero/zh-cn/course/15-applications/retrieval-answer-evaluation)入手，查清是检索没找到材料，还是回答没用好材料，再试着[交付一个能排错的助手](https://docjlm.github.io/llm-from-zero/zh-cn/course/15-applications/delivering-a-debuggable-assistant)。
- **正在读论文**　挑一句你想验证的结论，[找回原表与脚注](https://docjlm.github.io/llm-from-zero/zh-cn/course/17-independent-research/reading-research-evidence)，再[设计一组对照](https://docjlm.github.io/llm-from-zero/zh-cn/course/17-independent-research/designing-controlled-comparisons)。

> **设备怎么选？** 先用浏览器做互动练习，再按实验页的要求准备环境。打算用 GPU 时，打开[显存计算器](https://docjlm.github.io/llm-from-zero/zh-cn/resources/memory-ledger#先动手改几个条件)，试着改变参数量、精度和卡数，看看哪一项先超出预算。

## 📚 课程导航

主线共 **17 编、180 课**。点击编名进入该编第一课，也可以在[完整目录](https://docjlm.github.io/llm-from-zero/zh-cn/course/)按课选读。

| 编名 | 课数 | 你会动手做什么 |
| --- | ---: | --- |
| [01 · 认识大模型](https://docjlm.github.io/llm-from-zero/zh-cn/course/01-understanding-models/model-parameters-training) | 8 | 从两行数据看懂参数、训练和推理 |
| [02 · 电脑与 Python](https://docjlm.github.io/llm-from-zero/zh-cn/course/02-computer-python/files-paths-terminal) | 10 | 在终端运行第一个程序，读懂报错 |
| [03 · 数学与机器学习](https://docjlm.github.io/llm-from-zero/zh-cn/course/03-math-ml/tables-vectors-matrices-tensors) | 14 | 用梯度下降拟合一条直线 |
| [04 · 神经网络与 PyTorch](https://docjlm.github.io/llm-from-zero/zh-cn/course/04-neural-networks/two-layer-representations) | 13 | 让神经网络自己算梯度，保存并恢复训练 |
| [05 · 文字与语言建模](https://docjlm.github.io/llm-from-zero/zh-cn/course/05-text-language/unicode-and-utf8) | 6 | 写一个 BPE 分词器，预测下一个 token |
| [06 · Transformer 的形成与实现](https://docjlm.github.io/llm-from-zero/zh-cn/course/06-transformer/sequence-models) | 6 | 手算注意力，搭出一个完整的解码器模块 |
| [07 · 从零训练小模型](https://docjlm.github.io/llm-from-zero/zh-cn/course/07-first-training/from-documents-to-training) | 4 | 用中文笔记训练模型，检查它的续写 |
| [08 · 数据工程与预训练](https://docjlm.github.io/llm-from-zero/zh-cn/course/08-data-pretraining/data-provenance) | 6 | 清洗、去重、混合数据，检查训练集泄漏 |
| [09 · 现代架构与规模规律](https://docjlm.github.io/llm-from-zero/zh-cn/course/09-modern-architectures/architecture-budgets) | 11 | 追踪一个 token 在 MoE 里会选中哪些专家 |
| [10 · 微调与后训练](https://docjlm.github.io/llm-from-zero/zh-cn/course/10-finetuning/choosing-adaptation) | 10 | 动手做指令微调，比较 LoRA 和全量更新 |
| [11 · 强化学习与推理模型](https://docjlm.github.io/llm-from-zero/zh-cn/course/11-reinforcement/learning-from-scores) | 12 | 对同一组回答算奖励，读懂 PPO 和 GRPO |
| [12 · 训练系统与资源核算](https://docjlm.github.io/llm-from-zero/zh-cn/course/12-training-systems/training-step-execution) | 15 | 拆开显存开销，设计多卡并行方案 |
| [13 · 推理与端侧部署](https://docjlm.github.io/llm-from-zero/zh-cn/course/13-inference-deployment/request-lifecycle) | 11 | 用 KV 缓存减少重复计算，测首字延迟 |
| [14 · 知道模型哪里会，哪里不会](https://docjlm.github.io/llm-from-zero/zh-cn/course/14-evaluation-reliability/designing-task-evaluation) | 12 | 设计评测题，检查幻觉、泄漏和评判偏差 |
| [15 · 把模型接成能用的学习助手](https://docjlm.github.io/llm-from-zero/zh-cn/course/15-applications/application-client) | 14 | 接入检索和工具，定位回答出错的环节 |
| [16 · 从图像和声音到多模态模型](https://docjlm.github.io/llm-from-zero/zh-cn/course/16-multimodal/image-inputs) | 18 | 从图文对齐、语音识别走到扩散与视频生成 |
| [17 · 独立研究与综合项目](https://docjlm.github.io/llm-from-zero/zh-cn/course/17-independent-research/formulating-research-questions) | 10 | 做对照实验，写出别人可以复查的研究报告 |

## 🔬 模型专题、论文与实验怎么一起读？

**训练得越久，每句话都预测得越准吗？** 在 [Pythia-70M 的实验](https://docjlm.github.io/llm-from-zero/zh-cn/labs/checkpoint-observer#per-item)里，我们用三句中文考了考模型。分数用「损失」表示，数值越小，说明模型对后文的预测越准。

从第 3,000 步到第 143,000 步，三句话合起来的平均损失从 **4.06 降到 3.63**。但单看其中一句，损失却从 **4.20 升到 4.24**。如果你只看平均分，就会错过这次退步。

选一个你感兴趣的问题，横着读完一行。先看模型做了什么，再看论文用什么证据支持它，最后动手核对其中一步。

| 想弄懂的问题 | 模型专题 | 原文带读 | 动手实验 |
| --- | --- | --- | --- |
| 训练到哪一步，预测开始变化？ | [Pythia](https://docjlm.github.io/llm-from-zero/zh-cn/models/pythia) | [训练过程与对照](https://docjlm.github.io/llm-from-zero/zh-cn/papers/pythia) | [比较三个检查点](https://docjlm.github.io/llm-from-zero/zh-cn/labs/checkpoint-observer) |
| 在提示里多放一个例子，要花多少空间？ | [早期 GPT](https://docjlm.github.io/llm-from-zero/zh-cn/models/gpt-early) | [GPT-3](https://docjlm.github.io/llm-from-zero/zh-cn/papers/gpt-3) | [计算提示预算](https://docjlm.github.io/llm-from-zero/zh-cn/labs/gpt-early) |
| 怎样把一条原则变成训练信号？ | [Claude](https://docjlm.github.io/llm-from-zero/zh-cn/models/claude-constitutional) | [宪法式 AI](https://docjlm.github.io/llm-from-zero/zh-cn/papers/claude-constitutional) | [更新两个奖励分数](https://docjlm.github.io/llm-from-zero/zh-cn/labs/constitutional-feedback) |
| 每次只用部分专家，模型为什么仍然很大？ | [DeepSeek-V3](https://docjlm.github.io/llm-from-zero/zh-cn/models/deepseek-v3) | [效率数据](https://docjlm.github.io/llm-from-zero/zh-cn/papers/deepseek-v3) | [核对路由和缓存](https://docjlm.github.io/llm-from-zero/zh-cn/labs/deepseek-mechanisms) |
| 多试几次，怎样算答对？ | [Qwen3](https://docjlm.github.io/llm-from-zero/zh-cn/models/qwen3) | [评测条件](https://docjlm.github.io/llm-from-zero/zh-cn/papers/qwen3) | [枚举候选答案](https://docjlm.github.io/llm-from-zero/zh-cn/labs/qwen3) |
| 优化器怎样决定矩阵更新的方向？ | [Kimi K2](https://docjlm.github.io/llm-from-zero/zh-cn/models/kimi-k2) | [训练稳定性](https://docjlm.github.io/llm-from-zero/zh-cn/papers/kimi-k2) | [复算 Muon 更新](https://docjlm.github.io/llm-from-zero/zh-cn/labs/kimi-k2) |
| 长上下文怎样节省缓存？ | [MiMo-V2-Flash](https://docjlm.github.io/llm-from-zero/zh-cn/models/mimo-v2-flash) | [速度与实验条件](https://docjlm.github.io/llm-from-zero/zh-cn/papers/mimo-v2-flash) | [用三个 token 算注意力](https://docjlm.github.io/llm-from-zero/zh-cn/labs/mimo-v2-flash) |

[全部模型专题](https://docjlm.github.io/llm-from-zero/zh-cn/models/) · [全部论文与博客带读](https://docjlm.github.io/llm-from-zero/zh-cn/papers/) · [全部实验](https://docjlm.github.io/llm-from-zero/zh-cn/labs/)

## 🛠️ 用一个项目检验自己

| 综合项目 | 最后交出什么 |
| --- | --- |
| [从原始短文训练小语言模型](https://docjlm.github.io/llm-from-zero/zh-cn/course/17-independent-research/small-language-model-project) | 一套支持断点续训的[训练代码与记录](https://docjlm.github.io/llm-from-zero/zh-cn/labs/small-lm-project)，附数据划分、损失和生成样例。 |
| [改进模型的一项能力](https://docjlm.github.io/llm-from-zero/zh-cn/course/17-independent-research/capability-improvement-project) | 一份[对照报告](https://docjlm.github.io/llm-from-zero/zh-cn/labs/capability-project)，同时列出新题进步、旧题退步和额外开销。 |
| [让学习助手读懂新材料](https://docjlm.github.io/llm-from-zero/zh-cn/course/17-independent-research/assistant-research-project) | 一组[可以回查的回答](https://docjlm.github.io/llm-from-zero/zh-cn/labs/assistant-research)，逐句指出依据来自哪份材料，哪些问题证据不足。 |

## 💻 本地阅读与实验

只想跑一个实验时，去[实验手册](https://docjlm.github.io/llm-from-zero/zh-cn/labs/)按编号找下载包即可。204 个实验中，117 个有独立实验页，87 个随课讲解。单卡与多卡实验会列出所需资源和验证步骤，已运行的结果与实验方案分开标注。完整仓库包含实验产物和研究记录，体积较大，初学时无需克隆。

已有完整源码，想在本地启动网站？准备 Node.js 20.19+ 或 22.12 及以上版本，在项目根目录执行以下命令。

```sh
npm ci
npm run dev
```

[本地使用指南](LOCAL_GUIDE.md) · [实验源码](labs/) · [文件与许可查找表](docs/public/notices/experiment-packages.txt) · [版本与附件](https://github.com/DocJlm/llm-from-zero/releases/tag/v1.0.0)

## 🤝 反馈与贡献

遇到看不懂的推导、失效的链接或跑不通的代码，欢迎[提交 Issue](https://github.com/DocJlm/llm-from-zero/issues/new)。请附上**页面链接、卡住的那一步、你预期看到什么和实际看到了什么**。涉及代码时，补上运行命令和报错，记得删去密钥、账号和私人路径。

想改进教材，可以从修正一个例子、补一道练习或复现一项实验开始。正文位于 [docs/zh-cn](docs/zh-cn/)，交互组件位于 [docs/.vitepress/theme](docs/.vitepress/theme/)。修改前可先看[本地构建与测试说明](LOCAL_GUIDE.md)。

## 🙏 致谢与许可

感谢 Datawhale 社区的 [easy-vibe](https://github.com/datawhalechina/easy-vibe) 项目。本站在其部分源码基础上改造了阅读界面和交互组件，课程、案例与实验由本项目独立组织。本项目与 Datawhale 及所讨论的模型团队没有官方隶属或背书关系。

教程、原创图文及网站改编部分采用 [CC BY-NC-SA 4.0](LICENSE.md) 许可。第三方代码、数据、论文和模型各自适用原许可，详见[来源与修改说明](THIRD_PARTY_NOTICES.md)。

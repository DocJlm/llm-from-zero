# 语言模型与训练资料组：首批盘点与交接

盘点日期：2026-09-19。范围是用户指定的十个 Datawhale 仓库。文件清单和固定 commit 见 `research/manifests/datawhalechina--*.json`；本批仅修改本组十个清单、`.references` 下对应快照及本目录 `language-*`。

本批完成 **15 篇独立技术正文的全文阅读**，另读 Happy-LLM 前言和环境说明。15 篇来自 llms-from-scratch-cn：第1章1.0；第2章2.1—2.8；第3章3.1—3.6。Notebook 的 markdown 与教学 code 单元均逐个读完；不是运行Notebook，也未视觉检查插图。每篇有具体知识点、表达观察和疑点，记录在 `language-batch01.jsonl`。此范围远未完成十库全量阅读。

## 获取与正文盘点

工具选择的 1,518 个文本/许可文件已全部下载，无失败；这不是完整仓库克隆。下表是扩展名为 md/mdx/ipynb/rst/qmd/py/pdf 的盘点，合计 1,521 个条目，其中 PDF 仅有清单、尚未下载。requirements、shell脚本、JSON配置及图片不在当前获取脚本默认选择中，后续配套实验审读须补取。

| 仓库 | 固定commit前缀 | 文本及PDF条目 | 正文范围与当前缺口 |
|---|---|---:|---|
| happy-llm | 1e0b3a1e6f89 | 82 | 8章主线、Extra-Chapter补充与配套代码。第八章是远端PyTRIO训练，不得把本地CPU要求解释为CPU完成训练。6.4文件名带WIP，仍需读其实际边界。只读前言/环境说明，技术正文未读。 |
| so-large-lm | 2fe3caf27bc9 | 20 | docs/content 14个主章，加工具篇与探索篇；侧栏已核对，涵盖能力、架构、数据、训练、adaptation、分布式、有害性、法律、环境与Agent。无独立Python/Notebook，不代表无技术深度；正文待读。 |
| llm-preview | b0ad2d1dd2bf | 5 | 四个Notebook是主正文：介绍环境、使用、提示词、微调。README定位已有Python基础的理工科读者。配套视频是外部来源，未观看；不能标成课程全部已读。 |
| base-llm | b46efecd456c | 187 | docs各章、C2—C20配套实现，含NLP基础、BERT/GPT/T5、Llama/MoE、任务实验、微调、部署、安全、多模态。69.5MB测试版PDF未获取，是否为正文汇编待比对。12个零字节文件是包初始化，不能误记为缺章。 |
| llms-from-scratch-cn | 0c6bdb805bfc | 195 | Translated_Book译稿、Codes主章/练习/bonus、Model_Architecture_Discussions架构拆解是三个不同资料区，不能只读译稿就算整库。首批实际完成15篇译稿正文；配套习题答案和独立代码仍待读。 |
| tiny-universe | a5ae08d56bbe | 76 | TinyTransformer、TinyLLM、RAG、Agent、Eval、GraphRAG、IMGRAG、Diffusion、Qwen博客、CDDRS等。TinyIMGRAG内置CLIP第三方镜像，区分自编讲解与第三方代码。 |
| code-your-own-llm | 9184e70e7419 | 27 | README明确Alpha不完整。第1、2、3、5、8、9章及RTX5090报告有内容；分词、预训练、中期训练、推理、评测、安全六章是零字节，附录README也是空白。不要将这些章节算作已阅读或可用技术来源。上游AGENTS.md仅作元数据，不是本项目指令。 |
| diy-llm | 3afe8d388316 | 166 | 中英文讲义、CS336作业1—5及评测作业6、作业实现和tests；有11个PDF路径（其中中英目录MoE PDF完全重复），PDF需获取/抽取。中文/英文讲义是翻译候选，不能仅凭文件名直接全盘去重。 |
| llm-algo-leetcode | 518cc451c51a | 744 | 先修26条、硬件系统39、PyTorch算法101、Triton21、CUDA系统24、CUDA/Rust1、topic_discussion117、docs372，另有工具/学习组织资料。docs是源内容镜像但存在相对链接等差异，已记录路径候选映射；Notebook内容与docs生成页也需检查，不能把372个docs全部算新增正文。 |
| post-training-of-llms | caeb066fb13f | 19 | SFT→DPO→在线RL的中译课程。理论Markdown、实践Notebook和部分导出Markdown并存；helper.py两份完全相同。docs/README.md仅1字节，导航占位不算正文。实践md与Notebook的语义去重待核实。 |

`language-inventory.json`记录每个条目的初步类别、字节数、Notebook单元数量、下载状态和精确重复映射。分类主要由路径/扩展名/大小得到，明确是**候选分类**，不是正文审读结论。`language-inventory.py`是本项目自写的盘点脚本，没有运行上游脚本。

## 重复与范围边界

- 十库范围内共有92个非空条目的 Git blob 与更早条目完全相同，已逐一留映射；即便完全相同，也没有假装已读其代表文本。
- happy-llm `Extra-Chapter/CDDRS/readme.md` 与 tiny-universe `content/CDDRS/readme.md` 完全相同。tiny-universe另有 `CDDRS.md`，需单独比较，不能一并略过。
- base-llm的Llama2/MoE共用attention、norm、rope，NER训练/部署共用tokenizer和file_io；重复源码可读代表项，差异模块要单独读。
- llms-from-scratch-cn第4章4.2双文件、4.6双文件精确重复。4.1两个同大小文件的blob不同，不能仅按大小判重复；后续对照文字与Notebook元数据。
- diy-llm中文/英文若干代码、FlashAttention Notebook、MoE PDF精确重复；其他译文只标翻译候选，先读中文并核对英文是否有增补。
- llm-algo-leetcode已静态读 `tools/check_source_docs_mirror.py`，脚本说明docs镜像关系，但脚本只检测文件是否存在，**不证明正文相同**。本项目仅生成候选映射与blob精确比对，未执行该上游脚本。
- post-training-of-llms的DPO实践md/Notebook与在线RL对应资料需提取单元后做正文比对。当前保留全部阅读队列，未擅自排除。

## 首批对本项目写作最有用的发现

1. 从分词器失败例子引出新机制：先让陌生词触发KeyError，再展示UNK丢信息，最后引出字节级BPE。比一开始列术语更容易学会。
2. Attention沿用同一个小矩阵：手算一个点积→单query→全矩阵→可训练QKV→因果mask→多头。所有中间形状和数值可在页面内展示。
3. 不能照抄译稿：本批发现endoftext误译、正则输出与代码不符、截断输出、位置编码变量拼写错误、多个GPT历史结论被泛称为全部GPT等。具体位置逐篇记录。
4. 新手版须解释两个易混项：参数权重与动态注意力权重；每头维度与总隐藏维度。两者都是源码接口变化时真正会卡住读者的点。
5. 本项目应补中文分词、Unicode多字节边界、分词器无损往返、切窗前划分数据、防止未来信息泄漏、padding和因果mask组合等可验证例子。

## 下一批明确队列

机器队列见 `language-remaining-queue.json`，包括尚未完成的正文、配套代码和PDF，精确重复保留映射。建议下一批先完成 llms-from-scratch-cn 第2—3章主Notebook及练习答案，验证译稿与原代码差异，再读第4—5章模型与预训练；随后进入happy-llm原理与手写实现。其他仓库按照知识依赖持续通读。

未完成：十库其余正文、练习答案、上游图片视觉核对、PDF获取与阅读、近似镜像与译文去重、配套txt/json/yaml/sh文件审读、代码执行验证。没有修改网站、实验代码或部署配置，没有创建公开仓库或站点。

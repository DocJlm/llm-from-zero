# 语言组第三批交接

本批实际阅读全文/完整 Notebook 源单元及配套代码 40 份，记在 language-batch03a 至 03d：32 条 full_text_read、4 条 duplicate、4 条 non_tutorial。为完成后训练仓库的范围确认，另补读 6 份入口/依赖，记在 03e：2 条 full_text_read（依赖清单）、2 条 duplicate、2 条 non_tutorial。这些数字是文件记录数，不代表 46 篇独立教程。

累计 89 条记录：71 条 full_text_read、7 条 duplicate、11 条 non_tutorial。full_text_read 中包含前言/环境、配套代码、章末复习和依赖文件，不能直接宣称 71 篇独立长文。所有记录说明了阅读范围；没有执行上游代码或实际训练。

## 本批覆盖

- llms-from-scratch-cn：第 5 章完整英文 Notebook（包括翻译稿缺少的保存/加载和 GPT-2 权重导入）、训练/生成/下载独立脚本、Hugging Face 导入、Gutenberg 数据与预训练、调参脚本和它们的累积依赖代码；补齐第 1—3 章入口/总结。
- welcome.ipynb 并非空欢迎页：内含 1.0—1.4。1.0—1.2 与独立文件重叠，1.3/1.4 正文只在合并页；已记录段落重叠，未把缺少独立文件说成缺失教程。
- post-training-of-llms：本快照全部 19 个 md/ipynb/py 文件已实际阅读或检查为空/元数据；另补取并读完 3 个 requirements.txt，核对 Git blob SHA。理论、SFT/DPO/GRPO Notebook、辅助函数和 Markdown 实践均已覆盖。图像尚未视觉核验、外链原课程/数据和模型原文没有因此被算已读。
- happy-llm：第一章 NLP 基础概念全部 269 行分两页完成，连同例子、伪代码和参考文献。

## 影响课程制作的发现

1. 训练实验不能只检查损失下降。Gutenberg 的 max_size_mb 命令行参数没有传入实际函数；检查点条件写成非零余数，且检查位置在文件末；超参数搜索把 num_batches 写成 num_iters。只有模型权重的保存不构成精确恢复训练。
2. 权重加载需验证 logits/张量对应关系，不能只看同一句生成文字。GPT 导入代码存在设备不一致、1558/1558M键不一致和 top-k 阈值广播等静态问题；复制两份参数不等于 weight tying。
3. 后训练教材的实验归因需要修正。中文 SFT 页将官方 Qwen3-0.6B 成品载入“After SFT”位置，与原实验权重不同；DPO/GRPO 默认展示预先训练的 Qwen，而本次课堂训练用 SmolLM2。新教程必须对每张结果表指明训练模型、引用来源与配置。
4. DPO 的替换姓名例子可能产生 chosen==rejected；map 后又被另一数据集覆盖；生成和训练的 system prompt 不同。应先检查偏好对有效性，再讨论 loss。
5. GRPO 的小样本/全零奖励情况很有教学价值，但应同时观察组内奖励方差、优势和梯度。5 题从 1 题正确到 2 题正确并不能支持能力提升；原 Markdown 另报告 20 题反向变化，值得保留这种诚实的失败记录方式。
6. happy-llm 的输入输出例子清楚，适合借鉴。需纠正 Word2Vec 能处理未见词、CBOW 输出目标词向量、SentencePiece与算法并列、ELMo首次预训练等说法。

## 检查结果

全部 JSONL 可解析，repository/path 存在于固定提交 manifest，commit 一致，无重复键，具体笔记字段齐全。对 GRPO Lesson_7 的代码 cell 做 AST 静态解析，确认 cell 18/27 漏逗号导致语法错误。两个后训练 helper.py 逐文阅读后按字节验证相同。三个 requirements 已与 Git blob SHA 对照，未安装依赖。

注意：配套 requirements 实际固定 TRL 0.14.0 等版本，Notebook 中未列版本不等于仓库没有固定依赖；03c 对应笔记已订正。模型/数据 revision 和间接依赖仍未完整锁定。

## 后续队列

language-inventory.json 与 language-remaining-queue.json 已刷新，保留未读状态。该机械盘点主要统计 md/ipynb/py/pdf，3 份补读 requirements 的状态保存在 JSONL/manifest，未纳入该盘点分母。

下一批：llms-from-scratch-cn 第 6—7 章主 Notebook/习题/训练与评测代码，以及 DPO bonus；happy-llm 第二章 Transformer 至训练主线。之后仍需 base-llm、diy-llm、tiny-universe、so-large-lm、llm-preview、code-your-own-llm、llm-algo-leetcode 的系统正文。当前不能声称全组通读完成。12 份 PDF 和图像/外链仍有明确缺口。

未修改站点正文、实验工程或部署。

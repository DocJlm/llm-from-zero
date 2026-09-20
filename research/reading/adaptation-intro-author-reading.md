# 1001 作者实际阅读与取舍

日期：2026-09-20。作者 `/root/olmo_lab_review/llama2_appendix`。这是新候选 `sft-drafts/choosing-adaptation.md` 的来源与衔接记录，不把合作代理全文阅读量计为本人阅读量。

## 与已有课程衔接

以下 5 章本轮全文阅读，包含代码、表格、练习与解答；未执行旧实验，也未改旧文件。

|文件|本章取舍|
|---|---|
|`docs/zh-cn/course/07-first-training/from-documents-to-training.md`|沿用同一原创列表笔记；此前从随机参数训练，而本章从已有权重开始。不复制训练循环、词表建立或恢复教程。|
|`docs/zh-cn/course/07-first-training/reading-training-results.md`|承认原模型能复述并不等于会回答列表题；本章要求任务质量和格式/引用分开评，不重述旧日志。|
|`docs/zh-cn/course/07-first-training/designing-controlled-experiments.md`|沿用独立划分、来源组与开发集角色；不把已经看过的材料称最终测试。|
|`docs/zh-cn/course/07-first-training/moving-training-to-gpu.md`|沿用精度与四份参数形状张量的条件预算；1001 不重新讲 AMP、计时、恢复。|
|`docs/zh-cn/course/08-data-pretraining/continued-pretraining.md`|已有新旧域实训及重放数据；这里只引出“选择适配路线”和保留任务，避免再造一次同类训练。|

## 合作研究实际采用范围

- `instruction-tuning-primary-instructgpt.md`：全文读。它由父代理全文读固定论文后形成，本人没有重读 68 页。采用 SFT 示范、比较数据、奖励/PPO阶段分离；不采用未公开的逐 token mask 作为配方。
- `instruction-tuning-primary-lima.md`：全文读。本人没有重读 15 页。采用已有 65B、1000 条整理示范、假设不等于普遍定理、轮次不等于独立样例。没有引用摘要中的 43% 或将 7B 数据量消融挪到 65B。
- `domain-adaptation-primary-notes.md` 与 `domain-adaptation-primary-handoff.md`：全文读；父代理 19 页正文/附录阅读及 28 个官方文件研究是协作成果。本章采用第 1—3 节的 DAPT/TAPT/监督训练区别和 train-only 边界；不将其 MLM/分类效果外推现代 causal 聊天。
- `adaptation-primary-lora.md`：只读前 80 行，包括低秩增量/冻结原权重、需要基座前向及相关反传的解释；没有把该笔记的全文论文阅读声明算作本人阅读。为名称引入另回核原 p4。
- `sft-drafts/chat-templates-and-labels.md`：本轮只读前 58 行确认候选 id/part/衔接；此前本人有独立全稿审校包，保持其冻结状态。本章不引用 1002 尚未正式接入的正文路径。
- 查阅 LoRA acquisition manifest 前 58 行只定位版本和原页；文件索引/摘要/哈希验证均不记为论文全文阅读。

## 本轮亲自回核的固定原页

下表每个 TXT 页均全文阅读。页码为 PDF 物理页，未列出的原页本轮未读；4 篇共 **10 个文本页、3 个整页 PNG**。表中标“无”表示未在本轮查看该页 PNG，不表示论文没有图表。

|原文版本与路径|页|实际图像|具体采用或排除|
|---|---:|---|---|
|InstructGPT `instructgpt-v1`，2203.02155v1|3|整页 PNG|图 2 三段流程与数据箭头核对。没有把 1.3B 对 175B 人类偏好结果写成通用能力超越，也未取 RLHF 退化当 SFT 独立实测。|
|同上|5|无|本页是相关工作和行为干预语境，不是 SFT 实现定义；查页后转 p6。没有把其引文自动计为已读。|
|同上|6|无|第 3.1 节：示范 SFT、比较 RM、PPO。API 数据/用户划分是该历史协议，不照搬为本书原始数据。|
|LIMA `lima-v1`，2305.11206v1|1|无|65B 已有底座 + 1000 示范 + 无 RM/RL；摘要观点为待检验研究结论，不作“所有知识只能预训练获得”定理。|
|同上|2|无|第 2 节明确 Superficial Alignment Hypothesis。表 1 仅阅读文字，不引用长度统计、43% 等未经本轮原图检查的数表。|
|同上|4|无|第 3 节 EOT、15 epochs、开发选择 5—10 epoch 等条件。正文只采用底座/样例和轮次与选择的区别，不称完整 token mask 已公开。|
|Don't Stop Pretraining `dont-stop-acl2020`，ACL正式版|1|无|DAPT/TAPT 问题和任务/领域分布；不复刻图 1。|
|同上|2|无|RoBERTa MLM 编码器与下游监督训练；领域材料不是聊天回答标签。|
|同上|5|整页 PNG|第 4 节 TAPT 使用 unlabeled training set 与 MLM，检查 OCR 表 4 混排。没有把表 4 原始评论引入原创教程。|
|LoRA `lora-v2`，2106.09685v2|4|整页 PNG|第 4.1 节冻结 W0 与新增 BA；式 3/缩放和表 1 条件核对。只引入方法定义，不引用延迟/显存倍率或最优 rank。|

路径前缀分别是 `.references/instruction-tuning-primary/`、`.references/domain-adaptation-primary/`、`.references/adaptation-primary/`。原 PDF：

- InstructGPT：`2203.02155v1.pdf`，SHA256 `c1984bb50a5b90fddb895fdc3a0f72e5bc977148c9f63ef6040cbe7a3e1f0d98`。
- LIMA：`2305.11206v1.pdf`，SHA256 `759ddebaa24a03ee772a70d3a0ecc546f53310f209de0f8f6052a3dddb289144`。
- DAPT/TAPT：`2020.acl-main.740.pdf`，SHA256 `0b6eefb84456ba7ee0b5280ca8bf11be431dd6dc40329bb95fb419a153da214d`。
- LoRA：`source.pdf`，SHA256 `e9a0d3128767db616085dc0f4e6e455e672e89af823e8ed1282793682787395a`。

使用 web 访问了三个固定论文入口：2203.02155v1、2305.11206v1 与 ACL Anthology 正式页，确认链接与版本可达；这不是全文研究。没有新下载论文/权重/数据，不运行任何上游训练代码。

## 原创讲解与假设

- 四种材料去向与提示串、检索诊断表、损失小数、120 样例计数、5 亿/15 亿参数字节数、6 练习是本章原创教学构造，不是论文实验或助手实测。
- 主公式是本书依据条件概率链式法则推导；默认回答含约定结束标记、全批有效回答 token 平均。它不代表任何论文未公布的完整训练实现。
- 两轴表用于区分监督目标与参数开放范围；没有宣称所有实现直接支持任意组合。
- RAG 此处明确固定生成模型，检索训练和与 SFT 组合另行讨论；不武断定义所有 RAG 都不训练。
- 知识/行为可能共同被同一监督影响。LIMA 为研究假设与已有底座的历史例证，不能代证小模型只靠少量示范获得所有能力。
- 设备段只列原始张量字节，未给具体 GPU 可行性、速度或峰值；模型质量判断必须有开发与保留任务。

## 实际核验

`research/adaptation-intro-check.py` 执行正文 2 个标准库 Python 块；通过 17 项原始概率/不同分母/长度权重/预算/资源/6题结构/已有内链检查。未训练模型、未改动任何原数据或旧运行。报告 `adaptation-intro-checks.json`。

`research/adaptation-intro-math.mjs` 用已安装 KaTeX 严格语法检查 6 个块公式、40 个行内公式，另查裸 quad/qquad 与 6 个答案结构；报告 `adaptation-intro-math.json`。这是局部作者核验，网站构建、排版和独立编辑审校由 root 后续完成。

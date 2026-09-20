# SmolLM 家族：一手研究范围与检查点

日期：2026-09-19。执行者：read_foundations。仅覆盖文字模型 SmolLM / SmolLM2 / SmolLM3；SmolVLM 不在本批范围。

## 交付与写入范围

正式正文目标为 `docs/zh-cn/models/smollm.md` 与 `docs/zh-cn/papers/smollm-training.md`。先完成真实阅读台账、证据表和配套配置核对，再写原创教学解释。缩小实验优先作为正文中的完整设计/可运行小计算，若需要新 labs 路径先与 root 协调。

上游缓存经 root 明确同意放在 `.references/smollm-primary/`，不提交。现有代码快照 `.references/huggingface/smollm/`，对应 `huggingface/smollm@2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7`；只读，不改共享 manifest。

## 已固定的一手版本

| 来源 | 版本/定位 | 获取与阅读状态 |
|---|---|---|
| SmolLM 代码 | `2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7` | root 之前获取；本批已全文读根 README、text/README；11份主预训练YAML、pretraining与finetuning README及train.py已读；其他源码待读 |
| SmolLM2 论文 | arXiv:2502.02737v1，2025-02-04，24 页 | 本批已读全部 24 页文字（含参考文献及附录）；已实际查看全部 7 张图与所有 11 个表所在 14 页 |
| SmolLM / SmolLM3 官方博客 | huggingface/blog@`e59fe9267cd24ecf0fe431eb7a38ec933789cc38` | 两篇全文及相关34张图已查看（SmolLM3巨幅总图为概览，核心子图独立查看），细节见博客配置笔记 |
| Smol Training Playbook | HuggingFaceTB Space@`179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9`，API lastModified 2026-07-28 | article.mdx 485045 字节、5807 行已获取；5807行正文已分段全文读，21张静态图与官方PDF中113个图像已实际查看；交互仅默认导出状态，附加参考文献与失败面板保留缺口 |
| 官方模型卡与配置 | 14 个 base/instruct 仓库，各自 commit 见缓存 source-index.json | 14份config已全文读；README/tokenizer_config尚未读 |
| 官方模型名称盘点 | HF API author=HuggingFaceTB, search=SmolLM，2026-09-19 | 数据入口盘点；另发现 SmolLM2-1.7B-Instruct-16k 与 SFT-only 权重，需要核对是否进入关键演进 |

GitHub REST API 获取 blog commit 时遇到公共 API 403 rate-limit；随后用只读 `git ls-remote https://github.com/huggingface/blog.git HEAD` 成功获得 commit，再从固定 raw URL 下载。没有借此宣称博客正文已读。

## 下一步顺序

1. 读完 SmolLM 2024 官方博客、SmolLM3 2025 官方博客，实际查看所引用图表。
2. 通读并核对各规模模型卡、架构 config、chat template；补充官方 16k/SFT-only 分支资料。记录参数量、KV 头数、tie embeddings、RoPE、上下文训练/推理外推的区别。
3. 读 SmolLM1/2/3 预训练 YAML 与 README、评测 README/tasks；跟踪后训练明确依赖的 alignment-handbook 配方并固定版本。按需读数据生成/分类源码，读过才记状态。
4. 按 Playbook 5807 行逐段阅读，当前仅有索引。重点覆盖消融与基线、架构/超参、数据配方、训练故障与续训、后训练、算力/吞吐核算；图与嵌入材料单独登记实际查看范围。不得把旧搜索索引中的 TODO 或过期版本当当前正文。
5. 建立设计—数据—后训练—size—算力证据矩阵，对互相矛盾的来源做明确核查，不直接抄营销总括。
6. 写两篇完整正文，设计低资源可复核实验，运行适当的小计算；正文与研究记录分别说明作者报告、计算估计、实际小实验。

## 不进行的执行

不下载模型权重进行大规模训练，不租 GPU，不调用付费 API，不运行上游数据生成管线，不公开半成品。代码读取与配置算术不等于已经复现训练效果。

补充缓存：alignment-handbook@fedd1bb5a73d28a6899c3c3f19ac996255a8c31e 已获取18份配方/源码文件，9份SmolLM2/3 README与YAML已全文读，实际训练脚本/src尚未读；nanotron smollm3分支已核SHA bc1f5a612e9546ba19512130b13ec94b5f8609d2，尚未获取读取。

2026-09-19检查点：Playbook正文与图像核查已落盘；下面的“下一步顺序”为初始路线，前1、4项已完成。当前继续14组模型卡/chat template、必要源码，随后制作证据矩阵及两篇正文。

## 本批交接检查点

两篇完整正文已写：models/smollm.md与papers/smollm-training.md。证据矩阵已写research/model-smollm-evidence.md。此前“下一步”中的模型卡/核心代码与写作工作已经完成；其余边界以证据矩阵末节为准，未标全家族所有资料已读。Python3.12.10执行三个原创代码块，四个参数总数与Hub元数据一致，KV比例/预算守恒与输入边界通过；60个内联/展示公式通过KaTeX0.18.1解析；本地内链/元数据通过。未运行模型训练和发布benchmark。交根代理统一构建/浏览器验收，无共享配置改动。

# 1112 实际阅读范围

2026-09-20。阶段记录，可在本章写作中追加；没有把链接、索引、他人笔记或旧审校算作本轮原论文通读。

## 本轮已完整阅读

- `research/curriculum-reinforcement.md`：完整本编方案。教学观察：有限机制校验、奖励可信度、覆盖面和可用模型是不同层级，1112 应把前三章证据串联而非扩大训练预算。
- `docs/zh-cn/course/11-reinforcement/answer-verifiers.md`：当前完整 518 行，含 12 节与六题。教学观察：格式可用与终答正确、步骤正确分开；未知输出不当数学错误证明；36 固定诊断例不能变成模型准确率。
- `docs/zh-cn/course/11-reinforcement/test-time-compute.md`：当前完整 550 行，含六题。教学观察：固定池覆盖、具体选择策略、部署成本分开；重复子集不增加模型训练次数；选择器和 pilot 成本不能隐去。
- `docs/zh-cn/course/10-finetuning/checking-retained-abilities.md`：完整 448 行。教学观察：本章已有配对、知识组相关、三类随机性、单侧置信界、选模与保留消融，1112 引用而不重复完整基础教程。
- `research/reading/retention-review-statistical-check.md`、`retention-review-design.md`：完整。前者是他人标准库复算记录，不是本轮执行；1010 的小样本置信界不能直接套 Lab65 同源改写题。
- `research/reading/testtime-course-chapter-source-scope.json`：完整来源范围表。这里只读了作者范围记录，不表示本轮重读所列原页。
- `research/reading/math-foundations-evaluation-notes.md`：完整。原有划分和校准教学足够承接本章，暂不增加新的库和统计实验。

## 继承的真实阅读与后续来源

本代理在此前有界审校中已完整读过 Lab63 实现/保存包、Lab64 六源码/保存包、1108 Lab65 固定设计和恢复合同、1109 章节及其部分来源。那些实际范围和限制分别保留在 `verifier-independent-*`、`testtime-independent-*`、`rl-training-independent-*`、`reasoning-pipeline-independent-*`；本轮不会将这些旧范围计作新增实验或新增原文通读。

本轮刚用检索定位 R1 奖励劫持相关笔记，尚未在此记录中宣称新增原页阅读。后续若采用原图观察，会定点核相应保存页并注明页码。Lab65 实际训练结果尚未接收；只有设计预审，不能从设计推测结果。

## 执行与边界

截至本阶段只有文件读取和文字检索；没有执行模型、训练、FD、作者 CLI、保存验证器或新统计模拟。新原创算术若需要，按提纲最多六组、一次标准库固定输入核算，并单独保存输入/输出和真实运行范围。最终交接另绑定章节、所采用来源与报告的实际 SHA-256。

## 完稿时追加的真实范围

1. **既有研究笔记全文读取**：`r1-primary-teaching-notes.md`、`process-verifier-primary-notes.md`、`testtime-primary-self-consistency-notes.md`。这些笔记中的论文全文阅读属于原作者/原回合；本章继承其范围，不登记为自己在本轮重读完整论文。
2. **一手来源定点复核**：`.references/r1-primary/arxiv-v2/page-036.txt`全文、同页PNG全页实际查看，核图6轴、图例和奖励总体上升/Codeforces pass@1后期下降；`page-040.txt`全文，核去污染限制、温度/采样次数与pass@1的不同角色。只直接新读这两页TXT和一张PNG，不为本章数字从图上另作像素拟合，不宣称新读86页全文。没有新增网页搜索、其他论文全文或原文复现。
3. **Lab65交接与README全文**：`rl-training-course-numerical-handoff.json`、`labs/65-small-reward-training/README.md`。交接身份为SHA `af0b9295852039a8d6a6631217fcda87db016dec195caa2b5f9c10f4bd1881fa`。数值角色是已完成的一次主训练及一次有界恢复核查，不是本章重新执行。
4. **Lab65报告结构化有限读取**：`main/report.json`读取顶层身份/状态、24条更新摘要、第一更新检查、4个验证汇总（NTFC、内容/EOS和NLL、两个复制分项）、12个rollout的保存长度/停止与优势计数；`checks/final-report.json`读取12组保存检查、选择、单一测试模型及原样输出、三进程成本；`selection-before-test.json`全文。开始曾尝试直接输出大报告而被工具截断，那次输出不计全文阅读，随后以有界字段读取和保存检查补齐实际采用内容。没有全文人工审计1.7MB的重复概率/随机数数组，也没有重跑12组检查。
5. **本轮未完整重审Lab65源码**：此前完成设计与复用接口审校；现行688行源码完整审阅由root执行，本章只采用保存结果，不将root的阅读冒称自己的新源码全文审计。不加载任何`.pt`、不导入PyTorch或Lab模块。

教学采用边界：Lab65有奖励信号、实际更新与精确恢复，但验证正确数四次均6/16且NLL变差，选择起点；复制起点本就2/6，不造新遗忘叙述。最后只有去重的一份起点权重测试，不能声称RL最后权重已得到独立测试对照。正式采样无截断，结构检查中的人工截断例不混为训练日志。

## 唯一一次标准库调用

已执行：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/reasoning-evaluation-course-check.py --output research/reading/reasoning-evaluation-course-check-v1.json
```

退出码0。脚本仅使用标准库，六组固定假设分别是奖励拆分/独立的采样混合、四状态分母、三种KL归约、四个指定等可能选择结果、20题配对计数、生成/评分数量。第四组是四个纸面状态求均值，不是随机模拟。另只读核所采用的四项Lab65产物SHA及原报告有限字段关系，读取已存在结果并未执行生成器/训练器/保存验证器。

同时检查八节、六个折叠答案、13个展示公式块与65个行内公式的定界符及七个正文内链。1108/1111路径由root明确分配，将并行接入；本轮未运行KaTeX/VitePress构建或浏览器。公式定界符检查不是网站渲染验收。

正文候选身份和采用来源实际字节/SHA均写入该检查JSON。没有新置信区间、模型质量显著性结论、额外训练、抽样或故障实验；一次结果没有因不提升而重试。原Lab65冻结文件、docs、Git均未修改。

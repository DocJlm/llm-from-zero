# GLM-5原报告、固定发布物与Lab131

2026-10-22，父提交`1a771d237d5b0590cd373293a6d600d9a97f4e01`。Goal active，私有持续备份。本批完成原文研究、两份候选稿与原创标量实验；没有新增正式网页。目录仍180课程/24模型/36带读/41实验/1资源=282内容，加7导航共289。

## 实际阅读范围

[2602.15763v2](https://arxiv.org/abs/2602.15763v2)为2026-02-24版本，40页印刷文字全部读，含63条参考、贡献者名单与附录打印的提示；26页PNG实际查看，覆盖13幅编号图和13张表。图3细小榜单只核标题、范围和作者强调的排名，不把全部榜单底层数据记成逐条核验。附录的React画图任务、用户模拟器提示均是参考资料，未变成本项目指令。

26个来源对象HTTP200，149个缓存文件及SHA在[缓存清单](../glm5-primary-v1/cache-inventory.json)。获取manifest中的not_read是历史状态，最终读态以[40页台账](glm5-primary-pages-v1.jsonl)与[24条文件记录](glm5-primary-files-v1.jsonl)为准。文件分布：7全文、2已读锚点加完整diff、1完整结构差异、3指定区段、5字节重复、6选择元数据。不是26个来源全部通读。

版本：GLM-5仓库`83c03d317378f86f0a012f7c4cd48b6243c7e69b`；普通模型`c183ef8c61faee82855eca1ed9bb3a9a7ce3b0b2`；FP8模型`4f96cc5eec29dcee5d6ded54f7ffe889438f9516`；slime`18868a79b0b083a093798a94ed0f8cb4f71b9c14`（十月22日，晚于报告）。slime只读损失相关区段及两份测试，未审完整训练框架，也未运行上游代码。旧根README与GLM-V许可证分别SHA去重。FP8配置712个重复排除条目用完整结构归组核对，不把截断的大段输出记为逐行全文。

Datawhale self-llm旧三篇GLM-5.2文章仅对账，见[映射](../glm5-primary-v1/datawhale-reconciliation.json)。新增Datawhale全文信用0；三篇原有7+4+4图未审、5.2新结构与NVFP4作者运行缺口保留，二月报告不能覆盖后续分支。

## 会影响教学或实现的核查

- 78主层另1MTP受配置/表10支持，正文80未知；表QK192需结合配置nope192+rope64=256。索引topk2048、KV512+位置64与整体显存不是同一量。
- 图5各阶段相加28.57T，介绍28.5T为粗口径；warmup槽位2838528000与去重数据量分开。第6页印刷S/F串41字符（S21/F20），而实验底座写40层，保留差异。表3/6及Muon表都有局部退化，不宣传逐项无损。
- 第3节ρ为旧train/旧infer，PPO r为当前train/旧train；第4节直接当前/rollout，硬mask公式开区间、正文闭区间，不能混成PPO或CISPO。第15页中心化奖励平均恒0，不能当完整训练目标。
- Eq.3未写stopgrad，Eq.2蒸馏明确有。原创Lab131只演示数学区别，不断言作者真实训练错误。十月源码CISPO显式detach/clamp、REINFORCE与IS组合另有路径，无法补造二月配置。
- [官方topk文档](https://docs.pytorch.org/docs/2.14/generated/torch.topk.html)只读API主体，tie索引不保稳定；文档2.14与实际CPU运行2.9.1+cpu分开。冻结索引器不证明任意后端并列结果一致。
- TITO保存动作编号、概率与元数据；同文本不同分词不能贴旧概率。最旧版本差>τ丢；环境故障组超过一半才补齐，重复改变权重但不增加独立观察。
- CC-v2构建/全任务/检查项三个分母，220任务949项；CSR宏均74.8与图4一致，四构建宏均98.75与正文98.0缺权重解释。表9均值与Pass@5排序不同；SEM不是显著性检验。
- 图11浅4.7/深5，ToolCall-Badcase是60.8→95.8；badcase数据集名不代表错误率。初读会话摘要误反向已纠正，历史读态和过程保留。
- 模型卡ToolDecathlon38.0对论文39.2、Opus BrowseCM67.8对57.8保留版本差异；HLE text/fullset、Terminal原始/修订与执行器预算不能混比。p19HCM与附录discard-all描述未完全对齐。
- FP8不转712条混合精度组件，不是全模型FP8；tokenizer有媒体token名不等于文本模型支持多模态。模板内容列表只取text/string、arguments假定mapping、thinking两个开关分开。未运行Jinja/分词器。
- 代码Apache2.0、卡MIT、论文CC-BY4.0分别记录；HF两个inventory均无独立LICENSE。没有复制上游代码或论文图片到读者正文。

## 制作与验证边界

[模型稿](../glm5-primary-v1/model-candidate.md)和[带读稿](../glm5-primary-v1/paper-candidate.md)各8节6个展开答案；带读4公式。互链主线与[Lab131](../../labs/131-glm5-async-credit/README.md)。

CPU单次160个标量目标/反向/更新，120个非边界有限差分，40个边界规则检查；无随机采样。p=q=.1、A1反例同前向log(.1)，梯度+.9与−1.172326583694641。另有token对齐、最旧版本与补组例子。v1展示warning修到v2，结果SHA相同，原脚本/结果保留。[检查过程](../glm5-primary-v1/verification-history.md)记录失败与修复，不把修复前输出覆盖掉。

完整后续设计是4寄存器原创状态任务、2048键/1536-256-256分割、3SFT起点/9RL run，主采样上限41952条/10739712新token；3×2×1536=9216监督示范呈现另算。CPU固定批次→单GPU事件模拟→4GPU真异步，含DP分母、版本/动作元数据、工具幂等、恢复与费用边界。数据、模型训练器、GPU执行器均尚未实现，所有这些规模只是设计。

实际CLI、退出码、仓库外复跑、拒绝输入、SHA与Markdown/公式检查写入本批acceptance记录；本批不重跑全站271测试或网站build，因为无正式前端变更。旧GLM-V网页验收不重复计作本批成果。新代理0，B音频完整听核沿用用户确认。

## 剩余工作

本批两稿与Lab131接正式页面、交互、便携包及浏览器验收尚待下一批。GLM-5博客/部署recipes/完整后端/真实tokenizer运行未读或未执行；后续5.1/5.2/5.3与Bebop、IndexShare等未被本批覆盖。其他家族、多模态、Datawhale正文/Notebook练习/媒体、全书技术与阅读验收继续；完整首版前不公开、不启Pages、不标Goal complete。

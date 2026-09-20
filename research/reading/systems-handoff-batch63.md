# 第63批：参考答案全文与正文队列检查点

日期2026-09-19；hello-agents提交 b4aca1af44b7a492b4bfdec5aa100d556c65db54。

Extra-Chapter/Extra01-参考答案.md全部132417脱敏字符17段已读，问答1.1–6.10及文中留空/开放题均如实记录。台账systems-batch63-reference-answers.jsonl，75条具体知识口径/证据疑点；连续读点保存在systems-extra01-in-progress.md（已完整）。不声称本页提及论文已读，示例第一人称和AI回答也不当亲历实验。

更新后1501记录/547独立全文，2854已下载文件SHA通过。既有正文优先队列P1清空，但剩1595（P2=1096，P3=499）包含配套源码、数据、图像和需复核归类文件，不能宣称全部语料完读。

最直接的课程价值：先解释形状与概率再谈Attention/优化；Chinchilla过训练/欠训练术语在此页倒置；无位置Attention是置换等变而非不变；去FFN激活不使含softmax/norm的Transformer整体线性；奖励减参考KL不是PPO完整定义。RAG忠实证据不等于证据真实，固定judge也不保证稳定或无偏。上述为静态解释核查，后续章节取一手证据，不采信此页作方法定论。

评测末段建议将坏例同时加微调与评测集会泄漏；本书应拆出留出集。pass@k需有限n估计式与测试覆盖，不把一次至少成功一条当唯一完整协议。A/B、人工一致性、自动裁判和具身/软件对照均要明确前提。

MiMo-V2独立审校已单独完成，报告与算术证据在mimo-v2-independent-review.md、mimo-v2-independent-check-results.json；root已修12.9百分点和图8双轴对象说明，已复核修复。不改labs/docs/网站/正式report，不跑远程weights。继续本组剩余配套资料。

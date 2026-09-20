# InstructGPT / LIMA 原始研究交接

状态：本次有界研究完成，可用于第十编1001–1003及后续章节设计；尚未写入docs/labs，没有执行模型训练或产品质量复现，没有提交或部署。执行人 `/root/olmo_lab_review`，2026-09-20。原始PDF/页面/卡片保留在 `.references/instruction-tuning-primary/`，不得提交上游快照。

## 已读什么

| 原论文 | 固定版本 | 实际正文范围 | 视觉范围 | PDF SHA256 |
|---|---|---|---|---|
| Training language models to follow instructions with human feedback | 2203.02155v1 | 物理页1–68全文含参考文献与附录 | 50个包含图、表、界面、样例的页，全部相关图表核对 | c1984bb50a5b90fddb895fdc3a0f72e5bc977148c9f63ef6040cbe7a3e1f0d98 |
| LIMA: Less Is More for Alignment | 2305.11206v1 | 物理页1–15全文含附录A–E | 10个图表页，表1及图1–13全部核对 | 759ddebaa24a03ee772a70d3a0ecc546f53310f209de0f8f6052a3dddb289144 |

逐页实际观察见 `instruction-tuning-primary-ledger.md`。reading manifest记录每页TXT全读的具体1–N行、是否看过PNG、PDF/TXT/PNG身份，不以引用文献列表冒充被引论文通读。168个论文/页面文件加6个项目元数据/卡片文件，共174个获取身份逐一比对通过。

官方实现核查：

- InstructGPT固定repo commit `5c0534c78136809ab0118c5c1b74d159befa2467`，完整10项树、README 1–15行、model-card 1–79行。仅有2个Markdown、8份评测CSV；没有训练实现。CSV未读，Google Docs外链未另读，论文里的标注附录已读。模型卡说明当时部署API版本流程略不同，不能把论文模型直接等同所有产品版本。
- LIMA作者GAIR项目条目明确链接官方HF `GAIR/lima`。revision `68958e98267f5fb4a52a03ebcdae4ae59213fa7c`；完整API metadata和5项tree已读，公开短卡全文已读。raw README首次401，之后未再请求受限文件，未接受条款、未取loader/data、未将第三方训练代码冒认为官方。卡片声明CC BY-NC-SA或更严格来源条件；没有统一任意再用授权。
- GitHub匿名API请求先遇403限流，改用无blob checkout的git元数据取固定身份与树。未下载权重或执行外部训练代码。两个论文的逐token prompt loss mask、padding/packing与全部随机种子仍不能从当前官方材料确认。

## 可以直接用于写作的重点

1. InstructGPT：SFT训练记录12,725、RM prompt33,207、PPO唯一prompt31,144分别对应示范、排序、无人工答案的策略输入，不是一份“77k指令集”。K=4–9排名产生6–36相关对，不能宣称同数独立人工判断。
2. InstructGPT的16轮SFT是比较基线；PPO初始化另做2轮SFT并混10%预训练数据。最终6B RM实际来自经公开NLP任务微调的GPT-3，主图概述必须由C.2/C.3补齐。
3. 256k PPO episodes不是31k提示只跑一遍；batch512/mini64/单inner epoch。若k按1000计算，名义500批、4000策略mini-batch更新，ptx2,048,000 examples。比值是推算，不是训练日志或token总量。
4. PPO-ptx缓解能力退化但不完全恢复：175B few-shot DROP 35.27→27.78→33.34；改善5.56点、仍差1.93点。数据混合量、损失系数、KL约束是不同因素。
5. LIMA1000条建立在LLaMA65B预训练上，人工筛选/风格整理/开发集选checkpoint都有成本；没有1000条从零训练证据，也没有普遍“后训练只改风格”的证明。
6. LIMA43%是对GPT-4人工胜18%加平25%；数据消融切换7B/至少2k，数量平台只支持同SE来源/该协议范围内判断。ChatGPT评分模板直接奖励结构和格式，需检查指标偏好。
7. LIMA+30对话是从基座重训1030条；格式对照是994对1000；不是原模型只续训30条或1000再加6。13条拒答样例包含在1000里，安全率30题不能替代独立因果对照。
8. 两篇没公开足够mask细节。可以教清楚课程自己的assistant-only loss，但不得标成论文实现；prompt位置不直接记目标loss不等于prompt上下文路径无梯度。

细节、原始页链接、数字、模板、许可边界及未解决疑点分别在 `instruction-tuning-primary-instructgpt.md`、`instruction-tuning-primary-lima.md`，无需把全部上游笔误疑点都搬到读者正文。

## 实际执行的原创检查

`research/instruction-tuning-primary-arithmetic.py` 用标准库运行，结果存 `instruction-tuning-primary-arithmetic.json`。没有调用模型、没有外部训练。检查包括：

- 因果shift后的6个独立logit目标，回答/EOT mask、排除prompt/PAD；回答CE .340550415844，对比全有效token .986734850592、错误分母 .204330249506。
- 固定mask独立logit解析方向导数对中心差分，误差2.1858542754e−11；改变忽略logit不改loss、复制batch不改均值。仅此局部标量检查，未称整网梯度复现。
- K=4/9得到6/36对，上界64×36=2304；不等候选数的两题，按prompt等权loss2，对比摊平pair平均19/7，显示隐含权重变化。
- 表6精确条数，PPO阶段名义账与论文阶段PF-days比值；DROP百分点对照。
- LIMA表1按取整平均长度复算759,800 token，明确不是截断后/被监督token总量；主实验胜平负、多轮turn比例、994+6逐项算术核对。

运行命令：`.venv/Scripts/python.exe -B -X utf8 research/instruction-tuning-primary-arithmetic.py`。结果写入采用拒覆盖；如需再次运行，应先审阅脚本并明确新结果路径，当前记录不应覆盖。PDF获取/抽取使用bundled Python的pypdf/pdfium，未执行上游训练实现。

## 文件与冻结

- 研究：`research/reading/instruction-tuning-primary-{ledger,instructgpt,lima,handoff}.md`
- 结果：`research/reading/instruction-tuning-primary-arithmetic.json`
- 获取与阅读身份：`research/manifests/instruction-tuning-primary-{acquisition,projects,reading}.json`
- 获取、算术、冻结脚本：`research/instruction-tuning-primary-{acquire,projects,arithmetic,freeze}.py`
- 最终冻结：`research/reading/instruction-tuning-primary-freeze.json`（不将自己纳入自身SHA）。其中reading manifest SHA `08f2175bcd69db55bc546ced89ba405c61156ac95620b83aa72cc33b1b6d925b`。

冻结前后不变的是原始获取文件；获取manifest中的“尚未阅读”是当时真实状态，未追写为已读。后来实际阅读由独立reading manifest记录。没有变更其他批次、docs、labs或原冻结。

下一步建议由root将证据用于1001–1003，再另行分配DAPT/TAPT研究。本批未提前启动后续任务。任何课程实验对比都应明确是原创缩小实验，而不是InstructGPT/LIMA全配方复现。

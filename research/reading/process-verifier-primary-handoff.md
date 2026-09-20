# Let's Verify Step by Step v1：研究交接

状态：已完成限定的一手研究，等待root接收并用于后续课程；不是章节发布/训练复现。原文固定 `2305.20050v1`，PDF SHA `fbd170e2042c32950c3fe97d3a558d89e8a8dffaadc942e774ccb4b751abc123`。

## 实际完成

- 原获取manifest对应60文件的字节与SHA核验。manifest保持原字节。
- 29页TXT+PNG逐页全文，含参考文献条目、附录A—I、6幅编号图、4张表、12个附录案例。p6与23—29追加8张高清渲染/裁切；裁切区域外的正文仍以完整页核。
- 4阶段实际阅读台账：`process-verifier-primary-stage-1.md`至`stage-4.md`；主笔记`process-verifier-primary-notes.md`。
- 官方PRM800K固定commit `7ecc794703b2877f63226f2477a49b34f9b25163`，全文读README234行、eval89行、LICENSE21行、setup8行。目录HTML只读嵌入文件路径，不算全文文章。五个小快照身份在`process-verifier-primary-code-sources.json`，实质说明见`code-notes.md`。
- 独立纸面算术：product/min选择差异；4槽位丢失败导致1/4变1/2；表1加权ORM口径；表2六项和；附录12例的关键正确/错误步骤。没有执行数值扫描、抽样试验或上游程序。

## 需保留在写作中的限定

1. 78.2%是500题名义BoN1860的选答成绩，不是单次生成/步骤分类/RL后策略成绩。生成器在每个规模固定。
2. ORM标签可在多个token训练，仍是整题结果标签。PRM只在实际已标步骤位置监督，第二阶段首错后的原生成后缀不自动有标签。raw字段里的参考解也不能直接喂入训练。
3. 大规模PRM/ORM数据大小、采样与epoch不同；小规模同底层解答的教师对照更直接，但监督token/FLOPs不等价。小模型是200倍更少预训练compute，不是参数缩小200倍。
4. 2.6倍是小规模主动选择的标注数据效率估计，不是完整费用；原文小规模迭代重训selector没有显示收益。
5. v1表4product/neutral算正为78.2，min为77.6。版本和条件要跟原表，不用后论文转述覆盖。
6. 官方评估给不足1860的题补None后抽N，失败也耗预算。公开89行只读已算分数；没有训练器/模型权重。源码按出现题组数平均，未取样本文件，本研究没有核验其恰为500组或重新得到成绩。
7. p10正文224题与表234不一致，ORM四行加权约63.50却aggregate63.8；p16 MathMix六项1,785M与约1.5B不严格闭合。作为原版未解释口径保存，不编原始计数或数据重叠理由。
8. 原论文承认污染可能、PRM漏检、长解乘积偏置；不把可信度、低pass rate、近期考试或局部算术例当成全面安全/无污染/校准保证。

## 未执行与未读

没有模型下载、训练、生成、API、上游脚本执行、GPU/成本测量、公开候选再评估。未下载大型LFS标签/划分/已打分候选，未读两份独立标注说明PDF、grader实现或每一篇参考文献；附录D标注说明已全文读。作者未公开的参数、完整超参数、源训练/评分模型身份及完整资源账仍未知。

获取范围包括两次匿名GitHub API限流、两次web目录restricted后普通HTTPS成功，以及一次只读远端HEAD查询；没有本项目Git变更。root已明确授权必要小源码缓存。原 `testtime-scaling-*` 包不改；此次只读其官方代码入口笔记与做冻结身份复核。

## 冻结与再核对

运行：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/process-verifier-primary-freeze.py --verify
```

冻结文件 `research/reading/process-verifier-primary-freeze.json` 自身SHA在工具最终交接中报告，避免循环自哈希。包含本批13个产物和74个来源身份：原60缓存+原获取manifest+8新增高清图+5官方小快照。`.references/`仅本地上游缓存，不提交；台账、笔记、脚本和清单可以按真实状态私有备份。冻结后停止改本批文件。

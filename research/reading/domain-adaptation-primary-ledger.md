# Don't Stop Pretraining 原始阅读台账

读者 `/root/olmo_lab_review`；日期2026-09-20。固定版本为ACL 2020正式论文，DOI `10.18653/v1/2020.acl-main.740`，19页，PDF SHA `0b6eefb84456ba7ee0b5280ca8bf11be431dd6dc40329bb95fb419a153da214d`。arXiv2004.10964最新v3的元数据已核，但其PDF第一次返回406；转选官方ACL版，不声称两版字节/内容相同。物理页p对应印刷页8341+p。下载不算阅读，以下为实际读完后记录。

|物理页|实际范围|具体观察/疑点|
|---:|---|---|
|1|TXT全文+PNG整页|图1区分task样本、任务潜在分布与领域，分布会相交，不是互斥分类；4领域8分类任务，模型是RoBERTa而非聊天模型。|
|2|TXT全文|目标是MLM随机掩码CE，DAPT/TAPT都用无标签文字；科学域S2ORC内部版含版权不可公开论文，公开仓库不等于原训练全集可重下。|
|3|TXT全文+PNG整页|表1四域文档/token/GB/MLM loss完整核；News loss1.08→1.16反增。图2用前10k非stopword词及PT代理，Review抽150k其余50k，非BPE词表交集或原160GB全语料测量。|
|4|TXT全文+PNG整页|表2数据量/标签类别及表3均值SD完整核：RCT train印成18040但后文180K，保留单位/笔误疑点。DAPT不是所有任务都提升，AGNews93.9→93.9；无关域CS任务仍可小升。5seed SD非置信区间。|
|5|TXT全文+PNG整页|表4新闻/评论电影手机词重叠样例不等于严格判别域；TAPT只用训练集去标签文本，100epochs/每轮随机mask.15，不能悄悄加入测试集。|
|6|TXT全文+PNG整页|表5DAPT→TAPT多数最好但Hyperpartisan90.4→90.0；脚注承认在SD内。表6跨任务迁移损失不等于全面通用能力遗忘；TAPT→DAPT灾难遗忘是明确speculation，没有该顺序实测。表6部分TAPT基准与表5不同，不能跨表拼接相减。|
|7|TXT全文+PNG整页|表7Curated的RCT83.4/87.8约95%，不是95%准确率；500/180K约.3%标签但仍用大量无标签数据。Hyperpartisan Curated89.9低于TAPT90.4，作者概述不宜照抄“全部更好”。图3与表8示VAMPIRE邻居训练选择，无运行时RAG。|
|8|TXT全文+PNG整页|表9 47GB/80KB比约58.75万，主文5.8M疑似十倍错误；steps之比62.5不是实测时间。1M域句子训练VAMPIRE/余弦flatFAISS、去重候选；500查询×500上限250k，表185k可因共享邻居下降，不是固定等量。|
|9|TXT全文+PNG整页|表10把所有方案末端的任务监督分类列出来，DAPT/TAPT不是替代标签；相关工作域边界与选择方法，结论推广所有LM是建议/潜力，实测仍RoBERTa。|
|10|TXT全文|参考文献B–K，核出处，无追读这些引用论文。|
|11|TXT全文|参考文献L–W，核RoBERTa/多域/选择文献与来源，不计被引正文阅读。|
|12|TXT全文|参考文献W–Z，语言模型/领域训练前人来源，未把书目等同本篇实验证据。|
|13|TXT全文|附录A/B：IMDB更高既有结果用test作词向量训练因此不直接比；DAPT分句、2048有效batch、12.5ksteps，TAPT100epochs，小于5k用batch256，Adam/6%warmup；并非每种预算完全匹配。|
|14|TXT全文+PNG整页|表11已有工作的训练策略映射已核但非全文重读；Hyperpartisan退化随机种子被丢弃后重采，5seed平均是条件化结果。论文TPU/XLA实现指向tpu-pretrain，与GPU示例分开。|
|15|TXT全文|附录D/E/F说明域外MLM损失有噪声，review短句与不对称迁移有关；不要将域外loss单一数值当通用能力或因果遗忘证明。|
|16|TXT全文+PNG整页|表12全部5×5MLM矩阵：四个DAPT模型PT代理损失都升，内部域通常下降；News内部也升。表13batch2058与正文2048不一致；表14分类器3/10epochs、tanh/CLS/RTX8000，与适配TPU预算不同。|
|17|TXT全文+PNG整页|表15–18都是dev；Hyperpartisan dev基线84.0/DAPT79.1与test趋势相反；表17 ACL-ARC74.0−73.2应+.8却印+1.2，AG94.4−94.7应−.3却印−.4，不能抄箭头当计算。|
|18|TXT全文+PNG整页|表19列名实际ChemProt/RCT500/ACL-ARC，caption误列HYP/IMDB；ACLdev RAND78.7高于50NN70.1，不支持每个设置NN都更高。表20电影评论/新闻重叠是定性题材证据。|
|19|TXT全文+PNG整页|表21三个RCT查询各5邻居全文核：可匹配试验/住院术语也会只抓年龄、相似短语；近邻不是标签等价或医学结论，未将例中医学陈述用作事实教学。至此全文/附录/表1–21与图1–3全部读完。|

官方选定文本 28 文件已全文读完，逐文件行范围、SHA 与具体观察见 `domain-adaptation-primary-source-ledger.md`，实现解释和复用边界见 `domain-adaptation-primary-source-reading.md`。获取清单保留获取时的状态，完成阅读另记 `research/manifests/domain-adaptation-primary-reading.json`；已获取文件不自动计入已读。

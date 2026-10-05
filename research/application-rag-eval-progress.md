# 1510制作进度

## 2026-10-06：指标原文、RAGAs全文与完整起步设计

3bf397核ee41851干净；上一Goal回合为progress，1509正式接入与限定网页验收完成，网站220内容+7导航。继续已批准1510，不跳到1511，不缩小全书/独立/公开验收范围。

### 本轮来源工作

b68436下载固定一手来源并保存原字节/URL/SHA：RAGAs EACL2024九页PDF377888B/SHAe2038b8cff7574bf5302e1ceb6bfbac6d2471c352073b27f21460910936febce；Stanford IR book四页；NIST trec_eval从API固定ba38899cbd4de0fb699b47f39b64ef1c107e4a5c后下载README和五C文件。全部原件在忽略的.references/application-rag-eval-sources，不提交。

0e4aa8用现有bundled pypdf/Poppler准备九TXT/九PNG，没有安装或运行上游包。bc7777/363a29/d7cbed全文读PDF1–9页及全部参考条目；实际查看3/4/5/6/7图，覆盖四表一图、公式与API例。原论文的成对偏好一致率没有转成本书模型正确率；JSON稳定性图不等于语义正确性证明。

Stanford四页全部呈现文字/表/练习/公式alt已通过官方web读取，816af1下载四图和nDCG公式，五PNG实际查看；两个原栅格有旋转/边缘刻度裁切，不反推点值。采用信息需求、分母、pooling、等级增益与holdout边界，不宣称整书/整章全文阅读。记录kappa表630/800与印出0.7878的差异，不采用这份表作统计练习。

e23660完整读README/m_recall/m_recip_rank/m_ndcg_cut；89f3e9完整读form_res_rels/get_trec_results。核线性gain与Stanford指数gain不同、理想DCG来自全qrels、rank列被忽略/同score按docno降序、未判断项与condensed排名不同。未编译/运行trec_eval、未读其余模块；特别不把函数返回码当指标数值或主程序平均政策。

ed3f6d/f0011a复读Datawhale chapter6两文和C6源码全125行，68122b全文读15问/15答JSON并查看两图；倾斜Phoenix界面仍partial，不臆补小字。ed8559核六文件均匹配all-in-rag@583a61b09869bc3afc4552289171f6ec188f2c76，c89532按四个旧ledger精确排重。git -C缓存返回了父仓库HEAD，已辨明缓存无独立.git，不拿它当上游commit。题目中五种非题干/缺选项问题、同模型生成/裁判、返回窗口与命中句不同等写入teaching-notes。没有扩查IPCC事实、当前产品功能或运行上游API。

5c8048记录17采用对象及各自实际范围/具体观察，所有来源SHA现核。primary-notes与teaching-notes保存批次证据；旧HELM仅复读笔记限定段，不增加论文阅读范围。搜索未命中及目录清单没有当作已读。

### 已冻结的下一步

完整八节/六题接续设计见reading/application-rag-eval-intake-design.md。主线回读Lab90/91真实对象，标签绑定query/actor/索引/权限/单位，分开检索覆盖、入包支持、引文定位、语义判读、任务完成和协议状态。oracle/去证据/无context是另行输入干预，不把作者响应当模型对照结果。

原创10算例输入为3955B/SHA6ebb5f965270741039b3fd3422e6ff16eebffa1fdccb65cff335bd0f2737047a，2ca14b只核JSON形状/ID/等级/k并冻结，尚未计算指标。包括等级榜、短榜、零正例、空榜、未判断项、重复/未知ID、按原件组折叠、次序改变及二元阈值区别；H01/H02用于宏/微分母对照。空二元相关集与IDCG为0分开，避免阈值改变后误把正gain的nDCG说成未定义。

下一步：先私有提交本批输入，再写并执行有限算术程序，保留每名贡献/分母/空值原因；之后闭合Lab92完整输入/异常矩阵与CPU至多GPU生成/评估设计，再实现和写正文。当前没有1510候选正文、Lab92目录、指标运行、自动judge或新模型/API执行；没有待等session。2ca14b确认仓库PRIVATE，Goal active，独立和最终公开条件未达到。

## 2026-10-06：原创指标实算与正文前三节

f4548fb先提交完整来源/阅读/设计和十算例输入，faeb95推送成功。之后1e7d53执行compute-application-rag-eval-hand.py：七例可评分、H05未判断、H06重复ID拒绝、H07未知ID拒绝；另保留H05按0贡献政策和H08原件组单位两个单独变体。每名gain/discount/contribution、理想排名/分母、分数和空值原因都已保存。

P/Recall/RR使用Fraction；DCG/IDCG/nDCG同时用float和80位Decimal的ln公式核对，最大绝对差1.1102230246251565e-16。H01@3指数gain为0.5741414090136012，线性为0.5799960084920718；H01/H02宏P=1/2、宏Recall=5/6、MRR=3/4，合并相关项的微Recall=3/4。输出94350B/SHA9d4bf7b2b619d529e3defbf1623bc3362fff9bd773781ac3adb89d1b2d08a6e2。只有原创算术，无trec_eval、tokenizer、模型或judge执行，不是benchmark质量结果。

1510候选第1–3节落盘，沿Q01真实榜与Lab91人工F01/F02讲错误分层，再讲query/权限/版本/单位的相关性合同、未知与非相关、P/Recall/RR、宏微分母和空值。51ba9e完整回读本批候选，并通过首次限定静态16103B；作者发现原句把H01中C前移误说成可能提高Recall，已改成后三项全相关时互换不改Recall/RR、可改等级效用。补k正整数、R非空定义域和空适用查询不填平均0/1。

3af08b静态v2通过16373B/SHA34288cdec0ca11f66423efe802ca462189b827edeb3cf1010ebc637733a98b58，六显示公式/六表、零围栏/零解答；原Q01表及H01逐k分数与保存结果一致，17来源SHA再次核过。没有正式接入/构建/浏览器或独立复核，站点仍220+7。

下一步从第4节nDCG继续，重点展开两种gain、全评价宇宙IDCG、二元阈值与正gain的不同、空相关/未判断政策。随后闭合Lab92所有采用请求/来源投影/标签/人工判读/对照包/异常与报告合同，冻结后实现。第5–8节/六题、Lab92、全章及全书验收仍待；不因本次算术通过而宣称检索或生成质量改善。Goal active，无待等session，继续私有同步。

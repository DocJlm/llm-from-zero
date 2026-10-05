# 1510一手阅读：检索指标和回答评估的对象

2026-10-06。ee41851之后开始1510；本轮是来源阅读和实验设计，不是指标程序执行或模型评价。主线沿用原检索结果和Lab91响应，不能把新分析结果伪装成新的模型运行。

## 固定来源与实际范围

- [Introduction to Information Retrieval：系统评估](https://nlp.stanford.edu/IR-book/html/htmledition/information-retrieval-system-evaluation-1.html)、[无序集合](https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-of-unranked-retrieval-sets-1.html)、[有序结果](https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-of-ranked-retrieval-results-1.html)、[相关性标注](https://nlp.stanford.edu/IR-book/html/htmledition/assessing-relevance-1.html)：四个官方HTML页面的全部呈现文字、表格、练习和公式alt已读。另查看四幅引用图及nDCG公式PNG；两个图原栅格旋转，部分外缘刻度裁切，未据图重建数值。不是整本书或整个第8章通读，不继承外链论文阅读状态。页面显示2008版权/2009生成时间，2026-10-06取得固定字节。
- [NIST trec_eval](https://github.com/usnistgov/trec_eval/tree/ba38899cbd4de0fb699b47f39b64ef1c107e4a5c)：由公开API固定commit ba38899cbd4de0fb699b47f39b64ef1c107e4a5c，完整读README、m_recall.c、m_recip_rank.c、m_ndcg_cut.c、form_res_rels.c、get_trec_results.c六文件。未读其余模块、编译、安装或运行整个评测器。源文件版权/研究非商业许可保留在忽略的原件中，教材拟写原创小实现，不复制这套C代码。
- [RAGAs: Automated Evaluation of Retrieval Augmented Generation](https://aclanthology.org/2024.eacl-demo.16/)：EACL2024正式PDF九页（印刷150–158），377888B/SHAe2038b8cff7574bf5302e1ceb6bfbac6d2471c352073b27f21460910936febce。bc7777读物理1–3页，363a29读4–6，d7cbed读7–9，覆盖正文、API例、limitations和全部参考条目；看物理3/4/5/6/7 PNG，覆盖所有四表、一图与公式。未执行原库、API、WikiEval或作者实验；被引用的论文不算本轮已读。
- 1401的HELM笔记只复读已有笔记前105行，定位其线性增益与MRR定义，未新增HELM原文阅读或执行范围。

原件在.references/application-rag-eval-sources，下载清单和PDF准备清单分开保存。下载/提取阶段明确为尚未阅读；实际阅读状态由本笔记与source-ledger补充，不回写伪造旧状态。

## 检索指标先固定分母、排名与标注范围

Stanford系统评估页把文档集、信息需求及逐查询文档相关性标注放在一起。相关性针对明确的信息需求，不能因为包含同样词项就认定相关；开发集调参和最终报告集分开。其“约50需求”的历史经验不是本书无条件的充分样本量保证。

无序页区分Precision的返回集合分母与Recall的相关集合分母；大量真负例会让accuracy很高而检索没有用。有序页在前k集合上计算，MRR/AP/nDCG测量的侧重点不同；本章重点采用Recall@k、RR@k/MRR@k与nDCG，必要时附P@k，不把一组不同分母混成同一“正确率”。AP/MAP可作对照解释，不抢占整个传统IR评测课。

相关性标注页说明大库常用pooling，仅标注若干系统返回的池；未判断不等于确知不相关。人工判断也会有分歧，需保存准则和争议。该页kappa表的630/800旁写0.7878，而实际是0.7875；本章不采用这张表作统计手算，也不照搬经验阈值判定数据合格。

### trec_eval实际源码边界

- m_recall.c按给定相关阈值累计前k相关数，除以完整qrels相关总数；短列表沿用已有计数，没有把分母换成已返回的相关项数。num_rel为0时提前返回。此处的函数返回码不是Recall数值；没有据这一行独自推断整个主程序怎样计平均。
- m_recip_rank.c寻找第一项达到相关阈值的结果，找到则写1/(i+1)。它本身不是一个带K参数的MRR@K函数；本书若定义RR@k须明确截取边界，再声明跨查询平均的集合。
- m_ndcg_cut.c直接把正相关等级当gain，折扣log2(rank+1)，理想排序来自全部已判断等级计数。IDCG>0才执行归一化；这些代码分支不等于数学上0/0已被定义。不能只把返回列表自己排一遍当IDCG。
- form_res_rels.c按score降序排序，同分用docno字典序降序；可见的comp_sim_docno返回strcmp(p2->docno,p1->docno)。保留未入池与池内未判断的不同负值。可选judged-only会去掉未判断项并重排位置，与在原位置按零贡献不是相同指标。
- get_trec_results.c忽略输入rank字段，按score决定顺序；不能给它一组相同score却指望文本rank控制次序。重复ID检查在合并模块的已截取结果范围内，本章可选择更严格的整输入唯一规则，但须写成本书合同。
- README明确没有相关性信息与没有正相关文档不同，并提及缺请求/截断的CLI选项。本轮未读主程序/平均模块，因此不会把有限源码阅读宣称整个trec_eval兼容性验证。

Stanford有序页式44采用2^grade−1；NIST这份ndcg_cut直接采用grade，两者都除以各自的理想DCG，但数值一般不同。1510必须把增益函数、折扣、二元相关阈值、k、缺项、空相关集和聚合对象同时记入计算配方，不能只保存字符串“nDCG”。

## RAGAs中的三个分数，并非同一组检索标签

论文§3的Faithfulness先用LLM把回答拆成声明，再判断每条是否由给定context支持，最后用判为支持的条数除以提取声明数。声明怎么切、漏了哪句、judge是否误判，都会改变分子分母。论文公式没有给出零声明集合的软件政策，不能自行假设一份空答得满分。

Answer Relevance让LLM由答案生成问题，再用text-embedding-ada-002计算这些问题与原问题的平均余弦。它测的是一个替代信号，原文明确不把事实正确性包含进去。平均余弦在数学上也不能被不加说明当成概率。本书若使用人工逐点任务核查，与这种代理指标须分别命名。

Context Relevance从当前context中抽取有助回答的句子，用抽出句数除以context句数，偏重精简程度。它不是“所有标准相关文档被找回多少”的Recall，也不是后来版本某个同名Ragas API的完整定义。抽取模型不遵守逐字要求、句子划分不同、空context等细节，仍需自己的执行合同。

## 作者结果不能挪作本书成绩

WikiEval选50个2022年起事件的Wikipedia页面，ChatGPT生成问题/答案；两位英语熟练标注者按三维度比较，通过讨论解决分歧。Faithfulness对照额外生成无context回答；Answer Relevance对照要求不完整回答；Context Relevance通过反链内容或续写增加相关但非必要信息。它们是作者构造的有限对照，不是任意真实查询分布。

表4的0.95/0.78/0.70是对应维度的成对偏好与人工一致比例，不是生成答案的正确率、相关文档召回率或中文学习助手得分。论文没有给本章所需的逐题判分和完整计数，不倒推整数成功数。GPT Score基线还随机打破同分，本书比较时应保存tie政策而非任意挑胜者。

图1画两个运行分数的散点，JSON侧较集中；它没有证明格式约束消除了judge偏差或让判断成为语义真值。图没有给足复现每点的运行记录，不从像素反推原始成绩。§5.1明确API变化和随机性影响复现；§8保留评估器依赖LLM质量的限制。

§6 API样例是论文时代的历史接口，不直接作为2026安装指南。文中关于模型API不给概率、知识截止等叙述也按历史语境理解，不当作今天所有模型接口的事实。

## 对1510实验的具体约束

用Lab90原榜单、Lab91实际registry和原始响应，分别记录允许资料、召回/重排/入包、引文定位、支持审核和任务完成。Q01已提供支持项仍可写错；Q04相关定义可排第一却不给具体数值；Q08列表非空仍无答案；Q03未知记录本身可支持合理说明不足。这些状态不能由一个平均分替代。

人工oracle材料、去掉必要证据、无答案题是明确的对照条件。无新模型执行时，只能分析这些条件如何改变可提供材料以及评分合同，不能凭作者响应宣布oracle提高了模型质量。支持判读必须绑定实际response/packet身份，不能直接从Fxx名字、预期状态或参考答案推断模型表现。

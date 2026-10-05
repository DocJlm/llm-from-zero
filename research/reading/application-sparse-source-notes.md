# 1506来源接读：词项统计、BM25约定与教学反例

2026-10-05，root。当前已完成1505接入证据收口，1506仍在来源/设计阶段；Lab88未创建。下列阅读按实际范围登记，不把下载、摘要或旧台账转换成新的全文通读。

## Datawhale的本次接读

all-in-rag固定583a61b09869bc3afc4552289171f6ec188f2c76。全文重新读chapter4/11_hybrid_search.md、两份C4/01脚本、chapter8/03_index_retrieval.md、C8的retrieval_optimization.py与index_construction.py。C4两道练习题面读完；所链接的C3参考练习源码与基线源码已有全文记录，本轮只继承并核当前SHA，不冒称又全文复读或执行。C8 Mermaid代码已读，未额外渲染它的流程图。

C4教学从词袋/词频到混合检索的顺序清楚，但正文只列BM25主体，没有固定IDF与查询重复词合同；执行示例实际调用BGE-M3双向量或SigLIP+TF-IDF，不是逐项运行展示的BM25公式。稀疏表示不自动等于原始词频，“无需训练”也不能推广到所有稀疏编码。中文示例的分析器需明确，不能拿一句关键词精确匹配代替词项输出。

C4单路查询传search_filter，两个AnnSearchRequest却不带同一过滤条件。保存的混合结果因此可能包含单路列表中没有的类别，不能仅用RRF本身解释“第三变第五”，也不构成公平的检索效果对照。C4-v2的TF-IDF设置只声明英文停用词和ngram_range，没有明确中文分词；其所用依赖版本未固定，本章不承诺原脚本可在当前环境直接运行。

C8正文用id(doc)融合，而当前配套源码改为内容MD5；这两版要区分。内容相同的不同来源仍可能覆盖元数据；元数据过滤在固定每路k=5后的有限候选上进行，调用top_k*3不会自动扩大每一路的k。保存向量索引的目录存在不证明它与当前chunks、模型和BM25集合相同。以上均为静态观察，未启动Milvus/FAISS服务、运行反序列化、下载模型、删除集合或调用API。

llm-cookbook固定92440ede735a6c450228cb924a5ee488a6ae6415。关键词检索Notebook全部34个cells、教学文字、代码及写在Markdown中的英文/中文示例结果完整重读；utils.py完整读。没有代码执行输出可以证明顺序运行成功：cell22使用尚未赋值的keyword_search_results，cell25调用包含全角逗号。cell18错误声称TF-IDF不考虑文档频率，且f(t,d)、d与长度的释义混淆；这些不能照搬到教材。

四张原先未下载的配图从固定commit取得，字节长度和Git blob SHA-1均与旧tree manifest相符，然后实际查看。2-1是查询/搜索系统/资料库/结果示意；2-2把color、sky共同出现的804标红，但未给TF、DF或长度，不能据此算出BM25分数。2-3展示同义表达的词汇不重叠，不是模型实测；2-4画检索、重排、生成接口，也不能证明一定改善效果或代表今日API。原教材的颜色句子、菜谱和龙案例不进入本书原创课程卡。

## 原始论文：选读，不是59页全文

从[Robertson作者主页](https://www.staff.city.ac.uk/~sbrp622/pubs.html)定位[Robertson与Zaragoza 2009作者PDF](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf)。实际文件59页；正文题名与作者已核，PDF元数据里的其他Author字段不能替代题名页署名。

本次完整读文字并亲看页图：PDF15–19、22–31，共15页。对应§2.5、§3.1、§3.4–3.5.1全文及相邻小节的页边内容；另读第3页题名/摘要文字。其余章节、全部参考文献、BM25F、参数优化章节未读，不登记全篇已读。

采用的关键点是：排序等价变换可以丢掉概率校准所需项；RSJ的无反馈式可为负；饱和来自建模后采用的简化函数，不是唯一能从假设推出的表达式；长度因素区分冗长与覆盖范围。图3.1的隐变量、图3.2的候选曲线及图3.3的k/长度变化均已看到。§3.5.1明确有查询词频及乘(k1+1)等变体，必须先声明约定再比较分数。

作者分析另外核了两个表述条件：tf/(k+tf)在k>0时二阶导数为负，正文不机械沿用原文对曲线的convex用词；乘(k1+1)使单次出现回到单位TF因子，还需相应归一条件，不能把任意长度都当dl=avgdl。上述为公式推演，不称论文给出了本书实验验证。

## 教材与固定实现

[Stanford作者提供的IIR BM25页](https://nlp.stanford.edu/IR-book/html/htmledition/okapi-bm25-a-non-binary-model-1.html)正文已读，但HTML公式alt本身有省略号，不能靠补全猜式子。另读并查看[第11章PDF](https://nlp.stanford.edu/IR-book/pdf/11prob.pdf)第14–16页，即印刷页232–234：§11.4.3完整，图11.1及下一小节开头随页读到。不是整本书或第11章全文。式11.30–11.34及查询词频项已由页图核过；书中若干IDF形式与选定Lucene形式不同，参数示例不是所有中文任务最优值。

[Lucene10.3.0 Javadoc](https://lucene.apache.org/core/10_3_0/core/org/apache/lucene/search/similarities/BM25Similarity.html)类页面文字已读，对应[固定源码](https://raw.githubusercontent.com/apache/lucene/releases/lucene/10.3.0/lucene/core/src/java/org/apache/lucene/search/similarities/BM25Similarity.java)全文件静态读完，含Apache许可头。它采用log(1+(N−df+0.5)/(df+0.5))，字段统计docCount与平均长度、float运算、压缩长度norm及打分重写均有具体代码。其TF表达式不含常见教材分子中的(k1+1)。未读全部Similarity/SmallFloat依赖实现，未运行Java/Lucene，不把代数近似比较称逐位复现。

10.3.0是选定版本，不称2026-10最新版本。后续原创实现只采用明确的数学约定，不复制上游实现或宣称兼容全部查询语义。TF/DF与中文分析器还需接读相应一手小节后冻结最终Lab合同。

## 原创四文档算式探针

application-sparse-hand-example.json给完整词项序列，不假称从中文分词器得到。N=4，长度2/4/2/4、平均3，查询“更新/次数”，手工化简的TF因子22/19、22/15、22/25在运行前写明，再与实际算式逐项核对。

首次探针通过（41de93）。正IDF下匹配顺序D1、D2、D4，RSJ形式为D4、D1、D2；因此更换IDF不能普遍当作一个共同倍数。固定k1时去掉(k1+1)保留这组排序，但阈值1从选中D1/D2变成不选中任何项。D3没有共同查询词，明确是无命中，不能因原始RSJ分数为负就把它混入结果当更相关。

这只是四份作者词项输入上的算术证据，不是Lab88、中文分词、倒排执行、Lucene实测、检索质量或模型效果。下一步先补分析器/TF-IDF一手阅读，写前三节及完整实验合同，再冻结正常/错误全文输入。

## 获取与显示过程的真实限制

web取作者PDF首次超时，直接公开URL的后续下载成功。初版下载脚本在导入不存在的bs4时即失败，尚未进行下载；改用标准库HTMLParser后6份来源固定成功。没有安装额外包。

pypdf的layout模式提示旋转文字可能不全，且作者PDF目录产生过宽空白。保留原提取，再生成plain视图并对采用页逐页看图，补回否定事件上横线、分式与图形。尝试调用并不存在的pdftotext失败；实际可用pdftoppm成功渲染，未把命令不存在说成PDF损坏。

一次并行宽输出被总预算截断，C4-v2按两段补读，IIR网页尾部也补读；公式缺失最终以PDF页图解决。两个旧文件定位错误用rg定位后改正，不计作来源缺失或已读。所有上游字节仍只在.references，不提交。

## 2026-10-05补充：分析器与统计基础

第一批之后，实际读完IIR作者站的Tokenization、Term frequency and weighting、Inverse document frequency、Tf-idf weighting、A first take at building an inverted index五个网页的全部可见文字。倒排页和TF-IDF页的练习题面也读到，但没有声称已经执行或解完上游所有练习；这五页不是第1/2/6章或全书通读。

另外下载并亲看img54、img403、img405、img409四图，补足HTML截断的表格alt。img54展示term/docID排序、同篇去重与倒排；两张IDF表区分CF/DF和所选对数下的例子；TF表给出三文档词频。图内印刷编号与网页自动生成标签有不同，采用时按内容/文件身份对应，未据此伪造另一组来源。Tokenization中文配图没有完整核像素，明确保留未读范围。

本章采用的是概念与方法：文档和查询同规则分析；词项出现实例与词表项分开；TF逐文档计，DF数包含文档，CF累加出现；倒排按词找到文档并可附加TF。正文另写四份中文课程微型输入，不搬用原书英语案例、统计语料或数字作为本项目实测。

原创分析器只认六项中文词表及明示ASCII/汉字规则。它有短子串失配、数字符号丢失和有限字符范围；这是受限基线，不归因给所有中文分词器。选择按允许且非空片段统计、保留标题/context、查询去重，是本项目合同，不声称由一手论文唯一决定。完整范围与身份见application-sparse-iir-basics-ledger.json和../manifests/application-sparse-iir-basics.json。

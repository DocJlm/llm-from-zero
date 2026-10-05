# 1507检索向量：来源阅读与采用边界

2026-10-05，root；作者阅读记录，不是独立审校。固定身份见 `research/manifests/application-dense-sources.json`，逐项状态见 `application-dense-source-ledger.json`。下载、抽取、渲染与实际阅读分别记录；上游快照留在被忽略的 `.references/`。

## Sentence-BERT：11页正式论文全部阅读

固定 ACL EMNLP-IJCNLP 2019 PDF：https://aclanthology.org/D19-1410.pdf 。全文11页逐页读取抽取文字并亲看每页PNG；图1–2、表1–7全部看过，p9–11参考文献亦读。论文引用的其他作品不因此算已读。没有运行作者代码、训练或复现表格。

- p1：先解释共同编码句对为何在10,000句两两比较时需要49,995,000对，再提出可独立预计算句向量。论文的约65小时/V100与约5秒是作者特定方案的数字，不是本项目计时。独立编码降低昂贵模型前向次数，并不使随后所有两两余弦计算自动变为线性；索引加速另讲。
- p2：任务是有监督表示学习后的相似度检索、聚类等；相关工作区分联合交互与可独立编码，不能推出任何句向量都适合任何检索任务。
- p3：图1共享权重双支路，NLI分类器输入 `[u,v,|u-v|]`；图2使用余弦，pooling有CLS/MEAN/MAX，文中默认MEAN。三个目标分别是分类交叉熵、余弦分数回归MSE、欧氏triplet hinge。triplet达到间隔后损失为零，并非永远继续拉开。正文给 `W_t∈R^(3n×k)` 又写左乘，排版方向容易误读；本书统一为行向量 `zW` 或列向量 `Wᵀz`，不可混抄。
- p4：NLI训练1epoch、batch16、Adam2e-5、10% warmup均是本论文设置。表1的Spearman ρ×100不是准确率；“unsupervised STS”表示没有STS专项训练，不代表SBERT没用NLI监督。未经句表示目标训练的BERT mean/CLS在这个余弦评测下较弱，不等于BERT表示在所有下游任务无用。论文关于BERT预训练资料的简略说法不作为本书语料事实来源。
- p5：表2在STS-b训练/开发/测试条件下比较，报告10次随机种子平均。联合交互的cross-encoder有些结果更高，不能泛称SBERT“准确率相同”。AFS论证相似度另有领域和跨话题划分。
- p6：表3的跨话题退化说明分布迁移；表4的WikiSec同章节弱监督三元组约180万训练、222,957测试，评价正例是否更近，不能当问答正确率或STS相关系数。SentEval逻辑回归分类又是另一协议；数据集描述中的疑点没有扩成无关数据全面审计。
- p7：表5中原始BERT表示配合训练过的逻辑回归与表1直接余弦不是同一用途。表6按目标和特征组合消融，在指定dev集、种子条件下比较；不能写成“mean总比CLS好”。训练阶段的拼接分类特征不必在检索阶段重新两两拼接。
- p8：按长度分组减少padding；表7的CPU/GPU速度绑定i7-5820K、V100、CUDA9.2及实现。文中65%的CPU比较对应137相对83，不能换成137相对44。9%/55% GPU差异也要保留比较对象。不把这些历史数字做成当下成本承诺。
- p9–11：致谢和全部参考文献实际阅读；只用于追溯条目，不给所列论文添加全文已读标记。

教学采用：先提出“每个候选都要和问题共同进模型”的成本问题，再区分双编码器与联合编码器；用目标、pooling、度量三件事解释表示的用途，避免把一个数组称为完整语义。

## BGE-small-zh-v1.5：模型卡与七份配置全部阅读

候选模型 `BAAI/bge-small-zh-v1.5`，固定commit `7999e1d3359715c523056ef9478215996d62a620`；API记录lastModified为2023-10-12。选择它是为了设计有限CPU中文编码器路线，不是声称它是2026最新或最优模型。

README全文从元数据、版本记录、所有模型表、FAQ、FlagEmbedding/ST/Transformers/LangChain示例、benchmark、训练入口到许可均已读；外链训练资料、代码库和论文尚未因此读取。七份配置为config、tokenizer_config、special_tokens_map、sentence_bert_config、config_sentence_transformers、modules和1_Pooling/config。

- BertModel：4层、8头、hidden512、intermediate2048、vocab21128、maxpositions512；配置写float32。注意维度不是词汇量，每个维度也不天然对应一个可命名概念。
- 模块为Transformer→Pooling→Normalize；pooling明确CLS开启、mean/max/mean_sqrt_len关闭。直接Transformers示例取 `last_hidden_state[:,0]`，不能随手换成 `pooler_output`。
- 短查询搜段落时推荐中文查询指令“为这个句子生成表示以用于检索相关文章：”，资料端不加；v1.5也支持无指令使用，不能将推荐写成模型所有任务的强制输入。
- **待核差异**：tokenizer_config的do_lower_case=false，而sentence_bert_config的do_lower_case=true。需要读固定版本wrapper源码，或明确选直接Transformers路线及大小写规则。未核前不能承诺两套例子得到相同token IDs。
- 2_Normalize/config.json不在元数据树中，不直接判模型缺文件；需看相应load实现是否根本不读配置。
- config_sentence_transformers里的ST2.2.2/Transformers4.28.1/torch1.13.0+cu117是保存时版本，config另记4.30.0；都不能自动变成当前环境的安装事实或唯一兼容版本。
- 模型卡相似度区间和>.5的提醒用于说明“分数不是相关概率”；阈值应在任务数据上校准。表中历史结果不能当本书实测。
- 共享模型卡的LangChain示例使用英文模型却配中文query_instruction，部分示例默认CUDA或多GPU；不直接照跑。重排器部分虽读过，内容归1508，不扩大本章。
- 模型卡元数据及许可段标MIT；本书保留来源和许可记录，模型权重不提交到仓库。

当前只有权重元数据：model.safetensors 95,827,648B，LFS SHA-256 `354763b9b1357bc9c44f62c6be2276321081ed2567773608c0d0785b61d5a026`。**未下载权重、未安装推理依赖、未执行模型**。文件约95.8MB不等于运行峰值内存或完整下载量。

## Faiss度量文档：文章正文全部阅读

https://github.com/facebookresearch/faiss/wiki/MetricType-and-distances ，2026-10-05获取网页快照。抽取文本1091–1256行覆盖从METRIC_L2、INNER_PRODUCT、余弦，到Additional metrics、Mahalanobis、维度转换与farthest全部文章正文；GitHub界面壳不当正文，外链Notebook和Faiss实现未读未跑。

采用边界：

1. METRIC_L2返回平方L2；开方不改变排序，但数值不同。
2. 内积不天然等于余弦；要以内积实现余弦，需将非零查询与资料向量都归一化。
3. 单位向量才有 `||x-y||²=2-2<x,y>`，其内积降序与平方L2升序对应。
4. 查询范数乘正数不改变该查询的内积排序，资料范数却会影响内积，不能据前者省略资料端归一。
5. exact/ANN是搜索算法性质；选择cosine/L2/IP并不自动确定准确近邻还是近似近邻。文档也提醒归一化前后用某些近似索引未必表现一样。

Mahalanobis等扩展已读但不列入1507核心，不把一个文档页面的阅读扩称Faiss全源码审查。快照非固定库release，实验若用Faiss必须另锁实现。

## Datawhale all-in-rag：正文与配套代码复读

固定commit `583a61b09869bc3afc4552289171f6ec188f2c76`。06_vector_embedding.md全文163行；08_vector_db.md全文162行；C3/02_langchain_faiss.py与C3/03_llamaindex_vector.py全源码，以及正文两处练习提示均已重新读取。未执行服务、pickle、模型或API。

教学观察：从文字到数组，再把文本映射、索引存储与查询展示拆开，有助于建立流程；从嵌入转向数据库时需要加一层“到底计算了什么”的可手算过渡。

技术采用时纠正：

- 表示不保证唯一、无损或保留所有关键信息；同维不等于同空间。查询与资料可来自不同但联合训练兼容的编码器。
- BERT选15%位置不等于这些位置全部换成MASK；SBERT并非仅删除NSP后从头预训练。MLM目标不自动产生好用的检索空间；对比学习也不限triplet。
- 全表扫描通常按N、d计算工作量，不能说数据增长导致计算“指数”增长；向量库不是十亿规模毫秒响应的无条件保证。
- 关系数据库也能有向量索引；Faiss算法库与完整数据库服务区别开。IndexFlatL2是精确扫描，不因用了Faiss就叫ANN；.pkl是示例wrapper的保存方式，不是Faiss核心格式的通则。
- 示例没有完整固定查询指令、归一、模型revision及序列化可信来源，不据此给本章可复现保证。

06的三张图3_1_1/2/3及08的3_3_1，沿用2026-09-20 `systems-batch198-rag-embedding-index-images.jsonl`的逐图实际阅读，当前重核字节身份。**没有称本轮重新看了这四张像素**。向量库logo分类图不当2026现行许可或采购指南。

## llm-cookbook：Notebook与七张图

固定commit `92440ede735a6c450228cb924a5ee488a6ae6415`。Notebook3的38cells本轮全部复读，包括教学文字、代码、保存文本/HTML输出；runtime/CSS/SVG外壳和外链不算。无image/*保存输出，图片来自独立文件。Notebook4的62cells全文阅读沿用2026-09-19台账并核Git blob；本轮另外完整读cells29–39及图4-1的cell7说明。cells0–19首次请求输出9cf1d1被截断，**不算本轮完整复读**，也不升级为新一次全文阅读。

Notebook3观察：

- 先让读者给苹果在二维图上找位置，再展示句子数组，是自然的具体到抽象过渡；这些坐标不来自本项目模型实测。
- 英文three_words/sentences被中文赋值覆盖后再调用英文模型；4096只对应示例指定模型，不可推广到所有多语模型。
- 输入一个词得到的API句表示不等于LLM token查表；词多不意味着“每个词占一维”。cell19所称两个英文问候没有共同词不准确，实际均有how。
- UMAP二维靠近不证明高维余弦、全局关系或答案正确；问答相关与句子同义不是同一训练任务。
- cells31/36依赖的umap_plot/umap_plot_big不由当前utils.py提供（此前完整读过的文件仅三函数，当前核定义）；wikipedia.pkl未加载。世界杯等历史例子需要日期，本书采用原创例子不搬用。
- 保存数值和HTML属于上游Notebook已有输出；本项目没有调用Cohere、Weaviate或执行单元。

七张新看图片逐张观察：

| 图 | 本轮看见的教学内容 | 使用限制 |
| --- | --- | --- |
| 3-1 | 左侧水果/球类/建筑/车辆二维分簇，右表Apple(5,5)、Banana(6,5)等坐标逐项看；题目询问苹果位置 | 人工教学布局，不是训练得到的2D模型；不能用分类标签手填坐标证明语义学习 |
| 3-2 | 两个问候箭头对应0.39/0.49…与0.41/0.48…，另列上学与故事开头 | 中间省略号不可补造完整向量，也未给模型/度量/全维结果 |
| 3-3 | 8个点组成4对，静态tooltip展示Where does the bear live?，x/y轴有数值 | 静态图不能检查其他tooltip；这是UMAP视图而非原空间距离 |
| 3-4 | title/text/emb三列表，5个可见标题含24-hour clock、The Dark Knight Trilogy、Abella Danger、Cristiano Ronaldo、Carles Puigdemont | 文本与向量均截短，不假称读到完整条目或可从截图恢复所有数据 |
| 3-5 | 稠密点云与Cristiano Ronaldo tooltip；正文写free agent等历史状态 | 只记录图中例子角色，不把旧简介当当前体育事实；二维图不替代检索评价 |
| 4-1 | 加拿大首都问题与Ottawa句子在示意空间近邻，France/Paris较远，颜色句子成簇 | 演示查询—答案相关，不保证任何模型都复现布局；近邻仍须核是否回答问题 |
| 4-2 | Transformer页面按段切块，右侧查询recurrent structure与Background块并排高亮，其他块各映射一组格子 | 三格仅示意维度；图能帮助说明块级定位，不证明返回必然正确，也没覆盖字符偏移、截断、ACL |

4-2.png实际是JPEG。首次抓取脚本错误地假设扩展名保证PNG，f1c546失败；修复后755a1b依据固定commit的大小和Git blob SHA1验证，保留原扩展名、原字节，未重编码。另六张第一次并行请求已完成，恢复时只核既有字节，没有覆盖。

Notebook4的配套说明将GPT训练样本扩增与检索时切块混在一起；本书用输入长度、检索粒度、上下文完整性解释。按ASCII句点切中文会依赖预先改标点，空串加入标题后可能成为仅标题块；“按句就不超长”也无保证。旧台账中的ANN参数、负distance、候选数/查询不同等限制继续有效。

## 尚未完成

- DPR13页已下载和逐页抽取；截至这份初始记录，正文与图表尚未实际阅读。摘要/入口定位不算通读。
- BGE大小写和Normalize加载差异需源码核实，运行路线、版本、分词/截断、权重依赖尚未冻结。
- 1507正文、Lab89 fixture、几何probe及真实模型推理均未产生；不能拿这批研究记录冒充课程接入或实验通过。
- SBERT/BGE/Faiss的读取由作者完成，独立审校仍未完成；1503–1506待独立复核状态不变。

# 1508融合与重排制作进度

## 2026-10-06：接读来源并冻结限定探查输入

续作起点现查23a63a5，工作树干净；上一回合为progress，1507正式接入与私有推送已完成。本章按curriculum-applications.md继续，不缩小全书目标。网站维持218内容+7导航，1503–1507独立复核仍待。

fc9b88准备RRF论文、BERT reranking v5、BGE-reranker-base固定配置/分词资料；66f826抽取并渲染2+5页。d24ae5、1ae1d4全文读取两论文，七页图全部查看，RRF三表与BERT一表一图均核。没有作者代码/训练复现。模型revision2cfc18c9415c912f9d8155881c133215df768a70；权重只有大小/SHA元数据，尚未下载。

4877a4与7549ef全文复读all-in-rag 11/15两篇，380799及8daa19全文复读五份配套/练习代码。Notebook65cells旧全文记录在f46955核原件SHA，当前只定点复读23cells；4c9499中段截断以9b3aa7补读，没有虚增新全文范围。d5fd43两示意图随后view_image；不是实测向量/分数。

4c9499完整可见的模型卡范围129–211、331–418、502–529；814888三配置；6f47fb库分类头/forward和pair模板限定源码。发现单label默认带labels会选MSE，不能拿默认forward冒充官方重排CE；直接推理不用labels。分词器JSON和SentencePiece文件仅准备，尚未运行。

af6a8c生成21条具体来源记录与两个专题笔记。34857f写出原创手算输入与13条完整tokenizer输入，五文件SHA绑定；探查脚本和运行还没发生。接读设计列出八节六题及Lab90要冻结的合同，目前未创建Lab90或1508正式正文。

下一步在本批输入提交之后实现限定tokenizer/手算探查，保存真实结果，然后写1508正文并冻结完整Lab90输入。优先复用Lab89已存完整向量，在同一当前允许集合上执行词法/稠密候选；重排模型路线需独立固定输入合同与权重，不以期望排名筛选模型。Goal active，继续私有commit/push。

## 2026-10-06：真实分词边界、前三节和权重准备

77130b1已把来源/限定输入先提交并push。cebc47完成原创Fraction RRF、重复路/分数单位反例、候选上界和稳定BCE算术；不是模型结果。1508候选前三节已经写出并作者分段复读（b03f91、7d2569、6b57d8），17314B/SHA ee776a8e834a5b2e7fc40b1dff11daf20f30acef8c9991d3657c78f6a036fb07。7d11c1最新静态通过12显示公式、8表、2围栏，开篇四条数据核既有Lab89源身份；4–8节/六题未写，不是全章审校。

原tokenizer探查session41288在30d4ef实际exit1，单/批量一致性断言失败，未生成v1结果。v1脚本和failure记录原样保留；b66328/556d83定位_encode_plus对空text_pair的真假值分支。ce02b8第二次记录完整v2，13cases中11编码和2截断异常；仅empty_document单条9token、批量11token，明确差异。630078回读3449token注释、原文切片/截断/批量padding，未重跑tokenizer或模型。captured_diagnostics为空不代表终端没超长警告，notes如实说明。

新边界包括only_second只删长文20token、longest_first两边各删268、空白仍有token、literal<pad>的attention与position-ID规则不同、组合重音offset未完整涵盖来源码点。没有把offset切片成功等同于全部规范化可逆。完整来源/结果与待实施策略见tokenizer-notes和probe-validation。

6a733d启动固定1,112,206,140B safetensors下载，session40830；5c2e06确认exit0/SHA ced967c45fd1902eb92716c9ceeca7c95a936770ea9db611f5a841b926e33fbd，耗时253.267s。7d2569仅检查头部202tensor：278044417个F32元素、514个I64位置buffer；未加载权重、未模型前向。新的runtime manifest记录已准备状态，早期未下载条目是历史检查点。

Lab90设计已落盘。8307a3发现Lab88/89资料对象字段/签名不同，需要明确适配；b7d492现查Q01保存4项ranking及10项all_scores，深候选可回读全分数，不重跑既有编码器。完整逐请求/失败矩阵与容差仍未冻结，下一步补齐后再实现真实CPU重排，并续写4–8节六题。无活跃探查/下载执行session，均已终止；网站不变，550867仓库仍PRIVATE，Goal active。

## 2026-10-06：Lab90完整输入冻结

续作现查11e9ced干净，上一回合为progress。9451bc核26个main来源的完整分数及空/拒绝状态，Lab87各阶段最大17项；没有重跑旧编码器。66a99f生成完整输入：26继承请求、8浅/深对照、1个c0，共35请求；47异常、6直接pair诊断、191上游文件SHA，固定CPU数值容差与五步训练设计。先冻结后实现，当前模型尚未加载/前向。

首次生成2c5315发现保存view文件有外层view键，留下的只有config.json；755bfa查看真实结构后修正，已有config必须逐字相同才复用，未覆盖不同文件。后续实现不得把这个准备阶段错误说成模型错误或藏成首次全通过。冻结身份见application-rerank-fixtures-freeze-v1.json。

## 2026-10-06：Lab90真实CPU实现、正式产物和作者检查

cd1c656先提交全部输入后实现。核心retrieval.py/7组测试/prepare_model/README落盘；fd9b0e确认首次七组测试exit0（harness91.332s），加载四类keys列表全空，3对单条/批量及首对重复logit差0。未用相关标签规定模型第一名。

正式CLI前发现report路径错误，保留测试核心v1，只改file_identity相对输出目录，79f52f针对性验证绝对/相对路径与六个已有模型文件核验。随后唯一正式CLI session40328在8714b3完成exit0，wall74.652s；35请求=27有结果/5空/3拒绝，实际71pair、24forward batch、75缓存命中，47错误/6pair诊断完整保存。forward+输出检查24.278s不是纯内核或在线双模型性能，旧Lab89未重跑。

e76a31回读316个非report产物SHA、10448token注释、140请求到pair分数引用和222来源片段；所有融合、mask/原生位置ID、原件字节与当前范围检查通过。5pair截断、1个原文字面pad有效位置。实际结果保留失败：Q01最终T05/T06/T03，错误组别的等待记录T06排第二；Q04定义T07高于实际数值T01；Q08无支持仍有排序。浅/深池没有被事后改成期望输出。

作者随后修复测试固定写v1证据导致读者不能重复运行的问题：默认不写，可由LLM0_LAB90_TEST_EVIDENCE指定新路径。24eaa1用AST核所有模型/协议断言不变，并验证三种保存状态，生成lab-validation-v2记录当前test/README与原运行副本差异，未重跑模型。第一次7组测试的原核心和测试脚本仍保留，不冒称当前SHA就是当时测试SHA。

1a4a9c从18个产物抽取正文投影/9个深度对照。正式batch与测试单条相比最大差7.152557e-7，未把测试中0泛化。核心由ccac22/e76a31/92b542全文回读，当前test和prepare在1a4a9c全文读；作者检查见application-rerank-lab-author-review.md，独立复核仍待。

1508正文仍仅前三节；维护状态和code路径已更新，c9294b静态v3通过（17449B/SHA e26450639f067b45d75c89e48d7d94bc80a3f6be60664f10f77ba4f8c402600f，12公式/8表）。下一步直接用保存的真实投影完成4–8节、训练/资源设计和六题，然后全章审校/正式接入/网站验收；不再为写作重跑这些模型结果。当前测试和正式CLI会话均exit0，无待等任务。c9294b现查PRIVATE，站点仍218+7，Goal active。

提交前800c07的diff --check只报告复制的EMPTY-v1.md故意包含空格/Tab/末尾空行。原件和副本逐字相同，保留实验输入及SHA；再次检查只排除这一条明确的空白fixture，其他修改继续检查，未修改全局Git设置或清洗实验数据。

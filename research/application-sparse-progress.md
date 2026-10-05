# 1506制作进度

2026-10-05，root。Goal继续active，整书尚未完成；仓库保持私有。

## 已完成的第一批

- 1505正式章、Lab87与已发生的限定网站验收在c447245完成证据收口并push。沿用2026-09-22真实构建/浏览器证据，没有把2026-10-05的接收写成重新执行。
- 1506接续设计、6份一手来源固定、Datawhale正文/源码/Notebook限定接读已落盘。23个实际阅读单位与14份Datawhale文件身份见source-ledger和sources manifest；4张Notebook图新增下载并亲看，2份既有练习源码只继承旧全文阅读并核hash。
- PRF论文选读15页文字和页图，另读题名/摘要页文字；IIR第11章选读3页文字和页图。未登记整篇/整本通读。Lucene10.3.0 BM25Similarity单文件全文静态读，未执行Java。
- 原创四文档BM25算术探针首次通过41de93。保留正值IDF与RSJ、共同缩放与固定阈值的差异。这不是完整检索器或模型质量实验。
- 34ce02重核ledger/manifest引用的57个文件身份，SHA和长度均匹配；23个阅读单位ID唯一，上游PDF确认被Git忽略。该检查验证台账与文件身份，不重新创造阅读记录。

## 第一批之后的边界

1506尚无正式章，Lab88尚未创建，没有完整检索/分词/倒排执行结果。来源接读、草稿、实现、作者复查、独立复核和最终全书验收须分别记录。

继续接读IIR的词项分析、TF/DF与倒排一手小节，固定小范围中文分析器和唯一打分合同；写前三节后冻结完整输入与手工期待，再实现Lab88。1507向量、1508融合、1509RAG保持各自范围，不在本章提前声称已完成。

来源笔记：reading/application-sparse-source-notes.md。阅读台账：reading/application-sparse-source-ledger.json。版本与文件清单：manifests/application-sparse-sources.json。算术证据：application-sparse-formula-probe-v1.json。

## 第二批：基础接读、前三节与明确实验规则

第一批在b709f87提交并push；64ef30记录成功。随后接读IIR五个网页完整文字（tokenization、TF、IDF、TF-IDF、倒排构建）并固定来源；倒排图与三张统计表实际看像素。中文切词配图未完整核，台账不夸大其范围。补充ledger/manifests独立保存，不改写第一批的历史待办身份。

reading/application-sparse-course-candidate.md现有前三节，23569 B，SHA d96c1ec9d6503c0364fd5ee229781d97618eef7191d2d11ccc4aea9201d6b5fa。四份完整原创文字、六项词表、词项位置、TF/DF/CF及倒排表都明确列出。root分段全文读回候选，未安排独立审阅；不是全章验收。

reading/application-sparse-lab-design.md已经确定course-lex-v1有限最长词匹配、ASCII词/小数、明确符号损失与Unicode边界；打分采用正值IDF和带(k1+1)的BM25，按当前actor允许的非空片段重算统计，以search_text为唯一输入字段，查询去重、同分按ID、空态分开。Lab87接入使用其原candidates边界与可信已校验快照，不重新跑Lab87，也不声称快照注入是通用安全恢复。

716564首次限定检查通过：3节，4公式（均显示式），6表，9围栏，3份JSON；相关metadata身份有效，例子坐标与倒排表匹配。唯一Python片段实际执行并逐字核三行输出；它的输入是手工词项，不能据此称分词器或完整检索器已运行。补充来源台账24处身份引用核过。未构建或修改正式站点。

ced25b再次读取远端，isPrivate=true、visibility=PRIVATE。完整首版、独立复核和最终发布仍有未完成项。

## 第二批之后的下一步

先按lab-design逐份写出完整机器可读的资料/请求/分析边界/错误输入及手工expectations，生成实现前freeze清单；复核后实现Lab88的分析、倒排、逐词评分和Lab87固定快照接入。然后续写后五节与六份解答，按真实实验结果审校，而不是先填输出。

本章尚无formal页、完整Lab88、全章静态/构建/浏览器验收或独立复核。本轮来源已足够支撑当前规则，不继续扩大为其他检索服务、向量模型或多模态产品的审计。

## 第三批：Lab88输入冻结与实际实现

上一Goal轮为实质进展：b9e5012保存前三节及明确合同并push；本轮核工作树干净后继续，没有重启旧进程或重复旧Lab。

2421bad先提交并push完整展开输入：24 toy场景、21分析边界、42错误输入、12 Lab87阶段/actor请求，15个上游文件绑定。9b626a确认7份原始fixture身份与手工位置，retrieval.py当时不存在；freeze、原预期及历史FIXTURES.md保持原字节。

随后实现labs/88-lexical-retrieval/retrieval.py、六组test_retrieval.py和README。分析、统计、倒排与逐词BM25按合同执行；实际调用Lab87原candidates保留权限和旧index/policy拒绝边界，可信恢复不调用advance。错误替换保留状态，无持久化检索缓存。源码审阅额外处理显式None与过大整数的输入边界。

845312六组测试首轮全过，测试运行2.278秒（驱动墙钟2.4726秒），完整输出与代码身份在application-sparse-tests-v1.json；不作为性能基准。b2df3e唯一正式CLI exit0，结果在labs/88-lexical-retrieval/results/reference-v1。76e149回读136个非report产物、26输入副本、36视图和4572次跨视图词项位置，手工分数与实际统计/倒排吻合。42个错误全部按预期拒绝且状态不变，一个绑定文件故障实际发生于临时镜像。

主例实际D1/D2/D4得分1.2155835125774161/1.1330927700028928/0.3138739506660845。S3 learner/teacher各17个非空允许片段，学习率DF=3，来源排名C01/ADDED/NOTES；visitor为空。微型权限对照中不可见资料修改不改变learner的统计/排名，teacher的统计按其可见集合改变。这些是具体输入的离线结果，不是检索质量、模型能力或概率。

作者限定检查见reading/application-sparse-lab-author-review.md；独立审查仍未进行。第一批/第二批的“尚未实现”是历史快照，当前以本节和application-sparse-lab-validation.json为准。

## 现在的下一步

Lab88已实现并通过上述限定离线检查。继续完成1506第4–8节与六份完整题解，把IDF变体、BM25手算、同分/空态、权限/统计变化与真实产物连接起来，再完成全章审校和正式接入。前三节候选源暂未改动，旧限定静态报告仍匹配其hash。站点仍216内容页+7导航；没有把新实验直接算作新正式章、全书验收或公开发布。

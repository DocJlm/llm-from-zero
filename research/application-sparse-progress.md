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

## 现在的下一步

先按lab-design逐份写出完整机器可读的资料/请求/分析边界/错误输入及手工expectations，生成实现前freeze清单；复核后实现Lab88的分析、倒排、逐词评分和Lab87固定快照接入。然后续写后五节与六份解答，按真实实验结果审校，而不是先填输出。

本章尚无formal页、完整Lab88、全章静态/构建/浏览器验收或独立复核。本轮来源已足够支撑当前规则，不继续扩大为其他检索服务、向量模型或多模态产品的审计。

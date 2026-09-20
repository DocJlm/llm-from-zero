# 系统与应用资料：批次12交接

日期：2026-09-19。此为检查点，继续负责语料通读，未表示完整语料阅读完成。

## 实际完成

- llm-cookbook C4完整六篇主线Markdown、六份Notebook及概览/总结/目录变体。逐cell精确匹配已读正文并全文补读差异；运行时JS、图片和完整数据PDF单列缺口。
- Chroma高级检索五份Notebook及helper/概览/总结/目录全文。保存文本与代码均读，图像未像素检查。
- 高级RAG评测四份Notebook及utils/概览/总结/目录全文。所有保存表格、日志和回答读完。长日志260段逐段精确去重映射，非重复段全读，不是关键词摘要。
- 4份评测问题文件及2份requirements从固定提交下载，核对Git blob SHA与SHA256后阅读全文。
- 共41条记录，独立技术正文15篇；累计602条记录、201篇独立技术正文。2670份下载快照SHA256全部通过，待续读队列2410项（含辅助源码、数据和非教程候选，不等于独立文章数）。

## 主要审校结论

1. C4正文对map_reduce/refine/map_rerank的定义错误；Refine“框架只能英文”与Notebook已保存中文输出直接矛盾。
2. C4 Notebook向量相似度输出更换模型后，解释仍沿用旧数值；MMR返回中英混合并没有包含正文声称的毒性信息。属于保存输出与文字矛盾，混库原因仅静态推测。
3. 聊天GUI仍有db_query参数名尾空格、只清history未清面板及来源、固定临时文件等静态问题；Notebook持久索引目录也与前章不一致。
4. Chroma章保存回答将“公共预算收入突破6000亿元”改成“财政总收入即6000亿元”；重排将直接包含GDP数值的候选由第一降为第三；改进不能凭图或模型分数判断。
5. Embedding adapter按单个样本历史最小loss挑best_matrix，无验证集；全1向量输出是矩阵行和，不代表维度相关性；仅UMAP可视化，没有实际适配后检索评测。
6. 高级RAG第2章cell58英文评测调用中文engine；第4章cell74英文题错误追加中文列表，英文列表为空；窗口3之后展示的head仍是旧窗口1记录。第5章cell42/43创建AutoMergingRetriever却将基础retriever传给engine，前半例子绕过合并；后半整合函数已正确传入。
7. 第3章保存16题反馈中Groundedness仅4个有效、Context仅3个、Answer仅8个；缺失不可当完成或零分。部分保存cost=0并不证明无API费用。评委、索引版本、实际传入上下文和指标完成率需在自编实验中逐项记录。
8. 已读依赖文件给出明确历史版本：C4 LangChain0.2.3/Chroma0.5.0/Panel1.4.4；高级RAG LlamaIndex0.9.8/TruLens0.18.1/OpenAI1.3.5。不能写成上游没有版本固定；实际可安装性及模型revision仍未验收。

## 记录与证据

- systems-batch12-cookbook01.jsonl 至09.jsonl，逐篇详细知识点、写作观察、静态疑点和范围。
- systems-cookbook-c4-mirror-evidence.json：Notebook与已读MD的单元映射。
- systems-cookbook-chroma-evidence.json：各Notebook哈希/cell与未读图片清单。
- systems-cookbook-advancedrag-evidence.json：跨Notebook精确重复单元映射。
- systems-cookbook-automerging-log-evidence.json：54711字符日志逐段区间与重复映射，区间覆盖全文。

## 检查范围与继续队列

没有运行上游脚本、训练、外部API、GUI或安装依赖；数值均为上游保存记录，未伪称复现。该批文本全部完成，PDF原文、图像像素与生成式运行时JS保留未读标记。原始完整教程语料仍未全部通读。下一批继续llm-cookbook微调、函数工具Agent、语义检索等选修正文及相关辅助代码，之后回到self-llm/hello-agents剩余源码。

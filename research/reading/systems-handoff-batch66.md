# 第66批：多模态Embedding与检索专项

9条全文：all-in-rag Omni README/脚本/TOML与PowerRAG README/config/main/requirements/sample/questions。新增2独立教程；3小依赖/问题文件按固定commit及Git blob下载，不运行上游。累计1521记录/555独立全文，2857SHA通过，剩1575（P2=1085/P3=490）。台账systems-batch66-rag-supplements.jsonl。

Omni最关键发现：README声称语料每轮重新编码且R1/R2/R3最高检索项保持不变；实际corpus在循环外只算一次，后段scores一直用base[0]（R1 query）比较不变corpus，所以aligned1.0与排名不变由程序构造决定。独立二维反例systems-omni-query-counterexample.json展示，R1[1,0]/R2[0,1]对两个正交文档本应换排名，源码后比较仍只算R1。仅构造算术，没有运行模型或声称实测。fusion含同一query后cos更高不证明检索质量更好；英文同义doc异常不能直接归因nano能力。它适合作为评测变量控制的反例，模型家族事实须另核一手资料。

PowerRAG把文件/document/chunk分清以及只验检索证据有教学价值；parse返回格式与同步DONE是未固定SDK契约，空/非list放过而RUNNING可误判失败，preview260字符可能不够验原文。main默认localhost遮蔽后续base_url别名fallback，已记静态疑点。服务端注册/RSA/凭证脚本全部读但没执行，不扩产品审计。

图片/音视频/两页PDF样本尚未查看，外部GELATO论文、Jina/Google规格、模型remote code和SDK源码未扩大读取，不计本轮一手精读。无打开未读完正文。继续P2/P3。

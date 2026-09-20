# 系统、部署与应用资料：第4批检查点

日期：2026-09-19。继续根代理批准的研究任务；不构成整套语料通读完成。

## 实际完成

本批新增60份配套源码/Notebook全文记录，按每20份保存。40份来自 all-in-rag，20份来自 hello-agents；后者包括FirstAgentTest.ipynb的全部9单元、378行源代码及全部保存的文本输出。配套源码没有冒充独立教程计数。

- systems-batch04-code01.jsonl：RAG C1–C6的20份基础、切块、向量存储、路由、结构化输出和评测源码。
- systems-batch04-code02.jsonl：RAG C4混合/元数据/SQL/重排，C8全部7份模块与入口，C7 tools，共20份。
- systems-batch04-code03.jsonl：Agents C1–C4配套实现及C7六个实现、计算器检查示例，共20份。

累计台账147条，独立完整正文75篇。systems-refresh.py已同步限定11仓库的manifest、inventory及续读队列；2592份下载文本逐份SHA256与清单一致。仍有2831条队列（含代码、正文、重复候选与二进制缺口，不能解释为独立正文篇数）。

## 对正文审查的修正

必须保留来源层级，不能把教材摘录的问题套在更新后的源码上：

- all-in-rag C8 data_preparation.py的父文档ID已改相对路径MD5，正文随机UUID导致重启错配的问题在此源码已修正。但无内容版本仍可能混用旧向量索引与新文本。
- retrieval_optimization.py用内容MD5融合，已不使用正文的id(doc)。相同内容不同来源仍会合并并覆盖元数据，BM25中文分词与后过滤候选不足仍需处理。
- main.py已经接通流式分支，不能沿用正文所示“stream参数未使用”的结论。列表/拒答返回str与生成器仍混用。
- text2sql_agent.py最后一次失败不再做无用修复；然而它直接提交非SELECT语句，并非只读执行器。

## 新的教学与技术观察

- RAG C1把名为DEEPSEEK_API_KEY的值送到AIHubmix端点；改写必须明确服务商、接收端和配置变量，不能只改模型名。
- 视觉Milvus演示的glob会包含同目录query.png，需排除查询自身才能讨论检索效果。图文示例用英文基础模型接中文，不应泛化为中文效果保证。
- hybrid两版单路检索有过滤、融合请求无过滤，比较条件不一致；SigLIP版实际只编码文本，TF-IDF默认英文分词用于中文会产生整段token问题。
- SQL第二版入口只运行写死SQL，并未调用其知识库或LLM生成。SQL能执行与回答正确需要不同检查；未知评分人数填0会改变最小值答案。
- “ColBERT”重排示例实际采用bert-base-uncased的未检索训练表示做MaxSim，适合标为计算机制示意，不能称训练好的ColBERT性能。
- RAG自动评测从前10文档生成15问题、同模型生成和裁判，没有金标准与显著性分析；不据此下普适优势结论。
- Agents Notebook的上游广州轨迹有一次重复同输入搜索，保存的天气/行程没有时间与来源，不是本项目测量。
- Transformer.py仅随机输入前向形状演示；需要补训练标签右移、损失和生成。奇数d_model位置编码、全mask行和FP16负常量是边界检查方向。
- Reflection.py仅生成和自评代码，没有执行或性能检查；“无需改进”的子串终止有否定句误判。Plan-and-solve的每步同样只是模型回答。
- 自定义AST计算器未限制Constant为数字、没有UnaryOp及未知节点显式拒绝；现有test只打印无断言，所谓SimpleAgent集成实际手动调用工具再让LLM描述。
- 多源搜索是顺序回退，不融合，空结果仍拼标题导致误报成功；MySimpleAgent流式路径不执行工具。

## 下一批

继续hello-agents剩余中文主线与对应代码、部署主线。C7 agentic_rag的agent/demo/README、C9图谱实现、附加RAG教程与必要配套代码仍在队列。上游图像像素、PDF/Office和外链正文未隐含标记已读，二进制固定出处见systems-inventory.json与各manifest。

未执行上游代码、联网API、下载模型权重或训练。没有修改站点、创建公开仓库或部署。

# 第 104 批：上下文预算、记忆与 RAG 实现

全文读取同一社区框架副本的 13 份文件：context 两份、memory 入口/base/manager/embedding、types 入口与 working、MemoryTool/ContextFetchTool、rag 入口/document/pipeline。新增 12 条辅助源码全文与 1 条非教程入口记录。pipeline 全文 42284 个脱敏展示字符分三段读完；被脱敏器误判的 `cross-encoder/ms-marco-MiniLM-L-6-v2` 名称从原始 AST 单独核读。

台账：`systems-batch104-context-memory-and-rag.jsonl`。原始 AST 13 份通过；独立反例在 `systems-memory-rag-static-examples.json`。没有导入/运行上游、加载模型、数据库或网络 API。

可用于本书的具体内容：

- 上下文预算必须包含最终问题、模板和引用；按行从头截断会丢掉末尾问题，“必须保留”不能只写在注释里。固定 cl100k_base、字符估算和空格词数各有不同边界。
- 记忆整合在这个副本中是移动原记录并乘 1.1，不是训练模型或抽象新知识；先删源再写目标没有回滚。工具入口关闭自动分类，不能把 Manager 的默认行为套到所有入口。
- embedding 回退复用不兼容 kwargs，TF-IDF 还需要拟合；补零/截断向量维度不保证语义兼容。HF mean pooling 没有剔除 padding。
- 段落切块有不推进路径：当前 80 tokens、下一段 900、预算 800/重叠 100，保留全部当前段后重复同状态。独立有界状态模拟验证了这个控制流，没有触发上游死循环。
- PDF 清理删纯数字行会丢表格数据；跨文档去重会丢第二来源；图排序信号来自候选同文档邻近关系，不等于事实推理。

此副本是固定社区源码，不代表第八章外部安装包的真实版本或当前推荐实现。未扩大外部依赖调查。

累计 2051 条记录 / 592 篇独立全文。2945 下载 SHA 全过。剩余 1048：P2 592、P3 456。下一批继续该副本的存储与其他记忆类型，追踪向量、原始文本和元数据如何对应。

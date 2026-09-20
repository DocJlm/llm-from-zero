# 系统/应用资料批次129–131交接

完成 Personal Information Signaling System 剩余7份源码全文，另补脱敏器误吞的无密钥条件行；7份 AST 解析通过，不导入/运行上游。该项目当前正文/源码队列清空。相关记录是辅助源码，不增加独立文章数。

- batch129：write_report、manage_themes、daily_reminder。日报人工输入；定时来自外部任务计划，脚本无23:30调度逻辑，不延伸为本书操作教程。
- batch130：extract_dimensions、analyze_dimensions、dimension_analysis。LLM抽取和规则建议分离；confidence为模型自报/默认值，不是校准。统计优先提取日期，重提取历史报告会刷新近期。重复维度可使频率大于1。
- batch131：search_youtube_mcp_videos。基础流程HTTP检索+规则排序，无MCP调用；LLM研究只用标题/频道/日期/URL/规则分数，未读字幕或视频。提示明确说推断和可能，不能把结果写成全文研究证据。

具体静态问题：近期次数由int(frequency*(30/7))估算而非实际计数；默认30天窗口缺失时days_without_match=30，与删除阈值60无法相交。独立标准库算术/JSON构造见systems-dimension-statistics-static-examples.json，仅验证局部逻辑，不是项目运行。配置写入失败仍可能被上层显示更新。V1 active/candidate与新themes是两套调用，不把版本差异误报成同算法矛盾。

对本书价值：结构化输出需schema校验、频率要注明单位分母和时间字段、置信分数需验证、检索元数据不能替代原文；不扩充本书工具/UI主题。

当前2328条记录，592篇独立全文，3021下载文件SHA全通过；剩771=P2 342/P3 429。全语料和图片通读仍未完成。接下来继续P2配套源码与必要P3图/样例。

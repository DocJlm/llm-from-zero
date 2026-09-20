# 第146–148批：上下文恢复、模型评分与保存结果

新增19来源，累计2408记录/597独立正文；3052下载SHA全部通过；剩692=P2 268/P3 424。全语料及图片缺口未清空。

- 146：小说生成前端全文，章节POST不携带整个大纲/前文，需后端追踪上下文；仅内存项目ID不等于可恢复项目。1辅助源码，不重计旧后端。
- 147：SoftwareDevHelper剩6来源全读，3 Python AST通过。模型写pytest→退出码→0/100只能证明这组生成测试结果，不能客观测编程水平。保存工具日志但重启仅恢复user/assistant文本，展示历史≠模型上下文；测试按字符串断言ToolResponse是静态契约疑点，外部包未固定运行。
- 148：12来源，两个README、依赖、LoveAnalysis源码/样例/旧输出、三份竞品报告、两份ColumnWriter JSON。Product README20组87%/78%等没交代单位/标注/原始数据，沿第53批Notebook证据：定义工具不代表注册，计划完成口号不代表真检索。本批读到完整三份报告；140100报告中2026信息与截至2025初说明不一致，仅内部日期口径，不查零售经营事实。
- LoveAnalysis样例60行0行匹配源码固定日期正则，stdlib独立复算；主流程直接给LLM原文，因此不声称整个项目必然空结果。negative低信心前标无奈/平淡，后全部计生气/难过；DataFrame与JSON object适配缺口、plt无导入均静态；0–100关系分无真值校准，不作为心理或人际判断。
- ColumnWriter 4文里2个needs_revision=true，总统计0修改且4个一次通过；JSON独立核对。自评与统计不能作质量验收，全文主要概念列表没有可跑配置/实验。7篇生成文本作为2个saved_output文件计数，不算7独立教程。

证据：systems-softwaredev-static-evidence.json、systems-output-score-static-evidence.json；逐份见systems-batch146/147/148。未导入运行上游、模型、pytest、浏览器、金融或聊天分析API；继续P2/P3原队列，无业务主题扩张。

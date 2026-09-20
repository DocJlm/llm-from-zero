# 第15批研究检查点

新增20份完整教学正文/共享源码：算法47—52六份Notebook、14份工具。另53—59为同构占位页，记7份non_tutorial；53全文后逐单元规范化验证54—59只编号不同。累计992路径：724全文、112重复、150元数据/占位、6部分。队列和逐仓库盘点已刷新。

## 实际发现
- MoE路由与并行决策Notebook多为人工字典审计，不能当真实通信/训练实测。
- Online DPO页未实现在线采样、偏好配对、参考策略与优化更新，只比较指标。
- fine_tuning runtime未填cuda_available导致GPU预检必失败；memory_strategy runtime未填baseline_available导致决策必拒绝。
- inference runtime文件句柄/路径接口混用，cleanup会TypeError；共享结果schema为格式化器，不等于证据验证。
- 服务基准把messages序列变单条字符串，改变chat语义；content为空仍可算成功，字符/4不能支持中文token结论；默认报告丢失估算标记。

未执行上游脚本、服务或训练。所有结论来自本批逐行阅读；后续需对Notebook调用环境交叉核对导入路径。开始60起项目和其依赖；剩余algo539路径与DIY26未读、PDF/图表范围待补齐，研究未完成。

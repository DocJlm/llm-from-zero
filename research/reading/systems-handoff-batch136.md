# 批次132–136：规则基线与几何验证器

新增14条：邮件7份、GPS正文/依赖/源码6份及架构图1份。邮件3份Python与GPS4份Python全部仅AST解析；3个新增配置固定提交下载，GPS依赖/图固定提交下载；未运行上游、邮箱/API、几何求解器或绘图脚本。

## 邮件项目

当前7项队列完成。规则分类+regex+模板是demo实际实现，非LLM。README 95%/90%/100%/小于1秒为作者未附评测方法的声称；classified计数非准确率，reminders只是个数相加非调度。独立字符串小例见systems-email-rule-static-example.json，固定垃圾样例仅命中一种spam关键词，未达到阈值2。用途限本书的基线、输出/动作与指标解释。

## GPS项目

README全文包含完整提示/定理表和作者日志；72144字符solver逐段读完，chart/utils/agent_loop也全部读完，架构图完整像素检查。外部数据/GDL/prompt/日志在网盘未固定未读，不扩大下载。当前队列6份完成。

- utils.get_theorems从test的theorem_seqs提取定理名，agent_loop据之过滤system prompt定理表。静态源码显示测试标注参与候选集，不能照搬“不依赖任何问题特定标注”；不夸大为逐题完整答案直接输入。
- chart的context为历史content字符累计，非token/峰值/计费量。模型基线有硬编码数，未核原始出处和预算，不沿用模型排名。
- solver最后状态而非LLM finish决定solved，是可教的验证器分工。但README“根本消除幻觉/完备性/首个/指数优势”无相应证据。
- 函数接口疑点：两处if not直接测试(bool,msg)元组；utils DAG把非空失败字符串作bool；过滤完负几何解后空集合未单独处理；方程排序未同步前提数组；无参apply把无受影响goal与无新fact混淆。独立标准库局部例保存于systems-gps-solver-static-examples.json，未构造/运行上游几何题，不推断实际成绩影响。
- 架构图含Parser/Translator，已读入口仅接受形式化CDL而未实现端到端原图解析/最终证明翻译，明确图与实现范围。

本书价值集中于：候选集的评测泄漏、形式验证器本身的正确性、token成本口径、模型建议与执行判据。不会把各应用操作选题扩入本书。

刷新前2341记录/592独立全文，3025 SHA通过；图记录添加后预计2342/592/3026，待refresh以实际为准。剩余P2/P3和其他图片并未读完，继续原队列。

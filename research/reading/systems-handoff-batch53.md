# Systems reading checkpoint 53

新增20记录：13完整Notebook（所有教学文字/源代码/保存输出）、1无效Notebook的完整源内容、6份对应SRE源码。累计1463记录/546独立正文，2849下载SHA全部通过；剩1633（P1=31/P2=1103/P3=499）。本批 systems-batch53-agents01/02/03.jsonl；无效JSON解析证据 systems-email-invalid-recovered.json。没有执行上游、调用邮箱/API、付费服务或运维命令。

对本书可靠性/实验方法的价值：
- ProductAnalysis PlanSolve定义三工具但没有注册/传入agent，日志依然称已搜索；不能据报告内容证明检索。319.49秒与文中30—120秒也不一致。Simple版本工具只返回固定成功模板；新版正则实现与评测章旧描述冲突。范式优劣缺同工具/模型/预算对照，不纳入既定结论。
- FinReport两个完整保存运行中，贪婪Action解析吞进后续Observation/Finish；AAPL整个报告成为news query，NVDA整个报告成为ticker而404。模型仍把自造Observation视为真实检索。原百分号URL用stdlib解码完整读，非本次实测。示例可转化成原创结构化参数/失败传递实验，不使用其中金融结论。
- SRE Notebook保留API403、空报告、默认7分、0%准确率和0.5秒失败耗时。六源码核实：异常转空、空draft仍ready、评论仅见draft不见原证据。新版investigation有重复调用去重而旧NB日志反复执行，须分清版本。日志query查message/level不查service，未命中不等于无故障。
- Email项目分类评测用整段含预期词判断且异常排除分母；所谓90%/<1s没有保存结果。另一日报JSON语法通过不保证原邮件ID/分类合法，模型失败后生成0封日报；演示仅替换数据仍调用LLM。EmailSmart原文件在首Notebook对象后接18额外cell，JSON无效，实际25cell源内容全部读并记为supporting_code。另一main保存jieba导入失败。
- DataAnalysis保存表格13行与报告三均值不符；统计工具未注册。Healer完整报告对七个不同模型单次分数做bootstrap而目标总体/采样单位不明，不能推稳定性，模块归因缺消融。原作者绝对路径图未查看。
- HelloClaw保存记住后空0KB记忆记录不能证明持久化；stream重复片段和最终正确需分开。其余LoveAnalysis/GiftGenius只抽取工具参数/单位/预算边界观察，不把心理/推荐等产品题材移入书。

剩余主优先项为译文/补充章节31份；教学配套代码和图片仍多，未宣称整个语料读完。继续定量记录，优先补齐核心实现和译文差异。

# 系统应用组第30批交接

2026-09-19。新增20条：7篇独立正文、9份教学Python、4份配置。累计970条阅读记录、322篇独立完整文章；2739份下载SHA256核验通过，无失败。队列2045（P1 323 / P2 1202 / P3 520）。全语料未读完、图像像素未完整审查。

记录：systems-batch30-agents01..08.jsonl。前三篇及证据在前次上下文已完成；本次从Extra09字符11000续读，未重跑已读材料。

- Skills规范/本地skill-creator版本差异：systems-skills-spec-crosscheck.md、systems-skill-creator-local-evidence.json；仅研究原文，不激活这些技能。
- Extra09的普通管道不会自动传stderr；GNU官方Pipelines节定点核对见systems-agent-tools-crosscheck.md。mtime+size不等于原子写入，Summary升为system会混淆来源权限，均静态分析。
- Extra10的四类更新对象可作课程组织，但固定rubric升分不证明真实效用单调改善。各外链项目和论文未扩展通读。
- Extra11的“Playwright界面变化即失效”“所有生产系统必然DOM+视觉”“生产90%与学术30–40%证明混合优势”不能沿用。官方Playwright定位/Shadow DOM与AnthropicComputer Use仅搜索返回段落核验；TinyFish SDK/API未实跑。
- Extra12自然写法与错误账本案例值得借鉴，明确承认frozen eval是validation。更改context仍影响可比性；本地n4与MiMo不同评测规则/预算不能证明追平；完整训练配置/数据外链仍待读。
- chapter11示例：多份训练/评测实际调用全部注释，固定print宣告提升；00并列从原模型SFT和GRPO不是串行；06配置阈值未消费且main覆写config；08误列07命令、总batch漏累积。
- 奖励示例tolerance0.01却称3.14与3.14159超界（差0.00159）；LoRA资源/参数数字没有模块形状和实验条件。应检查RLTrainingTool固定版本后再设计原创实验。

本批不执行上游命令/测试/训练/API，不把示例输出当实测。下一批继续chapter11配套说明、chapter12评测生成材料及其他剩余教学正文。

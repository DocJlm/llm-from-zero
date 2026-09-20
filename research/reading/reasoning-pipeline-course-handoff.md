# 1109《推理模型如何形成》作者交接

日期：2026-09-20。状态：**完整作者候选与静态核验完成，待独立审校及网站验收**。本批只写`research/reading/reasoning-pipeline-course-*`，没有修改docs、labs、旧研究冻结包或Git。

## 可接收正文

- 候选：`research/reading/reasoning-pipeline-course-1109.md`
- ID：`course-reasoning-model-pipeline`；order：1109
- 建议路径：`/zh-cn/course/11-reinforcement/reasoning-model-pipeline`
- 字节：32427；SHA256：`1cf93370fd8062cb58ece4adcdb0783eaa32a278e438468a75111b98346efc13`
- 8节、6题完整答案、26个公式、2张Mermaid、概念伪代码。没有可执行Python块。

主例是原创“6题、每题4分钟、题间5次休息”的29分钟问题，四条假设回答用于分开终答、步骤、语言和完整性。RL信号练习与三题四槽选答练习均是明示的人工固定数值，不是模型成绩。

R1图和概念伪代码明确两次SFT均从V3-Base开始。Zero和Dev2提供筛选材料的虚线与权重训练的实线分开，优化器状态未公开的地方不补猜测。MiMo画Base到RL-Zero和Base到SFT再RL两支；OLMo画Think-SFT的DPO/RL路线及其到Instruct-SFT的warm-start，不将最终Think当作初始化。第二次RL的1700步与末400步通用偏好范围、804745数据的样本含义、六个蒸馏学生各自底座及仅SFT都有限定。解释文字不冒充内部机制证据；训练改变权重与推理预算改变分开。

## 实际来源范围

`reasoning-pipeline-course-reading.md`给逐类范围，`reasoning-pipeline-course-sources.json`保存路径/字节/SHA/读取范围。

本次直接回读R1 v2 TXT 14页（3、4、6、7、8、9、13、20、26、27、35、40、60、61），实际看p6图2和p9表3整页PNG；MiMo v2 TXT 17—20；OLMo v2 TXT 25、43、45、57、63。合计23 TXT+2 PNG。固定PDF身份也保存，但这不是本次重新读完86+28+118页。完整或部分读取本地笔记的具体范围按读取记录区分；首次OLMo笔记组合输出被截断，随后明确回读128—209行，不称全文。

## 实际检查与尚待完成

一次`reasoning-pipeline-course-check.mjs`执行通过，输出在`reasoning-pipeline-course-check.json`。它实际渲染Markdown并严格检查26个KaTeX公式、6答案容器、来源frontmatter和内部依赖/正文链接。10条是正文内部链接计数，不是全部外部引用数。

0模型运行、0训练、0采样、0外部API、0伪代码执行。本批没有为纯文字修改增开数学实验，也没有重跑旧Lab或论文全套检查。两幅图的箭头/文字由作者审查，未声明完成Mermaid浏览器渲染、手机与全站QA；后者由root接入后处理。尚待独立技术/教学审校，没有把推送备份称为验收。

## 冻结入口

```text
.venv/Scripts/python.exe -B -X utf8 research/reading/reasoning-pipeline-course-freeze.py verify
.venv/Scripts/python.exe -B -X utf8 research/reading/reasoning-pipeline-course-freeze.py verify --with-sources
```

默认核8项本批产物；可选项另核45条来源/依赖身份。后者含本地笔记、此前课程和静态渲染依赖，未来正文被正常编辑时这些源SHA可能改变；这不自动否定已经保存的读取时身份。固定快照仍不提交。冻结清单不自哈希，脚本不动态导入来源，也不执行模型/实验。不要为修正文而覆盖这一作者版本的清单；后续root正式页及审校修改应保留版本关系。

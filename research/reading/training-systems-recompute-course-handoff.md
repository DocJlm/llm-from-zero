# 1206完整候选交接

2026-09-20。候选《少留一些中间结果，反向时再算回来》已完成，包括固定Lab68真实结果与六题详解；交root审读和正式接入，未标成网站验收。

- 候选：`research/reading/training-systems-recompute-course-candidate.md`，39787字节，SHA256 `56e8408be79e3094b473dc7ca5a6c2e06cf92c983848ecc63f7873039ae26a73`。
- 作者范围/检查：`research/reading/training-systems-recompute-course-check.md`。
- id：`course-activation-recompute`；order：1206；part：第十二编 · 训练系统与资源核算。
- 建议正式位置：`docs/zh-cn/course/12-training-systems/activation-recompute.md`，URL `/zh-cn/course/12-training-systems/activation-recompute`。

正文从w/x平方链的原创新手例子开始，接16层四段时间线，再推k+n/k、带费用系数的最佳点、O(√n)与递归方案的条件。之后解释固定2.8非重入接口、early_stop、RNG/闭包/可变状态、autocast与默认检查的边界，最后读两条真实一次更新路径和外层保存对象。没有重复本编完整状态账、Roofline或Profiler教程；精度与磁盘恢复均有现存页链接。

三条先修已核实际id/title/link：1201 `course-training-step-execution`、1202 `course-training-memory-lifecycle`、1205 `course-training-precision`；related含1204 `course-training-profiling`。根可在前文的相关列表或内文衔接新增本章，但作者没有改共享docs或catalog。

Lab68结果只读来源为 `results/reference-v1/report.json`，SHA `699d1f7aa538d2f2b2b89a9fedf85614913110af24638f85f96abf22912c4418`。正文记录两次更新16目标、8类检查、输出/全部参数梯度/一步状态相等、F外层63/15槽及33096/2856字节，准确说明槽2为单个空管理槽、早停缺少第二Block与region正常返回。没有读取PT或取得loss标量，没有新增执行、时间/峰值或质量推断。

实际检查：六题与纸面算术核对；两Python块AST；三先修与正文内部路径存在；9显示+116行内共125公式KaTeX解析全部通过。没有整站/浏览器验收，不能据静态公式解析说手机显示已通过。

研究依据继承两篇固定论文及2.8接口的冻结笔记与明确原始源码阅读范围。本轮读笔记/页账，不记作本人重读原论文全文。前五正式章已读；截断输出补齐和一次Windows rg通配路径失败在check如实记录。

本次改动仅candidate/check/handoff三文件；源码/原设计/旧冻结/报告/docs/Git均未修改。作者到此停止改候选，后续采用与网站验收由root负责。

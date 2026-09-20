# OLMo 1/2 四稿与 Lab47：交接到网站整合

2026-09-20。root编写四篇原创草稿，独立代理核查实现、数值、指定原文图表与稿件。当前不计入网站已验收文章；站点保持131篇内容页与7个导航页。此批先进入私有GitHub进度备份，后续整合及浏览器验收仍需完成。

## 成果位置

| 草稿（位于research/reading/olmo-history-drafts） | 正式目标 | id/order |
|---|---|---|
| models/olmo-history.md | docs/zh-cn/models/olmo-history.md | model-olmo-history /119 |
| papers/olmo-1.md | docs/zh-cn/papers/olmo-1.md | paper-olmo-1 /128 |
| papers/olmo-2.md | docs/zh-cn/papers/olmo-2.md | paper-olmo-2 /129 |
| labs/olmo-training.md | docs/zh-cn/labs/olmo-training.md | lab-olmo-training /124 |

四篇共24个详解，分别负责家族形成过程、第一代开放/评测证据、第二代稳定性/数据/控制变量、原创可运行实验。用本书学习助手与小数组组织，不使用easy-vibe课程内容。OLMo3由另一作者交付，相关冻结包另存，未把历史专题冒称整个OLMo家族调查完成。

## 实际验证

- Lab47在`labs/47-olmo-training/`，正式输出`runs/2026-09-20-cpu-v1/report.json`。原18项检查通过；仅小数组、一个公共logit偏移的8次更新和配置整数核算，无OLMo权重、真实大模型训练/推理、GPU测量或API。
- `research/olmo-lab47-review.py`由独立审查者编写并执行，root已读完整脚本、笔记和输出。六份发布配置经Transformers4.57.6 meta构造，全部参数/缓冲留在meta，逐项参数计数吻合。随机2×7输入/gain解析及有限差分、随机5×7损失梯度、新维度参数平均、共同前缀DAG、异cwd整份JSON一致与拒覆盖通过。范围和非目标见`olmo-lab47-review-notes.md`。
- 原四个计算文件未因稿件写作改变；新增`requirements.txt`不改变保存报告的源码SHA。教程中的参数、KV、末步z-loss均与真实JSON核对。
- 两篇论文稿各一段Python代码由独立审校者实际提取执行：评分例给A/B三列结果，detach例给前向4/4和梯度4/0。完整审校记录`olmo-history-editor-review.md`区分笔记阅读、定点原文文字和原图查看，没有重计全篇通读。
- 静态脚本`research/check-olmo-history-drafts.mjs`核4稿metadata、id/related/先修依赖、内链、24答案、KaTeX语法及真实Markdown数学数量。v1修复一处数学后接英文单位导致未渲染；Lab页修订后v2为217公式全部渲染。该检查不证明移动端无超宽。

## 已采纳的审校修正

1. 定义GSM*的200道开发题及表14“最佳单分支”，区分Safety套件均分、AE2长度控制胜率；补PPO/GRPO/value职责。
2. 补第一代shot/CoT/pass@10含义、Alpaca annotator和生成上限。
3. 修CORE official/OLMo2来源目录、图7/重复过滤页码，spike改“至少7标准差”；增长指数补随机初始化、50篇Pile和首末层条件。
4. 保留32B阶段相加6.66T与文内6.6T差异，不无依据解释成舍入。历史笔记32B表9误抄65.3，已追加66.3纠错及直接原图证据，未改上游。
5. Lab的两层网络采用与批量形状一致的公式；预算练习区分替代计划1650与旧方案已运行后的实际累计1700。目标祖先账不包含弃用实验，其研发支出须另记。

## 下一步

先审读OLMo3三稿/Lab48并复核其独立证据，再统一整合这组七页，补必要双向导航。完整build后检查公式、Mermaid、搜索、前后页、移动端/深色/图片和实际可展开答案；使用新的预览端口，不依赖旧build缓存。当前没有启动新预览或浏览器。

Llama草稿与Lab45/46尚待root接手审校；课程后续阶段、其他模型/精读及Datawhale媒体阅读仍未完成。完整首版发布门槛不变；每批制作与审校继续私有push，不等待全书结束。

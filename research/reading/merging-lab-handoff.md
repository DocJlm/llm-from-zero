# 1009与Lab57最终交接

2026-09-20。授权范围已完成：完整1009候选、Lab57及固定实跑结果、作者核验与独立审校。未改正式docs、其他Lab、已有研究freeze；未提交或部署。

## 交付入口

- 章稿：`research/reading/merging-drafts/combining-adapted-models.md`，id `course-combining-adapted-models`，order1009；建议正式路径 `docs/zh-cn/course/10-finetuning/combining-adapted-models.md`。
- Lab：`labs/57-model-merging/`，6个Python文件、fixture、README、requirements及4个reference-v1保存文件。
- 真实执行记录：`merging-lab-formal-run-plan.json` / `merging-lab-formal-run-execution.json`。
- 作者核验：`merging-lab-author-review.md` / `merging-lab-chapter-static.json` / `merging-lab-chapter-check.json`。
- 原文采用范围：设计期 `merging-lab-source-use.json`；新增精确原页与写作状态见 `merging-lab-source-use-supplement.json`。
- 独立审校：`merging-lab-independent-core-review.md`、`merging-lab-independent-handoff.md`、`merging-lab-independent-chapter-review.md`。独立包保持其自己的冻结边界。

## 固定身份

|对象|SHA256|
|---|---|
|完整1009候选|`c5182eab7241ffe08c4f27de559dbb41088d371f2e11403644471f4a984a664c`|
|设计freeze|`461b9741a758850ac77ca4f40e10162ac5aaff3092489aea8e6ea1da8dfdd731`|
|fixture，设计与Lab原字节相同|`69c1a10f927ed068d09b71b19804308a66cefdf32ed4ee8e98fcdaafa530fe54`|
|validation/selection与holdout/selection|`51f2533ba3b674bab9a9a428f00299153d189c828f31be047e270b19f978dd53`|
|测前started|`114df3dd242f8a0e993ab7a974475f17c7eb3548dc8033552753bbb5eac7d84d`|
|最终holdout|`86b5ab291cab69b99f356b8cb35ac9d62aa2c90f5a7fed51fb5751f939d73de4`|
|选中参数身份|`65054405c90b1b887d8d25103645c53df726f6f97ab970f77c653e4f1d5a00cd`|
|独立核心审校freeze|`b85a65a76d8a2de8dd053a35d0956d19d43b4072e6803fd3bf2118d835e8f096`|
|独立保存审校freeze|`93f0a21d91659dd945537c9e4ed2780f13c0d7cd10f6257118c146efe9a13567`|
|独立正文审校freeze|`f4a29013a2782bf35d9ee21dec0bf5302296f42b3da52812212c852769b03a63`|

最终包为 `research/reading/merging-lab-freeze.json`，自身SHA在生成及再次verify输出中提供，避免自引用。创建/复核命令：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/merging-lab-closeout.py freeze
.venv/Scripts/python.exe -B -X utf8 research/merging-lab-closeout.py verify
```

freeze命令只接受新目标文件，后续用verify。核验直接产物/来源及四个直接依赖freeze中列出的产物/来源，不重新运行模型或宣称重新审读全部原始论文。

## 验证结论与采用边界

108处公式语法和网站实际Markdown插件渲染通过（36块、72行内），6题6完整答案，正文唯一Python片段执行通过；6题及两表数字由独立30项检查核对。作者25项机制检查、另一个代理52项不同小例检查、11类重绑定篡改拒绝、全部1184行另一种前向及Decimal计分已通过。没有遗留阻断问题。

主实验固定25条验证记录、17个可选命名候选和12个最终比较项。选择结果 `ties-keep1of3-lambda1of2`，目标留出13/16、保留留出14/16。完整结果保留了不合格、变差与别名重复项。来源是事前人为构造的9参数网络，没有训练过程；留出规则公开，不冒称作者盲测或真实语言模型质量证据。

正文先讲学习助手多份适配权重的使用问题，再手算输出集成/参数平均、共同坐标、greedy成员计数、任务增量、TIES/DARE、LoRA/词表/量化和条件资源账。现代mergekit工程只采用本章必要的版本与参数差异，没有写成工具全面审计或bug清单。easy-vibe仅作讲解方式参考。

原文证据继承已冻Soups、Task Arithmetic、TIES、DARE与mergekit研究；本阶段设计时实际读11份研究笔记全文、4页原文TXT+PNG，写作新增Task Arithmetic p5。没有把他人的通读登记为自己本轮通读。精确范围见两份source-use与独立报告。

下一步由root复核并接入正式1009、全站构建/浏览器/移动端验收与私有push。此章和实验已完整，但没有把私有备份或单章通过称为全书验收。此交接冻结后本代理停止修改本批文件；如有真实问题，另存修订与新验证记录。

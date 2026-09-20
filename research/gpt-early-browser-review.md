# GPT 2018—GPT-3 五页与 Lab29 分批验收

2026-09-20，root。本批通过局部验收，累计89篇正文与7导航；不代表首版完整，不发布。

## 阅读、编辑和代码

root全文读完五篇（含30题答案）、early_gpt.py、check_examples.py、verify_results.py、tokenizer_probe.py、README、SOURCES与来源/交接笔记。集成前核20份交付SHA全部吻合；原稿、旧报告和冻结清单未改。正文放入docs/zh-cn/models/gpt-early.md、papers/gpt-2018.md、gpt-2.md、gpt-3.md、labs/gpt-early.md。

正文修正：模型开头明确Python列表；GPT-2开头不暗示2018原论文已经用任务头实现摘要/翻译；将误用的“高置信区间”改成“高置信度子集”。补上与605/606的相关入口。完整阅读30题推理，不以答案容器计数代替审读。

实际重跑gpt-early-verify.py通过：19组Lab检查、独立保存报告复算与拒覆盖、4段草稿代码、9例固定官方GPT-2真实重新编码及146个原始形状解析。root另外运行verify-gpt-early-published.py，四个已集成正文的Python块逐个独立执行，输出与正文一致，记录reading/gpt-early-published-snippets.json。

Formal report SHA256为1b55044bde4a6eb4916ef0e4351761de01b944075cabca2b8240deed71a75308。没有下载模型权重、执行GPT推理、跑模7扩展训练或验证论文全部实测结果。分词、人工构造数值与论文报告的效果在正文中分开标示。

## 构建与真实浏览器

首次构建19.53秒；390×844检查发现2018的三向量式宽348/容器342，Lab提示预算中文公式宽406/容器342。分别分行、改为已解释的P+G≤T。GPT3一处数学模式内中文改成普通句子，消除该警告。

最终构建19.74秒，27项JS检查通过；只保留原有大chunk提示。4197全新预览五页共156处数学，0个KaTeX错误、0条display公式超宽，页面宽390。30个答案依次真实滚动并点击，每页循环结束后读取open=6；没有只统计details标签就写交互通过。

真实点击2018下一节→GPT2→GPT3，GPT3相关实验→Lab29，Lab相关带读→2018，2018相关模型→早期GPT专题。中文搜索“辅助任务有没有帮助”命中2018表5小节，点击后URL与锚点正确，标题top124.15625，搜索框关闭。桌面1440×1000和手机390×844、浅色/深色已看；console/errors为空。

生成并实际查看7张截图：gpt-2018-candidate-mobile.png、gpt-2018-search-mobile.png、gpt-3-data-mobile.png、gpt-3-data-dark-mobile.png、gpt-early-family-desktop.png、gpt-2-desktop.png、gpt-early-lab-mobile.png，均在research/screenshots。手机宽表保留表内横向滚动，不让整页超宽。

完成后关闭llm0-qa浏览器和4196/4197预览进程。没有创建公开仓库或部署。

## 研究范围

2018和GPT2的全文/图像及选定原始实现来自root先前真实阅读；GPT3的75页文字和55张内容页图像来自协作者既有阅读。本批root审阅协作笔记与正文，不冒记root亲自再通读75页一次。当前OpenAI家族仍缺后续指令、偏好、推理、多模态与现行系统卡的系统展开。

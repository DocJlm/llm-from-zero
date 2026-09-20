# 基础模型、训练阶段与输入资料：两章检查

2026-09-19，新增 `from-base-to-assistant.md` 与 `prompt-retrieval-finetuning.md`，稳定ID分别为 course-base-to-assistant / course-prompt-retrieval-finetuning。

内容核对：

- 以练习题区分原始文本、示范、偏好对和生成后评分，所有候选/概率/奖励明确是教学设计，没有伪装模型实测。
- 区分SFT目标与参数高效训练方式；assistant-only并非全部库或模板默认行为。区分强化学习训练与多次生成/筛选，区分inference与reasoning，Zero不代表无预训练。
- 原创课程手册v1/v2/报名说明用于桌面演练；1页资料直接放输入、多文件检索、参数更新分别定位。注明原始RAG存在可训练模块，广义RAG不应绝对描述成从不训练。
- 100token预算纯假设配置、50token余量手算可核对，未用于推断任何产品真实上下文上限。
- 两篇各5道练习含解答，涵盖误判参数更新、best-of与一次成功率、引用数量、资料版本与检索失败；本章无训练代码或付费服务调用。
- 主要资料定点阅读范围与DeepSeek固定README全文记录见 reading/intro-training-primary.jsonl。InstructGPT与DPO只核摘要的阶段概述，未把它们标为原文带读完成。

工程：生产构建18篇正文＋7导航页通过，稳定ID/相关页/先修图/死链检查通过。两篇在390px浏览器打开，scrollWidth=390；桌面截图人工查看，标题/正文/侧栏正常。前后节链接指向文字预测→训练阶段→提示词检索。移动全文搜索输入“手册”，结果定位到新章桌面演练小节，实际点击后锚点出现在视口内（top约124px）。无console/error输出，服务器和浏览器检查后关闭。

截图：base-assistant-desktop.png、prompt-retrieval-mobile-search.png。尚未逐项屏幕阅读器检查；第一编余下模型/产品、规模与开放、评测、学习路线继续制作，不算第一编完整。

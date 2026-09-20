# 本论文的官方实现入口核查：限定范围

查询日期：2026-09-20。本记录仅核链接身份和入口说明，没有读取/执行训练、搜索或判分实现，没有下载权重，未把第三方代码冒称本论文官方实现。

1. 固定 v1 全文（37 页）没有给出对应 PaLM2 实验完整代码库链接。已缓存 arXiv 摘要页只检索相关链接，不记成网站全文阅读。
2. 打开第一作者[个人主页](https://sea-snell.github.io/)，实际核该论文条目（网页工具行12—15）：只有 paper 链接，没有 code 链接。本次有限核查未定位到作者发布的 PaLM2 实验官方完整代码；这不是证明互联网上绝对不存在。
3. 论文附录 G 指向 Lightman 等人的评分函数。已定位官方 [openai/prm800k](https://github.com/openai/prm800k)，实际核 README 的 Answer Grading/MATH Splits 段（网页工具行333—342）：入口为 `grading/math_normalize.py`、`grading/grader.py`，推荐 `grader.grade_answer(model_answer, gt_answer)`；文档承认判分可能误拒或误收。这里是被引用的评分/数据项目，不是 Snell 等 PaLM2 revision/search 全套实现。未继续读取函数或跑测试。目录链接一次返回 Internal Error，未重复重试。
4. 搜索发现 [huggingface/search-and-learn](https://github.com/huggingface/search-and-learn)，核 README News 和 Citation（网页工具行181—189、230—250）：自称2024-12-16首发、复现 Hugging Face 自己的开源模型博客，并另引 DeepMind 原论文。可作为后续工程入口；不是本论文作者公开的原实验代码。本次不克隆、不读源码、不采纳其数值。

网页是本次读取时的动态入口，不声称固定 commit/逐字快照，也不作为论文实验数值来源。三个网页的上述部分以外不记已读。核心研究证据全部来自已固定 SHA 的 v1 PDF/TXT/PNG。开放复现实现如果以后进入课程，需要另开有界任务锁 commit、读实际采用的函数与配置。

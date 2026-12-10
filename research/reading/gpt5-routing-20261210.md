# GPT-5 首发系统的模型名称、选择条件和预算

2025 年 8 月 7 日的发布页把对话类型、复杂度、工具需要及用户意图列为路由选择的输入。作者还交代了额度耗尽后的较小模型和改进路由所用的反馈信号。这些描述足够解释为什么同一个产品的评测要记下入口和所选模型。发布页没有逐请求的真实分配记录。[Introducing GPT-5](https://openai.com/index/introducing-gpt-5/)

系统卡网页同日发布。此次另对读 arXiv v1，PDF 封面所署日期为 2025 年 8 月 13 日，v1 提交日期为 12 月 19 日。查了封面和引言，目视核过 PDF 物理第 5 页、印刷页码 4 的表 1 及上文。表中六个角色为 main、main-mini、thinking、thinking-mini、thinking-nano 和 thinking-pro，完整名称均有 gpt-5 前缀。引言分别描述了 ChatGPT 的路由、API 直接访问及 pro 的并行测试时计算。对应表支持“哪个名字在旧产品中对应哪种定位”，没有给出训练检查点继承关系。[系统卡网页](https://openai.com/index/gpt-5-system-card/) · [v1 版本记录](https://arxiv.org/abs/2601.03267v1) · [表 1](https://arxiv.org/pdf/2601.03267v1#page=5)

开发者发布文的推理预算、默认输出篇幅和 CharXiv 评测段落分别回答三个问题。模型允许花多少计算，读者看到多长的答案，以及评测是否给了 Python 工具。本文采用的历史例子保留工具条件。此次选读覆盖上述正文、图注或表格；系统卡后续章节与今天的线上路由均在本记录范围以外。[开发者发布文](https://openai.com/index/introducing-gpt-5-for-developers/)

配套材料固定了四个上游文件的字节数和 SHA-256，网页与 PDF 快照保存在忽略目录。校验程序可复查所选段落中的标识、日期与表 1 的六个名称。教材只保存原创讲解、校验值和出处。[快照校验](gpt5-routing-20261210.json) · [校验程序](gpt5-routing-20261210.py) · [家族专题](../../docs/zh-cn/models/gpt5-routing.md) · [本书两个检查点的实验](../../docs/zh-cn/labs/answer-routing.md)

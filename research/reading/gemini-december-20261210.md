# Gemini 4 的家族关系、GraphWalks 和音频输入

2026-12-10。教材[家族专题](../../docs/zh-cn/models/gemini.md#gemini-four-tasks)已有 Gemini 1.0、1.5、2.5 与 3 系列阅读记录。本次读[官方目录](https://deepmind.google/models/model-cards/)及七张卡片的发布栏、模型描述、依赖、输入输出和架构段落。另看 Audio 的渠道、评测入口和局限。目录的卡片日期与评测表自述的成绩月份分别保留。未将七份卡的其余段落或链接的安全报告登记为全文阅读。[下载时间、最终 URL 与原件校验值](../manifests/gemini-december-20261210.json)

| 卡片日期 | 模型 | 从相应段落读出的差别 |
| --- | --- | --- |
| 10 月 13 日 | [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) | 新基座，原生多模态稀疏 MoE。从文字、图像、音频或视频输入生成文字，输入输出共用窗口。 |
| 11 月 10 日 | [Carbon](https://deepmind.google/models/model-cards/gemini-4-carbon/) | 架构与数据说明指回 Argon。依赖关系没有披露完整训练配方。 |
| 11 月 12、18 日 | [Hydrogen](https://deepmind.google/models/model-cards/gemini-4-hydrogen/) 和 [Neon](https://deepmind.google/models/model-cards/gemini-4-neon/) | 两张卡均写由 Carbon 适配。同步输出、后台长生成与输入输出共用上限是三个条件。 |
| 12 月 2 日 | [Live 与 Live Translate](https://deepmind.google/models/model-cards/gemini-4-audio/) | 主要基于 3 Pro，另有 Hydrogen 的扩展能力。输入栏分别列四类和一类模态。共享音频及文字输出这一点，不能据以推断 Translate 也接收视频。 |
| 11 月 5 日、12 月 8 日 | [Omni 1.2 Flash](https://deepmind.google/models/model-cards/gemini-omni-1-2-flash/) 和 [Nano Banana 3](https://deepmind.google/models/model-cards/nano-banana-3/) | 前者沿 Omni Flash 生成带音频的视频。后者基于 3.6 Flash，图像输出标 4K token，文字输出标 64K token。此处的图像 token 计数不能直接读作像素分辨率。 |

## 从结果表回到计分方法

两份方法 PDF 按物理页定位，封面算第 1 页。对两份第 4 页的 Long Context 段落渲染选区，另渲染 Carbon 第 5 页和 Neon 第 6 页，人工对照表头、GraphWalks 行与 BFS (F1) 的单位。Carbon 表自述成绩截至 10 月，该行 Carbon 96.2%、Argon 84.2%。Neon 表自述成绩截至 11 月，该行 Neon 95.2%。两份方法均给出 200 题、256K 至 1M token。这里记录的是发布方成绩，不读取第三方总体排名，不把 F1 反推为全对题数。未审校其他成绩行。[Carbon 方法 PDF](https://storage.googleapis.com/deepmind-media/gemini/gemini_4_carbon_model_evaluation.pdf) · [Neon 方法 PDF](https://storage.googleapis.com/deepmind-media/gemini/gemini_4_neon_model_evaluation.pdf)

[五节点复算](gemini-december-20261210.py)逐层排除已经访问过的节点。两条边都到 D，最短距离为 2 的集合只有 D、E。三种自拟回答得到 F1 分别为 2/3、1/2、1，只有最后一种集合完全匹配。[算术回执](gemini-december-20261210.json)

## 端侧摘要

另读 Chrome 的消息回复方式、摘要接口的下载、用户操作与执行上下文说明。两次本地实验分别验证“仍可读取缓存”和“收到一个对象后的取值”，模型创建次数为零。窗口暴露接口但报告 unavailable 是该次浏览器会话的观察。资料与实验边界见[英文异版与浏览器实测](easy-vibe-browser-editions-20261210.md)。Google 模型卡与方法表只作来源，上游文件及截图保存在忽略目录。

# GPT-6 的历史列能和后来的图直接接起来吗

2026-12-11 局部核读。原文、版面与图表归 OpenAI 等原权利人，未确认再分发许可。仅留来源链接、少量人工转录、原创比较与摘要，原件和局部渲染留在忽略目录。[核验脚本](gpt6-comparison-20261211.py)与[结果](gpt6-comparison-20261211.json)绑定四张卡的官方 HTML 与对应 PDF，后两份 PDF 复用[11 月两份卡的选读证据](gpt62-factuality-20261211.md)。本次收到四个入口与两份新增 PDF 的 HTTP 200。页面标题和下载指向均已检查。封面日期不保证文件后来没有修订。

## 两条曲线各问哪件事

[9 月 3 日 GPT-6 Astra](https://deploymentsafety.openai.com/gpt-6-astra)共 176 页。渲染查看物理 1、24、25、128 页。实读限封面、[7.1 与图 6](https://deploymentsafety.openai.com/gpt-6-astra/gpt-6-astra.pdf#page=24)、8 节开头的修订说明与上下文、[A.5.1 与图 60](https://deploymentsafety.openai.com/gpt-6-astra/gpt-6-astra.pdf#page=128)。第 8 节开头有 9 月 9 日说明。图 6 在先前用户标记过的会话上比较有无事实问题与指定问题重现，图 60 才把 Sol、Luna 放进这组比较。读图先核形状、图例和模拟延迟轴。这里的描述不足以确认和 [11 月 17 日 3.3 节](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf#page=72)采用同一个重大错误阈值。后者还明确更新样本、重跑比较模型。只在同版题上比较，不把过去报告里的数搬进新图。

## 相同的紫色也要再找一遍图例

[10 月 7 日更新](https://deploymentsafety.openai.com/gpt-6-october)共 24 页。渲染查看物理 1、5、15、16 页。选读封面、[第 2 节](https://deploymentsafety.openai.com/gpt-6-october/gpt-6-october.pdf#page=5)对旧版本的说明、[第 6.1 节](https://deploymentsafety.openai.com/gpt-6-october/gpt-6-october.pdf#page=15)与[图 3](https://deploymentsafety.openai.com/gpt-6-october/gpt-6-october.pdf#page=16)。同名的用户报错小节在这里还包括事实密集与高风险两组。对三组都用能访问网络的模型判分，分别数回答和断言。第 2 节提示旧名可能对应后来的版本，这一提醒不能替代某项评测本身的重测记录。

放大两份图 3。10 月图每簇六柱，Luna 在 Sol 前。[11 月 23 日图 3](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=17)每簇八柱，10 月 7 日 Sol 在同日 Luna 前，还多了另一日期的 Luna。按名称与日期重配，分别核三组的回答和断言，共 12 个显示值相同。一个易错处是高风险组的两根相邻柱，10 月 7 日 Luna 的回答一项是 4.5%，Sol 是 4.1%。若机械取倒数第二根，11 月会读成 10 月 29 日 Luna 的 7.8%。

脚本核本地哈希、PDF 路径、选读页位置及人工转录的数值关系，未做自动识图。两次报告显示值相同，仍无法由此判定是否复用了同一批逐题回答、标签或未舍入的分子分母。没有调用模型，也没有通读四份系统卡。

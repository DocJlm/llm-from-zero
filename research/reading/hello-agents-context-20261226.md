# 三个节省比例，究竟各算到了哪一步

2026-12-26。对照 Datawhale 的 [hello-agents 扩展章第五课](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra05-AgentSkills解读.md#L118-L124)，把三幅对比图的数字分开看。假设一段说明把启动时需要的 16,000 个词元缩成了 500 个，后面读说明、取资料和解释结果还要花多少？只凭这两个数字算不出来。

## 图里的三本账

| 位置 | 图中比较的范围 | 复算 |
| --- | --- | --- |
| [第 205 行](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra05-AgentSkills解读.md#L202-L210) | 一边列出 100 个工具，另一边从 50 个技能的元数据开始，另加详细说明和脚本 | 5,000 + 3,000 + 1,000 = 9,000，较 30,000 少 70% |
| [第 596 行](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra05-AgentSkills解读.md#L593-L600) | 发现、读取、任务执行与解释结果四段 | 3 × 100 + 3,000 + 500 + 800 = 4,600，较 16,000 少 71.25% |
| [第 800 行](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra05-AgentSkills解读.md#L798-L802) | 结合第 121–124 行的初始载入说明 | (16,000 − 500) ÷ 16,000 = 96.875%，图上写 96% |

第一行的两份清单连条目数都不同。第二行中间的 500 是一次查询结果的假设长度，第三行的 500 是初始描述。把第二行换成第三行的比例，会把后续读取和解释一并省掉。这三笔都是依图复算，没有测量任何分词器、接口、时延或费用，也不从图上的标签推断一种协议必须一次加载全部定义。

## 后台找到了，应用能引用吗

[扩展章第九课](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra09-Agent应用开发实践踩坑与经验分享.md)的一张图把工具状态、程序数据、供阅读的摘要分别列出。回到本书[第十五编的控制循环](../../docs/zh-cn/course/15-applications/agent-control-loop.md)，可以用 [Lab93](../../labs/93-agent-control/README.md) 验证一个更具体的问题。查找甲组记录时，后台的游标已经前进，应用端能否把这次查找记为已完成？

| 对照 | S01 | S67 |
| --- | --- | --- |
| 第一次查找的后台记录 | 找到 T01，游标 0 到 1 | 同样找到 T01，游标 0 到 1 |
| 应用是否接收第一条返回 | 是 | 否，样例模拟工具执行后返回丢失 |
| 整次过程保存的返回文件 | 2 份，查找和读取各一份 | 0 份 |
| 最后可用的正文证据 | 后续读取建立 T01 证据 | 无，停在 `execution_unknown` |

S67 里工具体确实返回了一次，应用接收计数却是零。两个计数看不同的边界。后台诊断里看得见编号，不能让模型在下一个请求里假装读过正文。即便在 S01，第一次返回也只定位候选，正文来自下一次读取。

首次只取实验目录和研究记录，缺了 Lab90 的语料。改按 `source-bindings.json` 补齐包中六份共享材料，此后从校验过的 [读者 ZIP](../../docs/public/labs/assistant-workbook/assistant-workbook.zip) 取 193 个输入和程序文件，逐一对上源码字节。在独立临时目录运行包内程序，逐项对照包中参考结果的停止原因、调用、接收游标、证据编号、最终检查、可交付标记、请求与工具返回文件记录。67 个预写场景和 3 个固定代码工作流均吻合，20 个变更诊断符合设计。两次检查输出的清单逐字节相同。未比较墙钟时间，没有模型请求，也没模拟发送邮件或执行上游工具。

## 范围与复核

[本轮逐图记录](hello-agents-context-20261226.jsonl)沿用媒体原表的行号，补充扩展章 02、04 至 09 共 44 个位置。核 43 处直接引用。另一个位置 2255 在同一目录，透明背景下部分文字看不清，改在白底重看，左边是临时笔记与记忆的区分。未为它补造正文引用。对照[原表和结果](../manifests/hello-agents-context-20261226.json)，这 44 个位置均为复核。只补主要图文、连线、可辨数字与相邻说明，未核背景小字和截屏以外的信息。七篇既有正文状态不变。

[通用检查](systems_figure_checks_20261226.py)使用仓库外固定资料。首次复查时把本机 Playwright CLI 的 JavaScript 入口作为唯一参数运行此脚本，生成独立预览目录 `llm-from-zero/.references/hello-agents-views-20261226`。通过空白页读取内嵌图像，拦截页面网络请求。已有本次预览时直接在项目根目录运行[本表程序](hello-agents-context-20261226.py)。Python 3.13.7，Lab93 要求 jsonschema 4.26.0。

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath '.venv/Lib/site-packages').ProviderPath
python -B -X utf8 research/reading/hello-agents-context-20261226.py
```

[上游项目说明](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/README.md)标 CC BY-NC-SA 4.0。原图、预览和上游文件均未提交。

统计范围见[六批复查与原 79 表的逐行对照](systems-media-repeat-20261226.md)。本批清单的 progress 从原第 68 表起算，只用于还原复查过程。

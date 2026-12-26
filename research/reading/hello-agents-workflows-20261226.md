# 绿勾亮了，读者会看到什么

2026-12-26。对照 Datawhale 的 [hello-agents 中文第五章](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter5/第五章%20基于低代码平台的智能体搭建.md#L1045-L1147)、[英文对应段落](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter5/Chapter5-Building-Agents-with-Low-Code-Platforms.md#L1041-L1143)和[扩展章第三课](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra03-Dify智能体创建保姆级操作流程.md#L185-L237)。这次沿着插图回看有关段落和代码，保留原来的正文与译文记录。

## 从结果往回读三张图

先看[成品所在的段落](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter5/第五章%20基于低代码平台的智能体搭建.md#L1130-L1147)。画面开头露出了布尔值和几个字段名，接下来才是写给人的内容。回到前一张图，右侧已显示发送标签，左侧的正文输入引用了整个输出。再往前看[格式要求](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter5/第五章%20基于低代码平台的智能体搭建.md#L1088-L1103)，里面分别定义了要不要回复、主题和正文。把这三个位置放在一起，就能解释为什么节点有完成标志，成品开头却还带着结构标记。

按图能确认三件事。上游要求分字段，发送页接收整个输出，结果页可见字段文字。单靠截图不能还原当时各节点拿到的运行时类型，也无法判断截屏外是否另有条件检查。这里没有连接邮箱、运行工作流或发送消息。

换一个读法，从写入库的连线开始。[左侧主线标了 3 项输入和 6 项输出](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter5/第五章%20基于低代码平台的智能体搭建.md#L976-L1000)，另有两条线连到文档和嵌入模块。相邻图里编号、正文能各自成为片段。到检索图，相同的工作时段说明出现了两次。要回答“手上有几条不同的依据”，先按原始记录和片段位置对照。把连线上所有数字相加没有可解释的单位。

## 回到本书的学习记录卡

[第 1503 课的第 4.3 节](../../docs/zh-cn/course/15-applications/structured-output.md)已经区分自动检查与采用条件。拿 [Lab85](../../labs/85-structured-output/README.md) 的 F01 做一次选择。程序收到了完整记录，数值也算对了。此时若给页面一个状态标签，可以写“待人工核对”。若要填入已经核准的答案栏，仍要等检查结果中的 `deliverable` 允许。两处展示使用同一次检查，各取不同字段。

从读者 ZIP 取六个文件，先对下载总表的 SHA-256 和源码字节，再用包内检查程序重放全部 29 条记录，逐一核对包内预期结果。

| 程序返回的状态 | 数量 | 说明 |
| --- | ---: | --- |
| needs_human_review | 4 | F01、F12、F25、F27 都还缺人工核对 |
| content_rejected | 21 | 内容有未通过的检查，具体层次要回看对应记录 |
| incomplete | 2 | 未正常结束 |
| refused | 1 | 拒答事件 |
| service_error | 1 | 服务错误事件 |

29 条的 `deliverable` 全为布尔假。为防止“总是拦住”也能通过测试，另给一个**独立的本地判断函数**八份人工输入。只有布尔真被识别为满足这个单独条件，布尔假留待处理，两个同名字符串、整数 1 与 0、空值及缺字段均报类型或缺失问题。合成的布尔真只检验判断分支，未把它写回 Lab85，也未把状态字段当作已执行的人工审查。这里没有发布操作。

## 对回每幅图和引用位置

[逐图记录](hello-agents-workflows-20261226.jsonl)沿用原媒体表行号，[结果清单](../manifests/hello-agents-workflows-20261226.json)保存七份来源文档、图像标识、引用和本地检查结果。

- 中文和英文第五章各引用 65 张图，顺序一致。按每组文件名编号排列再和原文对照，65 个位置有 32 个顺序不同。比如 [Dify 的分段预览](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter5/第五章%20基于低代码平台的智能体搭建.md#L347-L359)在整组第 5 个位置，文件末尾编号却是 15。章节里的 130 个地址都写了上游 main，本次按仓库内路径映射到固定提交，对应关系不代表远端此刻仍返回相同字节。
- 四份说明页合计引用三张图 12 次。扩展章另有七个位置与第五章共用画面，按固定文件标识和长度逐个对回。[扩展章的查询与分析图](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra03-Dify智能体创建保姆级操作流程.md#L373-L411)分别对应原表 2503、2504 行。图 26 的问题问年龄，露出的饼图画性别。对话里已经给出年龄范围，但要核年龄分布，还需原表或相应的年龄统计。
- 75 个位置合并为 68 份图像。按实际解码有 67 份 PNG、1 份 JPEG，后者对应原表 2274 与 2507 两处，文件名均以 png 结尾。等比缩览核了主要连线、可辨的选择、字段与成品。长画布、背景小字、被遮处、二维码目标和图中音视频链接均未算作逐字或视听核验。

## 复查

[检查程序](hello-agents-workflows-20261226.py)沿用 [上轮图像复核](all-in-rag-setup-20261226.md)和本机仓库外的固定缓存。首次试用了两套环境，一套缺少图像解码库，另一套有一项依赖版本和包内要求不一致。最终用 Python 3.13.7，优先从现有项目虚拟环境读取五项固定依赖，Pillow 12.0.0 仅用于解码核对。以下在项目根目录的新 PowerShell 会话内运行。

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath '.venv/Lib/site-packages').ProviderPath
python -B -X utf8 research/reading/hello-agents-workflows-20261226.py
```

[上游说明](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/README.md)标 CC BY-NC-SA 4.0。上游图未收入教材，不把第三方平台画面当作当前功能、额度或实验表现的依据。本批 75 个位置均已在原媒体表登记，不增加通读数。

统计范围见[六批复查与原 79 表的逐行对照](systems-media-repeat-20261226.md)。本批清单的 progress 从原第 68 表起算，只用于还原复查过程。

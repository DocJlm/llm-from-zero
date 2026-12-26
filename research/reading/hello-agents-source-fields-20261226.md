# 答案图相同，两边的表也相同吗

2026-12-26。接[第五章与扩展章的七处同图](hello-agents-workflows-20261226.md)，补读 [Datawhale 扩展章第三课](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra03-Dify智能体创建保姆级操作流程.md)剩下的 19 张图，以及[安装说明](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Additional-Chapter/N8N_INSTALL_GUIDE.md)的 7 张图。两篇正文已有阅读记录，这里单记配图与对应段落。

## 把结果图往前翻一页

[主章的年龄查询](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter5/第五章%20基于低代码平台的智能体搭建.md#L555-L602)和[扩展章的年龄查询](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra03-Dify智能体创建保姆级操作流程.md#L334-L378)使用同一幅结果图。两个位置在原表中是 2503 和 2276，Git 文件标识相同。再往前各找一张介绍工具输入的配图，这次看到的材料就不一样了。

| 原表位置 | 自定义提示里能辨认的表 | 直接看得到的列 |
| --- | --- | --- |
| 2518，主章图 5.31 | test02 | 编号、科目、名称、获奖类型、获奖项目、获奖级别、获奖时间、主办单位 |
| 2275，扩展章图 24 | student | 编号、名字、年龄、性别 |

两张设置图都放大核过字段。主章图里的定义缺少年龄列。扩展章这一张能说明示例表给年龄留了位置，但看不到里面有哪几行。两处都无法仅靠这张配置图复算结果。还需要当时所用的表、行、筛选条件与查询结果。不能由配置图的差异断定实际执行时一定用了其中哪张表。

反过来，[主章的咖啡图](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter5/第五章%20基于低代码平台的智能体搭建.md#L539-L544)和[扩展章的结果](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra03-Dify智能体创建保姆级操作流程.md#L256-L263)用了相近的请求，文件标识和画面都不同。后者的白杯周围有花，前者深色背景下的杯面有花形图案。若只按问题文本合并样例，会丢掉一次展示。

## 换成学习卡试一次

假设要核对“A 卡做了 4 题”。本地例子只允许按卡名找到唯一一条记录，并把题数限制为整数。这个条件来自算例，实际允许多次练习时，还要指定批次或决定是否求和。

| 输入 | 本例的判断 |
| --- | --- |
| 列只有编号、卡名和标题 | 缺题数列 |
| 有题数列，表为空，或只有 B 卡 | 找不到 A 卡 |
| A 有两行，分别为 4 和 7，正序和逆序各试一次 | 都需要先区分两行 |
| A 只有一行，题数是空值或字符串 4 | 两次均不能取得要求的整数 |
| A 只有一行，题数是整数 7 | 与声称的数字冲突 |
| A 只有一行，题数是整数 4 | 这一条支持声称的数字 |

[检查程序](hello-agents-source-fields-20261226.py)实际跑了上表九份手写输入。只用内存里的小表，没有连接数据库、执行上传的查询或发送消息。参照本书[答案与依据的核对方法](../../docs/zh-cn/course/14-evaluation-reliability/checking-answer-evidence.md)。

## 定位图片也要看对字段

[安装说明第 7 行](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Additional-Chapter/N8N_INSTALL_GUIDE.md#L7)里，方括号内的说明文字看起来像一个文件名，尾数却和圆括号里的实际目标不同。用说明文字去找文件会漏掉这张下载菜单图。其余六张的说明与文件主名相同。按文档目录逐一解析引用，七处均能对回固定资料。后面的空白工作区、触发器清单与执行结果是不同阶段，未因看见按钮就计为已部署。

[本轮逐图记录](hello-agents-source-fields-20261226.jsonl)记录 26 处复查观察。[固定输入与输出](../manifests/hello-agents-source-fields-20261226.json)保存映射和九份算例。扩展章 26 幅图中 7 幅已在前一表登记，现有 19 幅补齐，逐一将文件尾号对回图注数字。其余操作截图按等比缩览核关键位置，未逐字读背景小字。带临时参数的链接和配置值没有转录或访问，未播放图中的视频。

使用与[上轮](hello-agents-workflows-20261226.md)相同的仓库外资料，在根目录执行 `python -B -X utf8 research/reading/hello-agents-source-fields-20261226.py`。上游 [README](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/README.md)标 CC BY-NC-SA 4.0。未复制上游图片。这 26 个位置与原媒体表重叠，未增加正文通读数。

统计范围见[六批复查与原 79 表的逐行对照](systems-media-repeat-20261226.md)。本批清单的 progress 从原第 68 表起算，只用于还原复查过程。

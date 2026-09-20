# 1301 完整候选交接

2026-09-21。写作与作者检查完成，以下文件停止写入，交根任务审稿、独立复核与正式接入。本交接不代表网站已验收。

## 三份产物

| 路径（均在research/reading） | 字节 | SHA256 |
|---|---:|---|
| inference-request-lifecycle-course-candidate.md | 41,725 | `11be2fde72ba3f4c95c510b3647e0ecfad289de6c582cc0254a9bbedf43326e3` |
| inference-request-lifecycle-course-author-check.md | 6,558 | `23ba8987987fd252065f1d817178e35d66369c15b11598fdb64399edb9530122` |

本handoff为第三份产物；其最终身份在交接消息提供，不循环写自身SHA。

标题《发出一个问题以后，模型程序依次做什么》，id `course-inference-request-lifecycle`，order1301，part `第十三编 · 推理与端侧部署`。拟正式URL `/zh-cn/course/13-inference-deployment/request-lifecycle`；本轮未写正式页或目录。

## 已完成内容

完整560行、12节、6份详解、3个深入折叠段。用中文学习助手提问贯穿权重/tokenizer/模板/生成器职责，消息到ID/mask，逻辑前缀与分数形状，eval/禁用梯度/选择策略，新增预算/EOS/停止字符串，返回切片、streamer和Unicode字节边界。包含7种现象排错表及下一次真实演示的固定条件建议，不开展新模型实验。

前置为真实存在的0505 `/zh-cn/course/05-text-language/sampling` 与1002 `/zh-cn/course/10-finetuning/chat-templates-and-labels`；没有用尚不存在的1302–1305占位。相关条目均指现有正式页。

源码结论继承已封版研究：Transformers4.57.6 `753d61104116eefc8ffc977327b441ee0c8d599f`、PyTorch2.8 `ba56102387ef21a3b04b357e5b183d48f0afefc7`。研究freeze SHA `7b19cb851c168e5e86291793a40140bb980463e684706a82baa131a3abfea26d`。真实上游阅读行范围与模式子代理分工仍以原reading/mode笔记为准，不把本轮写作当新增全文源读。

## 检查结果

- 5段Python代码AST通过；前4段仅展示消息与已加载对象接口，没有执行。
- 第5段只读Lab23 JSON的查看代码实际运行一次，3个保存摘要与4步greedy trace正常打印并与正文对应。报告SHA `6203a0b2706b46f37becf980df5bfc8d2851591d5ab3e20f78a9d9c50148ee43`；未改报告、未导入Lab、未抽样或重算频率/PPL。
- 37公式严格KaTeX解析与Markdown渲染计数一致，其中5显示块；9个details闭合、6个完整答案；2个前置id/title/path、2个related ID和3条正文站内链接通过只读定位。
- 作者全文自读。纸面模板/ID/END/UTF-8例与Lab23真实旧结果分开；Lab23明确是手写条件表，不充当LM质量、速度或字节分词验证。

0模型、tokenizer、生成/采样、训练、权重下载、新数值机制、服务或计时执行。没有修改docs、labs、旧研究、公共台账或Git；未构建网站、未做浏览器/移动端验收。根任务可先私有备份完整候选，再安排独立审读与接入。若后续需要修改被审版本，保留身份并注明具体变更即可，不需要为文字修改重复运行旧Lab。

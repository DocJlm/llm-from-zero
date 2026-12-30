# 模型专题新增的 23 处来源

2026-12-30。对照[上次按地址核对的清单](model-source-links-20261227.md)，作者 `ad67eb2fb` 的 462 处专题来源均能按页面与 URL 在 `c987d2f06` 找到，后者在 9 篇专题中还列了 23 处。这里只核增加的入口，不把旧网址算作当日重新访问，也不统计正文内其他位置的链接。

## 哪些可以逐字节复核

[本次程序](model-citations-20261230.py)按课文引用的固定版本取文件正文。19 个文件合计 1,022,883 字节，返回 200，逐份 SHA-256 与七份已有记录中的取值相符。没有下载模型权重或执行上游代码。浏览器中的源码页面与原始文件是两种表示，此处散列只针对原始文件。

- Claude 的修订表和 SGLang 的实现分别对到[后训练变更记录](post-training-revisions-20261227.json)与[文件移动记录](kernel-move-20261227.json)。固定的是具体文件版本，不能用今天的默认分支替代。
- GLM、混元与 Muse 的八个来源连到[发布文件表](../manifests/family-december-20261228.json)。一个例子是权重索引中的映射。INT4 的 2,772 个键指向四个分片名，NVFP4 的 2,778 个键指向五个分片名。键数、分片数与模型参数量不能互相替换。
- Kimi、Molmo 和三个聊天模板对到[文件版本表](model-texts-20261227.json)。另核[早期路由函数](mixtral-selected-20261227.json)、[Large 4 卡片](../manifests/mistral-large4-20261229.json)与[两份预览版参数](../manifests/mistral-five-20261229.json)。两份预览配置顶层维度分别为 5,632 和 3,072。没有据此推断每个草稿层的维度或吞吐。

## 页面能打开时，还要找对段落

[1 月的公告](https://www.anthropic.com/news/claude-new-constitution)解释原则文件怎样参与生成训练材料。[12 月 21 日的修订说明](https://www.anthropic.com/news/updating-claudes-constitution)另有 v2 的用途和变化。核日期时查看各自的 Published 字段，相关报道的日期也会出现在同一页面上。另对照[训练干预说明](https://alignment.anthropic.com/training/interventions/)里的监督微调和强化学习段落，区分材料生成和训练时的实际使用。

[GLM-5.4 发布文](https://z.ai/blog/glm-5.4?lang=en)的普通 HTML 响应只有 1,997 字节。文本检索未取得正文，另在临时浏览器里打开该地址，渲染后可读发布日期 2026-11-23、Loop Transformer 标题、Hybrid KV Cache 小节的全局共享与独立滑动窗口说明。网页首响应摘要只能辨认当时收到的外框。原有[架构阅读范围](../reading/family-december-20261228.md)仍单列。本轮只按这些位置核对，不登记新的整篇通读。

用 `python -B -X utf8 research/first-edition-review/model-citations-20261230.py` 比较[固定回执](model-citations-20261230.json)与历史文件。默认命令不联网。网页内容可变，不能据旧摘要推断现在仍逐字相同。

# 第154–156批：阅读范围、摘要与任务完成

AgentPlatformBase剩36个P2来源完成，累计2501记录/600独立全文；3079下载SHA全通过；剩599=P2 175/P3 424。仍不能标全语料完成。32 Python AST（8 RSS+17平台+7包入口）及source JSON解析通过，未导入执行上游。

本书直接价值：
- RSS默认24来源仅取前10，每源5条；原文提取失败改用最多2000字符feed摘要，状态仍extracted。摘要请求只前14000字符，所谓全文翻译只前16000字符。生成阅读卡片不能代表完整原文阅读。
- HTMLParser属性命中nav/footer等就增加_skip_depth，普通div结束不减，后续正文可能被抑制；仅静态+独立事件计数推演。RSS命名空间encoded与content:encoded匹配问题也只stdlib小例，不运行提取器。
- JSON状态ready/非空summary并不总意味有效摘要：缺字段填暂无，错误文本也入summary；每天“delivered”标的是HTML渲染，非读者看过。重复运行按新条目覆盖同日期HTML，不是累积全日报。
- 适配器把异常转文字/错误artifact后仍agent_completed；runner只看函数返回即task completed。smoke test只查接口、dry_run completed和group-chat键，不能称真实模型/检索通过。dry_run/group guard之前还会cleanup，本次没有执行测试或任何删除。
- RSS缓存分支硬写llm_enabled=True、用最近8条数据库数充digest条数；缓存存在与本次模型调用须分开。前端poll是真服务状态，不是token遥测，事件未按任务ID过滤；单聊界面每次只发新输入，不能推断历史自动入上下文。

证据systems-rss-static-evidence.json、systems-platform-static-evidence.json、systems-platform-remaining-static-evidence.json；详记154/155/156 JSONL。仅研究，不复制业务选题，不运行RSS/API/模型/浏览器/维护脚本，不扩大外部文章清单。

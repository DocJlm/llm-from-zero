# 第162–165批：缓存、资料范围与健康状态

新增55记录；累计2601记录/602独立全文；3095下载SHA全部通过；剩499=P2 75/P3 424。全语料/图片通读仍未完成。

实际范围：45个Python配套文件AST（含短包标记/空骨架），1 TOML解析；SKILL领域角色模板全文。8份行业参考只读各0:850与全标题，按domain_reference/non_tutorial登记，未计全文。root已确认从LLM教程通读范围排除。

本书具体价值：
- 启动日常量_TODAY会使原启动日缓存长期绕过24h判断，自有日期/条件例已落盘；文件缓存financial键不含indicators，不同查询可命中同文件；旧_mx_meta的from_cache=False也可随文件结果重返。缓存命中/内容新鲜/正确查询是三件事。
- MemorySnapshot.from_dict重新设created_at，丢原生成时间；记忆服务实际是仪表盘快照，不是模型会话上下文。偏好转提示函数在已下载项目仅定义未调用，不能把存储偏好称为模型已使用。
- analyze_sentiment服务只是按新闻/研报/公告分组，没有情感模型；缺类别默认NEWS与OTHER归news_items是程序规则。数据工具合并摘要/正文，不代表全文。
- 回放开关只在fixture命中时离线，未命中可走live；fixture只strip，TTL缓存压缩全部空白，两个请求的等价关系不同。capture直接保存raw未校验成功；smoke即使异常响应仍return0且mx_ok未使用，零退出码不等于所有检查通过。未运行这些脚本。
- 健康agent_ready/skills_ready仅检查密钥非空/非占位，不是网络请求；预热失败内层日志后外层可能仍说已完成。旧模板报告生成无LLM，当前API已410废弃，README旧路由表需按版本解读。
- 精简框架pyproject许可声明CC-BY-NC-SA-4.0，上层README写MIT；仅记录逐来源差异，不推定整目录统一许可。无代码复制、安装、部署或外部业务研究。

证据systems-stocksage-cache-static-evidence.json、systems-stocksage-query-static-evidence.json、systems-stocksage-support-static-evidence.json；逐篇162–165 JSONL。下一步继续LLM配套实现/余下P2，保留P3待审。

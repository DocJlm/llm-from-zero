# 第159–161批：接口契约与实际提示

31份来源新增记录；累计2546记录/602独立全文；3094下载SHA全过。剩554=P2 130/P3 424，全语料与图片仍未完成。HelloClaw12个P2支持文件及两项目requirements清空；StockSage已读3文档（英译去重）及14应用源码。

本书具体价值：
- StockSage README明确区分Service直调API、LLM路由、顺序子Agent、JSON缓存和MemoryManager，写法可借鉴，行业题材不移入书。
- 当前应用与第114批已读精简框架接线有实质缺口：registry.execute_tool传input，MXData/MXSearch只取query，因此通常进入空查询返回；两边单独语法正确不能证明连通。自有dict例，不跑上游。
- 数据/舆情/顾问的system_prompt在该框架run/stream_run未进入messages；coordinator传stream_invoke max_tokens1400也只转temperature。已定点复读4函数，与114全文记录衔接，不重复计数。
- 合法路由none与解析失败混同，再按关键词fallback；只看新消息/stock提取history未读取。单Agent路径不接具体原问题约束；综合路径接到的也是子Agent文本而非完整原始证据。
- Reflection默认0轮；数据先替换进initial字符串，框架再format(task)导致含字典花括号的合成例KeyError。只独立stdlib字符串验证，未实际模型运行。stream先prepare完整messages后丢弃，仅取name并重新收数据；和sync生成并非同路。
- 业务流将原始模型text与工具observation都作delta，最终又发Finish正文；保存全部delta可混进中间输出。内层error后外层还可能done，不应仅用done称成功。
- 数据工具每表30行10列、新闻前15条各2500字符；UI另有参数100/结果500截断。应分别标模型输入、来源全文及可见日志范围。

验证：14 Python AST、5 JSON解析；独立正则/模板/dict例。锁文件仅头1600与JSON结构，非全文。证据systems-stocksage-routing-static-evidence.json、systems-stocksage-tool-static-evidence.json、systems-helloclaw-support-static-evidence.json。继续StockSage余下既定P2/P3，不扩展外部业务/产品审计。

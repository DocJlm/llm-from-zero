# 系统应用组第31批交接

2026-09-19。20条：3篇完整独立说明、16份保存输出/导航/发布材料、1份精确重复映射。累计990条、325完整独立文章；2746份下载SHA256全通过。余2025条（P1 320 / P2 1195 / P3 510）。全库及图片审查未完成。

- systems-batch31-agents01.jsonl：分布式配置说明、chapter12导航/运行指南及全部Markdown报告。
- systems-batch31-agents02.jsonl：30题合成数学数据全文、30条judge原始评价、20条win-rate比较、5条BFCL调用/评分、天气MCP说明与元数据。
- systems-aime-saved-output-audit.md：逐项选定数学反例、JSON提取与报告展示问题。
- systems-aime-saved-output-audit.py / .json：自写只读标准JSON解析与确定性算术检查；没有导入/执行上游、训练或API调用。

最重要发现：高分和胜率不保证答案正确。gen_aime_10答案26被写34且judge正确性5；gen_aime_22最小值存在1/125反例而judge给5；gen_aime_29十一进制末两位10要求11整除5的幂，无解而judge给5。判生成胜的5题全有直接错误或条件矛盾。另1号judge自己纠错也错。

19/24/26/27嵌套评价JSON含非法转义，标准解析失败；24/26/27保存分数全3与原始文字不同，具体fallback须核外部框架版本。WinRate第2条原始判Reference胜却因解析失败保存Tie。JSON actual_order保留换序，Markdown误把A总叫生成、B总叫参考；不能由展示错误推出汇总全反转。

Accelerate说明把sqrt(batch比)称线性缩放，ZeRO资源固定百分比无条件；常规运行指南声称自动恢复与已读第6批生成器删除旧checkpoint的行为相冲突。

继续剩余系统正文/部署教程；原始数据只作错误案例，不作为教材数学训练集。

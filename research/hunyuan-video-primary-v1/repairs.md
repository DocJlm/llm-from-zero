# 本批检查中的修正

首次delivery-v1在git diff --check处失败：工程日志新追加段留下文件末尾空行。尚未到后续交付检查，因此不将该次登记为通过。只修剪本次新增段末尾换行，旧工程日志全部字节仍为前缀；原追加版本保存在corrections/implementation-log-before-trim.md，首次退出1与输出保留。

后续check-delivery-v2采用更新后的维护文件校验值，并只将已知delivery-v1退出1列为历史失败，其他阶段仍必须退出0。旧脚本及初版锁不改，追加v2锁与最终检查；不重跑论文下载、数学检查或旧实验。

此前许可差异输出截断后已完整重读1.5 NOTICE；一次尝试读取不带日期的remaining文件发现不存在，实际维护目标为first-edition-remaining-20261021.md，未改错文件。两份上游展示config尾逗号按原样保留，不当成本项目解析器故障。

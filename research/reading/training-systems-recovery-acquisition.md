# 1215 恢复与资源综合：获取和范围

2026-09-21，限定研究已完成，准备交接。只写本前缀及 `.references/training-systems-recovery/`；1214、Lab74 和其它既有成果不改。

本轮复用 1211 的 FSDP2/offload/state_dict 阅读和 Labs66–74 保存维护结论；新读限定于 PyTorch 2.8 固定提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7` 的 DCP save/load、异步 staging、完成元数据和必要文件 writer 接口。只采用实际选中的完整函数和教程，不扩整个存储/分布式框架。

当前预算：0 新训练、0 模型、0机制/资源汇总执行、0 模拟、0 故障注入、0 多进程/通信、0 Torch import、0 下载模型。允许上游文本获取、提取/读图、AST/JSON/SHA。TS-H 只设计同一目标与工作量下最多三个明确假设配置，复用既有证据，Lab75/76 留待接收。

**最初盘点时点记录（保留历史）：** 六个固定 DCP 源文件当时已下载但尚未通读。随后尝试固定 `docs/source/distributed.checkpoint.rst` 返回404，前六文件仍保留；这只是文档入口失败，不是模型/保存执行失败。2.8 API页面当时已定位；浮动 tutorials 页面显示2.14，不能当2.8教程，需要另固定采用的教程身份。

**最终状态：** 使用既有 1211 选定的官方 tutorials 提交 `b5637fab3b5a7a0d5687ca8c865b9045428e03f0`，两份 DCP/async DCP RST 全文（含代码）及同步教程的一幅截图已实际读取。十个固定 PyTorch 源文件只将 reading 明列的完整函数/范围计为已读；API 只读采用条目，不宣称整页通读。复用的 2.8 HTML 和 `_state_dict_utils.py` 保持上游字节，与新下载来源统一记在缓存 acquisition.json 和研究 sources.json。

入口寻找中另有 GitHub API 403、猜测 `.py` 教程路径 404、浮动教程 HTML 获取403；最终按官方页面的 RST 链接和既有教程提交定位成功。这些只是获取失败，没有触发模型、分布式保存或重试训练，也没有绕过登录权限。一次 PowerShell 路径表达式错误后改为明确路径读取，未执行数值。

最终交付包括实际 reading、中文 notes、唯一三配置 TS-H 设计 MD/JSON、sources、handoff、freeze。检查只解析源码 AST、JSON 并核文件字节/SHA；设计公式没有求值，原结果未重算，Lab75/76 没有填入任何结果。

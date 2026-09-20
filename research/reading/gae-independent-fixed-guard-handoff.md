# 修复后四项身份复核交接

2026-09-20。原独立审读包保持原字节；本次是 root 明确追加授权的 4 项有限复核，不是扩大数学实验。

全文读修复后的 `labs/59-advantage-estimators/verify_saved.py`，SHA `560c1b68bf2ea578293d59905553b0bd609823eab17b7ee95e373b3912ba125a`。新函数 `verify_identity` 的完整第 12—49 行由 AST 提取执行；没有导入 checks、没有执行 main 或 44 项作者套件。

设计先保存为 `gae-independent-fixed-guard-design.md`，SHA `5f9e9176f3df527251ced213a3bf3c6e4c22b4d09ac290e9dd55a1412d32d102`，随后只执行一次 `research/gae-independent-fixed-guard.py`：

| 固定情况 | 实际结果 |
|---|---|
| 原 v2 报告 | 接受 |
| device/dtype/threads → cuda/float16/9 | ValueError，Run metadata mismatch: device |
| provenance → {} | ValueError，Provenance inventory |
| mechanisms 来源改指真实 v1 归档/其真实 SHA | ValueError，Source inventory: exact current paths required |

四项都满足预定期望；0 SGD、0 critic 拟合、0 backward、0 数学套件重跑。三份变体的 results/verification 均保持原报告内容。没有失败、改变输入、追加反例或重复选参。

结果路径 `research/reading/gae-independent-fixed-guard-results.json`，SHA `a1bdfaf97cdb7e1c1ed20fd971616f034f80c7324bc3040e433a5a796d6852ae`。原 v2 报告 SHA 仍为 `2b601124b150a6fa5baa60438757ba7e6cdd91144f80655f23513d6ae298308b`；数值生成五文件没有因本次复核改变。

此前旧身份 guard 的三个具体遗漏在这些原反例上已修复，可以接收这项修补。没有声称完成任意 JSON 恶意输入的全面审计，也没有把这四次身份调用算作重新验完数值算法。root 的完整 44 项保存验证和正式网页检查由 root 自行记录，本人未重复。

原历史包：`research/reading/gae-independent-freeze-v1.json`，SHA `e9e8f08e738314bcbfb2503f44cfec3cd27e35f0df39aab3e1df7c97bbaf3b58`，8 产物/30 来源；其中原 verifier 映射到 `gae-independent-author-verifier-v1.py` 同字节快照。这份历史记录不因修复改写。新复核 freeze 单列当前 verifier 与旧包依赖。

本次只写获准的 `gae-independent-*` 新文件，没有修改任何候选/正式稿/Lab/旧冻结/Git。独立审读完成；root 负责最终集成和备份。

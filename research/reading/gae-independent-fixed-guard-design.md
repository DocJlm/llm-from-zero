# 修复后保存身份检查：四项固定复核

2026-09-20。原独立审读包已冻结为 `gae-independent-freeze-v1.json`，SHA `e9e8f08e738314bcbfb2503f44cfec3cd27e35f0df39aab3e1df7c97bbaf3b58`。本文件新增，不改原设计、18 项结果、审读结论或历史来源。

root 授权最多 4 项新检查，并提供修复后的 `labs/59-advantage-estimators/verify_saved.py` SHA `560c1b68bf2ea578293d59905553b0bd609823eab17b7ee95e373b3912ba125a`。已全文阅读新文件，新函数 `verify_identity(report)` 固定五来源完整路径、两 provenance 键及路径、完整 identity、fixture、运行元数据与预算。root 已自行运行完整 44 项保存验证；该协作记录不算本人执行。

新脚本只 AST 提取并执行 `verify_identity` 函数，传入固定原 v2 报告与相同三个内存变体：

1. 原报告应通过。
2. device/dtype/threads 改为 cuda/float16/9，应拒绝。
3. provenance 改成空字典，应拒绝。
4. mechanisms 来源行改指 v1 归档，使用该文件真实 identity，应拒绝。

其余字段尤其 results/verification 不变。无新反例、无新数学设置，不按结果改输入。预期错误类型为 ValueError；错误消息只保存实际观察，不预先要求措辞相同。0 SGD、0 critic、0 backward、0 作者套件重放、0 数值生成。四次调用不导入 PyTorch 或 checks，不运行 verifier 的 main。

先保存本文件，再执行新脚本，结果及 SHA 另存。旧 source 由 `gae-independent-author-verifier-v1.py` 相同字节快照保留，旧 freeze 的历史映射不改。

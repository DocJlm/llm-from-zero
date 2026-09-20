# Lab61 保存验证入口修复方案

原数值运行 cpu-formal-v1 已通过 32 项检查，使用 5 次自动求导、6 个固定差分坐标、0 次优化器更新。其 report.json SHA256 为 7c6b0147fcf7028bd3c34e85c9dd48b77085c0fd5a32f26e4dad647d5ddfff3b，禁止回写。随后相对路径验证在最后的路径身份计算处失败；绝对路径验证通过。首次失败记录另存。

root 已批准以下入口修复，数值不重新运行：

1. 把生成时 verify_saved.py 的原字节保存到 labs/61-ppo-clipping/archived-source/cpu-formal-v1/verify_saved.py。旧来源准确身份是 labs/61-ppo-clipping/verify_saved.py、1316 字节、SHA256 beafe261bfcd035e582186ef03eb4c8115d6997c858c8dc72c838c68a94096bc。
2. 现行同名入口先 resolve() 输出目录。读原报告后，只允许上述准确的旧验证工具身份映射到经实核的归档字节；其余六来源不变。
3. 仅在内存报告副本中把已知旧验证工具身份换成现行验证工具身份，以复用保持原字节的 protocol.verify。报告数值、fixture、来源顺序、其它六来源、provenance 与预算仍严格重建核查。原报告与 storage-checks 的绑定按原始文件字节核验。
4. 输出分别报告生成时验证工具身份、现行验证工具身份与归档映射。新报告若本来由现行入口生成，则直接按现行身份核验。不建立第二套长期 CLI。
5. 修复后各用相对、绝对路径复核一次，保存真实输出；仅标准库公式重建，无新增 backward、critic、优化或抽样。固定的六坐标差分在每次独立验证进程中重算，属于保存审计，不是新数值运行或新选点。

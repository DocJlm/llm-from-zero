# Lab73实际执行记录

2026-09-21。所有生成源码、输入、独立静态审查及root执行前范围已先私有push `a0cccb55194d761353db218fa3745119ccde4f8b`，远端main身份一致后执行。没有修改源/输入/容差或扩大范围。

## 唯一运行

在仓库根目录执行 `.venv/Scripts/python.exe -B -X utf8 labs/73-sharded-training-state/run_lab.py run --output labs/73-sharded-training-state/results/reference-v1`，退出0。报告时间2026-09-20T16:36:38.428535+00:00至16:36:38.727455+00:00，对应北京时间9月21日。时间只为记录身份，不是benchmark。

运行Python3.12.10、Windows11，环境详细字节保存在report，读者正文不写用户设备信息。本次标准库模拟，实际0Torch/模型F/B/worker/网络通信/计时实验。

八组检查全部passed；3AG/2mean-RS，reference_coordinate_update13、candidate_coordinate_update13、sqrt26、checkpoint_write1/read1，各项attempted=completed。22阶段全部complete；52核心比较最大绝对差0。载荷事件模型重算352/304B峰值、192/144B基线，非真实内存。checkpoint.roundtrip_equal=true、restored_alias_is=[true,true]，恢复后无更新。

root随后从 `C:/Users/___________` 以Python/脚本/结果绝对路径唯一执行只读verify，退出0，报告mechanism_calls=updates=sqrt_calls=0。再用标准库读取报告的环境/阶段/检查/比较字段与四文件SHA，没有导入机制或重放数值。

| 原始文件 | 字节 | SHA256 |
|---|---:|---|
| checkpoint.json | 5519 | `15c067d370c9a57c192878d42a3dd75efe070c8b9cd8c991f326f02c886e406b` |
| manifest.json | 2005 | `0670ac163e0310267ef1e76211f72b1be650795b1d691187b1a74df0b9b0f3b5` |
| progress.json | 155361 | `b09a7f2c0de46fb3c91b1774a3d259d5fb33640506921b8421d21f0d60b9818b` |
| report.json | 155361 | `b09a7f2c0de46fb3c91b1774a3d259d5fb33640506921b8421d21f0d60b9818b` |

没有失败包、重试、预热或额外故障场景。原包此后冻结；README和正式正文只新增真实结果解释，不改变生成源码。

独立结果审读已完成：`training-systems-sharding-results-independent-review.md`，11160B SHA `6a415156fadd31d0a975cfd61afeae10d1a6a983ebc6bc6ae2c860b289c9920a`。root已全文接收；审查只读核四原件/九来源、38贡献/52对、保存更新中间关系与载荷区间、39状态值及362细项，无阻塞，没有新增CLI/机制/sqrt调用。正文新增§8.6和README的结果陈述对应此包。

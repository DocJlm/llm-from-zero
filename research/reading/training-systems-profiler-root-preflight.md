# Lab67 与 AMP/checkpoint 接收记录

2026-09-20。此文件写于 Lab67 首次运行之前，不含运行成绩。

## Lab67 静态接收

root 全文阅读 config.json、workload.py 152 行、run_lab.py 415 行、README，以及 implementation-check/handoff。另直接读取 Lab28 decoder.py 109—134 行，确认构造先用默认 FP32 初始化、最后转 CPU float64；本次不重复宣称读完旧 Lab。四份新文件的字节数和 SHA 与交接表全部匹配。

已核固定输入 shift、两路各 3+10+1+1 次更新、S3 与 S5 独立复制、构造/load 后恢复 RNG、p.step 之前登记完成量、活动窗口之后才复制 S5，以及完整原始父子事件字段。普通计时包含同一更新函数内的阶段计数和空上下文成本，README 已说明；它不是无任何观察开销的理想程序。结果保存只读本次生成且已核身份的状态文件，不接受外部检查点。

run_lab.py SHA 为 42e5c530ea6a0adb63f0c986489af2cecfab39826e7298aa8bd9fc824b450862，workload.py 为 79877512854921b407918a6ab686afdf84a555b0a8a65ba44432e8577da39deb，config 为 59093ef303a0220332bffc1a3b4ccf84825889b96ef87f79ecbb9f01bfff261d。后续首次执行使用这个固定来源，不因计时波动增加轮数。

独立设计审查全文读完，D1—D3 已落实到实现。独立源码审查尚在收尾；root 在其稳定结论到达后执行一次既定程序。当前没有导入 Torch、执行模型、采集 trace 或运行 Timer。静态阅读不代替平台可用性或数值结果。

## AMP/checkpoint 研究接收

root 全文阅读 reading、notes、teaching-design、handoff；以 acquisition/freeze 核版本与身份。只读脚本复核 5 份产物、7 份上游、5 份本地读取输入，字节数与 SHA 全部匹配。freeze 自身 SHA 为 97b820a45480cb578cf36e4dd30413405504a5bb860d636a3291b03685c8bbfd。

root 另直接核读固定 2.8 grad_scaler.py 607—677 行、checkpoint.py 738—766 与 1042—1053 行，检查 scaler 状态保存、early_stop 上下文和默认元数据字段。其余采用范围由协作者 reading 的真实记录承担，不把笔记接收写成 root 通读整个框架。

采用时保留三条边界：autocast 管理算子精度而非统一转换常驻参数；scaler 的五项状态不是完整训练状态，普通 step 返回 None 也不能判断 skip；nonreentrant 的默认元数据核对只看 shape/dtype/device，默认提前结束的重算也不保证重放函数所有副作用。2.8 的 early_stop 用专门上下文，不照搬未来版本的关键字。

研究中的数值小例与溢出状态轨迹都是纸面设计，尚无新 AMP/checkpoint 运行。旧 Lab32 的 CPU FP32 结果及 GPU BF16 入口范围保持原状，不增记已验证路径。

## 写作状态

1204 候选机制与练习已写，真实实验段待首次结果；尚未并站。前六节独立反馈中的 RNG 必然变化、CPU total 百分比和重叠区间相加三处歧义已在候选修正，完整审校和正式页验收尚未完成。1205 作者稿与 1206 最小实验设计继续并行，先备份这批已落盘工作。

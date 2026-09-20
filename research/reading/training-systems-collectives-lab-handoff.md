# Lab71静态交接

2026-09-20。四文件身份及静态范围见lab-author-check。root已完成源码/配置/读者说明，固定一次模拟、61远程消息、7快照、16检查；当前0模拟/CLI/真实通信。没有Gloo/NCCL运行。

独立代码审读正在进行，首次执行前源码先私有push。后续入口：

```powershell
python labs/71-distributed-collectives/run_lab.py --output labs/71-distributed-collectives/results/reference-v1
```

已有输出目录拒绝。普通失败保留原状态，不自动换目录/输入/重跑。完成后可在另一cwd以绝对路径使用--verify，只读JSON/SHA和保存值关系，不调用模拟消息生成。四份产物为config、source_manifest、report、artifacts。

剩余：独立代码审查、唯一首次执行、保存结果只读复核、按真实成绩更新README与课程。当前代码未证明实际运行通过，更不证明异步Work、网络或GPU吞吐。1209候选当前仍正确标设计，root正式接入时再据真实结果更新。

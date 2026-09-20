# 1311：资源观察的采用范围

2026-09-21，root 部分阅读 [NVIDIA System Management Interface 官方文档](https://docs.nvidia.com/deploy/nvidia-smi/index.html) 的 query/display/loop、FB Memory 和 GPU/Memory Utilization 定义。浮动文档按当日缓存；没有运行 nvidia-smi。

读者可在另一终端以 `nvidia-smi -q -d MEMORY,UTILIZATION -l 1` 保存周期查询，结束后 Ctrl+C。`-l 1` 是查询间的等待间隔，样本最大值不是真实瞬时峰值；不支持项保留 N/A。FB 用量包括设备/驱动层占用。GPU utilization 表示采样窗口内有 kernel 执行的时间比例，不能解释成峰值 FLOPs 使用率。该步骤不设置功率、时钟或重置设备。

本次获取完整 HTML 仅用于可追溯快照，实际阅读范围为提取文本的 54–119、961–984、1005–1027 行；其中相邻 Decoder 只读到开头，不算完整。前序 web 多段返回截断，采用定义后来用缓存定点补读。HTML 解析只去掉 script/style 并提取文本，不把这种转换称为原文全部阅读。资源采样与安装条件仍需读者记录工具版本、设备身份和轮次时段；本轮没有资源数值或性能成绩。

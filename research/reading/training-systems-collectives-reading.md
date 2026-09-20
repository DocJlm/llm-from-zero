# 1209 通信原语：本轮实际阅读记录

状态：研究进行中；2026-09-20。仅原始资料阅读与实验设计，没有导入 Torch/NCCL/MPI，没有启动进程、通信、模型、计时或安装。下载与索引不计全文阅读。

## 已有资料排重

- `training-systems-course-planning.md`：全文实际读取。继承其中指向的历史台账，不将它引用的整套源码/PDF算本轮重读。
- `smollm-playbook-notes.md`：全文实际读取。基础设施笔记区分 NCCL bus bandwidth、算法带宽和物理链路带宽；不同拓扑/消息长度的曲线不能泛化所有集群。原 MDX 与全部原图本轮未重读。
- `language-batch11n.jsonl`：唯一 Notebook 台账完整读取。旧示例 world_size=1 和仅 rank 0 进入 collective profiler 的边界，说明单卡输出不构成通信证据；本轮不重跑。
- `language-batch31b.jsonl`：assignment2 原文记录全部字段读取。继承 Spring2025 v1.0.4、37 页的原作者阅读，重点 p25 全局/本地 rank、p27 有效目标加权、p29 CPU wait 与 CUDA stream。没有把此笔记阅读登记为本轮 37 页原论文阅读。
- `language-batch11k/11l.jsonl` 仅按路径筛选；此次 collective 关键字筛选无显示条目，不记阅读原代码。
- `curriculum-training-systems.md`：1209 完整9行；1210/1211/1214 与 TS-E/TS-F 规划匹配段。首次大范围搜索和组合输出有截断，未显示内容不补计已读。

本轮选择重新核 PyTorch 2.8 的通信接口和 NCCL 固定版本页面，补齐 API 边界；不重做 CS336 作业，不沿部署产品或模型并行扩审。

## 新来源正在固定

PyTorch 固定 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`（2.8.0）。NCCL 固定 2.27.3 文档档案；它是教学 API 的明确参考版本，不声称当前项目 CPU 轮子带有 NCCL，也不声称它恰是所有 PyTorch 2.8 GPU 发行包捆绑版本。

已在线读 NCCL 2.27.3 `usage/collectives.html` 全部正文，以及 `usage/streams.html` 全部正文。前者5图待逐图实际查看；原生页面只列5种基本 collective，all-to-all 将另核点对点组合页面和 PyTorch 实现，不能拿当前 NCCL 2.31 新接口混入2.27。

已在线读 Sylvain Jeaugey 2019-02-04 NVIDIA 官方 NCCL2.4 博客原文章节、错误处理代码与参考目录；未把页面新增的 AI 摘要作为依据。5个原图待实际查看。博客引用的2009论文以及外链训练论文尚未读，也不引用其独立证明。

PyTorch2.8网页当前只显示了入口/初始化与部分正文，正式范围待固定源码逐段补录。

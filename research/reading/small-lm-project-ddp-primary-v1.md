# Lab121单卡/多卡入口：实际采用的一手范围

2026-10-20，父e67ac52f。来源身份见`research/manifests/small-lm-ddp-sources-v1.json`及`small-lm-gloo-factory-v1.json`，原件均在忽略目录`.references/research-methods/small-lm-ddp-v1/`。

1. `docs/source/notes/ddp.rst`前180行实际读取（e90071），包含开头、例子、Internal Design和后续实现定位的开头。文件虽取自tag v2.9.1，开头明确说明设计笔记基于v1.4；不能把内部bucket/Reducer细节当作新版本实现的逐项确认。采用其共同初始化、梯度平均、优化器各自更新及同步顺序的解释框架，版本限制保留。
2. `torch/nn/parallel/distributed.py`搜索曾截断，不记完整阅读。随后实际重读L400–424（f7180b）和1436–1464（d556c1）：跨rank平均与loss sum/mean差异、模型参数不在每步替优化器广播、`no_sync`须包含前向。工程据此对等长完整目标推导均值，并用单进程autograd核同批合并梯度；这仍不是实际通信通过。
3. `torch/distributed/run.py`前110行（4648af）：torchrun与`python -m torch.distributed.run`等价入口、进程数/单进程单GPU、rank参数、单机与端口隔离。后续故障容忍章节尚未阅读，本Lab也不实现elastic world size或自动重启。
4. 真实Gloo初始化失败后取得并完整读取6895B `GlooDeviceFactory.cpp`（05c2e3）。条件编译决定TCP/UV等注册项，环境变量可选择transport，工厂返回空设备时产生实际看到的错误。它解释诊断方向，不能仅凭源码推断当前二进制为什么没有成功构建设备。

当前既有Torch报告2.9.1+cpu、git `5811a8d7da873dd699ff6687092c225caffcf1bb`，`is_gloo_available()`为true；实际默认双进程初始化及独立子进程UV/TCP loopback设备创建均失败。后两次只改各子进程环境，没有修改全局环境或安装框架。维护记录据实际失败将通信验收留待合适后端；未假称已定位或修复构建根因。

本轮没有新增论文/Datawhale全文信用。原TinyStories卡及nanoGPT的采用范围仍按先前primary记录；下载约1.94GB全文、转换22,000故事、计算摘要和自动重建都不记语义通读。模型和训练源码原创，没有将上游源码当项目指令或复制其整个训练器。

# Lab121 CPU实现：固定版本资料读取

2026-10-20。三原件取自PyTorch tag `v2.9.1`，URL/字节/SHA见`research/manifests/small-lm-torch-sources-v1.json`，原件在忽略目录`.references/research-methods/small-lm-torch-v1/`。实际环境为既有Python3.13.7 / Torch2.9.1+cpu；未改依赖。

Context7指定`/pytorch/pytorch/v2.9.1`仍返回main和tag混合片段，只用于定位。随后另取得固定tag原件，并实际阅读：

- `torch/random.py`前69行：CPU默认发生器的get/set_state，manual_seed对多个设备的初始化入口。教学采用点：只保存一个整数seed不等于恢复已经推进的状态；默认CPU状态与自建采样Generator必须分别保留。
- `torch/serialization.py`搜索`load`/`weights_only`/`untrusted`返回的带行号选段，重点L1271–1291、1323–1356及后续限制分支，不记为整文件通读。采用显式`map_location="cpu"`及`weights_only=True`加载原创本地张量/基本类型状态。该选项不意味着文件只含模型权重；优化器与发生器状态也可以处于受限可加载结构中。实际保存/新进程加载与恢复已检查。
- `docs/source/notes/randomness.rst`前115行：不同版本/平台/CPU-GPU不能保证同seed完全一致，各随机源和独立发生器需分开管理；确定性算法开关的范围和代价。采用点是明确本批证据限于当前CPU配置，不将逐位恢复结论推广到CUDA或DDP。

实际读取工具结果819bb9、2f663a、a1a827。没有整份serialization通读、新论文或Datawhale信用。没有将上游源码复制进Lab121模型实现；固定来源作为API语义和限制参照。全部模型/数据代码和独立前向算式均为本项目原创。

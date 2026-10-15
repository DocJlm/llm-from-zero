# 来源与原创范围

源码与报告的实际阅读范围、版本、疑点分别保存在：

- [InternVL1.5阅读笔记](../../research/reading/multimodal-resolution-internvl15-v1.md)：arXiv2404.16821v2及官方模型revision`5fde09e092da1be5a86ffdae196913570f81c5ad`。采用README188–239的选格/裁剪及modeling_internvl_chat.py168–182的空间重排。
- [Qwen2-VL报告笔记](../../research/reading/multimodal-resolution-qwen2-vl-v1.md)：arXiv2409.12191v2完整52页。
- [Qwen2-VL实现笔记](../../research/reading/multimodal-resolution-qwen2-vl-code-v1.md)：模型revision`895c3a49bc3fa70a340399125c650a463535e71c`，Transformers4.57.3/commit`47b0e478f324b54f177ea7998a0791870fdd0324`。
- [Pillow resize说明](https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.resize)：本次12.3.0，RGB默认BICUBIC；实际已安装Image.py2336–2373逐行核对。1/P模式不同，本实验输入统一RGB。

上游快照保留来源/原许可于`.references`，不提交。Lab中的参数化图卡、5×7字形、坐标/条纹输入、Fraction参考、NumPy实现、包装检查与运行记录为本项目原创。`upstream.py`只从哈希一致的本地快照执行明确的已读函数，保留其路径/行号和修订身份；不在Git重新分发上游函数。

同一研究材料的重复查阅不重复计为Datawhale新增全文；本批新增唯一Datawhale通读为0。图像resize用Pillow已安装行为，不把文档检索或函数调用称为Pillow全库审计。

模型协议新增[固定损失辅助代码及精确阅读记录](../../research/manifests/multimodal-resolution-model-helper-v1.json)：loss_utils.py只读28–67，已安装字节与同commit上游一致；模型LICENSE本批补完全读，旧台账保留当时状态。DDP/FSDP采用PyTorch2.9的输入分配、梯度平均、no_sync、冻结与共享参数限制，只读明确采用的局部，不称整页通读。参数/状态/KV计算见[独立算术](../../research/resolution-resource-arithmetic-v1.json)，权重索引元数据不是权重payload实测。

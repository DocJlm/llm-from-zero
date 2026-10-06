# 1602真实模型路线：固定checkpoint元数据

2026-10-06。Lab98已00bf9a06私有推送且仅作者检查完成。为补全CPU/单GPU/多GPU的真实模型实验设计，查询[google/vit-base-patch16-224](https://huggingface.co/google/vit-base-patch16-224)并固定revision `3f49326eb077187dfe1c2a2bb15fbd74e6ab91e3`。这一步只读元数据，没有下载或加载权重。

实际完整读README104行（含YAML、代码和BibTeX）以及preprocessor_config15行；config读全部非标签映射字段，标签映射只做结构与重名核查，不声称逐项阅读1000个语义标签。网页入口工具turn662view0；raw配置网页工具不可达，随后用固定revision的resolve入口采集原件，e414a7/5661a8/2ca8b4。原件在`.references/multimodal-vit/hf-vit-b16-v1`，manifest绑定SHA。

采用范围：D768、12层、12头、MLP3072、RGB三通道、patch16、224尺寸、QKV bias、dropout0。config中的layer_norm_eps是1e−12，与历史Flax0.3.3的1e−6不同；不能把形状相同当作逐浮点相同。config记录transformers_version=4.13.0.dev0，是配置里的版本字段，不代表本次安装或必须沿用的运行环境。

处理器配置只明确do_resize、do_normalize、size=224和三通道mean/std=0.5。它没有列出重采样方式、除255开关/因子及全部后端选择，因此不能只读JSON就宣布完整预处理合同。下一步按具体采用版本读取ViT图像处理器、resize/rescale与模型插值实现，显式选后端；缺省值也要记录。

模型卡说明权重经timm从JAX转到PyTorch，卡片由Hugging Face团队撰写。BibTeX却列Wu等人的2006.03677，与正文开头的Dosovitskiy等ViT2010.11929不是同一篇；本书采用已经完整核读的正确ViT原文。卡片关于增大模型必然提高性能的表述不照搬；“8核TPU”也不能作为所有变体训练成本的已核依据。样例图片链接及COCO文件未下载/查看，卡片示例代码未执行。

config的id2label有1000项，label2id只有999项。实际重名是crane：134、517，反向表只保留517。后续保存预测和评测时以数值类别ID为主，不先转换成名字再反查，也不把两类合并。此处仅核结构和该重名，不代表重新验证ImageNet标注。

服务器元数据报告model.safetensors为346,293,852 B，LFS SHA256 `1cea07110a4a47edc51420b2dda6f3b8b58e7256e8f44b4ea6aa9696162ccb5d`。这是将来下载时应核的远端声明，不是本地权重已验证；下载字节0，模型执行0。许可元数据标Apache2.0，材料来源与变换链继续保留。

只读包元数据确认现有`.venv-dense`为torch2.9.1+cpu、transformers4.57.3、NumPy2.3.5，可作为下一步固定源码核查入口。此探针没有import模型或运行推理；尚未读该版本ViT文件，也未安装图像相关新依赖。模型实验脚本/分档协议仍待完善，不能把这份intake当作可运行完整模型实验的验收。

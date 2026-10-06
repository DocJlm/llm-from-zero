# Lab98来源与采用范围

- [ViT v2](https://arxiv.org/abs/2010.11929v2)，2021-06-03版。root实际读全文22页及全部页图，含14图9表、参考文献和附录。采用分块投影、CLS/位置、pre-LN编码器、池化/位置与计算对照思路；论文图表数据不伪装成本实验实测。
- [同期官方实现](https://github.com/google-research/vision_transformer/tree/a4920ede0fb269b01e99c30d15a72b6e8e201f99)，按v2日前最后一次仓库提交选择，2021-05-24。读models.py、checkpoint.py、configs/models.py、models_test.py、README、LICENSE和requirements。该选择不证明论文全部实验使用此精确提交。
- [Flax0.3.3采用源](https://github.com/google/flax/tree/v0.3.3/flax/linen)，来自历史requirements固定版本。只读linear.py1–286、attention.py1–274、normalization.py140–192，核维度布局、bias、softmax和LN。未安装或执行这些上游代码。

官方代码的许可为Apache2.0，源快照与许可原件保存在忽略的`.references/`。本实验权重、数值图、案例、标准库参考和后续NumPy实现为本书原创，不转载上游训练材料；需要引用实现机制时保留上述精确入口。README提及的Colab、Mixer和训练流水线没有因为已读README就记成全文通读或已执行。

本书前一实验Lab97核图像文件输入，本实验接数值图，不重复其文件解码。相关Datawhale start-mllm第一/二章已有真实全文和配套代码阅读记录，本章不沿用其课程案例。精确阅读与疑点见`research/reading/multimodal-vit-primary-v1.md`及ledger；本Lab引用这些材料不增加唯一教程已读数。

本实验位置插值明确自定端点/单元素轴合同，LN用中心化方差、GELU用erf表达式，不宣称逐浮点复现历史上游。矩形网格、补边掩码和无效查询池化是本书显式扩展，需要按本实验合同验证。

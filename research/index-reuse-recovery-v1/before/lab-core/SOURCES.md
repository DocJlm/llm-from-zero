# Lab149来源与原创边界

档案世界、DSL、四选六缺失控制、解释器、字节协议、训练/生成方案及本目录实现由本项目原创制作。既有Lab148的角色隔离、不可覆盖输出与完整状态恢复思路作为工程约定延续，未修改该实验。

机制来源是[Hy4官方仓库](https://github.com/Tencent-Hunyuan/Hy4-preview/tree/509799be8cc7bfeb63353e7322b2daddf7f73a28)、[固定HF模型实现](https://github.com/huggingface/transformers/blob/50e35cc0ca18ec19b80653690de553e6decf74f5/src/transformers/models/hy_v4/modeling_hy_v4.py)、[动态缓存实现](https://github.com/huggingface/transformers/blob/50e35cc0ca18ec19b80653690de553e6decf74f5/src/transformers/cache_utils.py)与[IndexCache论文](https://arxiv.org/abs/2603.12201)。相关上游代码标注Tencent/HuggingFace与Apache-2.0；原始快照、许可和实际阅读范围保存在仓库维护目录，不包含在这个核心包中。

本目录未导入或复制整套上游模型，未分发发布权重、词表或论文。公式与算子在原创小维度实现中重写；这里的六层Dense、字节词表、稳定有效top-k、gather读取、显式KL训练分支和拥有身份的不可变缓存，均不等于Hy4生产实现。原生HF索引器no_grad与本实验可微KL分支尤其要区分。

iHC式门在FP32累计，FP64模式仅为数值检查保留双精度；发布源码强制FP32的细节因此不能直接套到FP64检验。训练初始化fn std0.02、线性权重std0.03是本实验配置。主对照无MoE、MTP、FP8或GPU内核，不报告生产速度。

已有核查：固定generated/config/modular与专用tests全文、缓存/loss/名称映射按范围读；原生算子体CPU合同与实际词表检查在`research/hunyuan-hy4-code-v1`。官方iHC文章获取缺口仍保留，不能把采用公开实现算成文章全文。本文未新增Datawhale或论文通读信用。

当前核心结果在data-check-v3、protocol-v1、model-v2、targets-v1和estimates-v1目录。model-v1是保留的失败计数；完整失败日志与core-source-v1/v2/v3快照保存在仓库`research/index-reuse-core-v1`，不是模型质量结果。训练、完整生成/保存恢复、读隔离与评分仍待后续实现。

# Lab149来源与原创边界

档案世界、DSL、四选六缺失控制、解释器、字节协议、训练/生成方案及本目录实现由本项目原创制作。既有Lab148的角色隔离、不可覆盖输出与完整状态恢复思路作为工程约定延续，未修改该实验。

机制来源是[Hy4官方仓库](https://github.com/Tencent-Hunyuan/Hy4-preview/tree/509799be8cc7bfeb63353e7322b2daddf7f73a28)、[固定HF模型实现](https://github.com/huggingface/transformers/blob/50e35cc0ca18ec19b80653690de553e6decf74f5/src/transformers/models/hy_v4/modeling_hy_v4.py)、[动态缓存实现](https://github.com/huggingface/transformers/blob/50e35cc0ca18ec19b80653690de553e6decf74f5/src/transformers/cache_utils.py)与[IndexCache论文](https://arxiv.org/abs/2603.12201)。相关上游代码标注Tencent/HuggingFace与Apache-2.0；原始快照、许可和实际阅读范围保存在仓库维护目录，不包含在这个核心包中。

本目录未导入或复制整套上游模型，未分发发布权重、词表或论文。公式与算子在原创小维度实现中重写；这里的六层Dense、字节词表、稳定有效top-k、gather读取、显式KL训练分支和拥有身份的不可变缓存，均不等于Hy4生产实现。原生HF索引器no_grad与本实验可微KL分支尤其要区分。

iHC式门在FP32累计，FP64模式仅为数值检查保留双精度；发布源码强制FP32的细节因此不能直接套到FP64检验。训练初始化fn std0.02、线性权重std0.03是本实验配置。主对照无MoE、MTP、FP8或GPU内核，不报告生产速度。

已有核查：固定generated/config/modular与专用tests全文、缓存/loss/名称映射按范围读；原生算子体CPU合同与实际词表检查在`research/hunyuan-hy4-code-v1`。官方iHC文章获取缺口仍保留，不能把采用公开实现算成文章全文。本文未新增Datawhale或论文通读信用。

核心结果继续保留在data-check-v3、protocol-v1、model-v2、targets-v1和estimates-v1。核心model-v1失败及源码快照见仓库research/index-reuse-core-v1。完整流程的train-full/paused/resumed、generation-check-v1、training-check-v1、scoring-controls-v1、isolation-v1和score-greedy-v1分别记录真实训练、恢复、控制与成绩，不能混成一条学习曲线。

完整运行使用原始data-v1；未更改核心数学源码。source-contracts.json是核心阶段身份，runtime-source-v1.json是完整流程身份。训练与生成的checkpoint按角色绑定源码，验证时使用weights_only=True加载本实验自己的张量/原始类型；张量仅本地保存，包内保留结果与校验记录。CPU使用当前已有Python/PyTorch，不安装新依赖或下载上游权重。

一次贪心恢复编排的两个子命令都成功，末尾校验器却因父进程使用-S而无法导入Torch；保留失败日志，并在正常环境独立核验现有结果，没有重跑生成或掩盖失败。完整便携检查命令为verify-workflow.py；其短输出预算不用于模型能力结论。

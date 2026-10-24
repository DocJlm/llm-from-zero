# 来源与原创选择

- [Hy3正式固定仓库](https://github.com/Tencent-Hunyuan/Hy3/tree/b20268970234437e73665fdce202e574eda598f5)：主配置、微调/RL入口和公开评测背景。
- [固定HF模型配置](https://huggingface.co/tencent/Hy3/tree/a960ebc3da325ba167f069f76c41eb62c9280d22)：显式head_dim、首层Dense/其余MoE、sigmoid选择、专家偏置、缩放与单MTP声明。
- [Transformers5.6.0模型源码](https://github.com/huggingface/transformers/blob/3e80155a968c1080f11b2710e8b31741ac5ab0ed/src/transformers/models/hy_v3/modeling_hy_v3.py)：QKnorm→RoPE、选中权重与共享专家的计算。该入口不执行MTP，不能作为完整辅助模型运行证明。
- [固定vLLM MTP源码](https://github.com/vllm-project/vllm/blob/1a1540480dd202a14067cac3eb5c2449f6fd38ef/vllm/model_executor/models/hy_v3_mtp.py)：嵌入/前表示拼接、末端归一化、共享输出与复用单层的背景。上游代码Apache-2.0，版权归Tencent/HuggingFace/vLLM贡献者等。本包不复制、导入或分发上游模型代码/权重。

本实验DSL、512世界数据、两套求值方法、字节协议、证书、四层小模型、参考计算及缓存校验为本书原创；common与缓存拥有者思路沿用本书Lab145–147。不是Hy3逐行缩放或生产训练配方。Stable TopK并列顺序、FP64参考累积、1个原创辅助块、教师消费位置与独立缓存是明确教学选择；并未实现Hy3所有框架、GPU融合内核或生产服务。

前期实际阅读范围与62/88项采用检查分别保存在研究目录hunyuan-hy3-primary-v1、hunyuan-hy3-code-v1、hunyuan-hy3-integration-v1。本包的原始运行结果属于原创Lab148；没有把先前模板/源码检查当作本模型的训练结果。

core-v3修正中间padding留下的MTP位置缺口，保留消费词元真实位置；新增EOS后续拒绝与数值配置检查。旧实现/检查和实际失败在research/rule-drafts-core-v1保留。训练、完整推测生成/恢复与独立评分已在recovery-v1接入；旧core包保留，当前完整便携交付另有版本，不能混用结果身份。

数据v2移除输入中MISSING任务名，缺失与已知规则统一CURRENT查询；任务类别保留在元数据供分组评分。原v1的512缺失题存在名称捷径，旧源/数据/核心包均保留；当前core-v4包采用data-v2和已修复的MTP计算。


新增checkpoint/training/generation/sampling/scoring及检查脚本为本书原创，沿用Lab147的恢复、读审计和失败分母思路，随机接受推导沿用Lab78。没有导入上游服务或原生训练框架。Lab148明确采用目标锚、单辅助层递推、目标核验后教师缓存刷新、只屏蔽PAD和每请求RNG；不是对vLLM吞吐或Hy3完整MTP实现的复现。原文阅读范围仍以前期台账为准，本批未增加论文或Datawhale通读信用。

本书原创内容沿用仓库CC BY-NC-SA 4.0许可；上游链接的Apache-2.0来源保持原版权归属。本包不含依赖、上游快照或权重。CPU诊断输出是真实运行，scoring-controls中的正确输出明确是人工评分控制，不是训练成果。

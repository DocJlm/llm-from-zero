# mergekit：现代实现与 1009 写作依据

日期：2026-09-20。这里记录已读官方资料和小算例，不是合并模型的复现报告。

## 1. 固定哪个版本

官方仓库为 [arcee-ai/mergekit](https://github.com/arcee-ai/mergekit)。本次固定 commit `9eeb539892c6753b032ea164e818b44a8c7a401b`，提交时间 `2026-09-12T05:24:42+02:00`，标题 `New merge method API (#706)`。该提交的 `pyproject.toml` 写版本 `0.1.5`；这是固定 Git 快照的版本字段，不冒称某个已验证的 PyPI 发布包。`v0.1.3/v0.1.4` 标签不是本次 HEAD。

只获取并阅读实际需要的文档、配置和实现：30 个文件全文、2 个文件的明确片段。完整行号/SHA 在 reading-ledger；没有通读整个库，也没有安装或导入 mergekit、PEFT，未下载权重、训练、评测或部署。官方 PEFT 文档另存 `v0.21.0` URL 和精确页面字节。

本次依赖声明是 Python >=3.10、Torch >=2、Transformers >=5,<6、PEFT >=0.18；可选 vLLM 指定 0.7.2。源码声明的版本范围不是我们实际验证过的兼容矩阵。许可字段是 LGPL-3.0-only；模型权重与数据的许可仍须分别核实，工具许可不能替代模型授权。

## 2. “合并”不是一个固定公式

已完整阅读 `docs/merge_methods.md`。它给出的路线包括权重平均、SLERP/多模型插值、任务向量、TIES/DARE、其他剪裁和自适应方法、层拼接等。1009 的工程段宜聚焦读者已经推导过的线性平均与任务向量，再讲 TIES/DARE 的配置。其余方法可以做明确标注的资料入口；本次没有逐个复核那些方法的数学实现，不能把文档介绍统称为已复现。

固定实现入口是 [registry.py](https://github.com/arcee-ai/mergekit/blob/9eeb539892c6753b032ea164e818b44a8c7a401b/mergekit/merge_methods/registry.py#L60-L95)。这组默认值有实质影响：

| 方法 | 稀疏化 | 符号共识 | normalize | rescale |
|---|---|---|---|---|
| task_arithmetic | 无 | 无 | false | false |
| ties | 每个张量的绝对值 top-k | 加权 delta 求和后选符号 | true | false |
| dare_linear | 独立 Bernoulli 保留 | 无 | false | true |
| dare_ties | 独立 Bernoulli 保留 | 加权 delta 求和后选符号 | false | true |

`weight` 对每个非 base 输入必填；`density` 默认 1.0，表示保留比例；全局 `lambda` 默认 1.0。因此不能把 “DARE 默认已经随机删掉大部分参数”写进正文：若没设 density，当前路径没有随机稀疏化。`int8_mask` 只改变共识掩码的 dtype，不等于模型 8-bit 量化。

对某个待合并张量，记共同基座为 b，各输入任务差为 d_i=θ_i−b；S 表示稀疏化。实现先算 u_i=w_i S(d_i)，然后才选共识符号。在 TIES 路径，某坐标的符号由 Σu_i 是否非负决定，恰好为零时选正号；零 delta 本身 sign=0，不会当作正号保留。保留掩码 m_i 后，默认 normalized TIES 输出为：

`b + lambda * (Σ m_i u_i)/(Σ m_i w_i)`。

分母恰好为 0 时用 1；无共识路径分母绝对值小于 1e-8 时用 1。`normalize=false` 则不做这一步除法。以上解释通常先限制非负权重；源码接受的数值类型本身不代表负权重一定符合读者预期。源码 [generalized_task_arithmetic.py:91–172](https://github.com/arcee-ai/mergekit/blob/9eeb539892c6753b032ea164e818b44a8c7a401b/mergekit/merge_methods/generalized_task_arithmetic.py#L91-L172)。

例子：同一坐标 d=[3,−2]，w=[1,2]。加权后为 [3,−4]，选择负号；normalize=true 得 −4/2=−2，false 得 −4。先用未经加权的 [3,−2] 选正号会得到另一结果。另一例：b=10，两个子模型参数为12、14，任务差相加是16，平均任务差是13。只改变 normalize 就改变更新幅度。

### DARE 的当前实现不能直接套论文的无偏解释

[sparsify.py:23–74、114–130](https://github.com/arcee-ai/mergekit/blob/9eeb539892c6753b032ea164e818b44a8c7a401b/mergekit/sparsify.py#L23-L130) 先采样 mask，再按 `||d||₁ / ||mask*d||₁` 恢复该张量的 L1 范数。任一范数小于 1e-7 时直接返回被遮挡张量。`GeneralizedTaskArithmeticMerge` 的 rescale=true 明确传入 L1，不能只看到函数名 DARE 就假定它除以保留概率。

独立枚举 d=[1,3]、每坐标保留概率1/2，四种等概率 mask 的 L1 恢复结果是 [0,0]、[0,4]、[4,0]、[1,3]，期望为 [1.25,1.75]。统一除以1/2的期望才是[1,3]。这证明当前默认恢复范数不保证每个坐标无偏；没有测量模型精度下降或提升。全部丢弃事件概率1/4，不能解释成“每次总保留一半”。当前 `dare_ties` 还默认不除共识权重和，应与论文以及显式 normalize=true 配置分开。

TIES top-k 也有层级条件：代码对每个输入张量分别取 `floor(density * numel)`，不是将全模型展开后统一取分位数。两个张量 [0.1,0.2]、[10,20] 各留一半会留下0.2和20；全局留两项会留下10和20。非常小的张量可能出现 k=0，此实现直接 assert；教程配置不能假设所有带 bias 的模型都能用任意低 density。

## 3. 配置有层次，固定模型名还不够

`MergeConfiguration` 要求 models/slices/modules 恰选一种。任务向量需要 base，plan 会把缺失于源列表的 base 加入计划；InputContract 检查重复 ID、base 是否在输入和数量限制，TensorGroup 检查形状/设备等。实际合同没有要求至少两个非 base 模型；无非 base 时该算法返回 base。不要把文档的典型“两模型+基座”场景当成运行时唯一合法输入。

参数优先级：输入源/模型参数 → 输出 slice → module → 顶层 parameters，未命中才读方法默认值。filter 是张量名子串匹配，不是任意正则；第一个匹配项先用。列表形式的 gradient 是按层位置插值的参数安排，不是反向传播得到的梯度。见 `parameter_resolver.py:19–66`、`config.py` 的 evaluate_setting 和 `plan.py` 的参数来源及 t 计算。

示意配置应显式写 base、模型/adapter revision、weight、density、normalize、rescale、dtype、tokenizer/chat template 和随机种子。以下只用于解释字段；模型路径是占位，本次未解析或运行它：

```yaml
base_model: org/base@COMMIT_BASE
models:
  - model: org/task-a@COMMIT_A
    parameters: {weight: 1.0, density: 0.5}
  - model: org/task-b@COMMIT_B
    parameters: {weight: 1.0, density: 0.5}
merge_method: ties
parameters: {normalize: true, rescale: false, lambda: 1.0}
dtype: float32
tokenizer: {source: base}
```

改成 dare_ties 是换算法；如果想采用当前 DARE 的默认组合，应明确改为 rescale=true、normalize=false，并说明 L1 恢复。YAML 与随机 seed、mergekit/依赖版本、输入权重 SHA、词表文件及模型训练来源须一起保存。`org/model@revision` 支持 revision，`base@revision+adapter@revision` 支持 LoRA 引用；只写浮动仓库名不足以重做同一实验。

## 4. “张量一样大”与“参数可以直接平均”相隔几件事

[architecture/__init__.py:70–91](https://github.com/arcee-ai/mergekit/blob/9eeb539892c6753b032ea164e818b44a8c7a401b/mergekit/architecture/__init__.py#L70-L91) 按模型配置识别架构描述，不同描述默认拒绝；allow_crimes 可以绕过部分架构判断。`base.py:278–307` 检查张量形状、设备、词表轴。它们不能证明训练共同起点、隐藏单元的坐标语义、位置编码设置或数据协议一致。

1009 应先选同一精确预训练 checkpoint 分出的任务模型，核训练记录和未改变的模块映射，再谈不同模型家族的复杂情形。即使形状相同，一个网络把隐藏单元互换后可保持自身函数不变，直接逐坐标平均仍可能破坏函数。这个理由来自参数坐标的数学条件，不能写成 mergekit 已经自动做了神经元匹配。

`allow_crimes`/`unsafe_truncate_embeddings` 都不能作为已验证兼容的凭据。后者默认关闭，裁到相同前缀尺寸是假设原 token ID 对齐，既不校验词义，也不是词表并集方案。

## 5. 词表、embedding 与聊天模板

顶层 tokenizer 和 tokenizer_source 都默认 None。只有显式提供 `tokenizer` 对象后，内部 source 默认才是 union；没有相关配置时通常走 donor tokenizer 复制路径，不能笼统说 mergekit 默认总构造并集。显式 base 避免 donor 选择歧义；本版 referenced_models 从 set 转 list，无 base 时不宜依赖某个稳定的“第一个”。

`tokenizer/build.py` 的 union 保留基座 tokenizer 的流水线，再补别处的 token 字符串；它不融合所有 tokenizer 的 BPE merge 规则和 normalizer。同一个字串的 ID 对齐，也不能证明整句分词过程相同。若某输入 tokenizer 读取失败，代码会警告并假定其与 base 相同；这条后备路径必须检查日志，不能把最终文件存在当成词表已验证。

plan 对所有声明 `vocabulary_axis` 的权重做排列，包括输入 embedding、输出头及适用 bias，相关轴之外还须形状相同。`tokenizer/embed.py:40–153` 保留已有 token 的本模型行；缺行时可取基座/单一持有者/持有者平均，无任何来源时为零并有警告。新增 pad 行是已有行均值。新增 token 没有自动获得专门训练；扩展输出头还会改变 softmax 分母。

`force` 在合并前把各输入的该 token 行替换为指定来源；最终还要经过所选合并法。独立反例：两个被强制成3的标量行，linear、weights=[1,1]、normalize=false 输出6。因此对所有方法都声称“最终 embedding 必然完全保留原行”太强。归一化线性或 delta 为零的任务向量是不同条件。

`chat_template: auto` 从可读取模板里取最多者；复制模板不代表合并权重已经学会对应格式，多个模板的投票也没有能力评测。发布前要固定 system/user/assistant 分隔、generation prompt、EOS/PAD/BOS ID、多轮模板，核分词与输出头的词表尺寸，并保存实际生成例。PEFT 文档也提示独立添加的特殊 token 可占同一 ID；单纯 resize 只解决尺寸，ID 语义仍需对齐。

## 6. LoRA 有三种不同操作

1. 把单个适配器加回其基座：W'=W+sBA。
2. 把若干适配器/完整模型的更新合并成一个更新：需要明确定义作用在 BA 还是 A、B 上。
3. 给已有完整模型与基座求差，再用低秩近似提取一个适配器。

`common.py:100–140` 的 `base+adapter` 路径做第一种：先载入基座，再 PeftModel.from_pretrained，接住 `merge_and_unload()` 返回值，safe save 到本地缓存，再参与普通权重合并。它不等于 PEFT 的 add_weighted_adapter 多适配器 API。

独立算例：A₁=B₁=1，A₂=B₂=−1，两个 BA 都是1；平均更新仍是1，而分别平均 A、B 再相乘是0。不能在正文用“LoRA 两个小矩阵分别平均就等于全量权重平均”替代推导。本次没有阅读 PEFT weighted-adapter 内核，故这个反例不指认 PEFT 的某方法实现错误。

本版 LoRA cache 的目录名由基座/adapter 路径和 revision 字符串生成，存在目录便复用；dtype 不参与该缓存键。换 lora_merge_dtype 时应采用独立缓存目录并保存实际输出哈希，不能只看新命令行宣称缓存里的权重已经换精度。这是源码可见的身份条件；没有实际跑缓存复用试验。

[extract_lora.py:196–253](https://github.com/arcee-ai/mergekit/blob/9eeb539892c6753b032ea164e818b44a8c7a401b/mergekit/scripts/extract_lora.py#L196-L253) 对 ΔW 做 float32 SVD，按 rank/epsilon 取截断，默认把平方根奇异值分进 A、B。它近似当前权重差，不能恢复历史训练的唯一 A/B，也不保证低秩误差小就保留所有任务质量。embedding 默认可能走全矩阵 modules_to_save；词表不同还会强制保存相关矩阵，不能说提取后永远只有很小的 LoRA 张量。输出 adapter_config 保存 base_model_name_or_path 的 path，没有在该函数写回 base revision，外部审计记录应补精确来源。

官方 [PEFT checkpoint format](https://huggingface.co/docs/peft/v0.21.0/developer_guides/checkpoint) 区分 adapter_model.safetensors/adapter_config.json 与完整基础权重；单独 adapter 文件不能代替基座。merge_and_unload 后保存的是普通完整模型，失去 PEFT 的多 adapter/disable/unmerge 接口。某些 PEFT 方法或量化设置不支持合并，不能从一个浮点 LoRA 样例推广到所有变体。

## 7. 量化、精度和资源：操作顺序必须明确

本次读到的 mergekit 基础 LoRA 物化路径没有传入显式量化配置，也不是一个通用 packed-4bit 解码/合并器。官方 [PEFT merging guide](https://huggingface.co/docs/peft/v0.21.0/developer_guides/model_merging) 有 4-bit 基座搭载适配器的示例，但“载入量化基座并保持适配器运行”与“把权重合成任意部署格式”不是同一次操作。我们没有运行这些 API，保留具体 backend 支持未知。

课程可采用清楚的实践顺序：固定兼容的浮点基座与适配器 → 应用/合并更新 → 保存并验证浮点合并模型 → 单独量化、转换部署格式 → 在实际后端重新验证。它是本项目的建议流程，不冒称所有场景唯一合法。玩具 round 量化器给出 Q(0.49+0.49)=1，但 Q(Q(0.49)+0.49)=0，说明“先量化还是后量化”一般不可交换；这不是 int4 backend 实测。

`dtype` 可在运算前对输入做类型统一，`out_dtype` 只规定输出转换，不能取回输入存储时已经舍掉的低位。独立 IEEE half 检查1和1.0001都存成1；再转 float64 相减仍为0。`linear.py` 内部提升到 float32 或 float64 计算；任务向量的 dtype 路径应按读到的 `dtype.py/base.py` 解释，不能因此宣称整个库都用 float32 相减。

资源账应分输入读取、当前张量/任务差堆叠、掩码/临时结果、输出缓冲、磁盘副本和后续评测。generalized_task_arithmetic 创建 `[模型数, *单张量形状]` 的 deltas；低 RAM/out-of-core 不等于任意数量大模型都能常数显存合并。LoRA 物化本身还加载完整基座，并产生磁盘缓存。

一个已核的文档单位差异：options.py:101 的帮助写“每分片参数数目”，实际 [tensor_writer.py:67–82](https://github.com/arcee-ai/mergekit/blob/9eeb539892c6753b032ea164e818b44a8c7a401b/mergekit/io/tensor_writer.py#L67-L82) 累加 numel*element_size，即字节。默认 parse_kmb("5B") 是5,000,000,000字节，忽略头部时可容纳约25亿个 fp16 数值，不是50亿参数。单个巨大 tensor 不在这里切半，分片上限也不是整个进程的内存峰值。

## 8. 验证数据选择与发布兼容

本次完整读了 evolve 文档、配置、主脚本、actors/helpers 的实际调用，未运行搜索。它用 CMA-ES 反复选择合并参数，用 lm_eval 的任务结果给候选打分。`helpers.py:26–47` 对 metric*weight 直接求和，没有自动把不同尺度指标归一成同等重要性。评测提示模板、fewshot、多轮设置、截断长度、样本 limit 都是实验条件。

`evo/config.py:52–86` 对一些常见 benchmark 名称前缀发出拒绝/警告，`_train` 后缀例外。这只是名称规则，不会检查样本级 train/validation/test 重叠。不能靠通过这个检查宣称无泄漏。挑 λ、density、normalize、数据混合权重、随机 seed 都使用了验证信息；最后测试集应独立并在选择完后一次使用，附基座、单模型、简单平均等对照和旧任务保留指标。还要计算所有候选合并与评测成本，而非只报最终产物那一次。

固定版本主脚本 [evolve.py:151–154](https://github.com/arcee-ai/mergekit/blob/9eeb539892c6753b032ea164e818b44a8c7a401b/mergekit/scripts/evolve.py#L151-L154) 明确发出弃用警告。课程可借它解释自动调参流程，不应把它承诺成长期稳定接口。4/8-bit 选项沿已读调用路径用于候选评测加载，不代表合并输出就是这种量化格式；运行脚本还限制某些评测模式组合。文档的 max-fevals 是软预算，不能用它担保精确评测次数。

输出侧保存 config、可选 model card/merge YAML、safetensors 分片及多分片索引；tokenizer 复制失败的异常可能只被记录并继续。输出 config 主要从 donor 复制并调整层数/词表等，并不证明所有后端都接受它。最低验收建议分开记录：

- 文件/索引/张量名、尺寸、dtype、有限值、tied weights 与 tokenizer/template/special IDs 一致性。
- 在明确版本的加载库里实际 load、固定输入前向与生成；和保存前结果按精度给出容差。
- 在选模后独立数据上报告目标能力、原有能力、失败样例和全部搜索预算。
- 目标部署后端的模型架构、上下文、模板、EOS、量化格式和数值/输出复查。

这些是交付应做的检查，不是本批已经执行的模型验证。本批只完成源码阅读、来源校验和11个小算术检查；没有实际质量、运行速度、峰值内存或 API 兼容性主张。

## 9. 给 1009 的采用边界

正文先用同一基座的两个任务更新解释合并，再将工具配置中的 weight/lambda/density/normalize 对应到公式。DARE 理论、论文实验设置和这里的2026实现分成三层，别因函数名称相同抹掉 rescale 差别。词表对齐、LoRA因子反例、量化顺序与验证集选模能各承担一个具体排错场景。

TIES 论文及作者代码由另一研究任务核查，DARE 论文及作者代码由 root 核查。本批未重读或替代那两份证据；也未展开 mergekit 其他方法内核、PEFT adapter 算法内核、权重许可证与模型真实来源调查。需要实际教程执行时，应在独立设计/授权范围固定具体模型和资源，再做运行验收。

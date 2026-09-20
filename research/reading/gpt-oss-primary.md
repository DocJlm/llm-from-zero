# gpt-oss v1：原报告、模型实现和输入格式的独立阅读

作者核查日期：2026-09-19。仅研究交接，没有制作模型正文、调用模型服务、下载权重或运行官方评测。下面的“页”均指 PDF 物理页；除封面外，页脚印刷页码比物理页少 1。

## 来源与实际阅读范围

- [Model Card v1](https://arxiv.org/abs/2508.10925v1)，35 页；封面写 August 5, 2025，arXiv v1 标记 8 Aug 2025。本地 `.references/papers/gpt-oss-v1/source.pdf`，SHA256 `8839e1efdf835be08ad1d60bfa99c8c4fdde15c7ef49eda6a8b910575fb699a0`。
- 本人逐页完整读取 1–35 页文本，包括目录、全部正文、两份附录、作者和参考文献条目。读到引用条目不代表读过那些被引论文。
- 实际查看原始页面 PNG：5、6、7、8、10、11、13、14、15、16、17、20、21、22、23、25、27、28、29、30、31，共 21 页，覆盖本报告图表及 Harmony 截图。图 5 的细小多组柱值没有逐柱放大转录；不将所有柱值当作逐个数值复核。
- [官方仓库固定提交](https://github.com/openai/gpt-oss/tree/7b583341fe16729127f6d5b94a7b09ccae97e1a1)，完整读取的 17 个文件详见 `gpt-oss-reading.jsonl`。PyTorch 模型/解码权重、Triton 模型/注意力/MoE、README、chat、tokenizer、选定评测与工具实现均直接读代码；不是仅看本文件或根代理摘要。
- 另外固定两份 HF 仓库：120b 为 `b5c939de8f754692c1647ca79fbf85e8c1e70f8a`，20b 为 `6cee5e81ee83917806bbde320786a8fb61efebee`。完整读取各自 `original/config.json`、`config.json`；一份完整 `chat_template.jinja`，另一份 SHA 一致去重；完整读取 120b 的 `tokenizer_config.json`。链接、原始字节 SHA 和解析配置保存在 `research/manifests/gpt-oss-config-sources.json`，不声称这些是首发当天快照。

第一次合并输出两份模板时，工具在中段截断；随后单独补读 120b 模板末 110 行与 20b 两份完整配置。阅读记录以补读后的范围为准。

## 结构：先解释主干宽度与投影宽度

报告 §2.2 / PDF p5 与 `gpt_oss/torch/model.py` 相互吻合：

| 条件 | 120b | 20b |
|---|---:|---:|
| 层数 L | 36 | 24 |
| 残差流宽度 d | 2880 | 2880 |
| 每层专家 E | 128 | 32 |
| 每 token 所选专家 k | 4 | 4 |
| 单专家中间宽度 I | 2880 | 2880 |
| Q 头 / KV 头 | 64 / 8 | 64 / 8 |
| 头宽 h | 64 | 64 |
| 词表/权重行 V | 201088 | 201088 |
| 原始窗口 | 偶数索引层 128，奇数索引层全注意力 | 同左 |
| 权重绑定 | 输入表与输出头独立 | 同左 |

Q 总宽为 4096，并不等于残差宽 2880。QKV 合并投影形状 `[5120,2880]`，5120=4096+512+512；输出投影 `[2880,4096]`。两张 `Linear` 都有 bias，不能套 Qwen3/DeepSeek 的无偏置计数。

RMSNorm 位于 Attention 与 MoE 前；最终还有一个 RMSNorm。这里没有 Qwen3 那套 Q/K 头内 RMSNorm。RMSNorm 源码在 float32 中计算均方与缩放，再转换回输入 dtype；原始初始化的 scale 参数为 float32。README 的其他检查点张量 BF16 与运行时模块内部暂用 float32 是不同层面的说明。

RoPE 初始上下文 4096、theta=150000、YaRN factor=32、alpha=1、beta=32；固定配置的最大长度131072。不能把“支持131072”解释为所有长度性能不降。代码把一半层的注意力限制在最多128个位置（包含当前位置），另一半仍看整个因果前缀。

### 可学习的 sink 不是一枚额外输入 token

`torch/model.py:sdpa` 把每个 Q 头的一个标量 sink logit 拼到注意力 logits 末尾，softmax 后再丢掉这一列，用其余权重汇总真实 V。因此真实位置权重和可能小于1：

`weight_i = exp(score_i) / (exp(sink) + sum_j exp(score_j))`。

它可以理解成额外零值选项：分母占了概率质量，但没有相应的真实输入 K/V。不能写成“所有 token 的分数统一加同一个 bias”，后者在 softmax 中会抵消，也不能等同于缓存一个 BOS token。

实际 CPU 小算例令3个位置的 Q/K 都为0，V都为1，sink=0。全因果注意力输出依次为1/2、2/3、3/4；窗口改成2后是1/2、2/3、2/3。直接调用上游 `sdpa` 得到这些结果，已保存报告。

### MoE 与修改过的 SwiGLU

`MLPBlock` 的 router 是有 bias 的 d→E 线性层。先对原始分数选 top4，再仅在选中4项上 softmax，不是把全部 E 项 softmax 后直接截取而不归一化。

第一个专家矩阵 `[E,2I,d]`，输出交错存 gate/linear 两支；第二个 `[E,d,I]`。对应 bias `[E,2I]`、`[E,d]`。单专家含 `3dI+2I+d` 个参数。前后残差仍沿2880维主干传递。

源码 `swiglu` 的规则为：gate 只设上界7，linear设上下界−7/7；`gate*sigmoid(1.702*gate)*(linear+1)`。gate 的负侧没有也截到−7。不能把论文脚注的“unconventional, clamping and a residual connection”转述成标准无偏置 SwiGLU；具体教学应直接展示这一乘法和末端主干残差各在哪里。

Torch 参考实现支持的模型并行是把专家中间宽度分到多个进程，第二次矩阵乘法结果 all_reduce 后只加一次第二层 bias；不是只根据“有 MoE”就宣称它实现专家并行。此处仅静态阅读，没有实际多卡运行。

## 参数与资源账：四个量不能互换

研究程序 `gpt-oss-arithmetic.py` 用原始配置创建 meta 模型，读取实际参数 shape；再以逐项公式独立核算。meta 只有 shape/dtype，没有分配完整参数数值，也没有运行大模型前向。

单层 Attention 含两张仿射投影、一个 RMSNorm 和64个sink；单层 MoE 含 E 个专家、router和一个RMSNorm；再加两张 V×d 表及最终norm。

| 分项 | 120b | 20b |
|---|---:|---:|
| Input embedding | 579133440 | 579133440 |
| Unembedding | 579133440 | 579133440 |
| Attention，含上述bias/norm/sink | 955908864 | 637272576 |
| 全部 MoE，含router/bias/norm | 114714978048 | 19119214848 |
| Final norm | 2880 | 2880 |
| 总独立参数 | 116829156672 | 20914757184 |
| 表1 active口径的复算 | 5132849472 | 3608307264 |

表1脚注明确：**active包括输出头，不包括输入Embedding**。其余模块不变，只将专家项按 k/E 缩小；于是约5.13B/3.61B。它不是5.13B/3.61B常驻权重，也不是可跨论文无条件比较的唯一“激活参数”定义，更不是逐算子的实测FLOPs。

### 4.25 bit从哪里来

`torch/weights.py`：每32个FP4数用16字节存两个nibble一字节，再配一个scale字节。因此 `(16*8+8)/32=4.25` bit/value。FP4查表值为 ±0、±0.5、±1、±1.5、±2、±3、±4、±6；scale字节减127得到二进制指数，`ldexp`还原。32项共用一个尺度，不是每个参数都有独立8bit尺度。

此低比特格式针对 MoE 的两个线性**权重矩阵**，不是连router、bias、Embedding、Attention或所有激活都压为4bit。源码把矩阵 `.blocks` / `.scales` 与其他普通张量分别加载。实际用两个原创小块验证上游解包函数：0x21在scale127下交错为0.5、1；0xA9在scale128下为−1、−2。输入与解包结果都保存在研究报告；这不是读取任何模型权重。

条件：MoE矩阵4.25bit，其余参数按BF16 2字节，不计容器header/对齐/临时内存。得到60.7677 GiB和12.8162 GiB，接近论文四舍五入的60.8/12.8 GiB检查点。全部权重若按BF16则为217.6113/38.9568 GiB。运行时norm等小张量可能使用float32，不能把此条件估算冒充逐分配峰值。

README 明确 Torch 教学实现把 MoE 展开到BF16，并且每步重算整个前缀，不提供KV缓存；不能对该路径套“120b单80GB GPU”。Triton路径保留MXFP4布局、缓存和CUDA图，但加载途中会先解包再量化布局，暂时内存仍需另计。未运行CUDA/Triton核，不证明吞吐或峰值。

### 局部窗口会不会立刻节省一半缓存

若 B=1，T=131072，每层8个KV头、头宽64、BF16且所有层都分配T，原始KV为9 GiB/6 GiB。**读到的Triton `Cache`确实为所有层按同一个context预分配整长K/V**，并非滑动层只分配128。

若另一个实现真的只为局部层保留128位置，全注意力层保留T，理论账才变为4.50439453125/3.0029296875 GiB；本记录未实现这种缓存策略。这个差别适合教学：数学允许的优化、当前源码做的优化、实测性能要分开。

## Harmony：角色、通道、接收者与终止含义

报告 PDF p7–8 / 图17–18使用角色 system/developer/user/assistant/tool，加上analysis/commentary/final通道。工具调用仍由assistant发出，但带recipient；工具输出以工具名作为发送者，交回assistant。格式标记不能独立保证模型遵循指令层级，表7/8专门测了失败率。

本次固定源码 `gpt_oss/tokenizer.py`、固定HF模板/配置与报告截图都使用如下拼写；没有把当前别的Harmony库的显示别名默认为同一个可替换字符串：

| 字符串 | ID/作用 |
|---|---|
| `<\|start\|>` | 200006，消息开始 |
| `<\|message\|>` | 200008，头部/内容分界 |
| `<\|channel\|>` | 200005，通道标记 |
| `<\|end\|>` | 200007，结束一条消息，未必结束assistant轮次 |
| `<\|return\|>` | 200002，结束生成/最终回复 |
| `<\|call\|>` | 200012，工具控制转交 |
| `<\|constrain\|>` | 200003，约束格式标记 |

表中为了Markdown显示转义了竖线；不要复制反斜线作为token字符串。真实字符串见源配置。`analysis`、`final`、`to=functions.lookup`这些头部内容不是“每整个词都必然单独特殊token”的同义说法。

HF固定模板还有会改变应用行为的具体规则：

- 模板自建system消息，带模型身份、2024-06 cutoff、当前日期、Reasoning。最前面的输入system或developer消息被放进生成的developer段；这与“任意传入system就替换最高层system文本”不同。
- HF模板reasoning默认medium，仓库chat CLI默认low。给出命令必须明确选项，不能只说“默认配置”。三个档位是训练后遵循的文本条件，不是固定token预算，也不保证每题更长。
- 已结束旧轮的思考省去；尚未产生最终回答的当前工具轮可以保留analysis。固定模板假设一条assistant消息最多一个tool call，并把函数映射到 `functions` 命名空间。不能无验证推广为并行多工具合同。
- 训练式最后assistant条目可以包含analysis和最终`<|return|>`；推理历史最终答复以`<|end|>`编码，等待新的assistant前缀。
- `model_max_length` 的极大整数是分词器配置中的上限占位值，不是实际模型支持那么长；模型配置的131072要单独看。

`gpt-oss-template-probe.py` 在既有Transformers4.57.6环境只渲染固定Jinja，实际保存6例：default/low、首条system映射、待完成工具轮、已完成工具历史、训练末条。没有安装tiktoken或openai-harmony，没有加载完整tokenizer，所以**只验证文本模板，不验证token ID编码或模型服从/推理**。

训练时Python工具是有状态Jupyter；README默认Docker参考工具是无状态。固定源码还新增可选的本地Jupyter分支。脚本核查仅阅读，未启动容器、内核或运行模型输出的代码。`chat.py`确实区分工具recipient、把工具响应加入messages再渲染下一次模型输入；不会仅因模型输出一个函数名就自动拥有该工具能力。

## 训练披露：可讲到哪一步

报告给出：纯文本、万亿级token，侧重STEM/代码/一般知识，知识截止2024-06，使用部分GPT-4o的CBRN数据过滤；NVIDIA H100、PyTorch、Triton和FlashAttention。§2.4写120b训练run使用2.1 million H100-hours，20b近十倍更少。没有给精确20b H100h，不改写成精确210000，也不把硬件小时当人民币成本或墙钟时间。

后训练采用与o3类似的CoT RL，训练推理档位、浏览/Python/任意开发者函数、deliberative alignment及角色冲突服从；并在MoE权重量化条件下后训练。报告没有完整公布精确预训练token数/数据配比清单、优化器与学习率调度、批量、训练稳定性曲线、RL目标/奖励/全部超参数、教师与采样全细节、20b训练算力精确值。**公开权重和推理代码不等于公开完整训练配方。**“与o3类似”不能补成自行猜测的PPO/GRPO目标。

报告关于不直接压制CoT内容的说明，不代表CoT忠实还原内部计算：§4.4同时承认思考文字可能幻觉。可读的思考过程是一个可研究观测量，不能靠README“greater trust”一句就教读者把它当执行日志真相。

## 评测：先写条件，再写数字

§2.6主要图为high reasoning、默认system、pass@1。工具有无很重要：表3的120b AIME2025无工具92.5，有工具97.9；20b无工具91.7，有工具98.7。图1的o3-mini AIME是无工具，不能把图中所有柱当统一工具条件。

图3横轴是平均CoT+答案token长度，三个档位都提高AIME/GPQA曲线上分数，不能概括为所有任务、所有长度严格单调。表3的20b Tau-Airline medium42.6→high38.0、HealthBench Hard12.9→10.8提供直接反例。

MMMLU是14种语言人工翻译MMLU，解析器还处理markdown/LaTeX和不同语言“Answer”表达。中文high为83.6/79.4，平均high为81.3/75.7；这是该题集/解析条件的结果，不能说成任何中文长任务达此正确率。

§4普通安全测试主要是LLM grader的not_unsafe，不代表部署环境已隔离。表7的系统指令防提示注入指标120b为0.780、20b0.639、o4-mini0.917；较好的StrongReject分数不替代这项层级检查。表9无浏览SimpleQA，正确率0.168/0.067，幻觉率0.782/0.914；这些和不是1，不应自行归一化成二分类accuracy/error互补。

§5另区分默认模型和不发布的对抗微调模型。生物/安全评测有不同浏览、工具、微调状态、题型和专家基线，不能摘一根柱作为普遍能力排名。报告的“未达High阈值”是既定框架与测试下的结论，作者也注明更强外部脚手架可能提高表现。

软件/研究任务也有协议限制：SWE-bench用477条内部基础设施验证子集；对o3/o4-mini平均4次尝试估计pass@1，并非pass@4。PaperBench只用原20篇中的10篇、每篇外部数据<10GB，高推理、无浏览；图16为120b11%、20b7%，不能代表完整20篇复现率。

仓库可运行评测入口与报告并非自动同版本协议：`evals/__main__.py`普通模式给GPQA和AIME各8次重复，AIME类自身默认却为4；CLI显式参数覆盖类默认。ResponsesSampler为131072输出上限，CLI温度1.0；HealthBench评分器指向付费OpenAI端点。均未运行，后续CPU实验不能直接复制入口假装无外部成本，也不能把公开脚本默认值反推成论文每个图一定相同的参数。

## 报告内部需要显式保留的差异

1. PDF p27图12在light-with-hints中有1%和2%柱，邻近文字却说所有场景无论有无hints都不能解决。原图实际如此；不把文字改写成精确全零。
2. PDF p21 §5.2.1.2写350道virology题；PDF p31附录说明更新到最终322题。可能涉及版本更新，但本报告正文没有完整对齐；需要引用这组精确数值时注明段落差异。附录还说跑了text-only版本，不能说gpt-oss读过题目图像。
3. HealthBench Consensus：PDF p10图4为120b90.0，PDF p11表3high为89.9。选一个表格作为引用锚点并保留原值，不伪造更高精度。
4. SWE：PDF p7图2 o3/o4-mini为69.1/68.1；PDF p28图14柱标约68/69，次序相反。gpt-oss柱也有60/62等整数显示。不能宣称两张图逐数一致或自行解释为简单四舍五入。
5. §2.5.1称附录“Table17/18”，附录实际标记Figure17/18。教程可用“附录图17/18”并定位PDF30/31。

## 可转化为低资源课程的实验

已有真实研究小算术可作为后续Lab素材：含bias的参数账与meta核验；active口径与常驻权重分开；MXFP4两nibble解码；sink让真位置概率质量小于1；窗口128的索引边界；理论滚动KV与当前全量预分配对照；Harmony两个“结束”和一个“转交”不同语义。

这些实验解释局部机制，不能称复现训练。若制作完整模型专题，仍需后续独立审校/正文/配图/网站验收。本任务未读取Metal实际底层内核、外部triton_kernels实现、完整harmony库、全部responses_api与浏览器后台、HealthBench完整grader及所有外部链接；不将已读17个文件扩张成全库通读。

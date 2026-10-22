---
id: model-glm45
title: GLM-4.5与Air：稀疏计算、混合思考和工具协议
description: 从一次程序修复任务出发，理解GLM-4.5的MoE、注意力形状、后训练、对话模板与发布物边界。
kind: model
part: 开放权重模型的现代演进
order: 123
family: GLM
versions:
  - GLM-4.5 Base与混合思考版
  - GLM-4.5-Air Base与混合思考版
sourceChecked: 2026-10-22
prerequisites:
  - id: course-multi-head-attention
    title: 多个头怎样一起读：拆分、独立权重与输出投影
    link: /zh-cn/course/06-transformer/multi-head
related:
  - model-glm5
  - paper-glm5
  - lab-glm5-async-credit
  - model-glmv
  - paper-glmv
  - lab-glmv-curriculum-sampling
  - lab-glm45-reward-gradients
  - model-chatglm-glm4
  - paper-glm45
  - course-group-relative-policy-optimization
  - course-rotary-long-context
  - course-structured-output
  - course-limited-tools
  - resource-memory-ledger
sources:
  - title: GLM-4.5报告v1
    url: https://arxiv.org/abs/2508.06471v1
    version: 26页全文、全部13图12表
  - title: GLM-4.5固定模型卡
    url: https://huggingface.co/zai-org/GLM-4.5/blob/cbb2c7cfb52fa128a9660cb1a7a78e017899e115/README.md
    version: 文字全文；两幅外链图未看
  - title: GLM-4.5-Air固定配置
    url: https://huggingface.co/zai-org/GLM-4.5-Air/blob/a24ceef6ce4f3536971efe9b778bdaa1bab18daa/config.json
    version: 全文，与独立Base仓库配置字节同一但权重身份不同
  - title: Transformers 4.54.0实现
    url: https://github.com/huggingface/transformers/blob/3fd456b200ba434e567412cc4517309482653f60/src/transformers/models/glm4_moe/modeling_glm4_moe.py
    version: 注意力、路由、MoE、主模型及LM前向指定区段；未执行
  - title: 固定4.5对话模板
    url: https://huggingface.co/zai-org/GLM-4.5/blob/cbb2c7cfb52fa128a9660cb1a7a78e017899e115/chat_template.jinja
    version: 103行全文；Air模板字节同一
---

# GLM-4.5与Air：稀疏计算、混合思考和工具协议

程序有一个测试失败。我们希望助手先判断是否需要更多信息，再修改代码，运行测试，读懂结果并继续处理。这个需求同时考验基础知识、推理、代码和多轮动作。单纯把聊天回复写长，并不能补齐这些环节。

从[ChatGLM到2024 GLM-4](/zh-cn/models/chatglm-glm4)继续往前，GLM-4.5在这里引入了稀疏网络、专门的推理与代理训练，并让一个发布物同时支持思考与不思考的使用方式。本篇聚焦4.5及Air；较新的4.6、4.7和视觉分支有自己的版本与报告，不能因仓库名称相同而套用本篇全部细节。

## 1 先区分尺寸与训练状态

4.5和Air是两种规模，Base与经过后训练的混合思考版是两种训练状态。先问这两个问题，再看量化或推理框架。

| 报告项目 | GLM-4.5 | GLM-4.5-Air |
| --- | --- | --- |
| 报告总参数/每token激活参数 | 355B / 32B | 106B / 12B |
| 主干稠密层+MoE层 | 3+89=92 | 1+45=46 |
| 另列的MTP层 | 1 | 1 |
| 隐藏宽度 | 5120 | 4096 |
| 每MoE层路由专家/选择/共享 | 160 / 8 / 1 | 128 / 8 / 1 |
| 每个路由专家的中间宽度 | 1536 | 1408 |

表中的总参数口径包含MTP层，却不包含输入嵌入和输出层。激活参数是描述稀疏计算的一个尺度，不等于全部驻留权重，也不包括所有缓存与临时张量。用32B或12B直接乘字节数来决定整机容量，会漏掉关键部分。[原报告表1，第3页](https://arxiv.org/pdf/2508.06471v1)

固定发布物中，Base与对应混合版的config.json逐字节相同。这说明声明结构可以相同；训练阶段与权重仍不同。把Base文件换个聊天模板，也不会自动获得后训练模型的工具习惯或混合思考能力。

## 2 稀疏专家怎样共同处理一个token

把MoE想成多组前馈计算。路由器先为当前表示给出分数，从候选中选8组，分别计算，再按权重合并；共享专家则每次都参与。这里的“专家”不是有自己人格或独立对话记忆的助手。

在固定Transformers实现里，可以把路由拆成两步。第一步选谁：对路由logit取sigmoid，再加入用于选择的校正偏置，取top-k。第二步占多大权重：取被选专家原本的sigmoid分数，归一化，再乘路由缩放系数。选择时用的校正偏置没有直接加进第二步的混合权重。

这一拆分很重要。为了让较少被选中的专家有机会参与，选择规则可以加入负载平衡偏置；这不要求把相同偏置当作内容输出的混合比例。报告所谓loss-free balancing也不能解释为训练完全没有任何均衡损失：文中还保留系数1e−4的序列级均衡项。

本篇锁定代码的MoE路径会遍历专家并处理被选token，这是便于核对结构的实现。它不等于论文吞吐所使用的所有融合内核、通信与并行调度，也没有在阅读代码时自动产生性能实测。[固定路由与MoE实现](https://github.com/huggingface/transformers/blob/3fd456b200ba434e567412cc4517309482653f60/src/transformers/models/glm4_moe/modeling_glm4_moe.py#L224)

## 3 96个头为什么不能用隐藏宽度直接相除

两版都声明96个Q头、8个KV头、每头128维，因此Q投影宽度为12288，K与V各为1024。隐藏宽度却分别只有5120和4096。投影矩阵可以把表示扩展到更宽的注意力空间，再通过输出投影回到隐藏宽度，头维不必等于隐藏宽度除以Q头数。

这也解释了为什么不能只抄一个默认配置类。固定公开配置显式给出head_dim=128；所读实现优先采用它。若自己漏了这个字段，让实现用隐藏宽度整除头数的回退值，就已经不是这里声明的形状。

每12个Q头共享一组K/V，属于GQA。RoPE只作用于每头的一部分维度，固定配置的比例为一半。大版还给Q/K做归一化，Air配置明确关闭；不能把报告结构段落里概括性的QK-Norm表述扩展成两版都开启。

一个很小的算术也值得保留：报告说增加约2.5倍注意力头，但其5120宽度、每头128维的常见基线为40头，96/40实际是2.4。可以把文字当近似描述，不能把它作为精确公式，更不能套成Air的相同比例。[两版配置与表1](https://arxiv.org/pdf/2508.06471v1)

## 4 训练怎样把知识接到一次修复任务上

预训练与后续长上下文阶段先积累语言、代码、数学和长材料能力。报告对主要参数使用Muon，嵌入、bias与RMSNorm例外；没有公开的细节保持未知，不能擅自替这些例外指定某个优化器。代码填空与仓库材料让模型接触局部补全和跨文件关系，却不等于学会了在真实环境里反复运行测试。

后训练先提供完整轨迹示范，再分别增强推理、代理与一般聊天，筛选较好的回答供统一模型学习，最后用一般强化学习补足指令遵循等能力。领域专家是训练分支，和上一节的MoE计算专家不是同一层概念。

在修复任务里，奖励可能来自单元测试，协议检查则约束模型能否生成可执行的工具请求。一个答案即使解释得漂亮，如果请求格式错误，执行环境也无法继续。报告在格式错误时停止该轨迹并给0分；这使“正确调用接口”成为获得最终奖励的前提之一。

[原文带读](/zh-cn/papers/glm45)进一步讨论其印刷目标缺少参数依赖的问题，以及困难题、采样数和训练长度的对照边界。理解这一点，比把训练流程图记成一串术语更有用。

## 5 混合思考由模板和训练一起实现

面向用户的开关，最终要变成模型能识别的输入。固定4.5模板用`/nothink`等标记传达关闭思考的意图，在生成前缀里配合思考标签。它并不是把已经生成的长思考事后藏起来那么简单；是否会遵从这种格式，还依赖模型的后训练。

模板也决定历史怎么写回输入。这个版本会清掉最后一个用户消息之前的assistant思考，保留较新的相关assistant思考以支持工具循环。现代仓库中4.7的preserved thinking说明属于后来的行为，不能反套到这个固定4.5模板。

工具请求采用带标签的格式。模板期待参数是可遍历的映射：字符串值与其他类型有不同处理方式。已有API调用的arguments若仍是JSON字符串，不能不核格式就直接当成映射传入。外部工具回复会进入observation区段，具体执行、字段验证与权限仍由应用负责。

还有一个容易忽略的分词细节：固定tokenizer配置把think、tool_call与若干参数标签列为非special的added token，而`/nothink`是special。因此`skip_special_tokens`这个选项并不保证自动清除所有思考或工具标签。应用应该识别协议结构，而不是只依赖一次字符串删标签。[固定模板](https://huggingface.co/zai-org/GLM-4.5/blob/cbb2c7cfb52fa128a9660cb1a7a78e017899e115/chat_template.jinja)、[固定tokenizer配置](https://huggingface.co/zai-org/GLM-4.5/blob/cbb2c7cfb52fa128a9660cb1a7a78e017899e115/tokenizer_config.json)

## 6 长上下文、MTP和资源要分别核对

模型配置的max_position_embeddings为131072，tokenizer配置的model_max_length为128000。它们分别是两个组件的声明；实际服务还要考虑模板、已有历史、工具返回和预留输出。不能只拿较大数字减去用户文本长度，就认定请求一定可执行。

生成配置把151329、151336、151338列为结束token，分别对应endoftext、user与observation标记。这是固定发布物的配置，不应被其他家族教程里的停止ID替代。`observation`边界也提示：工具循环的控制权需要交还执行器，整段任务尚未因此完成。

报告训练了一个额外MTP层以支持推测解码；普通主干仍是92或46层。所读Transformers 4.54.0实现只构建这些主干层，并显式忽略额外layers.92/46键，没有在这条普通前向路径调用MTP。配置里出现num_nextn_predict_layers=1，不保证所选推理后端真的使用了推测解码。旧运行日志中出现额外层未使用的提示，也不能仅凭文件名断言权重损坏或所有警告都可以忽略。

资源表必须和运行条件绑定。当前官方说明的表格、FP8上下文说明、BF16行、MTP和并发条件，以及另处CPU offload示例，并不构成一个可以混用的配置。先记录精度、是否卸载、批量、上下文、缓存、并行切分和软件版本，再计算预算；实际峰值仍需运行确认。可用[缓存实验](/zh-cn/labs/chatglm-context-budget)理解统计方法，但不能沿用旧6B/9B的数值估算4.5。

## 7 从4.5接到新版本时，哪些结论需要重查

这个系列的仓库首页持续更新。本次固定的GLM-4.5仓库README已经含4.7/4.6内容，依赖文件和Transformers示例也转向较新模型。下载今天首页的requirements再加载历史模型，得到的是新的组合，不能声称复现了2025报告环境。

视觉系列同样要区分。tokenizer里有图像、视频或音频标记，不足以证明这里的文本模型有对应输入前端。GLM-4.1V、4.5V等视觉模型应核其视觉编码、融合、训练和评测报告；截至2026-10-22，[相关报告的最新v6标题与摘要](https://arxiv.org/abs/2507.01006v6)已扩展到后续版本，不能用旧摘要的评测数量覆盖它。本篇只识别这个入口，不代替视觉报告带读。

来源许可也按发布对象记录：所读代码仓库为Apache2.0，模型卡声明MIT，报告标注CC-BY4.0。四个固定模型文件清单中没有独立LICENSE文件，因此本篇只把MIT记为模型卡声明，没有虚构读过不存在的条款文件。许可与版本记录保存在研究台账，后续分发前继续核对实际采用的文件。

## 8 六个问题，把模型名字还原成可检查的对象

<details>
<summary>每个token只激活32B参数，能否按32B权重准备存储？</summary>

不能。其他专家仍可能在后续被用到，报告参数口径还排除了嵌入与输出层。权重放置、缓存、临时空间和运行框架都需要单独记账。

</details>

<details>
<summary>隐藏宽度4096，96个注意力头，每头应是4096/96吗？</summary>

这个发布物明确给出每头128维，Q投影宽度为12288，再投回4096。不能在没有看配置和投影矩阵时套用常见的等宽划分假设。

</details>

<details>
<summary>路由校正偏置是不是直接成为专家输出的混合权重？</summary>

在所读实现中不是。选择专家时加偏置，混合权重则取被选专家未经加偏置的sigmoid分数，再归一化并缩放。这两个步骤需要分开看。

</details>

<details>
<summary>Base与混合思考版config相同，是否只差聊天模板？</summary>

不是。结构配置相同不意味着权重和训练数据阶段相同。模板负责表达输入协议，不能替代后训练获得的能力。

</details>

<details>
<summary>配置有一层MTP，是否说明任何框架加载后都会加速？</summary>

不是。需要推理后端实际实现并启用对应路径；所读4.54.0普通前向只运行主干。加速还与接受率、批量、硬件和调度有关，不能从字段存在直接推出。

</details>

<details>
<summary>同名仓库如今写GLM-4.7，应不应该改写4.5报告的结论？</summary>

不应直接替换。历史报告与新版本分别锁身份，新的训练、模板、配置和指标需要新的证据。旧图表的内部差异也应保留，而不是拿新成绩填补。

</details>

下一步可在[Lab129](/zh-cn/labs/glm45-reward-gradients)亲手观察奖励归约怎样改变梯度，再读[组内相对目标](/zh-cn/course/11-reinforcement/group-relative-objectives)与[受限工具调用](/zh-cn/course/15-applications/limited-tools)。


继续到[GLM-V带读](/zh-cn/papers/glmv)区分奖励验证、筛样与跨域证据，再用[Lab130](/zh-cn/labs/glmv-curriculum-sampling)检查有效组预算和领域占比。


继续到[GLM-5带读](/zh-cn/papers/glm5)区分异步任务里的概率、权重和梯度，再用[Lab131](/zh-cn/labs/glm5-async-credit)复算与检查轨迹记录。

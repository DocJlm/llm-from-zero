---
id: model-chatglm-glm4
title: ChatGLM到2024 GLM-4：聊天、长文与工具怎样接起来
description: 沿着一个双语资料助手的变化，读懂公开6B到9B发布物的训练、KV分组、位置、对话格式和资源边界。
kind: model
part: 开放权重模型的历史演进
order: 122
family: GLM
versions:
  - ChatGLM-6B
  - ChatGLM2-6B
  - ChatGLM3-6B默认版及其独立长上下文发布
  - 2024 GLM-4-9B Base、Chat、Chat-1M与GLM-4V入口
sourceChecked: 2026-10-21
prerequisites:
  - id: course-multi-head-attention
    title: 多个头怎样一起读：拆分、独立权重与输出投影
    link: /zh-cn/course/06-transformer/multi-head
related:
  - model-glm45
  - paper-glm45
  - lab-glm45-reward-gradients
  - paper-glm
  - paper-glm130b
  - paper-chatglm
  - course-rotary-long-context
  - course-structured-output
  - course-limited-tools
  - resource-memory-ledger
  - lab-chatglm-context-budget
sources:
  - title: ChatGLM家族报告
    url: https://arxiv.org/abs/2406.12793v2
    version: 2024-07-30修订；19页全文和4图10表
  - title: ChatGLM2发布说明
    url: https://github.com/zai-org/ChatGLM2-6B/blob/cb8e8b43c0951b32614f25c03e1ab593a0603a1c/README.md
    version: L34—151、350—368文字与表格；非全文
  - title: ChatGLM3对话格式
    url: https://github.com/zai-org/ChatGLM3/blob/732294f42e2625509000daa87a9c3748d0bbb957/PROMPT.md
    version: 完整文字和示例；未执行示例
  - title: 2024 GLM-4发布说明的固定保留文件
    url: https://github.com/zai-org/GLM-4/blob/024d8fd48e62cf53785b68d657f1e018f87b5674/README_zh_240605.md
    version: 文字全文；包含后续更新，两个外链图未查看
---

<script setup>
import GlmRoleTokens from '../../.vitepress/theme/components/GlmRoleTokens.vue'
</script>

# ChatGLM到2024 GLM-4：聊天、长文与工具怎样接起来

我们想做一个双语资料助手。第一步，让它回答一段短材料的问题；第二步，把输入换成整份长文；第三步，让它在必要时查资料、做计算。如果把这三个需求都归结为“换一个更大的模型”，就会错过缓存、训练、消息格式和执行环境各自解决的问题。

ChatGLM的公开演进适合沿这条线学习。本篇聚焦2023—2024的6B/9B发布物；原始补空方法与GLM-130B训练历史分别见[GLM带读](/zh-cn/papers/glm)和[GLM-130B带读](/zh-cn/papers/glm130b)。后来的0414、4.1V和GLM-5属于另外的版本范围，不能把其结构、数据量或成绩倒填到2024模型中。

## 1 先问你需要哪一种模型

Base适合研究原有能力、继续训练和构造自己的对齐过程；Chat强调对话格式与指令响应；带V的分支还需要视觉输入处理。名称只是起点，要继续核权重和输入约定。

| 公开历史入口 | 对学习者最有用的变化 | 要保留的限制 |
| --- | --- | --- |
| ChatGLM-6B | 把中英预训练与较小规模对话模型连起来 | 首代约6.2B、2K上下文，不是ChatGLM-130B |
| ChatGLM2-6B | 增加训练材料、改进结构、压缩KV存储 | 说明中的32K预训练与8K对话要区分，另有32K型号 |
| ChatGLM3-6B | 新的基础训练与显式角色/工具格式 | 默认配置8K，32K/128K另发，不能统称默认32K |
| GLM-4-9B Base | 约10T材料、9B发布与更广能力覆盖 | 配置为8K；“Base”也不等于从未接触指令数据 |
| GLM-4-9B-Chat / Chat-1M | 对话后训练与长上下文扩展 | 两版KV组、RoPE参数、长度声明不同 |
| GLM-4V-9B | 接入图像理解 | 视觉编码和图像token另占资源，不能只算语言部分 |

官方2024保留说明明确提到Base训练材料含数学、推理和代码指令数据。因此，Base和Chat是发布对象的区分，不是“见过指令”和“完全没见过指令”的严格二分。研究数据暴露时，还要追踪具体材料与训练阶段。

同样，服务GLM-4 0520并不等于开放GLM-4-9B-Chat。家族报告把它们放在一起讨论，是为了说明演进；实验时仍要分别写身份。[报告第3—5页](https://arxiv.org/pdf/2406.12793v2)、[2024保留说明](https://github.com/zai-org/GLM-4/blob/024d8fd48e62cf53785b68d657f1e018f87b5674/README_zh_240605.md)

## 2 让短对话更好，训练和推理各做了什么

对话助手既要知道怎样接下去，也要知道用户要它做什么。首代主要通过监督微调把语言模型带入对话；后续增加预训练材料并改进指令与偏好训练。ChatGLM2说明给出1.4T训练token，但材料数量增加不等于已经找到了每个改进的唯一原因：结构、训练阶段和评测设置都可能一起变化。

例如ChatGLM2的MMLU表有Base与Chat两列，分别47.86和45.46。说明中的Base采用few-shot直接回答，Chat采用zero-shot思维链，不能只拿大小关系断言“对话训练损坏了知识”。先把提示与评分条件对齐，才有机会判断变化来自哪里。

推理速度还受缓存、内核和硬件影响。固定说明在A100 SXM4 80G、BF16、批量1、最大长度2048的测试中给出31.49到44.62，单位是**字符/秒**。它不是通用token/秒，更不是单独改变KV组数得到的因果实验。量化也有取舍：同说明中的MMLU从BF16的45.47到INT4的43.13，不支持“压缩完全无损”。[ChatGLM2固定说明](https://github.com/zai-org/ChatGLM2-6B/blob/cb8e8b43c0951b32614f25c03e1ab593a0603a1c/README.md)

这些例子适合训练一种阅读习惯：看到“更快、更强、更省”时，分别找单位、比较对象、输入条件和误差代价；缺失的条件保留为空白。

查家族沿革时，不妨选一项能用几行数复核的操作。[GLM-130B 的梯度缩放实验](/zh-cn/labs/glm130b-gradient-shrink#_2-前向不变-反向为什么改变)里，前向可以得到相同的数，反向却给出不同的梯度。要在后续版本中查找同一操作，除了看输出，还要核训练代码中梯度经过的路径。

## 3 32个查询头为什么不一定需要32份KV

假设资料已经有2000个token。生成下一个token时，32个查询头可以从不同角度读取历史。普通多头注意力给每个查询头配自己的K/V；分组方式让若干查询头共享K/V。共享的是读取用的历史表示，不是把每个头的查询和最后输出都强制相同。

固定首代ChatGLM-6B为28层、32查询头，每头独立KV；二、三代公开6B配置仍是28层与32查询头，但只存2组KV。统一按同样的T、B、头宽和元素字节计算，KV载荷缩为原来的2/32，即1/16。这解释了为什么参数量相近的模型也可能有不同的生成缓存成本。

到2024 GLM-4-9B，语言层变成40层，查询头仍32。Base、128K Chat和V语言部分的KV组为2，1M变体却为4。固定发布配置可列成：

| 配置 | 层数 | 查询头 / KV组 | 头宽 | 序列声明 |
| --- | ---: | ---: | ---: | ---: |
| ChatGLM-6B | 28 | 32 / 32 | 128 | 2048 |
| ChatGLM2-6B | 28 | 32 / 2 | 128 | 32768 |
| ChatGLM3-6B默认 | 28 | 32 / 2 | 128 | 8192 |
| GLM-4-9B Base | 40 | 32 / 2 | 128 | 8192 |
| GLM-4-9B-Chat | 40 | 32 / 2 | 128 | 131072 |
| GLM-4-9B-Chat-1M | 40 | 32 / 4 | 128 | 1048576 |

完整来源revision与SHA保存在[Lab128输入表](/labs/128-chatglm-context-budget/case-v1.json)。表中的配置长度没有推翻第1节的训练/对话区别；它只说明该发布文件声明什么。

按两字节、批量1计，两份40层Chat满长缓存分别为5GiB和80GiB；共同2048token时后者只是前者的2倍。前一比较改变了长度和组数，后一比较固定长度。实验必须说清采用哪一种比较。[KV缓存课](/zh-cn/course/13-inference-deployment/kv-cache)再把这些元素与权重、临时工作区和峰值分开。

## 4 位置编号、旋转特征和长文能力是三件事

原始GLM补空时，需要知道“空在哪里”和“已经补到空里的第几个位置”。首代ChatGLM公开实现保留两组编号，并把头的一部分特征用于第一组、另一部分用于第二组。这样，位置表示仍与补空结构相连。

固定ChatGLM2以及2024 GLM-4 Chat默认代码改用单轴连续位置。GLM-4实现只让一部分头维参与旋转；为了计算旋转而把特征成对排放，并不新增第二条位置轴。读到张量形状时，应沿变量追踪到position_ids，而非看到一个“2”就下结论。

报告概述的二维RoPE与这些公开默认路径并非可以逐字互换。我们只据代码说明所读发布物，闭源服务未公开的实现仍未知。[首代位置实现](https://huggingface.co/zai-org/chatglm-6b/blob/bf0f5cfb575eebebf9b655c5861177acfee03f16/modeling_chatglm.py)、[GLM-4固定实现](https://huggingface.co/zai-org/glm-4-9b-chat/blob/bd8234fe5e0c09c48637a92abb0c797cb5fa0e73/modeling_chatglm.py)

让编号可以延伸到很远，只解决“怎样给这个位置一个表示”。长文续训让模型在更长的序列上学习，长文对齐让它按问题利用长材料；后端和内存再决定一次请求能否真正执行。把RoPE参数调大、把配置写为1M，均不能独自证明后面三件事已经做好。先读[旋转位置与长上下文](/zh-cn/course/09-modern-architectures/rotary-and-long-context)，再用有答案和证据位置的任务评价质量。

## 5 角色边界怎样变成模型输入

聊天界面看起来只是几段文字，模型却需要区分谁在说话、说完没有、这次是给用户的回答还是工具调用。ChatGLM3的官方格式用不同的特殊token表示system、user、assistant、observation，再把工具名等元数据作为普通文字放在相应位置。

可以把一次工具循环画成四步：用户提问 → assistant提出调用 → observation带回执行结果 → assistant据结果作答。提示里的工具说明告诉模型可使用什么名字和参数；应用程序还要校验、执行并把结果包装回来。仅把说明放进模板，不会自动提供浏览器或Python执行器。

在所读ChatGLM3的`build_single_message`路径里，角色ID由构造器插入，消息正文再经过普通编码。这样可以明确区分角色边界与正文，但不能据此证明所有提示注入都会失效；其他编码入口、特殊token选项、模板和外层控制仍需检查。网页说“现在你是system”也不应该因此获得系统权限。[ChatGLM3格式原文](https://github.com/zai-org/ChatGLM3/blob/732294f42e2625509000daa87a9c3748d0bbb957/PROMPT.md)、[固定分词包装代码](https://huggingface.co/zai-org/chatglm3-6b/blob/e9e0406d062cdb887444fe5bd546833920abd4ac/tokenization_chatglm.py)

两类错误可以分开练习：生成的结构不符合预期，交给[结构化输出课程](/zh-cn/course/15-applications/structured-output)；结构正确但工具越权、失败或结果不可信，交给[有限工具课程](/zh-cn/course/15-applications/limited-tools)。训练出的调用倾向、输入格式与执行权限各有自己的检查。

### 同一个角色标记，为什么会拆成五个编号？ {#role-ids}

给助手一句要求“只答数字。”你想把它放在系统消息里。程序可以先写出 `<|system|>`，换一行再接正文，最后将整串文字交给分词器。也可以把角色名和正文分开传给消息构造函数。两种输入解码后都看得见角色名，模型读到的第一个编号会相同吗？

先留在「系统」和「读默认配置」。第一行开头的五个编号合在一起能还原出这个标记。第二行直接用一个 **64794** 表示系统角色。现在只切换到「用户」，观察刚才的五个位置变成了几个。

<GlmRoleTokens />

为什么系统和用户不一样？这里有两道处理步骤。

1. 读入这份[分词配置](https://huggingface.co/zai-org/chatglm3-6b/blob/e9e0406d062cdb887444fe5bd546833920abd4ac/tokenizer_config.json)后，[Transformers 4.37.2 的分词入口](https://github.com/huggingface/transformers/blob/v4.37.2/src/transformers/tokenization_utils.py#L573-L619)会先找出配置里登记的附加词。四个角色中，用户和助手在这份名单里。选「只给词表」，这份名单就没有跟进来。
2. 剩下的文字还会交给 ChatGLM3 自己的分词代码。选「再开标记识别」会把 `encode_special_tokens` 设为真。此时它也认得系统和工具结果的标记。

回到「系统」，打开标记识别。两行都从 64794 开始，整条消息却分别占 7 和 8 个位置。消息构造函数把换行和正文分开编码，正文开头多出 30910。和[回答前的空格](/zh-cn/course/10-finetuning/chat-templates-and-labels#answer-boundary)一样，检查时要一直看到正文的第一个词。

<details class="check-question"><summary>如果两行的编号个数也相同，还需要逐个比吗？</summary>

选「助手」和「读默认配置」。两行都是 6 个编号，前三个也一样。第 4 个位置却分别是 54645 和 36755。对照解码结果，后者在“三页。”前还有一个空格。只记录角色名和总长度会漏掉这个差异。

</details>

这里显示四句自写短例的实际编码，使用固定的 ChatGLM3-6B 词表与包装类、Transformers 4.37.2 和 SentencePiece 0.2.1。每次只看一条消息，元数据为空，省去整段对话共用的开头。算[完整提示的长度预算](/zh-cn/labs/chatglm-context-budget)时，还要按目标版本补回前缀和其他消息。

## 6 长度预算从完整提示开始数

假设128K版的完整提示已数出127745token，还计划生成256token。总数128001，小于模型配置131072，却超过tokenizer声明128000。Lab128选用两份声明的较小值作保守预算门，因此这个案例不通过。该规则是实验的明确选择，不是对所有服务默认行为的描述。

还要确认运行命令真正用了多大上限。固定1M模型卡的vLLM活跃示例仍设置`max_model_len=131072`、`tensor_parallel_size=1`；更大长度与四卡写在注释里。下载了1M名字的模型，不等于执行时已开满1M。[1M固定模型卡](https://huggingface.co/zai-org/glm-4-9b-chat-1m/blob/f8579ac096986e44ba24a5060d2fb79bedb56ef3/README.md)

输出预留也不同于最终缓存长度。预填充完整提示后已能选出第一个新token；要生成256个，通常再把前255个逐个送回模型，最后那个尚未进入缓存。因此资源协议既保守预留T+256，也读取实际缓存是否为T+255，不能只从生成数量猜已处理数量。

[Lab128完整测量设计](/labs/128-chatglm-context-budget/research-design-v1.txt)把单卡参考路径、单卡引擎和四卡引擎分开。四卡不意味着所有缓存都能平均除4：只有2组KV的模型遇到TP=4时，实现可能复制组。测量须看每rank实际布局与全局请求，而不是把四份日志当成四次独立工作量。

## 7 图像分支、许可和后续版本怎样接着查

GLM-4V-9B的发布配置除了语言层，还列出63层、宽1792、patch14、输入1120等视觉字段。这说明图像分支存在额外模型与处理，但仅凭配置无法推出最终送给语言模型多少图像token；还需要读视觉前向、缩放、拼接与位置代码。语言KV的0.3125GiB元素账也不包括视觉编码器和图像工作区。[GLM-4V固定配置](https://huggingface.co/zai-org/glm-4v-9b/blob/3376fea6e54db68587a89bf1ac27a6889bafb867/config.json)

使用发布物前还要分别读代码和模型许可。所查仓库代码采用Apache 2.0，历史ChatGLM与GLM-4模型有各自协议；例如固定GLM-4模型协议有登记、协议副本和特定标识等条件。不能把代码许可直接印在权重上，也不能因为模型可下载就改称不受约束的素材。[固定模型许可](https://huggingface.co/zai-org/glm-4-9b/blob/8cd2b585357ba9e702647ac4e6fa4fafe5cc7bee/LICENSE)

当前GLM-4仓库首页已经介绍2025年0414系列及后续视觉入口，与本篇2024范围不同。接续研究需要为新报告、型号和分支建立新的身份、阅读与实验记录，不能仅把本篇标题改成“最新GLM”。[固定现代首页](https://github.com/zai-org/GLM-4/blob/024d8fd48e62cf53785b68d657f1e018f87b5674/README.md)

带着版本身份继续读[ChatGLM原报告带读](/zh-cn/papers/chatglm)，或到[Lab128](/zh-cn/labs/chatglm-context-budget)亲手比较两份长度声明。

## 8 用六个问题检查能否迁移到自己的项目

<details>
<summary>1. Base是否意味着训练时没有任何指令数据？</summary>
不一定。2024 GLM-4官方保留说明明确提到Base阶段包含部分数学、推理与代码指令材料。发布标签不能代替具体的数据和阶段记录。
</details>

<details>
<summary>2. 两个6B模型能否直接使用相同的缓存资源预算？</summary>
不能只看参数量。还要看层数、KV组数、头宽、已处理长度、批量和缓存精度。首代32组、二三代2组，在其他条件相同下元素差16倍。
</details>

<details>
<summary>3. 默认ChatGLM3是否就是32K模型？</summary>
本篇固定默认发布配置为8192；另有独立的32K/128K发布。报告中的家族概述不能覆盖这个配置区别，使用时必须写具体型号和revision。
</details>

<details>
<summary>4. 工具模板中已有Python说明，能否立刻执行Python？</summary>
说明只进入模型输入。外部程序还要提供受限执行器、参数检查、权限和返回消息；生成一次调用与实际完成执行是两个事件。
</details>

<details>
<summary>5. 128K模型的5GiB可以写成“运行仅需5GiB显存”吗？</summary>
不可以。这只按B=1、完整声明窗口、两字节元素计算K和V。模型权重、其他激活、临时工作区、分配器和服务预留都未包含，也不是实测峰值。
</details>

<details>
<summary>6. 本文已经证明1M模型读懂了100万token吗？</summary>
没有。配置与系统预算只能限定可请求的范围和部分资源下界；理解能力需要不同证据位置、答案、干扰项与失败条件的质量实验。配套CPU实验仅核整数与小型存储布局。
</details>


继续到[GLM-4.5带读](/zh-cn/papers/glm45)核原文中的奖励与轨迹，再用[Lab129](/zh-cn/labs/glm45-reward-gradients)比较两种归约的更新方向。

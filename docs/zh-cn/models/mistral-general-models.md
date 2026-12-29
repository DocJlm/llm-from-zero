---
id: model-mistral-general-models
title: Mistral通用路线：名字里的Small，究竟小在哪一笔账
description: 沿Small、Medium、Large的具体版本，区分公开权重、推理档位、稀疏专家、低秩缓存和辅助草稿，并把版本声明与可核对的配置分开。
kind: model
part: Mistral与小模型
family: "Mistral"
versions: ["Small 2409、3、3.1、3.2、4", "Medium 3、3.5", "Large 2402、2、3、4", "Mistral 5 Nano、Flash 预览版"]
order: 277
sourceChecked: 2026-12-29
code: labs/162-revision-ledger
prerequisites:
  - id: model-mistral-small-models
    title: Mistral小模型路线：改词表、换窗口，再从教师剪出学生
    link: /zh-cn/models/mistral-small-models
related: [paper-mistral-general, lab-revision-ledger, course-inference-kv-cache, course-mixture-of-experts]
sources:
  - title: Small4固定模型卡与配置
    url: https://huggingface.co/mistralai/Mistral-Small-4-119B-2603/tree/a11f36bebf709121056b1dbcc943d1c6afbe494d
    version: 2603；卡片、原生/HF配置、模板与许可分别核对
  - title: Medium3.5固定模型卡与配置
    url: https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/tree/22b2b868a15677cfa6061277ed2f653d1349a9ab
    version: 包含YaRN修复后的配置；Modified MIT许可另读
  - title: Large3固定Instruct
    url: https://huggingface.co/mistralai/Mistral-Large-3-675B-Instruct-2512/tree/383ffea2c7d60dfd44ca960e8e691709d4fdb9cd
    version: 另核Base、BF16、NVFP4和EAGLE，不能互换身份
  - title: Mistral Large4发布
    url: https://mistral.ai/news/mistral-large-4/
    version: 2026-10-28可见正文与静态图快照；动态演示不作本章证据
  - title: Large 3 Instruct 的后版聊天模板
    url: https://huggingface.co/mistralai/Mistral-Large-3-675B-Instruct-2512/blob/51330c9da67945183568346369a07be224e5e1b0/chat_template.jinja
    version: 51330c9d，12 月 27 日增核日期、推理设置和助手区间。其余沿用 10 月记录。
  - title: Medium 3.5 的后版聊天模板
    url: https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/blob/ff62230e1c990bdf05bbf6efa1c73fefe094ebf4/chat_template.jinja
    version: ff62230e，12 月 27 日增核日期、推理设置和助手区间。其余沿用 10 月记录。
  - title: Small 4 的后版聊天模板
    url: https://huggingface.co/mistralai/Mistral-Small-4-119B-2603/blob/7ecb947bde3885a67436a956c76681660eb32456/chat_template.jinja
    version: 7ecb947b，12 月 27 日增核日期、推理设置和助手区间。其余沿用 10 月记录。
  - title: Large 4 公开主版模型卡
    url: https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/blob/6c0166e17ab8a3d504ff1553804abec9fb0993dc/README.md
    version: 6c0166e1，12 月 29 日增核公开版规格、原生配置和 54 个分片文件头。其他旧版仍按原日期。
  - title: Mistral 5 Nano 预览版的专家尺寸
    url: https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/blob/001e8a39c5a0559a4da5683056bcc5547f0a2a18/params.json
    version: 001e8a39，核对主干、草稿层和 4 个分片文件头
  - title: Mistral 5 Flash 预览版的专家尺寸
    url: https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview/blob/5941d164b2d55751022d52304750b9878eafac29/params.json
    version: 5941d164，核对主干、草稿层和 13 个分片文件头
---

<script setup>
import ExpertOverlap from "../../.vitepress/theme/components/ExpertOverlap.vue"
import MistralResourceLab from "../../.vitepress/theme/components/MistralResourceLab.vue"
import MinistralTable from "../../.vitepress/theme/components/MinistralTable.vue"
</script>

# Mistral通用路线：名字里的Small，究竟小在哪一笔账

## 1. 一份不断更正的交接单，要花哪几种资源

交接单先写“R1：数量6”，再写“R3：数量2”，最后撤销R3。现在的数量是6，依据是R1。要回答正确，模型既要保存早期记录，又要理解撤销，还要把引用指回有效记录。把整份单子装进上下文，只解决了输入能够提交的问题。

把模型放进机器也有几份不同的账：全部权重要有存放位置；每个token需要执行某些矩阵运算；已经读过的历史通常要留下KV缓存；如果另加一个模型先草拟答案，还会增加辅助权重与缓存。一个方案减少其中一项，不保证其他几项同时减少。

这正是本章读Small、Medium、Large的线索。Small4总参数比早期Small大得多，却采用稀疏专家；Medium3.5采用dense结构；Large3又把专家库扩大。名字是产品路线，不能直接代入显存或速度公式。

## 2. Small：从纯文本24B走到通用稀疏模型

下表按具体checkpoint列身份，长度为所引卡片的声明，不是本书的质量实测。资料采用2026-10-28至29固定快照，API是否仍服务与权重是否存在另行区分。

| 版本 | 主要公开信息 | 本章保留的区别 |
| --- | --- | --- |
| Small2409 | 约22B、纯文本、32K、MRL | 不套用后代Apache许可 |
| Small3，2501 | 24B、纯文本、32K、Base/Instruct | 发布时声明未用强化学习或合成训练数据 |
| Small3.1，2503 | 24B、视觉输入、128K、Base/Instruct | 视觉塔与投影另有参数；也是Ministral3父模型 |
| Small3.2，2506 | 24B、视觉输入、128K、Instruct | 指令、工具与重复行为改进，不代表各项分数全升 |
| Small4，2603 | 约119B总参数、128选4路由专家、共享分支、256K声明 | 同权重支持none/high推理档位，低秩KV缓存 |

Small3及后面这几版采用Apache2.0；它并不追溯改变Small2409的许可。[Small2409固定仓库](https://huggingface.co/mistralai/Mistral-Small-Instruct-2409/tree/4600506f6b13c7ef89e61a54263f4c9bf483de30)、[Small3固定卡片](https://huggingface.co/mistralai/Mistral-Small-24B-Instruct-2501/tree/9527884be6e5616bdd54de542f9ae13384489724)、[Small3.1](https://huggingface.co/mistralai/Mistral-Small-3.1-24B-Instruct-2503/tree/68faf511d618ef198fef186659617cfd2eb8e33a)、[Small3.2](https://huggingface.co/mistralai/Mistral-Small-3.2-24B-Instruct-2506/tree/95a6d26c4bfb886c58daf9d3f7332c857cb27b43)提供对应文本。

更早的Small2402是32K商业端点，不能仅凭Small一词把它等同于后来的22B或24B公开checkpoint。Small Creative又是创作定位的实验端点；本章没有证据把它画成某一公开模型的确定微调后代。

## 3. Medium：服务披露与128B开放权重之间有一道界线

Medium3于2025年5月发布，3.1是2508版本；二者卡片声明128K并支持视觉，但这些公开资料没有给出足以让本书重建模型的参数结构。所谓“从四GPU部署”缺少完整精度、上下文、并发与硬件条件，不能用来推出它一定是多少B。

Medium3.5的公开权重则给出约128B dense模型、256K上下文与视觉输入。固定原生配置为88层、残差宽12288、96个Q头、8个KV头，每头128；这些是具体可核对字段，而不是从Medium名字猜出来的。

时间也要说明对象：采用的API卡片写2026年4月28日、GA；治理登记为4月29日；5月22日产品博客又使用public preview。它们不能被静默合成一个“唯一发布日期”。治理登记的Active与API弃用/退休状态也不是同一个字段。[Medium3发布](https://mistral.ai/news/mistral-medium-3/)、[3.1卡片](https://docs.mistral.ai/models/mistral-medium-3-1-25-08)、[3.5产品博客](https://mistral.ai/news/vibe-remote-agents-mistral-medium-3-5/)分别支撑这些披露。

Medium3.5标注Modified MIT，固定许可含额外营收条件，不能简称为无附加条件的标准MIT。实际使用应查看[该版本许可全文](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/blob/22b2b868a15677cfa6061277ed2f653d1349a9ab/LICENSE)。产品中的代理工作流还包括工具、环境与调度，不全部是模型权重的能力。

## 4. Large：123B dense与675B专家库不能只比总数

Large2402是32K商业服务，首发材料未公开足以重建的参数结构。Large2的2407版本才明确123B、128K，并发布MRL权重；“单节点”指一台节点，可以包含多张GPU，不等于单卡。

2411是独立版本。它的固定配置可以支撑约123B的矩阵账，但不能用来填补2407的配置：本章取得了2407公开卡片，配置访问受限，未取得的内容保留未知。版本相近不构成文件相同的证据。[Large2发布](https://mistral.ai/news/mistral-large-2407/)、[2407卡片](https://huggingface.co/mistralai/Mistral-Large-Instruct-2407/blob/a286006d554cb37a61d13c7ae61bc90cc1d372fc/README.md)、[2411配置](https://huggingface.co/mistralai/Mistral-Large-Instruct-2411/tree/ba78820945ae22361b0274cf0ae6d696c967c1a4)应分开阅读。

Large3，2512，改为细粒度MoE并提供视觉输入，卡片声明256K，公开Base与Instruct及不同精度版本，采用Apache2.0。按固定结构计数，语言约673.42B，视觉约2.496B，投影约0.074B，合计约675.99B。大专家库带来存储要求；每token只调用部分专家，不会让未被调用的权重自动消失。

## 5. Large4有哪些已知，又有哪些还不能画成结构图

把 10 月的两份说明排在一起，读者会遇到一个问题。10 月 6 日的 [Large 4 预览公告](https://docs.mistral.ai/resources/release-notes/2026-10-06-mistral-large-4-public-preview)写着权重随后发布，为什么今天能在仓库里看到分片？

[版本表](https://legal.mistral.ai/ai-governance/models/mistral-large-4/)把预览和 10 月 29 日的 Large 4 分开列出。团队在[开放权重公告](https://mistral.ai/news/mistral-large-4-oss/)里说明，预览之后又继续做了强化学习。要问预览时给出了什么承诺，可以查前一篇。要算公开权重里有多少个专家，要从后一个版本的具体文件入手。[预览卡片](https://docs.mistral.ai/models/mistral-large-4-0)曾列出约 1.05T 总参数、52B 激活、1.6B 视觉编码器与 1M 上下文。两次发布的成绩也应分开记录。

打开[固定的模型卡第 52 行](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/blob/6c0166e17ab8a3d504ff1553804abec9fb0993dc/README.md#L52)，同一句话里既有 49B，又有 52B。前者按每个词元参与计算的参数计，后者又计入了嵌入层和输出层。这里的 B 指十亿。两项都是约数，不能把相减得到的 3B 当成两张表精确的元素数。

现在核算其中一部分。[配置](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/blob/6c0166e17ab8a3d504ff1553804abec9fb0993dc/params.json)写了 72 层，第一层使用普通前馈网络。余下 71 层各有 128 个路由专家，每个词元选 4 个，另有 1 个共享专家。分片中每个路由专家都有三张 $6144\times6144$ 的权重矩阵。先只数这些路由矩阵。

- 全部存下要放 $71\times128\times3\times6144^2$ 个数，约 1,029.18B。
- 单个词元在 71 层共选中 $71\times4\times3\times6144^2$ 个数，约 32.16B。
- 若再计入每层的共享专家，要另加约 8.04B。到这一步仍没有数第一层前馈网络、注意力和路由器等部分。

另一个容易算错的数是缓存份数。第 17 层沿用前面挑出的历史位置，却自己生成缓存。第 39 层自己挑位置，缓存则来自第 35 层。[对照报告图 3 和发布代码](/zh-cn/papers/mistral-general#large4-two-kinds)可以把这两条路径逐步追出来。文件头能告诉我们矩阵有多大，却不能还原训练时用了哪些样本、每种样本重复了几次。

## 6. 128选4为什么不等于只用整网的3.125%

设残差宽H、每个SwiGLU专家中间宽F，路由专家有E个，每token选K个，另有S个共享专家。忽略bias时，三个专家矩阵给出：

$$
P_{experts}=3HF(E+S),\qquad P_{selected}=3HF(K+S).
$$

公式只算专家。路由器还有HE，注意力、归一化、输入输出表和视觉模块也不在“4/128”这个分数里。共享专家每token都参与，其输出也不是被选择概率再缩放一次。

Small4按固定配置计算总参数119401298944；语言主体每token涉及5558846464，把输入输出两整张表都计入则为6632588288。若只计一个输入embedding行和完整输出表，又会得到不同数值。官方不同位置出现6B、6.5B、7B或含IO的8B，本章提供透明的计数约定，但没有证据宣布这些说法已全部由舍入解释清楚。

[MoE主线](/zh-cn/course/09-modern-architectures/mixture-of-experts)进一步区分专家数、专家容量与通信。模型选了哪个专家，也不能仅凭名称给它贴上“撤销专家”标签；需要实际干预和任务统计。

### 两个词元各选十个专家，会用到二十份权重吗？ {#mistral-five-overlap}

再看 2026 年 12 月 17 日发布的 [Mistral 5 预览版](https://mistral.ai/news/mistral-5/)。这批模型由 Mistral 和 NVIDIA 共同预训练，后训练由 Mistral 完成。两份模型卡都给出 512 个路由专家，每个词元选 10 个，另有 1 个共享专家。先把“选了几次”和“选了哪些编号”分开。

下表用固定模型卡的参数口径。Nano 仓库名里的 A7B 是较粗的标记，卡片写 6.7B。表中的专家层数只数语言主干，不含另设的多词元预测分支。

| 预览版 | 总参数 | 每词元激活 | 主干路由专家层 | 单个路由专家的内部尺寸 |
| --- | ---: | ---: | ---: | --- |
| [Nano](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/blob/001e8a39c5a0559a4da5683056bcc5547f0a2a18/README.md#L77) | 95.2B | 6.7B | 28 | 768 → 4,096 → 768 |
| [Flash](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview/blob/5941d164b2d55751022d52304750b9878eafac29/README.md#L76) | 422.1B | 24.1B | 36 | 1,536 → 7,168 → 1,536 |

所列尺寸可以分别在两份配置里核对，例如 [Flash 的原生配置](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview/blob/5941d164b2d55751022d52304750b9878eafac29/params.json)。这里不能直接搬用上面的 $3HF$。打开 [Nano 的配置](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/blob/001e8a39c5a0559a4da5683056bcc5547f0a2a18/params.json)，里面有单独的专家输入宽度 768。再沿[分片索引](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/blob/001e8a39c5a0559a4da5683056bcc5547f0a2a18/consolidated.safetensors.index.json)找 `layers.5.experts.0`。这个专家有两张主权重矩阵，分别把 768 个数变成 4,096 个数，再变回 768 个。只数矩阵，就有 $2\times768\times4096=6{,}291{,}456$ 个元素。

存成文件时，两个 4 位数装进一个字节。每 32 个元素还配 1 字节缩放值。因此一份专家权重要占 $6{,}291{,}456/2+6{,}291{,}456/32=3{,}342{,}336$ 字节。可以直接看第一张矩阵的两个形状，打包后是 `[4096, 384]`，缩放值是 `[4096, 24]`。这里按 [MXFP4 的分组方式](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf#page=10)和文件头计算。两份模型里共享专家的主矩阵都是 BF16，不能照搬这个存法。

假设甲、乙两个词元来到同一个专家层。拖动滑块，看看有几个编号在两行都出现。编号是为练习安排的，尺寸取自上表。

<ExpertOverlap />

<details class="check-question"><summary>重合 6 个时，为什么只用到 14 份权重，却仍有 20 次选择？</summary>

甲选 10 个。乙的 10 个里有 6 个已在甲的名单上，所以只多出 4 个。Nano 的 14 份矩阵连同缩放值合计 46,792,704 字节。两次都选中的专家仍要分别处理甲和乙的输入。

这个数字只描述此层两份名单涉及的不同路由权重。模型可能已经常驻显存，也可能把专家放在不同设备上。仅凭名单算不出本轮传输了多少字节，更算不出耗时。

</details>

把全部路由专家存下来，Nano 的这一项约为 47.92 GB，Flash 约为 215.62 GB，按十进制 GB 计。两者都没有包含共享专家、注意力、视觉部分或草稿分支。回到[修订单实验中的八选二](/zh-cn/labs/revision-ledger#two-sets)，可以只用标准库遍历所有重合情况。

## 7. 压缩KV：保存320个数，不等于计算过程只出现320个数

Small4的采用实现先保存256维低秩KV状态与64维旋转key，每层每token共320元素。计算注意力时，再把状态展开成各个头需要的K/V。32个头的展开K/V为32×(128+128)=8192元素，但这不是该路径的持久缓存大小。

就像保留一张压缩底稿，再在处理时展开成工作表：底稿较小，展开和注意力临时量仍要占空间。用8192算长期缓存会高估这一项；只算320并宣称总内存也只有这么多，又会漏账。

<div id="mistral-resource"></div>
<MistralResourceLab />

## 8. 三个KV数字怎样算，怎样不能比

仅算batch1、262144个token、每元素2字节，Small4为36×320×262144×2=5.625GiB；Medium3.5为88×2048×262144×2=88GiB；Large3为61×576×262144×2=17.15625GiB。GiB按2³⁰字节，长度也明确写成整数，避免混用十进制K。

这些数是逻辑缓存元素账，不是设备峰值。三个模型层数、能力与算子不同，不能把88除以5.625写成整体性能提升。完整资源计划还要加权重、视觉输入、展开临时量、运行缓冲与并发策略。

FP8或NVFP4权重也不意味着KV跟着用相同精度。量化配置可能排除部分模块，还会保存scale。反量化为BF16改变表示精度，不保证恢复量化前丢失的信息。

## 9. none与high：同权重的行为控制仍要经过模板

Small4与Medium3.5把指令、推理和编码放进同一模型，现代模板将none/high写入模型设置。这里的“同权重”与Ministral3的Base/Instruct/Reasoning三个独立变体不同。更长推理可能有帮助，也会消耗输出预算；不能把high当作每题必然更准的开关。

同名参数在其他版本不一定生效。固定Large3模板没有编码传入的high；将参数填入字典，并不证明模型实际收到了对应控制。工具调用也要分API消息、模板文本、token化和执行器：原生V13/V15要求应用提供tool_call_id，但ID本身不进入模型token序列，应用仍须正确匹配结果。

### 同一段对话，昨天是哪天？ {#template-calendar}

把模板读到的日期固定在 2024 年 3 月 1 日，问两轮。第一轮发“乘二，3”，给定回答“6”。第二轮发“加一”，给定回答“7”。先省去自定义系统消息，让模板写自己的开场白。

在 Small 4、Medium 3.5 和 Large 3 这三组对照里，前版把 `{today}` 和 `{yesterday}` 原样留在开场白中。后版填入 `2024-03-01` 和 `2024-02-29`。改成 2025 年 3 月 1 日，后版的昨天就成了 2 月 28 日。两次屏幕上的提问完全一样，开场白却已经不同。比较不同日期的答卷时，应该连实际送入的开场白一起存。

再让系统消息只有“只答数字”，把默认开场白换掉。固定同一个推理档位后，三款模型各自前后两版渲染出的对话文字都一样。接着只改一个设置，把 `reasoning_effort` 从 `none` 换成 `high`。

下面按字符从 0 开始数，末列给出后版在两轮中标出的回答起点。

<div class="model-comparison">

| 模板 | 两档文本 | 回答起点 |
| --- | --- | --- |
| Large 3 Instruct | 相同 | 第 55、75 号字符 |
| Medium 3.5 | 不同 | 第 116、136 号字符 |
| Small 4 | 不同 | 第 116、136 号字符 |

</div>

<details class="check-question"><summary>两个答案都只有一位数，为什么每段标出五个字符？</summary>

从 0 开始数。Large 3 后版的第一段是左端包含、右端不含的 `[55, 60)`。截出来是 `6</s>`，数字占一个字符，结束标记占四个。第二段 `[75, 80)` 对应 `7</s>`。前版在同一种区间检查下没有返回助手区间，给定的“6”和“7”仍写在对话里。

字符位置还要经过分词才能落到训练标签上。对照[编号不变而计分位置变化的例子](../course/10-finetuning/chat-templates-and-labels#assistant-span)，想一想哪一步能决定有几个 token 计入损失。

</details>

这组检查只排版给定对话，没有让模型做算术。三款后版的分词配置还增加了 `response_template`，这里没有测试把模型输出解析回消息的过程。

## 10. EAGLE草稿需要额外权重，也需要验证

辅助draft先提出候选，目标模型再验证。读到“草拟3个token”，只能知道候选预算，不能推出每轮接受3个，更不能承诺提速。

所读Mistral EAGLE路径把token嵌入与目标隐藏状态拼成2H，再投影回H。它需要融合矩阵、辅助层和自己的KV。Small4辅助两层虽经兼容配置映射出现MoE字段，实际仍走dense层；Large3一层辅助仍包含大专家库，“层数少”不等于开销小。

<MinistralTable label="EAGLE辅助参数与KV几何，数字不拆行" :min-width="780">

| 辅助版本 | 层数 | 新增参数，排除共享IO | 每token全部辅助层KV元素 |
| --- | ---: | ---: | ---: |
| Small4 EAGLE | 2 | 391666176 | 640 |
| Medium3.5 EAGLE | 2 | 3070291968 | 4096 |
| Large3 EAGLE | 1 | 11653176320 | 576 |

</MinistralTable>

这些是固定结构的矩阵计数，未读取完整权重核shape。是否共享IO还取决于加载条件、宽度和权重一致性，不能因表格排除了共享IO就断言所有运行都会共享。吞吐和延迟仍需完整验证流程实测。

## 11. 较好的评测数字，先问分母和条件

Small3.2重复率2.11%降至1.29%，降幅约38.86%，并非减半；一些视觉和知识项目同时下降。Small4长度图用的是k chars，不能换成token或毫秒；AIME图的较高分也可能伴随更长输出。Small2501 Base卡片中同名TriviaQA两行80.32与76.6未解释，不能取平均填成自己的指标。

Medium3“达到Sonnet3.7约90%”是跨项目的相对概括，不是绝对90%正确率；可见表中还有低于对应90%的项目。Large4预览发布文中的SciCode图标pass@1、n=6，不能改写成pass@6。模型加上工具环境后的成绩，也不能当作裸模型在不同环境中的保证。

## 12. 六个判断题

<details class="check-question"><summary>Small4总参数超过早期Small，是否一定命名错了？</summary>

不能由名字推定参数上限。产品路线、总存储参数和每token计算量是不同对象；先读具体版本与结构，再算自己的资源条件。
</details>

<details class="check-question"><summary>每token选4个专家，能否把119B乘4/128作为精确激活参数？</summary>

不能。分母只覆盖路由专家，还漏共享专家、attention、router、norm和IO等。应先定义计数范围，再逐模块相加。
</details>

<details class="check-question"><summary>Small4每层缓存320元素，展开K/V为什么还能超过它？</summary>

缓存保存低秩状态与旋转key；工作时可把低秩状态投影到多头K/V。持久状态与临时展开张量可以不同大小，二者都需要在完整资源账中说明。
</details>

<details class="check-question"><summary>给Large3模板传high，是否就得到了专门的推理版本？</summary>

固定模板未编码该参数，不能认定控制已经传给模型；即使模板编码了控制，也还需要真实生成评价，不能只凭参数名保证效果。
</details>

<details class="check-question"><summary>一个EAGLE只有一层，新增参数一定少于两层版本吗？</summary>

不一定。每层可能包含不同规模的专家库和矩阵。上述Large3一层的新增几何参数就大于另外两个两层版本；仍不等于实测显存或速度。
</details>

<details class="check-question"><summary>Large4卡片写Open，能否据此补出它的完整配置和许可？</summary>

不能。先分清预览与公开版，再分别查看同一版本的[配置文件](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/blob/6c0166e17ab8a3d504ff1553804abec9fb0993dc/params.json)和[许可原件](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/blob/6c0166e17ab8a3d504ff1553804abec9fb0993dc/LICENSE)。要判断某项用途是否允许，还要结合具体条款和使用方式。
</details>

接着读[模型卡与采用实现带读](/zh-cn/papers/mistral-general)，将每个数字沿代码追到实际保存的张量，再在[修订单实验](/zh-cn/labs/revision-ledger)中分开检查答案、引用与输入变化。

---
id: model-mistral-small-models
title: Mistral小模型路线：改词表、换窗口，再从教师剪出学生
description: 从NeMo、Ministral2410到Ministral3，核对版本、投影宽度、混合窗口、视觉占位和级联蒸馏，把权重、KV与训练投入分别计算。
kind: model
part: Mistral与小模型
family: "Mistral NeMo / Ministral"
versions: ["Mistral NeMo 2407", "Ministral 2410", "Ministral 3（3B、8B、14B）"]
order: 274
sourceChecked: 2026-10-28
code: labs/161-shop-count
prerequisites:
  - id: model-mistral-early
    title: Mistral早期路线：少留一些便签，还是多备几组专家
    link: /zh-cn/models/mistral-early
related: [paper-ministral3, lab-shop-count, course-learning-from-a-teacher, course-inference-kv-cache]
sources:
  - title: Mistral NeMo 发布与基座配置
    url: https://huggingface.co/mistralai/Mistral-Nemo-Base-2407/tree/a4477a2f977929a969745b69bbd62e03043551a5
    version: 固定README、config和params；与2024-07-18官方博客核对
  - title: Ministral8B Instruct2410
    url: https://huggingface.co/mistralai/Ministral-8B-Instruct-2410/tree/2f494a194c5b980dfb9772cb92d26cbb671fce5a
    version: 固定卡片、两格式配置与嵌入许可
  - title: Ministral 3
    url: https://arxiv.org/abs/2601.08584v1
    version: v1，14页含参考文献；图表及算法核读
  - title: Ministral3官方九变体集合
    url: https://huggingface.co/collections/mistralai/ministral-3
    version: 2026-10-28分别固定3B、8B、14B的Base/Instruct/Reasoning文本revision
---

<script setup>
import MinistralCascadeLab from "../../.vitepress/theme/components/MinistralCascadeLab.vue"
import MinistralTable from "../../.vitepress/theme/components/MinistralTable.vue"
</script>

# Mistral小模型路线：改词表、换窗口，再从教师剪出学生

## 1. 同一个门店问题，怎样放进更小的模型

南区有四家店，北区也有四家。表格记录每家是否营业、是否收包裹。现在问“南区有几家既营业又收包裹”。你可以完整读表，也可以先把表交给一个能力较强的模型，再设法让更小的模型完成同样的问题。

让模型变小有几种不同做法。改分词方式，可以让同一段文字使用更少token；改注意力窗口，可以少存一些历史KV；从大模型剪掉层或中间通道，再用教师分布恢复能力，则改变了模型本身。它们影响的对象不同，不能都用一个“更高效”代替解释。

[早期专题](/zh-cn/models/mistral-early)讨论7B的窗口和Mixtral的稀疏专家。本章接着看2024年的NeMo、Ministral2410，以及2025年底发布、2026年形成报告的Ministral3。这里的Ministral3表示第三代系列；“Ministral3B”里的3B只是参数规模，两者不是同一个名称。

## 2. 先给每个名字贴上版本标签

| 路线 | 本章采用版本 | 先关心的变化 |
| --- | --- | --- |
| Mistral NeMo | Base/Instruct 2407，约12B | Tekken、多语、非方形注意力投影 |
| Ministral | 3B/8B，2410 | 边缘预算；8B交错全局与局部层 |
| Ministral3 | 3B/8B/14B，2512 | 视觉输入；从24B父模型级联剪枝、蒸馏 |

NeMo与NVIDIA合作发布，不等于本章使用了NVIDIA同名训练工具链。2410的8B卡片采用研究许可，不能因为后来的Ministral3采用Apache2.0，就把前代一并写成相同许可；当时3B的商业服务入口也不等于公开权重。

Ministral3有三个尺寸，每个尺寸又分Base、Instruct、Reasoning。主集合的Instruct为FP8，Base/Reasoning为BF16。模型尺寸、后训练用途、存储精度是三条独立轴；“3B”不自动告诉你是否会按聊天模板回答。

## 3. NeMo为什么不是5120除以32

把一个token的当前表示想成5120个数。注意力并不要求把这5120个数原封不动分成32份：模型可以先用矩阵把它投影到另一种宽度，再分头计算。

NeMo固定配置写的是残差宽度5120、32个Q头、每头128，因此Q内部一共4096个数。K/V各8头，每组总宽1024；注意力输出再由4096投影回5120，才能与原残差相加。按行向量保存batch时，可读成：

$$
[B,T,5120]\to Q[B,32,T,128],\quad
K,V[B,8,T,128]\to O[B,T,4096]\to[B,T,5120].
$$

“隐藏宽度÷头数”在某些模型中恰好成立，是那些配置的约定，不是所有Attention的定理。NeMo基座README还写过FFN宽14436，而固定config/params和Instruct卡片写14336。遇到这种差异，要保留出处并核实际采用字段，不能挑一个数字直接复制。

Ministral3继续提供一个好例子：三个尺寸的Q内部宽都为4096，残差宽却分别3072、4096、5120。3B是投影到更宽的注意力空间，14B是投影到更窄的空间，再各自返回原残差宽。

## 4. 少用token，与少花同样比例的钱不是一回事

NeMo的Tekken采用不同的分词方案。若同一中文段落在旧分词器下是128个token，在新分词器下是100个，旧/新比为1.28。新token数减少的是28/128，即21.875%，并不是28%。

这还不是端到端速度：词表变大可能改变embedding和输出层，模型每个token的计算也不同。发布图中的压缩比没有提供本章这段文字的实测，我们用128与100只是解释分母。

NeMo发布页的基座表中，对Gemma2-9B八项有七项较高，MMLU仍为68.0对71.5。多语图中也有具体落后项。更合适的读法是“在哪种语言、哪种任务、哪个分母下改善”，而不是把“多语增强”改写成所有语言任务全胜。

## 5. Ministral2410让哪些层看远处

8B原生配置给出一个重复模式：一层完整注意力，接三层32768窗口，共36层，因此有9个全局层、27个局部层。全局层能直接读取远处证据，局部层限制当层读取量；不能把这幅图画成所有层都只看最近32K。

只算batch1、BF16、128K长度的KV张量，8个KV头、每头128，可得：

$$
M_{KV}=2\times8\times128\times2\times
(9\times131072+27\times32768)=7.875\ \mathrm{GiB}.
$$

如果36层都保存完整128K，则是18GiB。差别来自各层保存位置数，不是KV头数忽然又少了一半。这些数未包括权重、临时张量或分配器开销。

同一固定仓库的HF config写最大位置32768，原生params写131072，卡片解释当时vLLM的32K限制。这个历史说明不能直接变成当前所有后端的支持保证。结构、文件字段和实际后端接受长度，需要分别核对。

## 6. Ministral3从现成的父模型开始

Ministral3报告的父模型是24B的Mistral Small3.1。先从它得到14B学生，恢复一段短上下文预训练后，再从这个检查点剪出8B；8B的短上下文检查点再用于剪出3B。各尺度的长上下文成品另走分支。

这里容易把两条箭头画错：**参数初始化**沿14B→8B→3B传递；**预训练教师**仍是原来的Small3.1。上一学生并没有自动成为下一阶段教师。报告中的子模型1至3T训练token也不包含父模型预训练和教师前向的全部成本。

先用下面的原创小实验计划看清两条箭头。它的6/4/2层和更新步数属于Lab161，不是Ministral3报告中的训练规模。

<div id="ministral-cascade"></div>
<MinistralCascadeLab />

## 7. 视觉输入还要算投影和分隔符

三个尺寸都接入从父模型复制的视觉编码器，子模型重新训练视觉投影。按本章采用配置和无bias矩阵结构计算，视觉编码器约4.03亿参数，投影随语言宽度变化。报告称约410M，阅读时应保留“约”的含义。

图像先切成14×14像素块，再将2×2相邻块学习合并。1540×1540图像先产生110×110=12100个原块，再得到55×55=3025个视觉向量。序列中每行还需要一个结束标记，最后一个换成图像结束，因此相关语言token为55×56=3080。

3025与3080回答的是两个问题：需要多少个视觉向量，以及文本序列占多少个位置。只有IMG位置替换为视觉向量，行结束符仍保留自己的embedding；拿两者混算，会造成占位与特征数量不匹配。

## 8. 3B权重能装下，不代表256K请求能装下

在原生共享约定下，把语言、视觉和投影都计入，三个尺寸的结构参数账如下。这里核的是矩阵元素数量，没有读取权重张量或测量显存。

<MinistralTable label="Ministral3完整参数与KV账，数字不拆行" :min-width="980">

| 尺寸 | 语言参数 | 视觉＋投影参数 | 合计参数 | 256K纯KV，BF16/B1 |
| --- | ---: | ---: | ---: | ---: |
| 3B | 3429006336 | 420083712 | 3849090048 | 26GiB |
| 8B | 8489553920 | 428472320 | 8918026240 | 34GiB |
| 14B | 13506073600 | 438958080 | 13945031680 | 40GiB |

</MinistralTable>

后面一列还没加入权重。FP8 Instruct并非所有模块都是FP8：采用配置排除了视觉塔、投影和lm_head；KV的精度也需要单独指定。因此不能用“约4B×1字节”就宣称完整长上下文只需约4GB。

九变体卡片与配置都写256K，报告引言却单独写Reasoning128K。我们保留这处冲突：配置长度和卡片声明不替代长文本质量与后端运行验证。[KV课程](/zh-cn/course/13-inference-deployment/kv-cache)给出进一步的资源分解。

## 9. Base、Instruct、Reasoning怎样接起来

Base用于继续预训练和自定义后训练。Instruct把示范与偏好学习加入模型；Reasoning从长上下文Base起步，经过推理示范和强化学习，不应简单画成“Instruct再打开一个思考开关”。

Ministral3报告的Instruct包含SFT与在线偏好优化；Reasoning包含推理SFT、GRPO与后续偏好调整。3B推理示范为处理重复问题使用Magistral Small1.2蒸馏。教师版本、评分时是否包含thinking和最大生成预算，都会影响比较，详见[论文带读](/zh-cn/papers/ministral3)。

模型卡中给出的函数调用示例也不是可直接照抄的完整应用。计算器用了eval，而且只收集某类工具结果再与所有调用zip，可能配错结果；本书实验不会执行它。模型会输出调用、服务会解析调用、程序会安全执行并回填，是不同环节。

## 10. 用六个反问检查自己是否读懂

<details class="check-question"><summary>NeMo有32个Q头，为什么不能直接得到head_dim160？</summary>

因为5120是残差宽，实际Q投影输出宽4096，显式head_dim128。投影可以改变宽度，最终再投影回残差空间。
</details>

<details class="check-question"><summary>小学生由中学生剪出，教师是否必须换成中学生？</summary>

不必须。参数初始化和软目标来源可以不同；Ministral3预训练采用固定原教师。若教师也换了，应作为另一个实验条件记录。
</details>

<details class="check-question"><summary>1540方图的3025个视觉向量，为什么不能只预留3025个序列位置？</summary>

还有55个行/图结束标记。完整相关序列位置为3080，其中3025个IMG位置才对应视觉向量。
</details>

<details class="check-question"><summary>把FP8权重反量化为BF16，是否恢复了量化之前的精确权重？</summary>

没有这个保证。它改变表示和计算精度，不能凭存储类型恢复量化已经丢失的信息。
</details>

<details class="check-question"><summary>模型卡写权重能放进8GB，能否由此断言256K请求也能运行？</summary>

不能。长上下文还要保存逐层KV，另有临时激活和运行时开销；存储精度与KV精度也可以不同。
</details>

<details class="check-question"><summary>Ministral3B和Ministral3是否指同一个版本？</summary>

不是。3B表示参数量级，Ministral3是第三代系列，包含三个尺寸和三种后训练变体。需要补上2410或2512等具体身份。
</details>

下一步读[Ministral3论文带读](/zh-cn/papers/ministral3)，再下载[两区门店计数实验](/zh-cn/labs/shop-count)，把初始化、教师身份、数据配对与评价分母分别检查。


## 延伸：通用模型的几份资源账

[Mistral通用路线](/zh-cn/models/mistral-general-models)接着区分Small2409到Small4、Medium3/3.1到3.5、Large早期到Large4披露。Small4的名字不保证总参数小，稀疏专家与低秩缓存分别改变计算分支和历史状态。[原文带读](/zh-cn/papers/mistral-general)追踪路由、图像标记和EAGLE；[修订单实验](/zh-cn/labs/revision-ledger)将门店计数扩展为版本、撤销和引用的判断。

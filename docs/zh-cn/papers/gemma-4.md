---
id: paper-gemma-4
title: Gemma 4 报告带读：参数、输入与缓存，怎样找到可复算的证据
description: 带读17页技术报告，对照固定配置与实现，拆解参数统计、输入路线、KV节省率、MTP和多模态评测的条件。
kind: paper
part: 多模态模型的证据与实现
originalTitle: "Gemma 4 Technical Report"
originalUrl: "https://arxiv.org/pdf/2607.02770v2"
order: 119
sourceChecked: 2026-09-20
prerequisites:
  - id: model-gemma-4
    title: Gemma 4输入与缓存
    link: /zh-cn/models/gemma-4
  - id: course-language-model-evaluation
    title: 概率与语言模型评测
    link: /zh-cn/course/05-text-language/perplexity
related:
  - lab-gemma-4
  - model-gemma-3n
  - paper-gemma-3
sources:
  - title: Gemma 4 Technical Report
    url: https://arxiv.org/pdf/2607.02770v2
    version: v2，17页，正文、附录、12表与2图
  - title: 模型卡
    url: https://ai.google.dev/gemma/docs/core/model_card_4
    version: 2026-09-20正文快照
  - title: 发布记录
    url: https://ai.google.dev/gemma/docs/releases
    version: 2026-09-20正文快照
  - title: Unified固定源码
    url: https://github.com/huggingface/transformers/tree/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified
    version: 输入投影、图像与音频处理相关方法
---

# Gemma 4 报告带读：参数、输入与缓存，怎样找到可复算的证据

看到“缓存减少37.5%”，先拿一个16维头算一下：原来K、V各16个数，共32个；现在保存16维V与4维旋转后的K，共20个，确实少了12/32。

但这个结果还没有回答：哪些层能这样存？代码是否用了紧凑存储？读注意力时要不要临时重建？这些问题分别要回到正文、配置和实现。本篇用这样的方式阅读 [Gemma 4 Technical Report v2](https://arxiv.org/pdf/2607.02770v2)，架构原理可先看 [模型专题](/zh-cn/models/gemma-4)，算术验证见 [Lab 40](/zh-cn/labs/gemma-4)。

## 1. 先把时间和来源摆齐

报告共17页：第1—9页是正文与结论，第9—12页主要为参考文献，第13—15页为贡献者名单，第16—17页是附录。这里引用的版本为 `2607.02770v2`，arXiv修订日期2026-07-24，PDF首页另标2026-06-19。

官方发布记录则列出：E2B、E4B、26B-A4B、31B在2026-03-31发布；四者的MTP在4月16日发布；12B Unified在6月3日发布。论文上传、报告内部日期与模型发布不是同一事件。[官方发布记录](https://ai.google.dev/gemma/docs/releases)

| 材料 | 本篇用它解决的问题 |
|---|---|
| 17页报告v2 | 作者提出的方法、模块统计与评测结果 |
| 官方模型卡快照 | 模态、使用条件、effective/active口径、输入建议 |
| 五个IT权重仓库的固定config | 精确层数、头数、窗口、宽度与布尔开关 |
| JAX `0513283...` | PLE注入、K/V处理、共享缓存与MoE实际连接 |
| HF Unified `c587bc88...` | 12B原始像素/音频投影、padding与序列替换 |

不同实现不能互相代替。例如本篇固定JAX入口包含四种型号，没有12B Unified类；HF Unified配置类的默认参数也不能代替12B权重仓库的实际 `config.json`。完整的固定revision在文末。

## 2. Table 1：先问“这列算到了哪里”

第2页Table 1给E2列出：

| 模块 | 报告取整数 |
|---|---:|
| 音频编码器 | 305M |
| 视觉编码器 | 150M |
| 普通embedder | 400M |
| PLE | 2340M |
| Einsums | 1870M |
| Drafter | 76M |

“Einsums”这一列不是总参数。PLE不是主Embedding的别名，drafter也不是每次主干前向都必经的普通层。把表中数字相加前，要先声明你是在数“全部发布模块”还是“某种输入/解码设置下加载的模块”。

一个可以独立核实的量是PLE。固定E2配置含35层，每层宽256，词表262144：

$$
262144\times35\times256
=2348810240.
$$

这与表中约2340M的数量级相符。另一方面，26B-A4B的Einsums active是约2800M，而模型整体active约3800M。差异不一定是矛盾，可能来自Embedding等统计边界。未知边界不能靠“把表凑平”来补。

12B提供了另一个例子。正文用35M描述视觉投影，固定代码的计数可拆为：

$$
\begin{aligned}
N_{\mathrm{patch\ matrix}}
&=6912\times3840\\
&=26542080,\\
N_{\mathrm{2D\ position}}
&=1120\times2\times3840\\
&=8601600.
\end{aligned}
$$

加偏置和归一化，第一段为35176704；另一个3840×3840输出投影有14745600参数，全输入模块合计49922304。我们可以确认这份代码的完整边界，也可以看出“约35M”可能对应较窄的范围；论文没有列出精确逐张量口径，不能把可能性写成作者已确认的定义。[报告第2—3页](https://arxiv.org/pdf/2607.02770v2#page=2)、[视觉输入类](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified/modeling_gemma4_unified.py#L764)

## 3. Figure 2不是12B输入算法的完整图

翻到第16页。Figure 2把572×1024图片缩成96×192，标出72个16×16 patch，最后交给主干8个soft token。图注写清楚：先经过视觉编码器，再把编码器表示按3×3池化。

这描述的是有视觉编码器的路线。12B正文说输入48×48×3原始块；其processor把相邻3×3个16像素小块重新排列成48像素大块。输入数目也减少9倍，但这次没有对9个编码后表示求平均。

读图时要同时核对“图里的模块”和“正文在谈哪种型号”。仅仅看到字段 `pooling_kernel_size=3`，也不足以证明执行了平均池化；在Unified代码里该字段参与决定原始像素重排范围。

### 3.1 把缩放算法算一遍

令小patch边长 $p=16$，组边长 $k=3$，则大块边长 $m=kp=48$。软token预算为 $N_{\max}=10$，目标总像素面积：

$$
A=N_{\max}m^2=23040.
$$

以原图 $H=572,W=1024$ 计算缩放系数：

$$
f=\sqrt{\frac{A}{HW}}.
$$

理想长宽是 $fH,fW$。Algorithm 1再分别向下取到48的整数倍，得到96×192。大块数为：

$$
(96/48)(192/48)=8.
$$

预算是上限，不保证用满；长宽舍入后也不再严格等于原始比例。

原伪代码还省略了极端比例保护。一张1×10000长图可能把短边舍入为0；固定processor在这个分支会保证至少一个大块，并限制另一个方向。正常图像的算法说明和生产边界处理要分开读。[附录](https://arxiv.org/pdf/2607.02770v2#page=16)、[尺寸与重排源码](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified/image_processing_gemma4_unified.py)

## 4. Table 3：节省率、单位与实现，缺一项都算不准

报告第3页Table 3声明：text-only、32k上下文、int8 KV；权重分别有bf16、移动端量化、Q4_0等列。它还把26B的total/active并列。

需要先处理单位。表头写 `Gb`，但31B bf16写64.0，从参数量乘每参数2 bytes看，这接近几十GB字节量，而不是64 gigabits。本文保留这项标注疑点，条件预算统一从bytes计算，再除 $2^{30}$ 得GiB；不替原表擅自宣布单位已经校正。

也不能把active权重数当成模型完整存储量。一个token没访问某专家，不表示下一个token不会访问；权重仍需放在某处。

### 4.1 全局KV的37.5%

设KV头宽为 $d$，部分RoPE旋转比例为 $p$。原始K/V共用投影之后，V是不带可学习scale的RMS结果，K还带scale与旋转。未旋转K由V和scale重建；保存完整V加旋转K坐标需要 $(1+p)d$ 个数。

$$
\text{节省率}
=1-\frac{1+p}{2}.
$$

$p=0.25$时是37.5%。注意条件：

- 适用于采用K/V共用原始投影的全局层；报告排除了E2/E4。
- 需要把这一表示实际存成紧凑张量。
- 使用时的重建和其它工作区需要另外计入。
- 这项推导基于同一未量化表示；若K/V独立量化，还要处理量化误差和scale元数据。

固定JAX `_config.py` 的初始化给每层同样长度的完整K和V，包括局部层；`_modules.py` 返回的也仍是完整两份张量。它提供正确性参考，不自动实现论文所有理想内存节省。[缓存初始化](https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4/_config.py)、[注意力实现](https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4/_modules.py)

### 4.2 一个完整声明条件的算例

只考虑12B KV中的数值本身（payload），令batch=1、长度32768、每元素2 bytes。固定配置有40个局部层、8个全局层；局部8个KV头、每头256维，窗口1024；全局1个KV头、每头512维。

若每层都为全长保存完整K/V：

$$
\begin{aligned}
C_{\mathrm{local}}&=40\cdot8\cdot256,\\
C_{\mathrm{global}}&=8\cdot1\cdot512,\\
M_{\mathrm{full}}
&=2\cdot32768\cdot2\\
&\quad\cdot(C_{\mathrm{local}}+C_{\mathrm{global}}).
\end{aligned}
$$

两项 $C$ 分别是局部和全局每份缓存每位置的总坐标数。第一个2是K/V两份，第二个2是每元素bytes。乘法结果除以 $2^{30}$，得到10.5GiB。局部真正只保留1024个位置时，完整全局K/V合计降为0.8125GiB；再把全局表示改为上述紧凑形式，为0.625GiB。最后一步对总KV减少约23.08%，并非37.5%，因为局部部分没有参与这次压缩。

这些是公式结果，未计权重、位置元数据、量化scale、激活与重建临时量，也不是某个后端的运行实测。

## 5. Figure 1：小drafter节省了哪一次prefill

报告把MTP描述为一个自回归drafter。图中灰色是主干，蓝色是小模型：上一时刻的主干末层激活与候选token embedding先拼接、降维，再进入4层小Transformer。小模型读主干已得到的local/global KV，因而不需要自己再做一遍相同输入的prefill。

但蓝色各步仍有箭头依赖：候选token依次生成。后续主模型验证候选，决定接受多少。一次产生多个候选，和“几个未来token彼此独立算出”是不同事情。

报告公开了E2/E4 drafter宽256，26/31宽1024，三局部层加一全局层；小型号用词簇top-k，把一处末端矩阵乘法从 $d\times262000$ 缩到 $d\times4096$。从这条算式只能得到该操作规模减少，不能得到整个请求加速64倍：草拟、验证、接受率、内存搬运和批次都还在。

Table 1列出了12B的drafter参数量，但§2.6没有把同样详尽的12B尺寸配方列全。本篇不从其它型号推造缺失配置。[Figure 1与§2.6](https://arxiv.org/pdf/2607.02770v2#page=3)

## 6. Tables 4—9、12：对照条件比一行高分更重要

### 6.1 thinking不一样，比较就不是单项架构消融

Table 5默认thinking，Gemma3 27B明确为non-thinking。例如E2 AIME2026为37.5，Gemma3 27B为20.8；MMLU-Pro却分别为60.0和67.6。表格支持“不同任务有不同变化”，不支持“小模型所有能力都达到27B”。

这一代还改变数据、后训练、输入路线和计算预算，因此高分不能单独归因于PLE、K=V或MoE中的某一个部件。要证明单项作用，需要控制其它条件做消融。

Table 4是2026-06-19 Arena历史截面。31B为1451±8，26B-A4B为1438±8，附95%置信区间。时间、参评模型池和人类偏好评测方式都是结论边界；这不是本文发布时的实时榜单。

### 6.2 同一个模型，图像预算也能改结果

Table 6用1120视觉token，附录Table 12用280，均为thinking：

| 12B任务 | 280 token | 1120 token | 指标方向 |
|---|---:|---:|---|
| InfographicVQA | 58.7 | 88.4 | 高好 |
| OmniDocBench 1.5 | 0.408 | 0.164 | 编辑距离，低好 |
| MATH-Vision | 76.7 | 79.7 | 高好 |

读小字和文档布局需要足够的细节。这组同型号、不同输入预算的对照，比“12B对27B”更接近我们想问的预算影响；仍应保留具体任务条件。

也要读例外：E2 MATH-Vision从53.0变成52.4。少量差异没有误差条时，不应强行编出原因。主表中的Gemma3还使用Pan&Scan且non-thinking，不能把它与Gemma4当成只有encoder不同。

### 6.3 音频AVG到底平均了什么

Table 7的CoVoST有7个翻译方向。E2从3n的31.6到4的35.4，相对提高：

$$
\frac{35.4-31.6}{31.6}\approx12.03\%.
$$

这里是报告所列平均值的相对变化，不是每个语言方向都提高12%。FLEURS另混用WER与中文、日文、韩文的CER；不能把各列平均后称“统一的全语种词错误率”。

12B的Table 8只给6个翻译方向和10个ASR语言。官方模型卡又把CoVoST E2/E4列为33.47/35.54，和报告35.4/38.2不同。资料没有把差异条件解释完整，所以引用时明确使用哪一表，不能挑较高数字拼成一份统一榜单。

编码器盘上大小390→87MB减少约77.7%，是另一个分母；它既不是总参数减少比例，也不是运行峰值。

### 6.4 长上下文不只是在长文中找一句话

Table 9明确without thinking。RULER、LOFT检索、GraphWalks、MTOB翻译分别使用accuracy、recall、F1、chrF，考察的事情不同。

12B的MTOB kgv→eng，在约128k半本书时为37.3，约256k整本时为32.9。长序列可以放进去，和能有效利用更多材料，是两项不同的能力。设计实验时应同时记录输入长度、任务、成功指标和计算成本。[报告第5—8、17页](https://arxiv.org/pdf/2607.02770v2#page=5)

## 7. 训练配方与对话格式，公开程度不同

Table 2列出数千到上万TPU及data/sequence/replica分片，正文描述JAX、Pathways、优化器状态分片与故障后缩减slice继续训练。这些说明训练系统的大致组织，没有训练时长和完整token量，因此无法据此报价或声称多少卡就能重训同等质量。

§2.4给出数据来源类别、2025年1月截止、基准去污染和过滤。§3说明从PT到IT增加thinking，清理个人信息、重复、错误自我识别，加入有助于引用和表达不确定性的样本。没有完整损失函数、奖励设计或阶段预算，复现这些方法需要另行设计并标为原创方案。

相比之下，对话格式给得具体。Table 11说明PT使用EOS、IT以 `<turn|>` 结束；`[BOS]` 是对token的说明，不应把这个字符串本身拿去分词。固定chat template还处理历史thought移除、tool结果续接和非thinking空thought块。模板修改日期晚于首批模型发布，应使用对应版本，避免手工把多个版本片段混起来。

结构化函数调用只决定消息如何表示，不保证模型总能选对工具、给对参数、完成任务。Table 5的agent分数需要结合相应运行条件解释。

## 8. 固定源码入口

本篇使用如下来源；它们无需下载权重也可以阅读：

- [JAX Gemma 4目录](https://github.com/google-deepmind/gemma/tree/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4)，revision `0513283af5afffa27390b6ede2facc35d0f16e08`。
- [Unified HF目录](https://github.com/huggingface/transformers/tree/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified)，revision `c587bc884db2c2e31fc2b8102314656b17aa07b1`。
- [E2 config](https://huggingface.co/google/gemma-4-E2B-it/blob/3e22461f65e89153144f8adb70e3b8c2cc9845a7/config.json)、[E4 config](https://huggingface.co/google/gemma-4-E4B-it/blob/ee0ef6023621cff504d758262d4e04895a5af4a2/config.json)。
- [12B config](https://huggingface.co/google/gemma-4-12B-it/blob/707f0a3b8a3c7ad586ed01e27eafbad8a27dd0f7/config.json)、[26B config](https://huggingface.co/google/gemma-4-26B-A4B-it/blob/4d7ae4984b7db7de8f8457170b3f1a419ee76d52/config.json)、[31B config](https://huggingface.co/google/gemma-4-31B-it/blob/842da3794eaa0b77d5f08bae87a17459d91ff475/config.json)。

## 9. 练习

### 1. 为什么不能把E2的Table 1所有模块相加后，当成纯文字普通解码的工作量？

<details><summary>展开解答</summary>

表中包含图像/音频编码器、PLE和drafter。纯文字请求不一定走媒体编码器，不启用推测解码就不使用drafter；PLE主要查部分表项。参数保存量、一次前向参与的矩阵量和实际FLOPs需要分别统计。按全部模块加总可以得到一种发布组件口径，但要明确边界。

</details>

### 2. 64GB与64Gb相差多少？能直接把原表改成GB吗？

<details><summary>展开解答</summary>

1 byte=8 bits，同用十进制前缀时相差8倍。约31B参数的bf16权重需几十GB，因此表中的64.0与GB数量级更接近。但这是依据数量级作的判断，不是作者确认的勘误。引用应保留原标注疑点，自己的预算从参数数×每参数bytes重新算，并写清GB或GiB。

</details>

### 3. 1120比280多4倍视觉token，能推出质量或速度差4倍吗？

<details><summary>展开解答</summary>

不能。质量由任务和保留细节决定，并非线性函数；E2 MATH-Vision还有小幅反向变化。速度包含预处理、编码器、主干prefill、decode等部分，注意力模式也影响复杂度。应实测固定硬件/后端和输入长度下的各阶段耗时，分别画质量与成本曲线。

</details>

### 4. 报告E2翻译平均31.6→35.4，提升多少？这个数能和12B直接比较吗？

<details><summary>展开解答</summary>

绝对差3.8分，相对变化约12.03%。这是Table7平均值的变化。Table8的12B少了中文翻译方向，不能直接用不同语言集合的平均值排行。至少取共同方向、相同提示和同一BLEU计算协议，并保留逐语言结果。

</details>

### 5. drafter免去了自己的prefill，为什么短请求仍可能不获益？

<details><summary>展开解答</summary>

仍需执行drafter、组织候选并由主模型验证。短回答可摊薄的步骤少，接受率低时还有被丢弃的计算；小batch、大batch下瓶颈也不同。报告的一处词表投影缩小不能替代端到端时延、吞吐、接受长度的对照测量。

</details>

### 6. 用Table 2推算训练费用还缺哪些关键量？

<details><summary>展开解答</summary>

缺训练持续时间、各阶段设备使用曲线、利用率、故障与重启损耗、输入预处理成本、实际计费单位等；要评估可复现性还缺token量、数据配方和优化条件。TPU数量乘一个随意小时数会产生没有证据的成本。本书只在条件明确时给公式估算。

</details>

---
id: paper-ministral3
title: Ministral3带读：剪掉一部分以后，怎样把能力学回来
description: 沿级联初始化、层与宽度剪枝、forward KL、长上下文和后训练读14页报告，并用固定配置与代码解释公开细节及仍然未知的部分。
kind: paper
part: Mistral与小模型
order: 275
originalTitle: Ministral 3
originalUrl: https://arxiv.org/abs/2601.08584v1
sourceChecked: 2026-10-28
code: labs/161-shop-count
prerequisites:
  - id: model-mistral-small-models
    title: Mistral小模型路线：改词表、换窗口，再从教师剪出学生
    link: /zh-cn/models/mistral-small-models
related: [lab-shop-count, course-learning-from-a-teacher, course-inference-kv-cache, model-mistral-early]
sources:
  - title: Ministral 3 technical report
    url: https://arxiv.org/abs/2601.08584v1
    version: v1，14页全文；6图、5表、2算法
  - title: Ministral3参考实现
    url: https://github.com/huggingface/transformers/tree/dded62b5e641816d552098b1b8de578d17121740/src/transformers/models/ministral3
    version: Transformers v5.21；采用文本注意力、投影与位置缩放路径
  - title: 3B基座固定卡片与配置
    url: https://huggingface.co/mistralai/Ministral-3-3B-Base-2512/tree/6f9c4b12a95b139af68670a6713616b757923735
    version: 另核8B、14B及Instruct/Reasoning；3B共享embedding
---

<script setup>
import MinistralLayerLab from "../../.vitepress/theme/components/MinistralLayerLab.vue"
</script>

# Ministral3带读：剪掉一部分以后，怎样把能力学回来

## 1. 先看一张被删短的计算流程

一个已经会数门店的教师经过六个处理层。为了得到更小的学生，我们保留其中四层、缩小每层宽度，再继续学习。即使留下来的参数都来自教师，学生也可能立刻数错：删层改变了计算，改宽度改变了表示，原来的模块不再接收原来的输入。

因此问题不是只问“留下多少参数”，还要问“怎样选择、怎样拼接、如何恢复、恢复向谁学习”。Ministral3报告把这些步骤组织成级联蒸馏。它从24B Small3.1父模型产生14B、8B、3B，每个尺寸再有Base、Instruct和Reasoning。

本章对应报告v1的14页。模型的能力比较来自报告本身；我们另用固定配置、采用源码和小算例核查机制，不把小算例的通过当成论文基准复现。

## 2. 图1和算法1：哪一个检查点传给下一阶段

先把报告的流程拆成两列：

| 当前学生 | 初始化来源 | 预训练软目标来源 |
| --- | --- | --- |
| 14B | Small3.1父模型剪枝 | Small3.1教师 |
| 8B | 14B短上下文检查点再剪枝 | Small3.1教师 |
| 3B | 8B短上下文检查点再剪枝 | Small3.1教师 |

每个尺度还会从短上下文检查点继续训练得到长上下文成品。算法把`model`与`final_model`区分开：下一轮剪枝不是随手拿上一尺寸的最终长上下文模型。未公开的train返回/原地更新细节不能靠变量名补出实现，但图与算法共同给出的分支身份必须保留。

报告说子模型使用约1–3T训练token。这个范围说明子模型阶段，不能抹去父模型预训练、教师前向和中间阶段恢复成本。[教师身份交互](/zh-cn/models/mistral-small-models#ministral-cascade)用更小的原创计划演示同样的记账问题。

## 3. 深度剪枝：选层不等于重排层

报告算法2先收集每层输入和输出的范数比，再选重要层。伪代码写的是输出范数除输入范数；正文的一处措辞方向相反，`n_dims`也没有完整定义。本书保留这个差异，教学实验明确采用前一种约定并规定零范数处理，而不是声称已复原未公开实现。

假设校准分数为A=1.2、B=2、C=0.5，保留两层会选B与A。但它们在原网络中的顺序是A→B，不能因为B分数高就改成B→A。下面的二维线性例子能直接看到这一点。

<div id="ministral-layer-order"></div>
<MinistralLayerLab />

对默认输入(1,2)，A先得到(5,2)，B再得到(5,7)；若反过来，B得到(1,3)，A再得到(7,3)。这不是训练噪声，而是两个函数的复合顺序不同。

## 4. FFN剪枝：必须配对移除同一条中间通道

用列向量写一个SwiGLU块：

$$
h=\operatorname{SiLU}(W_gx)\odot(W_ux),\qquad y=W_dh.
$$

若输入宽d、中间宽F，则gate/up矩阵为F×d，down矩阵为d×F。保留中间索引集合I时，应取gate/up的I行、down的I列，并保持同一索引顺序。报告正文对行列的描述与这个列向量公式不一致，所以实现前必须先声明矩阵约定。

报告用中间激活绝对值的校准均值选择通道。它不是按权重绝对值直接删列，也不保证删掉低分通道后函数完全不变。Lab161保留一组固定索引，并比较正确配对、对原输出置零、错排down列三种结果。

## 5. 残差宽度剪枝：为什么一个基底要跨层共享

残差分支要把原表示与处理结果相加。如果两条分支各自用不同坐标描述同一状态，相加就没有原来的意义。报告使用PCA相关的共享基底来压缩残差空间；对源宽D、学生宽d，可以用列正交矩阵U表示保留的子空间。

对一个线性映射，输入和输出一起换基底，能写出类似：

$$
x_{small}=U^Tx,\qquad W_{small}=U^TWU.
$$

但“线性层能这样写”不等于整层无损。RMSNorm还带着可学习的逐坐标缩放，通常不与任意旋转交换；删去的方向也可能包含任务信息。报告没有公开足够实现来消除这些细节，本章不补成一种声称等价的完整算法。

原创训练设计因此把选择说清：训练集校准、共享U、明确的矩阵变换、缩宽后norm缩放初始化为1，记录恢复前的性能损失。它是可复跑的教学配方，不冒充原模型私有训练细节。

## 6. 剪枝之后，用整个分布恢复

在同一个前缀下，教师给三类概率(0.6,0.3,0.1)。只保留最大概率类别，就把第二类与第三类的差别丢掉。forward KL让学生匹配整份教师分布：

$$
D_{KL}(p_T\Vert p_S)=\sum_i p_T(i)\log\frac{p_T(i)}{p_S(i)}.
$$

教师固定、温度1时，学生logit的梯度为`p_S−p_T`；换成硬标签则是`p_S−one_hot`。它们都可能鼓励第一类，但尾部更新不同。报告比较纯蒸馏和混合下一token目标，不能从一张曲线推断任何任务都该去掉真值目标。

[蒸馏主线](/zh-cn/course/10-finetuning/learning-from-a-teacher)还讨论前缀由谁产生、温度和T²。本报告的恢复流程与那些问题有关，却不能把“软目标”一词当成所有蒸馏方法完全相同。

## 7. 长上下文：频率调整与Q温度分别发生

报告从16384短上下文扩到262144，并提到YaRN与位置相关温度。采用配置中，YaRN的factor为16，部分频率使用插值、部分保留原频率，中间逐渐混合。3B/8B theta为一百万，14B为十亿，不可用一个默认常数覆盖全家族。

采用实现还对旋转后的Q乘上：

$$
s(p)=1+0.1\log\left(1+\left\lfloor\frac{p}{16384}\right\rfloor\right).
$$

位置0到16383的倍率为1，16384开始约1.0693。K与V不乘同一个倍率，否则注意力分数会变成另一种缩放。YaRN配置的mscale和mscale_all_dim均为1，使额外cos/sin幅度比为1；这与Q温度不是同一处操作。

报告引言把Reasoning说成128K，结论更宽泛地说256K；固定卡片/配置也写256K。我们不替作者静默选一个数字，更不把“能配置”当成“长距离证据使用可靠”。

## 8. 视觉塔复制，投影重新学

报告从Small3.1复制并冻结约410M的视觉编码器，为子模型训练新的投影。采用代码显示：视觉特征先做RMSNorm，再学习合并2×2块，然后经过两层投影与GELU进入语言宽度。

冻结视觉塔不意味着整套视觉输入没有学习。适配器需要让视觉特征与新的语言空间对接；改变语言宽度也会改变投影参数。图像块数、行/图结束token、batch补齐与实际image_sizes都要配合，不能只把一个IMG标记塞进字符串就认为多模态管线完整。

## 9. Instruct：示范和在线偏好分别解决什么

SFT使用教师生成的示范，帮助模型按指令回答。报告一处写Medium3教师，另一处和脚注写Medium3.1；这里保留版本差异，不把两者擅自归并。训练描述包含FP8，视觉编码器冻结、适配器仍训练。

在线偏好优化从当前策略为同一prompt采两条候选，报告温度0.7。偏好不是永远只有“左一定赢”：方法使用概率形式的双侧偏好、奖励温度校准和beta重缩放。完整公式/实现没有公开到足以逐步重现，因此本章不写一条猜测的损失冒充原配方。

报告还处理循环回答，并在工具相关评价中实际执行工具。只解析到一个调用名称与真的执行成功不是同一指标；读评测时应追问评分输入、工具环境、失败条目的分母。

## 10. Reasoning不是从Instruct成品继续接一根箭头

Reasoning从长上下文Base开始，先推理SFT，再做GRPO。3B在SFT阶段出现重复问题，使用Magistral Small1.2蒸馏；之后的强化学习先面向STEM，再加入更一般的rubric。

最大生成预算由32K提高到80K，是上限，不是每题平均输出长度，更不是硬件成本。后续ODPO评分前去掉thinking，因此被评分的文本范围也不同于完整输出。

图6中14B/8B公共聊天评测改善更明显，3B公共指标改善不显著，报告提到内部人评更好但没有公开对应数字。保留这种不完整证据，比自行给3B补一条漂亮提升曲线更有价值。

## 11. 表2到表5：先读列名，再读“超过”

表2中14B对Gemma3-12B五项有四项较高，TriviaQA为74.9对78.8；这与正文“全部更好”的概括并不一致。14B、8B、3B对各自表内Qwen对照分别只有2/5、3/5、2/5较高。表3的某些学生超过父模型，也不代表所有能力逐项无损。

表4的Qwen14B是Non-Thinking，而8B/4B对照是VL；缺失项保留N/A，不能计成零。表5表头原样标pass@16，LiveCodeBench为pass@5，评测代码公开范围不足以让我们悄悄把它改成单样本准确率或另一种平均指标。

用一个无关论文结果的例子区分分母：16个预先给定候选中有3个正确，平均正确比例是3/16；至少一个正确为真；多数票未必正确。三句话描述不同事件，不能仅凭数字都在0到1之间就混用。

## 12. 图3到图5：更强教师和更短输出都需要条件

图3在报告的预训练设置下，Small3.1教师优于更强的Medium3教师；比较并非FLOP匹配，不能总结为教师越强越差。图4标签写MS3.1 Instruct2506，不应静默改成另一模型版本。

图5用输出token数与GPQA比较，图注提instruction/reasoning，但可见点标注是Instruct系列。不同tokenizer的token数不是同一物理单位，也不直接等于同硬件延迟。发布博客复用了这张图，它不是第二次独立实验。

## 13. 读代码时保留格式转换的边界

HF复合模型外层名为mistral3，文本子配置才是ministral3；默认构造外层不等于载入任何一个九变体。8B/14B Base与Reasoning的外层缺共享embedding字段，而原生params明确不共享；采用外层类默认值与实际权重加载时的相异张量处理还要分别看。

这不证明真实权重已经损坏。本章没有加载完整checkpoint，因而只说明风险所在和检查路径。原创实验直接规定是否共享，避免从缺失字段猜约定。代码注释中的示例模型ID也有自动生成的残留，源码并非每句示例都天然可靠。

## 14. 带着六个判断进入实验

<details class="check-question"><summary>剪枝后学生初始参数来自教师，为什么还可能立刻变差？</summary>

计算层数、宽度与输入分布变了；模块不再处于原来的组合中。恢复训练前后的结果应分开保存。
</details>

<details class="check-question"><summary>挑出B和A以后，为什么要按A→B执行？</summary>

评分决定成员，原网络顺序决定函数复合。重排通常得到另一函数；某个输入碰巧相等不能证明等价。
</details>

<details class="check-question"><summary>列向量SwiGLU中删中间通道，要同时改哪三处？</summary>

gate/up取同一组行，down取对应列，三者保持同一索引顺序。换存储约定时先重写形状。
</details>

<details class="check-question"><summary>共享PCA基底是否足以证明整个Transformer无损？</summary>

不够。丢失子空间、非线性和带学习缩放的归一化都要处理；报告未公开细节不能靠线性代数一句话补齐。
</details>

<details class="check-question"><summary>为什么1–3T子模型token不能直接叫总训练成本？</summary>

还需要父模型预训练、固定教师前向、可能的前级学生恢复与后训练。token数也不是GPU时间的替代物。
</details>

<details class="check-question"><summary>表格写pass@16，能否直接改写为“单次回答准确率”？</summary>

不能。先核采样与评分协议；公开范围不足时保留原标记和未知，不擅自转换。
</details>

到[两区门店计数实验](/zh-cn/labs/shop-count)先运行独立真值与有限机制，再按照完整训练设计比较初始化、监督形式与预算。

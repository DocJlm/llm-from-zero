---
id: paper-mixtral
title: Mixtral带读：八组FFN，只让两组处理这个token
description: 推导Top2输出门与46.7B和12.9B参数账，区分路由重复的三个分母，带条件阅读历史能力与偏见评价。
kind: paper
part: Mistral与稀疏专家
order: 272
originalTitle: Mixtral of Experts
originalUrl: https://arxiv.org/abs/2401.04088v1
sourceChecked: 2026-10-27
code: labs/160-label-window
prerequisites:
  - id: model-mistral-early
    title: Mistral早期路线：少留一些便签，还是多备几组专家
    link: /zh-cn/models/mistral-early
related: [paper-mistral-7b, lab-label-window, course-mixture-of-experts, course-inference-kv-cache]
sources:
  - title: Mixtral of Experts technical report
    url: https://arxiv.org/abs/2401.04088v1
    version: v1，13页含附录；8x7B架构、评价与路由分析
  - title: Mixtral初始支持源码
    url: https://github.com/mistralai/mistral-inference/tree/eb3d6c271eedd52a30e9d2125c959b97a36d9f72
    version: 固定2023-12-12提交；路由/缓存采用路径与meta参数账
  - title: Mixtral8x7B-v0.1模型文本
    url: https://huggingface.co/mistralai/Mixtral-8x7B-v0.1/tree/fc7ac94680e38d7348cfa806e51218e6273104b0
    version: 固定模型卡与配置revision；未将配置字段当原始训练配方
---

<script setup>
import MistralRouterLab from "../../.vitepress/theme/components/MistralRouterLab.vue"
</script>

# Mixtral带读：八组FFN，只让两组处理这个token

## 1. 多备几套工具，每次只取两套

登记簿读到“A现在是紫色”时，一个模块需要处理当前位置的表示。我们可以让它永远经过同一组FFN，也可以准备八组FFN，用一个小路由器决定这一次选哪两组。

Mixtral8x7B采用后一种方法。选择发生在每层、每个token，不是一句话从头到尾固定找同一位专家。专家也不是八个完整语言模型：它们替换的是FFN，attention等部分共享。

报告的32层、4096隐藏宽度、32个query头、8个KV头等沿用相近的骨架，但注意力采用完整32K上下文。不能因为它从Mistral路线发展而假定每层仍只有4096滑窗。

## 2. 路由器先给八组打分

把当前位置表示写为x，路由器用线性映射得到八个logit。logit是排序与归一前的分数，不是“这个专家正确的概率”。取最大的两个编号，组成集合S。

接下来仅在S里归一，再混合两个专家的输出：

$$
g_i=\begin{cases}
\dfrac{\exp(\ell_i)}{\sum_{j\in S}\exp(\ell_j)},&i\in S,\\
0,&i\notin S,
\end{cases}
\qquad y=\sum_{i\in S}g_i E_i(x).
$$

这里的E是专家函数，不是预先写好的知识库。每组SwiGLU专家把x投影到中间空间，做非线性门控后再投影回来。不同token的x不同，即使选到同一专家，输出也不同。

<div id="mistral-router"></div>

### 固定前两名，只调落选者 {#route-two}

先勾选比较选项，记下两种输出。把专家 1 的分数从 1 降到 0，其他分数保持初值。专家 0 和 5 仍然入选。两种输出里，哪个数变了？可以拿[早期实现里的单数字算例](../models/mistral-early#selected-denominator)复算分母。

<MistralRouterLab />

先保持其他分数不动，只升高专家1；观察它什么时候替换原来的第二名。再把全部分数设成0，看并列时的教学选择规则。真实实现的并列细节要按后端确认，不能从这个示意推断所有kernel的排序行为。

## 3. 为什么不能清零以后就结束

默认例子选到logit为3和2的专家，归一后权重约为0.7311、0.2689。固定输出分别为(1,0)与(3,1)，所以结果约为(1.5379,0.2689)。

另一条正确路径是先对八个数softmax，再取选中的两个，最后除以这两项之和。公共分母会约掉，得到相同结果。错误路径则省掉最后一步：未选六路虽然被清零，却已经分走一部分质量，留下的权重之和约为0.8650，输出被缩小。

门权的位置也不能随便移。这里是专家输出之后乘g。若专家只是平方函数，x=2、g=1/4，则gE(x)=1，而E(gx)=1/4。对带非线性的FFN，输入门与输出门一般不等价。

## 4. 从一层专家算到两种参数总数

无偏置SwiGLU有三块主矩阵：两块从d到f，一块从f到d。一个专家每层有3df个参数。取d=4096、f=14336，得到176,160,768。

32层各放8组，专家驻留部分为45,097,156,608。若每层只数选中的2组，专家活跃部分为11,274,289,152。再加共享部分：

| 共享部分 | 所选源码结构的参数数目 |
| --- | ---: |
| 输入与输出embedding，两表不共享 | 262,144,000 |
| 32层GQA的Q/K/V/O矩阵 | 1,342,177,280 |
| RMSNorm | 266,240 |
| 32层路由矩阵 | 1,048,576 |
| 共享部分合计 | 1,605,636,096 |

于是驻留总数为46,702,792,704，按共享部分全计的激活总数为12,879,925,248。这与46.7B/12.9B的舍入说法相符，也说明为什么不能算成8×7B或2×7B。

这个账按固定源码结构清点，未将它升级为所有检查点张量的实测存储。共享embedding整表计入激活数，也不表示一次token访问了表中每个元素。激活参数和FLOPs、带宽、延迟之间需要具体实现来连接。

## 5. 稀疏选择仍有负载问题

一个batch里可能很多token都选专家0，另一些专家没有任务。仅看“每个token都选2个”，不能判断设备工作是否均匀。实现要把token按选择送到专家、处理输出，再送回原位置并加权一次。

空专家也是正常情况：这一批没有token选它，不表示程序可以丢掉对应索引或破坏还原顺序。专家并行还要处理变长消息和可能的零长度分片。

固定早期参考实现包含按层划分的PP路径。它把不同层放到不同rank，与把同一层专家分到不同rank的EP不是同一种并行。源码中的简单通信接口也不能自动成为吞吐或多卡扩展性证据。

## 6. 相邻两个token“相同”的分母

假设前一个token选[0,5]。后一个选[5,0]时，专家集合完全相同，但第一选择不同；选[2,0]时只共用一位；选[2,3]时没有重叠。若不写清事件，所谓“重复率”可能混合三件事。

八选二的无序集合有28种。固定第一组之后，完全相同只有1种；完全不相交要从剩下6位选2位，有15种。因此独立均匀随机路由下：

$$
P(\text{集合相同})=\frac1{28},\qquad
P(\text{至少共享一位})=1-\frac{15}{28}=\frac{13}{28}.
$$

第一选择相同则为1/8。还有另一组分母：一个token包含某专家的概率是2/8，而一个专家占全部两次分配的预期份额是1/8。均匀路由不意味着两种统计都该等于1/8。

报告的局部路由观察不能一律改写成“所有层都比随机更重复”；DM数学的表中有两项低于上述均匀重叠基线。原图的具体either-choice实现口径也需要单独核清，不能用名字替代定义。

## 7. 路由分析不等于给专家命名学科

报告比较不同数据域和相邻token，未观察到明显按大主题分配的模式，局部语法与结构可能更相关。读到某专家在某类文本中使用较多，首先要问统计了哪些位置、选择次数还是token包含率、数据长度是否不同。

即使一个专家常接收数字，也不能据此证明它独立完成数学推理。要支持更强的因果主张，需要控制输入、干预路由并观察任务变化，同时排除负载和位置等因素。

## 8. 基准表里，三项较低也属于结果

以下只摘报告表2同一组条件，不与其他表混拼：

| 指标 | Llama2-70B | Mixtral8x7B |
| --- | ---: | ---: |
| MMLU | 69.9 | 70.6 |
| HellaSwag | 85.4 | 84.4 |
| WinoGrande | 80.4 | 77.2 |
| TriviaQA | 73.0 | 71.5 |
| HumanEval | 29.3 | 40.2 |
| GSM8K | 69.6 | 74.4 |

整张12指标表是9项较高、3项较低。GSM8K这一格采用8-shot、maj@8聚合；表3的5-shot结果为58.4。74.4与58.4的差不能被解释为模型突然退步，协议已经改变。

报告还给出多语言、指令模型和长上下文等评价。它们扩大了观察范围，却仍是特定任务、模型版本和测量条件。早期对话评分与今天API服务的能力不能直接等同。

## 9. BOLD和训练字段各有什么边界

偏见讨论中的BOLD表涉及五组文本生成统计。标准差两组下降、三组上升，均值三升、一降、一平；不能概括成各组都更公平，也不能把情感分数当成完整社会偏见测量。

训练细节同样要分公开与推测。固定HF配置中出现辅助损失系数0.02，只能证明那个配置字段存在，不能据此补写原始训练完整配方。我们的实验另选alpha=0与0.01，是可控对照，不冒充论文设置。

## 10. 用同一个数据集比较什么

[抽屉标签实验](/zh-cn/labs/label-window)安排dense128、dense256、dense1024与8×128选2四个FFN对照。dense256与MoE的活跃FFN矩阵工作相近，dense1024与MoE的专家驻留矩阵参数相同；router、共享部分和实际执行开销仍要单列。

先用[独立CPU包](/labs/label-window/label-window-v1.zip)检查门权、索引、失败分母和资源算式，再按完整设计实现训练。不要预先规定MoE一定胜过dense，也不要从给定向量交互中推断某个专家已经拥有专长。

## 11. 六个容易算错的地方

<details class="check-question"><summary>1. 8x7B是不是八个完整7B模型合起来？</summary><p>不是。八组主要指每层的八个FFN专家，attention等部分共享；应按实际矩阵重新计算。</p></details>
<details class="check-question"><summary>2. 全softmax后保留Top2，怎样才能与选中后softmax等价？</summary><p>必须再除以保留两项的权重和。仅清零未选项会留下小于1的总质量。</p></details>
<details class="check-question"><summary>3. 输出门能移到非线性专家之前吗？</summary><p>一般不能。平方例子中gE(x)=1而E(gx)=1/4，说明位置改变了计算。</p></details>
<details class="check-question"><summary>4. [0,5]与[5,0]在哪些口径下相同？</summary><p>至少共享一位和整个集合相同都成立，第一选择相同不成立。</p></details>
<details class="check-question"><summary>5. 为什么均匀token包含率是1/4，分配份额却是1/8？</summary><p>一个token选两位，因此包含某专家概率为2/8；计算分配份额时分母是每token的两次分配。</p></details>
<details class="check-question"><summary>6. GSM8K的74.4与58.4能直接当作能力涨跌吗？</summary><p>不能。前者来自表2的8-shot、maj@8，后者来自表3的5-shot；先对齐提示和聚合条件才能比较。</p></details>

---
id: paper-mistral-general
title: Mistral通用原文带读：从一个宣传数字追到张量和分母
description: 结合发布文、固定模型卡与采用实现，手算专家路由、低秩KV、位置缩放、图像标记及EAGLE融合，并保留各类证据的范围。
kind: paper
part: Mistral与小模型
order: 278
originalTitle: "Introducing Mistral Small 4"
originalUrl: https://mistral.ai/news/mistral-small-4/
sourceChecked: 2026-12-29
code: labs/162-revision-ledger
prerequisites:
  - id: model-mistral-general-models
    title: Mistral通用路线：名字里的Small，究竟小在哪一笔账
    link: /zh-cn/models/mistral-general-models
related: [lab-revision-ledger, course-mixture-of-experts, course-inference-kv-cache, course-checking-answer-evidence]
sources:
  - title: Mistral Small4发布
    url: https://mistral.ai/news/mistral-small-4/
    version: 2026-10-28可见文本快照，长度图另从固定模型卡核对
  - title: Transformers Mistral4采用实现
    url: https://github.com/huggingface/transformers/blob/dded62b5e641816d552098b1b8de578d17121740/src/transformers/models/mistral4/modeling_mistral4.py
    version: v5.21；固定attention、router与共享分支路径
  - title: vLLM Mistral原生配置适配
    url: https://github.com/vllm-project/vllm/tree/5df63a7203cdb9328d824a27b682e77c7b9928be
    version: v0.32.0；原生配置、RoPE、视觉与EAGLE必要路径
  - title: mistral-common图像编码
    url: https://github.com/mistralai/mistral-common/blob/df71fdd07de23091c9fd1c57f91d6d8ae54479be/src/mistral_common/tokens/tokenizers/image.py
    version: v1.13.0；图像布局与特殊标记，普通词表未作为通读范围
  - title: Large 4 技术报告中的缓存与索引器
    url: https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/resolve/6c0166e17ab8a3d504ff1553804abec9fb0993dc/assets/technical_report.pdf
    version: 6c0166e1，12 月 29 日增读第 1–9 页至第 3.2.3 节结束。其余材料沿用原查阅记录。
  - title: Transformers 的 Large 4 注意力前向和逐层循环
    url: https://github.com/huggingface/transformers/blob/2c43ed3aacd2a3891531b3309b8288c808a7c192/src/transformers/models/mistral_large4/modeling_mistral_large4.py
    version: 2c43ed3a，静态核对位置下标与压缩表示的传递路径
---

<script setup>
import MinistralTable from "../../.vitepress/theme/components/MinistralTable.vue"
</script>

# Mistral通用原文带读：从一个宣传数字追到张量和分母

## 1. “这次更省”需要一个可以核对的对象

一份交接单有两条同值记录：R1写6，R3也写6，随后R3被撤销。回答6看起来没问题，引用R3却错了。读技术材料也类似：数字相同，不保证对应同一对象；结论听起来合理，仍要检查它引用的是哪一份版本、配置和实验。

本篇串读发布博客、固定模型卡和采用代码，而不是假定存在一篇公开了全部训练细节的统一论文。发布文告诉我们作者声称改了什么；配置提供具体形状；实现告诉我们张量在哪里生成和保存；评测协议说明数字怎样得到。每种材料都有不能代替其他材料回答的问题。

先沿[家族页](/zh-cn/models/mistral-general-models)确定版本。以下采用Transformers v5.21、vLLM v0.32.0与mistral-common v1.13.0的固定提交；代码结论限定于列出的路径，不自动推广到其他版本或完整服务。

## 2. 给“激活参数”写出自己的定义

以教学网络为例：残差H=128，每专家中间F=128，8个路由专家，top2，1个共享专家。每专家的SwiGLU包含gate、up、down三个矩阵，合计3×128×128=49152参数。

全部9个专家共442368参数，router为128×8=1024，因此该层FFN与router全库443392。一个token所涉专家为2+1个，加router共148480。若dense FFN中间宽384，则为3×128×384=147456，两种每token几何数相近，但并不相同，更不代表实际运算或速度严格相等。

这些数字对应[Lab162的单卡设计](/zh-cn/labs/revision-ledger)，不是Small4的官方参数。手算的用途是让定义可见：总存储、选中分支、共享部分和router分别在哪里。随后才有资格读119B总数与各种激活数的关系。

## 3. 先选组再选专家，最大单项不一定赢

先分清程序能接收的设置和模型实际选用的设置。固定的 [Small 4 配置](https://huggingface.co/mistralai/Mistral-Small-4-119B-2603/blob/a11f36bebf709121056b1dbcc943d1c6afbe494d/config.json)写着 `n_group=1`、`topk_group=1`。128 个路由专家都在同一组，保留这一组就保留了全部候选，再从中选 4 个。另有 1 个共享专家。仅看代码里有选组这一步，容易误以为该配置会在这一步剔除某些专家。

为了看清选组的作用，下面特意把例子改成**两组，每组两个专家，只留一组**。[固定路由函数](https://github.com/huggingface/transformers/blob/dded62b5e641816d552098b1b8de578d17121740/src/transformers/models/mistral4/modeling_mistral4.py#L145-L167)先用 softmax 得到概率，再用组内最大的两个概率之和给组评分。按编号 0、1、2、3 排列，设概率为

$$
G_0=(0.40,0.01),\qquad G_1=(0.30,0.29).
$$

第一组最高单项0.40，但组分数0.41；第二组分数0.59，因此只保留一组时应选第二组。若随后从保留组选择两个专家，归一后的权重为30/59和29/59，约0.5085与0.4915。

保持四个概率和最后选两个专家的要求不变，改成一组。此时编号 0 和 2 胜出，权重为 $40/70$ 和 $30/70$。把这一步与两组时的结果对照，就能看出概率最高的专家是在哪一步被挡住的。两个算例都开启选中权重归一，路由缩放因子为 1。这段函数也没有给概率加纠偏偏置。

## 4. 共享专家为什么不再乘一个路由概率

所读实现把共享分支单独加回。可以把该步写成：

$$
y=\sum_{i\in\mathcal K}\tilde p_i E_i(x)+S(x),\qquad
\sum_{i\in\mathcal K}\tilde p_i=1.
$$

用上一节权重，让两个专家分别输出标量10和0，共享分支输出2。正确结果为300/59+2≈7.0847。若误把共享分支乘0.5085，又会得到另一个函数。

路由在训练中还可能产生负载不均。选择概率、实际token数量和硬件执行队列并非同一回事。实验应保存专家选择频率、负载CV和router熵，观察实体和事件类型的分布，再讨论专家是否有某种倾向。

## 5. 沿缓存写入位置看MLA

若每个头都保存展开K/V，历史状态可能很大。低秩路径改为先存一个较短的latent，再在需要时投影出多个头的K/V；额外保留带位置旋转的key部分。

Small4每层的持久状态为256+64=320元素，36层每token为11520。相比之下，该配置展开K/V每层为32×(128+128)=8192元素。固定HF实现把低秩状态与旋转key送入缓存，再作后续展开，所以不能仅看到展开张量的shape就把它当作缓存shape。

训练激活、注意力分数、临时展开和持久缓存是不同张量。低秩表示也不意味着无需学习就能无损压缩任意现成GQA模型；它是模型结构和训练共同决定的表示。[KV课程](/zh-cn/course/13-inference-deployment/kv-cache)可与这里对照阅读。

### 追两条线，挑位置和取内容 {#large4-two-kinds}

翻到 [Large 4 技术报告第 5 页图 3](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/resolve/6c0166e17ab8a3d504ff1553804abec9fb0993dc/assets/technical_report.pdf#page=5)，看长层 7 的箭头。它从第 3 层拿 KV。再打开[公开配置](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/blob/6c0166e17ab8a3d504ff1553804abec9fb0993dc/config.json)，数到 `kv_source_layers` 的第 7 号位置，那里却写着 7。两份材料打架了吗？

先读图题。图 3 画的是**早期结构**，下文才解释为什么要改。这里从 0 开始编号，第 7 层就是列表里的第 8 项。早期方案让三层只看最近 512 个词元，接着一层看长历史。有的长层复用前一个长层的缓存，后半段还有几层复用第 35 层的缓存。

接下来不妨按这个顺序读图。

1. **第 5 页图 4。** 横轴 100% 表示作为参照的中期训练长度。右边超过 100% 的部分是接下来的监督微调。别把两段都当成同一阶段。
2. **第 6 页图 5。** 先在右图选一个相同的验证困惑度，向上看各条线。它们在修复任务上的得分仍有差距。仅凭语言模型的困惑度接近，不足以决定保留哪种节省缓存的办法。
3. **第 7 页第 3.2.2 节与第 8 页图 8。** 小规模实验试过把两种跨层共享都去掉。放大规模、限制继续训练的预算后，作者选择去掉局部窗口和相邻长层之间的共享，保留后半段从第 35 层取缓存的做法。图中各条曲线的结束位置也不同，不能把末点都当作相同训练进度。
4. **第 8–9 页第 3.2.3 节。** 为了少算长历史上的注意力，作者后来加入了索引器。它为查询挑选最多 2,048 个历史位置。一些层沿用前面挑好的位置。这就有了第二条要追的线。

把索引器想成先在一排抽屉中挑出编号。知道打开哪几个抽屉，还要知道从哪一层的缓存取东西。下表按[固定实现的配置约定](https://github.com/huggingface/transformers/blob/2c43ed3aacd2a3891531b3309b8288c808a7c192/src/transformers/models/mistral_large4/configuration_mistral_large4.py#L45-L56)沿两个列表逐层追。

| 当前层 | 谁挑了历史位置 | 谁生成压缩的 KV |
| ---: | ---: | ---: |
| 7 | 7 | 7 |
| 16 | 16 | 16 |
| 17 | 16 | 17 |
| 18 | 16 | 18 |
| 35 | 35 | 35 |
| 39 | 39 | 35 |
| 43 | 43 | 35 |

沿[注意力前向代码](https://github.com/huggingface/transformers/blob/2c43ed3aacd2a3891531b3309b8288c808a7c192/src/transformers/models/mistral_large4/modeling_mistral_large4.py#L533-L585)查两处判断。第 537 行问的是能否取已保存的低秩表示。第 569 行问的是本层有没有自己的索引器。再看[最外层循环](https://github.com/huggingface/transformers/blob/2c43ed3aacd2a3891531b3309b8288c808a7c192/src/transformers/models/mistral_large4/modeling_mistral_large4.py#L877-L895)，传给后继层的是本次返回的下标。第 17 层沿用第 16 层的结果，再传给第 18 层。

<details class="check-question"><summary>第 39 层拿第 35 层的 KV，能否连查询和最后的答案也一起拿走？</summary>

不能。这里复用的是压缩表示。第 39 层保留自己的查询、展开投影和索引器。本层可以选不同的位置，也可以用不同的权重把压缩表示展开。

实际核对这份发布物的 72 层，有 63 层带生成低秩 KV 的输入投影，9 层改用第 35 层的缓存。有 44 层带索引器的查询投影，另 28 层沿用之前的下标。前面那 9 层都在 44 层之内。不能把 $63/72$ 当成整机显存比例，索引器、展开时的临时空间和其他张量还没有计入。

</details>

到[修订单实验的三行输出](/zh-cn/labs/revision-ledger#positions-versus-values)亲手换一次下标和内容。回到[专家层](/zh-cn/models/mistral-general-models#mistral-five-overlap)时还会遇到一次选择，那里挑的是处理本词元的专家。

## 6. 两个旋转结果排列不同，点积也可能相同

RoPE把成对坐标旋转。一个实现用偶奇交错布局，另一个先把相应坐标分成两半，直接比较数组可能不同。若同一个置换P同时作用Q和K：

$$
(Pq)^T(Pk)=q^T P^T Pk=q^Tk.
$$

采用路径的小张量检查用置换[0,2,1,3]对齐两种布局。它说明“数组排列不同”不足以证明注意力点积不同；前提是Q/K与权重加载变换保持一致。只置换Q而不置换K，就不满足上式。

完整模型还有权重转换、量化scale、缓存布局和算子选择。局部点积等式不能单独保证两个后端完整输出一致。

## 7. 同叫YaRN，也要分开频率、幅度与score系数

Medium3.5的[官方修复提交](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/commit/c4be198050fb5789774a55b92ed697becfbf20ae)将mscale_all_dim由1改为0。固定HF函数检查里，逆频率相同，cos/sin的幅度从1变为1+0.1ln64≈1.4159。Q与K都经过旋转，幅度对它们乘积的影响约为1.4159²≈2.0047。

Small4还需要单独检查attention score系数与query位置温度。以下只列本篇已核函数路径中的数值，不能当作预训练输出对比。

<MinistralTable label="固定后端路径的旋转幅度与score系数" :min-width="860">

| 配置与路径 | cos/sin幅度 | score系数 | 已核到的范围 |
| --- | ---: | ---: | --- |
| Small4，HF | 1 | 0.19496949473302969 | 额外mscale_all_dim平方因子 |
| Small4，vLLM native | 1 | 0.08838834764831845 | apply_scale=false后的分派 |
| Medium3.5，HF | 1.4158883083359672 | 0.08838834764831845 | 修复后配置 |
| Medium3.5，vLLM native | 1.4158883083359672 | 0.08838834764831845 | 普通YaRN分支 |

</MinistralTable>

Small4两条路径列出的score系数比约2.205828。没有加载同一组完整权重、核对转换补偿并比较完整输出，就不能据此断言预训练结果必然不同，也不能擅自改一个系数称作修复。正确做法是固定所选路径，在跨后端实验中把这项列入待验证条件。

## 8. 最大位置数不是长距离证据使用成绩

Small4固定配置写1048576最大位置，而公开卡片声明256K；Large3配置294912与卡片256K也不是同一个数字。配置允许形状、服务接收上限与长文本质量应分开记录。

如果一段原本有用的交接记录被推到更远的位置，模型可能仍能接收输入，却忘了撤销关系或引用错误。[修订单实验](/zh-cn/labs/revision-ledger)只插入不改变状态的NOTE，用相同世界检验这种变化。训练世界的长视图与未见世界的长视图也分别报告，不能混叫“长文本泛化”。

位置温度的若干标量检查只能证明函数在这些位置算出了预期倍率；它不能替代上述任务评价。

## 9. Medium的两个-1为何没有取消图像行标记

Medium3.5原生params里的image_break_token_id与image_end_token_id是-1。若停在这个文件，会容易推断“没有分隔符”。实际路径先从tekken配置读取特殊token字符串到rank的映射，再由load_image_encoder构造图像编码器；这里不使用那两个-1来决定行标记。

所读固定tekken条目中IMG、IMG_BREAK、IMG_END分别为10、12、13。一个2×2合并patch网格的语言序列是：

```text
10 10 12
10 10 13
```

四个10对应四个视觉向量；12和13占用语言位置，但不是额外patch特征。1540方图可有55×55=3025个合并视觉向量，而相关序列为55×56=3080位置。把视觉向量数当完整输入长度，会少算分隔符。

图像尺寸预处理也有边界：所读native缩放用round，某HF网格估计路径用floor；1550×29的窄图会分别得到55×2与55×1网格。这个局部差异不证明完整模型效果怎样，却足以说明应固定处理路径，不能随意互换processor后仍称输入完全相同。

## 10. EAGLE先把两份信息融合，再提候选

所读Mistral EAGLE路径把当前token的嵌入e与目标模型隐藏状态h拼接，输入维度变成2H，再用矩阵投影回H：

$$
z=W_f[e;h],\qquad W_f\in\mathbb R^{H\times 2H}.
$$

无bias时融合矩阵有2H²参数。Small4的H=4096，仅这一步已有33554432参数；辅助层的attention和FFN另加。Small4的draft两层保持dense，Large3的一层仍有大专家库，不能用层数直接估开销。

IO共享也有条件。所读加载器检查流水线条件、是否自带IO、权重与宽度是否匹配。共享对象的小fixture可以证明某条方法分支确实复用引用，不能声称完整checkpoint已经加载成功。[固定加载实现](https://github.com/vllm-project/vllm/blob/5df63a7203cdb9328d824a27b682e77c7b9928be/vllm/v1/spec_decode/llm_base_proposer.py)保留这些判断。

## 11. 模板控制流也是模型输入的一部分

Small4和Medium模板处理none/high，Large3模板忽略high；同一个调用参数不会自动跨版本获得相同含义。模板中的today/yesterday还可能只是字面占位，不会自己查当前日期。

历史模板也有具体边界：Small2409的HF模板在历史末尾为assistant时可能丢掉system；九字符tool ID的代码只检查长度，不因错误信息写alphanumeric就真的检查字母数字。Large2411与Small2501的HF嵌入模板拒绝tool角色，也不能据此推断其原生协议没有工具能力。

因此验证应分层：先检查消息结构，再渲染模板，再token化，再让模型生成，最后由执行器回填正确调用结果。只通过Jinja渲染，证明不了服务端工具调用已经跑通。原生V13/V15要求应用层tool_call_id但不把它编码进模型token，也不意味着应用可以省略关联ID。

## 12. 图上的缩短、提升和加权，不替作者补定义

Small4三张长度—成绩图采用k chars。字符数、token数和时延是三个量；图中可见刻度与部分打印标签还存在不一致，不能重绘成没有问题的官方精确曲线。AIME的较高成绩点也伴随27.9K字符，不能概括成所有任务输出都更短。

Large4一处STEM偏好图列五档比例7/43/15/22/14与加权69。比例因舍入合计101，权重没有完整披露，不能任意给平局计半分凑出69。SciCode图的pass@1和n=6分别是指标与重复设置，合并为pass@6会改变含义。

发布文中的33B生成token/天与16B过滤、mask后的训练token/天，也不是两个相互矛盾的总量。先问过滤和计数范围，再谈利用率；没有训练记录就不推算精确GPU账单。静态图、动态演示与真实复现各自需要证据，本篇不借未观看的动态内容支撑结论。

## 13. 六道手算与判断

<details class="check-question"><summary>两组概率(0.40,0.01)和(0.30,0.29)，按组内top2之和该选哪组？</summary>

选第二组，0.59大于0.41。最高单项在第一组并不改变组评分规则；第二组两项归一为30/59与29/59。
</details>

<details class="check-question"><summary>上述专家输出10、0，共享输出2，总输出是多少？</summary>

为10×30/59+0×29/59+2≈7.0847。共享分支直接相加，不再乘一个路由权重。
</details>

<details class="check-question"><summary>Q/K数组排列不同，怎样验证只是坐标布局变化？</summary>

写出明确置换P，同时应用于Q和K，再比较旋转结果及点积。P正交时点积不变；只对齐一侧不够，也不据此保证整个模型等价。
</details>

<details class="check-question"><summary>2×2图像网格有四个特征，为什么示例序列长六？</summary>

每行增加一个结束位置，最后一行改用IMG_END；四个IMG承载视觉特征，另两个是语言侧特殊token。特征数与序列长度分开数。
</details>

<details class="check-question"><summary>H=4096的2H→H无bias融合需要多少参数？</summary>

为2×4096²=33554432。这只算融合矩阵，辅助层、可能未共享的IO和运行缓存还要另列。
</details>

<details class="check-question"><summary>Small4两条路径的score系数不同，能否直接改成相同？</summary>

不能。先固定权重格式、转换与输入，核是否存在其他补偿，再比较完整结果。局部系数差是明确的验证边界，既不能忽略，也不足以宣布某一模型有错。
</details>

在[修订单实验](/zh-cn/labs/revision-ledger)中先运行原创规则与独立真值，再按设计分别研究缓存、专家和长度变化。这样的顺序能让模型失败对应到具体问题，而不是只留下一个总分。

---
id: paper-molmo-pixmo
title: 带读 Molmo 与 PixMo，先指出来再数有什么用
description: 从自行车裁块、PixMo-Count 数据划分和计数消融，读出点的位置、生成顺序和最终计数各自受到什么检验。
kind: paper
part: 视觉定位与计数
order: 379
originalTitle: "Molmo and PixMo: Open Weights and Open Data for State-of-the-Art Vision-Language Models"
originalUrl: https://arxiv.org/abs/2409.17146v2
sourceChecked: 2026-12-10
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 数值与视觉证据
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related:
  - model-molmo-grounding
  - lab-card-points
  - paper-chartqa
sources:
  - title: Molmo and PixMo
    url: https://arxiv.org/abs/2409.17146v2
    version: 2024-12-05 v2，第 3 页图 2、3，第 4 页数据与第 8 页表 3、4
  - title: 初代 Molmo 的点定位评分实现
    url: https://github.com/allenai/molmo/blob/793fa387edfd6fd0f5b21eb8e0a7620a1f3799e1/olmo/eval/evaluators.py#L418-L473
    version: 固定提交，PointingEval 的距离分配、区域核验和空场景分支
---

# 带读 Molmo 与 PixMo，先指出来再数有什么用

请你数一排杯子。可以直接报数，也可以用手从左向右逐个指过去，最后报出总数。第二种做法留下了一串可以复查的位置。Molmo 论文表 4 把这件日常小事拆成几组实验。读表前，先认清图像怎样进入模型、每份标签又是怎么来的。

## 图 3 的两辆自行车，其实是同一张图 {#overlap-and-keep}

看第 3 页图 3。左边把自行车图分成四块，相邻块在边缘相接。右边也有四块，但视野有重叠。找一找车架上斜着的品牌字样：要是恰好从一个笔画中间裁开，负责读取那一块的编码器只看得到字的一部分。右图让它多看一些邻域。粉框标出送往后续模型的区域，重叠上下文帮助编码，保留的特征仍能按空间位置拼回去。旁边图 2 再补上另一条路：整张图缩小后也会编码，帮助局部细节找到全局位置。[原论文图 2、3](https://arxiv.org/pdf/2409.17146v2#page=3)

## 一个计数档的 120 张怎样变成两份 540 张？ {#count-split}

PixMo-Cap 的采集让人看图口述细节，然后转录并整理成文字。PixMo-Count 用另一种办法造题：先让检测器在图上找对象，按阈值筛选，再为选定的类别形成计数题。制作验证和测试材料时，作者对计数 2 到 10 的每一档各人工核对 120 个样例。两端都算，一共有九档，合计 $9\times120=1080$，分成各 540 张的验证集和测试集。另留 3.6 万张训练图，计数范围为 0 到 10，带有位置点和问答。[原论文第 4 页](https://arxiv.org/pdf/2409.17146v2#page=4)

这两个范围会影响结论。假如助手总在空桌面上多指一次，计数从二起步的这两份评测不会直接给出它在零目标时的失误率。可以另做一份含空桌面的题，并在记录中保留每种计数的题数。[在原创空桌面上核一次](../labs/card-points#empty-table)

## 表 4 为什么要把“先数后指”也放进去？ {#why-point-first}

第 8 页说明，这里研究的是只用 PixMo-Points 和 PixMo-Count 微调的计数消融。先固定 4(a) 的列：左列是 CountBenchQA 测试集，右列是 PixMo-Count 验证集。同一个数字必须跟着列头读。直接报数的两列分别是 87.9、80.2；先给位置再报数是 89.4、86.3。右列上升 6.1 个百分点。把顺序倒过来，先报数再给位置，右列只有 77.6。后写的点无法成为模型生成前面那个总数时已经看到的上下文。[原论文表 4(a)](https://arxiv.org/pdf/2409.17146v2#page=8)

还可以只让模型输出点，再用程序数输出中有几处点。论文把这行单列，右列为 85.4。它与 86.3 回答不同的问题：模型最后写出的数字，和程序从坐标列表中数出的项数，可能不一致。即便二者都等于三，仍要检查是否三张卡各指到一次。

表 4(c) 再问，收益会不会只来自多写了几个 token？在右列，实际位置、正确点数的配置为 86.3；点数保持正确而把位置换成随机，变为 76.3。表 4(b) 还分别训练了按空间顺序和不按该顺序列点的配置，右列为 86.3 与 74.1。这些对照支持在这组任务上保留位置和顺序。要推断别的模型、目标大小或图像分布，还得有相应对照。

<details class="check-question"><summary>同样先给位置再报数，为什么有人算出提高了 1.5 个百分点，有人算出 6.1 个？</summary>

两人都拿直接报数作对照。左列用 `89.4 − 87.9 = 1.5`，对应 CountBenchQA 测试集。右列用 `86.3 − 80.2 = 6.1`，对应 PixMo-Count 验证集。若把右列里的 77.6 当起点，差会变成 8.7 个百分点。此时改的是输出顺序，两种做法都写了点。

</details>

<details class="check-question"><summary>已知两份各 540 张，能直接写出测试集里恰有 60 张图包含两个目标吗？</summary>

九档各取 120 张，两份合起来确有 120 张属于“两目标”。若逐档平分，每份就是 60 张。但只凭两份总数，也可以把测试集前两档放成 61、59，验证集放成 59、61，余下七档每档各放 60。两边仍各有 540 张。要确定实际分布，须再查逐档拆分记录。

</details>

## 有三个点，为什么位置分只有三分之二？ {#match-before-mask}

初代作者仓库给出独立的指点评分器。它先计算预测点到各个参考点的距离，并做一对一配对，让配对的距离总和最小；预测与参考数量不同时，只配较小的数量。配上之后，还要逐对检查预测点是否落在所配对象的区域里。因此，配对成功和位置命中是两个步骤。[固定 PointingEval 源码](https://github.com/allenai/molmo/blob/793fa387edfd6fd0f5b21eb8e0a7620a1f3799e1/olmo/eval/evaluators.py#L418-L473)

三张卡 A、B、C 上，若三个预测点依次落在 A、A、C，A 只能占用一个配对，B 仍然没被点到。三点中两点正确，三个目标中两个被找到，精确率和召回率都为 $2/3$。若删掉重复点，只提交 A、C 两点，精确率成为 1，召回率仍为 $2/3$。这次用位置计分；表 4 则报告计数任务的成绩。可以在[卡片指点实验](../labs/card-points#inspect-three-points)里切换这两份答卷，再到[三代模型对照](../models/molmo-grounding#same-card-next-frame)看加入时间和对象编号以后，配对还缺哪一维。

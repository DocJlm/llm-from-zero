---
id: lab-label-mixture
title: 印章配比实验，三把尺会选中哪一份
description: 把四份训练权重分给票根、借书卡和展签，逐项复算形状概率、来源内损失与十五个候选的排名。
kind: lab
part: 混合训练与验证
hardware: Python 标准库与 CPU。单卡和多卡扩展设计见下载包。
order: 327
sourceChecked: 2026-11-14
code: labs/177-label-mixture
prerequisites:
  - id: course-data-mixtures
    title: 多种数据怎样混合，模型究竟读了几遍
    link: /zh-cn/course/08-data-pretraining/data-mixtures
related: [model-granite-early, paper-granite-early, course-continued-pretraining]
sources:
  - title: Granite Foundation Models
    version: 2024-05-31 修订版
    url: https://www.ibm.com/downloads/documents/us-en/10a99803c92fdb35
  - title: Granite 3.0 Language Models
    version: 固定 5960b7f
    url: https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf
  - title: Granite 3.3 的文本、语音与适配器版本说明
    version: 3.3 发布文
    url: https://www.ibm.com/new/announcements/ibm-granite-3-3-speech-recognition-refined-reasoning-rag-loras
---

<script setup>
import LabelMixtureLab from '../../.vitepress/theme/components/LabelMixtureLab.vue'
</script>

# 印章配比实验，三把尺会选中哪一份

档案室收票根、借书卡和展签。预测器只知道卡片是正面还是背面，要猜上面印的是圆、方还是三角。假设训练总量固定，允许把四份权重分给三个来源。一共有十五种分法。先保持训练份数为 1/1/2，换一把评分尺，看看变的是预测器给出的概率，还是它在十五种分法中的名次。

<LabelMixtureLab />

## 从九个圆的分子算起

把训练份数改为 4/0/0。展开原始计数，票根正面有 8 个圆、3 个方、1 个三角。为了让三种可能都有正概率，每一类都加 1，得到概率 $9/15,4/15,2/15$。验证时若见到圆，记损失 $-\ln(9/15)$。再遇到一个圆，就再记一次。把正反两面所有验证印章的损失相加、除以该来源的验证印章总数。这就是表中的“候选”列。

“参照”列用完全相同的算法，但每个来源都只取自己的训练卡。选择 4/0/0 时，票根那行候选和参照相同；换一个训练配比，只改变候选。“相减”列保留了候选相对该域参照多付出的平均损失。[论文怎样定义这个差](/zh-cn/papers/granite-early)

## 保持训练不动，只换评分方法

再选 1/1/2。按三个来源等权时，该配比得分约 0.239561，排在首位；按每枚验证印章等权时，票根、借书卡、展签分别占 $18/38,8/38,12/38$，最低分配比变为 2/1/1。如果只关心损失差最大的那个来源，胜出的是 1/2/1。三个最优结果都来自同一份固定数据。当前表里显示到六位小数，程序用未舍入的值排序。

有个值得手算的细节：只要来源权重固定，给每个候选都减去同一组参照，计算加权平均时相当于减去同一个常数，平均值的排名不会因此变化。但“取最大值”会先在各域间比较大小，逐域减去不同参照后，最大项可能换域。要检查选出的配比能否迁移到新材料，还需预留独立测试集。[原模型的训练来历](/zh-cn/models/granite-early)

## 参照一减，最难的是哪个来源 {#largest-gap}

把配比设为 1/1/2。看“候选”列，最大值是票根的 1.145021。沿这一行减掉参照 0.867591，差约 0.277430。借书卡的候选损失只有 1.081142，但它自己的参照低至 0.745969，相减后约 0.335174，反倒比票根的差大。页面从未舍入的值算出各列，末位可能与手减显示值差一。

试着在 1/1/2 和 1/2/1 之间来回切换。后者把最大差从约 0.335174 降到 0.310581，却把最大的原始损失从约 1.145021 提到 1.192111。前一个问题关心谁落后于自己的参照最多，后一个问题关心哪一类绝对损失最大。两种选法的偏好恰好相反。[回到训练配方中的分母](/zh-cn/papers/granite-early#code-share)

## 下载并核十五个候选

[下载印章配比 CPU 实验包](/labs/label-mixture/label-mixture.zip)。解压进入 label-mixture 目录，依次运行以下命令。第一条会同时打印最佳配比、两面形状概率和三个域的损失；第三条将验证计数展开为一个个目标，用另一种算法对照每个候选。

~~~sh
python -B run.py --metric macro
python -B run.py --metric worst
python -B check.py
~~~

可用 micro 再核按印章数加权的结果。扩展到真实语言模型时，按数据来源保存负对数似然总和和词元数；分卡验证先归并这些量，再算域内均值。实验包说明了如何固定训练预算、分组与随机种子。

<details class="check-question"><summary>把票根的训练份数设为四，票根相对损失为什么是零？</summary>

这时当前预测器与票根参照使用同一批训练计数和同一平滑规则，在同一验证集上平均损失相同。

</details>

<details class="check-question"><summary>一个来源有 18 个验证目标，另一个只有 8 个，每个来源都该占 18/38 吗？</summary>

按来源等权时每个来源占 1/3；按每枚印章等权时，两个来源分别占 18/38 与 8/38。

</details>

<details class="check-question"><summary>这十五种配比中验证分最低，能否称为独立测试分最低？</summary>

不能仅凭这批材料断言。它同时用于比较和选择配比，独立测试需要另一批未参与选择的目标。

</details>

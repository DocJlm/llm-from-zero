---
id: paper-granite-early
title: 带读早期 Granite，怎样给训练配比打分
description: 从 13B 检查点的两列分数读到 3.0 两阶段混合目标，分开域内词元、域间权重与下游准确率。
kind: paper
part: 数据配比与预训练评测
originalTitle: "Granite 3.0 Language Models"
originalUrl: https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf
order: 326
sourceChecked: 2026-11-14
code: labs/177-label-mixture
prerequisites:
  - id: course-data-mixtures
    title: 多种数据怎样混合，模型究竟读了几遍
    link: /zh-cn/course/08-data-pretraining/data-mixtures
related: [model-granite-early, lab-label-mixture, course-continued-pretraining]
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

# 带读早期 Granite，怎样给训练配比打分

13B 报告表 II 的一行写着 300B，下一行写着 400B。如果把这两行画成折线，零样本平均准确率从 53.7 降到 52.9，少样本那列却从 56.1 升到 57.1。同一对检查点，改了评测提示，连局部变化的方向都不同。读后来的数据配比报告，也要先弄清“更好”到底指哪一列。[13B 报告，第 9 页](https://www.ibm.com/downloads/documents/us-en/10a99803c92fdb35)

## 阶段一：每个来源分别跟谁比

3.0 报告第 11 页先在每个数据域里累计负对数似然。某模型给真实的下一个词元分配概率 $p$，这次的损失是 $-\ln p$。在同一个域里求和、除以有效词元数，就得到域内平均损失。作者再减去只用本域训练的参照模型在相同验证材料上的平均损失。对同一候选模型，最后会有一组损失差，每个域一个。

公式 7 给每个域相同的权重。设三个域的差是 $g_1,g_2,g_3$，这个目标就是 $(g_1+g_2+g_3)/3$。如果改为取最大差值，选配比时最落后的域就会主导决策；若先把所有验证词元混在一起算平均，拥有更多验证词元的域会得到更多权重。作者写明，他们考虑了域间冲突，第一阶段选择平均相对损失。用 [印章配比实验](/zh-cn/labs/label-mixture) 可以保持验证集固定，只改变这一步。

作者报告用大约 1000 万参数的代理模型，每个训练 150 亿词元，比较随机采样的许多配比。这些是论文描述的上游实验。图 4(a) 最终给出 Web 69.5%、代码 19%；这两个百分比是被选中的第一阶段**训练**配方，不是计算验证分数时域的权重。[3.0 报告，第 10–11 页](https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf)

## 阶段二：从词元损失换到任务表现

第二阶段的问题变成：哪种配方能同时改善自然语言、代码和数学任务？作者先在每个域内平均多个任务的分数，再按域权重汇总。很小的代理模型在这些任务上的得分不足以区分候选，所以他们使用 2B 稠密模型，为随机配方各训练 300 亿词元，做了数百次实验，再用线性回归拟合配比与任务分数之间的关系。

第 12 页图 5 的横轴是实验得到的准确率，纵轴是回归预测的准确率。三个小图的刻度不同。点云靠近对角线，说明在图里这些配方上预测和实验值接近；它没有给出把同一配方换到不同规模后仍然最优的保证。此时图 4(b) 中 Web 变为 45%、代码为 10%。要比较两阶段实际读过多少代码，还须分别乘各自的训练词元量。[模型与训练规模](/zh-cn/models/granite-early) · [3.0 报告，公式 8 与图 5](https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf)

## 两个阶段合起来，代码占多少 {#code-share}

顺着图例找 Code。图 4(a) 的紫色扇区表示代码，图 4(b) 的紫色却表示指令。再翻到同一份[报告第 2 页](https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf)，找每个阶段的总词元量。T 表示万亿。用图里的配方估算，稠密模型第一阶段每 100 个词元有 19 个来自代码类，10T 中约有 1.90T。第二阶段是 2T 的 10%，约 0.20T。

| 模型 | 第一阶段代码类 | 第二阶段代码类 | 两阶段合计占比 |
| --- | ---: | ---: | ---: |
| 稠密 | 10T × 19% | 2T × 10% | 2.10 ÷ 12 = 17.5% |
| 混合专家 | 8T × 19% | 2T × 10% | 1.72 ÷ 10 = 17.2% |

如果直接算 $(19+10)/2=14.5$，相当于假定两个阶段一样长。第一阶段实际更长，合起来的比例自然靠近 19%。这些数只按配方里的 Code 类估算，其他类别的文章或指令中也可能出现代码。做[印章配比实验](/zh-cn/labs/label-mixture#largest-gap)时，也可以试试给每个来源一样的权重与给每枚印章一样的权重。

## 多看一眼图注中的任务集合

3.0 报告首页的图 1 给出底座在 6 个域、19 项任务上的平均，图 2 给出指令模型在 8 个域、23 项任务上的平均。两图纵轴同叫平均表现，题目集合却已变。要估计指令训练对某项任务的影响，应找相同任务、提示与评分规则下的同尺寸模型。报告的表 8–11 按底座或指令、稠密或专家分开列结果，查具体行比相减两根总分柱更稳妥。[3.0 报告，图 1–3 与表 8–11](https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf)

<details class="check-question"><summary>验证资料中票根数量翻倍，域内平均损失都保持原值，按来源等权的结果怎样变？</summary>

不变。来源仍各占三分之一。逐验证目标平均时，票根的权重才会改变。

</details>

<details class="check-question"><summary>某个域的参照损失高，能直接判断当前候选在该域表现最好吗？</summary>

还要知道候选损失，并计算候选减参照的差。高参照只说明这个参照模型在本域的损失高。

</details>

<details class="check-question"><summary>图 5 的纵轴是 2B 模型的训练损失吗？</summary>

纵轴是根据配比预测的任务准确率，横轴才是该实验得到的准确率。

</details>

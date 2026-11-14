---
id: lab-reading-room-retrieval
title: 阅览室检索实验，补办说明去哪了
description: 从六张真实编码的原创告示中取候选，重算三路相关分，核对逐词最大值与支持答案的资料。
kind: lab
part: 检索与应用
hardware: 浏览器或 Python 3.10+ 标准库，CPU 重放
order: 348
sourceChecked: 2026-11-14
code: labs/185-reading-room-retrieval
prerequisites:
  - id: course-fusion-and-reranking
    title: 找到候选以后，再检查谁真的相关
    link: /zh-cn/course/15-applications/fusion-and-reranking
related: [model-bge, paper-bge-m3, course-lexical-retrieval]
sources:
  - title: BGE-M3 固定发布版
    url: https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181
    version: 用发布权重和分词器计算包内表示
---

<script setup>
import BgeReadingRoom from '../../.vitepress/theme/components/BgeReadingRoom.vue'
</script>

# 阅览室检索实验，补办说明去哪了

你丢了借阅用的蓝卡。默认设置先找与问题有共同词元的告示，只留第一张，再按三路混合分排序。读一读留下的卡：它写了办证要带的材料吗？把“先取候选”改成“词面前二”，其余条件保持相同。

<BgeReadingRoom />

## 同样是蓝卡，哪张告示能回答问题

Q3 的参考卡是 D5，它写清需要有照片的身份证明。D4 说蓝卡可以借什么。给 D4 贡献词面分最多的两个词元是“蓝”和“卡”，合计约 0.127，两者在 D5 的表述中没有产生相同的匹配。D5 的词面分主要来自“补”“失”“带”等词元。展开明细可看到每一项的乘积。显示为“▁”的符号来自分词器的空格边界标记。

只留 D4 的时候，即使再用更复杂的算法排序，也只有它能排第一。允许 D5 入选以后，它的混合分近似为 $0.721+0.3\times0.107+0.722=1.4751$。页面从完整精度算完再显示，手算用四舍五入的数字会有尾差。[为什么先看候选，再看名次](/zh-cn/course/15-applications/fusion-and-reranking)

## 零个共同词元也能有匹配分吗

切到 Q2，在单张告示里选 D2。这是英语提问与中文告示的一对，词面路径没有共同的正权重编号，词面分为 0。整段和逐词表示却能产生正相似度。此时再查 D3。它具体说了地图册在周日应放入室外蓝箱，D2 说的是中文画册和东门值班台。亲自把告示与问题对上，才能判断实际支持哪个答案。[BGE 的输入与输出](/zh-cn/models/bge)

逐词明细的每行对应一个查询位置，箭头所指是该行点积最大的文档位置。编号从零起，首个特殊分类位置被跳过，句尾符号仍参与逐词比较。把各行最大值加起来除以行数，便能重算逐词得分。每行独立选择，所以箭头可以多次指向同一个位置。[论文中的逐词匹配公式](/zh-cn/papers/bge-m3)

## 下载榜单背后的数值

[下载阅览室检索 CPU 实验包](/labs/reading-room-retrieval/reading-room-retrieval.zip)。解压并进入 reading-room-retrieval 目录，直接比较两次候选选择。

~~~sh
python -X utf8 run.py --query Q3 --mode hybrid --pool sparse-1
python -X utf8 run.py --query Q3 --mode hybrid --pool sparse-2
python -X utf8 check.py
~~~

包内包含问题、告示、已编码的整段向量、词面权重和逐词点积。三种原始分来自同一批中英文输入。重放覆盖三个问题、四种打分和七个候选池，共 84 种组合。若要换一张告示，需用同一版模型重新编码，再把新结果加入比较。包内 README 还有单卡批处理与多卡分片检索的实验设计。

<details class="check-question"><summary>Q3 用词面前一，改按整段分排序能找回 D5 吗？</summary>

候选池仍只有 D4。把池扩大到词面前二，或者让整段路也选候选，才有机会比较 D5。

</details>

<details class="check-question"><summary>为什么混合分 1.4751 可以大于 1？</summary>

这里把三个不同来源的分数加权求和，用于排序，权重和为 2.3。这个数没有概率含义。

</details>

<details class="check-question"><summary>两个分支各取前二，取并集后一定会有四张卡吗？</summary>

同一张告示若同时被两路选中，只保留一次。实际数量取决于两份名单重叠多少。

</details>

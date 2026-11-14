---
id: lab-speaker-assignment
title: 包裹交接实验，字都对了是谁说的
description: 给四轮对白更换说话人或货品词，亲自选择配对，核对每个代价格、普通词错率、分人词错率和干扰词。
kind: lab
part: 多人语音与转写评测
order: 312
hardware: CPU，Python 标准库。单卡和多卡语音评测设计见实验包。
code: labs/172-speaker-assignment
prerequisites:
  - id: course-speech-recognition
    title: 从声音帧到一段转写
    link: /zh-cn/course/16-multimodal/speech-recognition
related: [model-voxtral-3, paper-voxtral-3, course-speech-generation-dialogue]
sources:
  - title: 固定 MeetEval 分配实现
    url: https://github.com/fgnt/meeteval/blob/bd4e1a878dcd40ead241e0e55466315405f85bde/meeteval/wer/wer/cp.py
    version: 固定 bd4e1a8
  - title: 原创八组人工候选
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/172-speaker-assignment
    version: Lab172
---

<script setup>
import SpeakerAssignmentLab from '../../.vitepress/theme/components/SpeakerAssignmentLab.vue'
</script>

# 包裹交接实验，字都对了是谁说的

甲说“拿来 jade”，乙说“先留着 amber”。随后甲要求扫描 jade，乙要求打包 amber。四句话各用两个英文词写下来，每个词都能与参考逐一对上。若字幕把第三句记成乙的指示，用这份记录追查是谁要求扫描货物，还能找到正确的人吗？

<SpeakerAssignmentLab />

## 一句话移了位置，为什么算出四次编辑

选“把第三句归给乙”。先把标签遮住，按顺序读英文，八个词全部相同。再只看甲的词：参考是 bring jade scan jade，候选只剩 bring jade。要把前者变成后者，需要删除两个词。乙的候选则比参考多了 scan jade，需要插入两个词。所以按 A→A、B→B 配对得到 $(2+2)/8=50\%$。改用另一套配对，会选中矩阵中另外两格；两套之中取代价较小的，才是这里的 cpWER。[分人指标在发布文里怎样用](/zh-cn/papers/voxtral-3)

选“整场更换标签”，试两套配对。虽然 A、B 在候选里叫作 Y、X，只要整场能一一配回，两个人的词序都不变。若选择“两人合为一人”，程序会在较短的一侧补一个空人。与空人匹配时该删或该插的词也要算。看看有几套配对达到同样的最低代价，就能分清“最少错几次”和“究竟该把谁叫作甲”这两个问题。

## 找全货品代码，还有什么漏在分数外

选“漏掉一次货品名”。jade 在另一句话里仍然出现，按两种独立目标词计，术语召回还是 2/2，但普通词错率已经变化。再选“结尾多写 opal”。两个目标词依旧齐全，这次干扰词也出现了。对照这两例，可以在报表里同时给出目标种类召回、无关词的误写和原文里的逐次错误。本页只比较固定文字候选；要查一个人何时打断另一个人，还要另外记录声音与时间。[一次真实会话要记哪些证据](/zh-cn/models/voxtral-3)

## 下载后核矩阵里的每个格

[下载包裹交接 CPU 实验包](/labs/speaker-assignment/speaker-assignment.zip)。解压后进入 speaker-assignment 目录，运行以下命令。第一条显示候选的说话人和每人词串的两两代价，第二条会列出并列最优配对的数量。

~~~sh
python -B run.py --case one-turn-moved
python -B run.py --case merged
python -B check.py
~~~

每一行选一格，每一列也只能选一次。两个人就有两种选法，补齐到三个人就有六种。教学程序穷举这几种配对，维护复核用 MeetEval 上游分配函数和独立编辑距离核过每个格子。扩大到真实会议时，还应保留原始发言时间段、识别系统返回的分人结果、规范化后的词，以及每次合并/拆分的处理规则。单卡和多卡的对照与合并方式见包中 README。

<details class="check-question"><summary>只改第三句的说话人，普通词错率的分子会加几？</summary>

加零。按时间顺序串起来的词完全一样，变化只出现在按人分组的词串中。

</details>

<details class="check-question"><summary>三个参考行都挑自己最便宜的一列就行吗？</summary>

还要满足不同的行使用不同的列。若两行都匹配同一候选人，就没有得到一对一分配。

</details>

<details class="check-question"><summary>候选出现了 jade、amber 和 opal，目标种类召回是多少？</summary>

两种目标都有，故为 2/2。opal 是额外干扰词，需要另报，普通词编辑也会记录这一处插入。

</details>

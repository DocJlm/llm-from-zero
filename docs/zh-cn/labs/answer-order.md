---
id: lab-answer-order
title: 交换回答的位置，奖励模型还选它吗
description: 用 PairRM 的两道英文题、八份候选和 32 次真实比较，核对交换位置、自比、胜场及净分。
kind: lab
part: 偏好与后训练
hardware: 浏览器或 Python 3.10+ 标准库重放，模型前向记录来自 CPU
order: 352
sourceChecked: 2026-11-14
code: labs/187-answer-order
prerequisites:
  - id: course-preferences-reward-models
    title: 两个回答哪个好：偏好数据与奖励模型
    link: /zh-cn/course/10-finetuning/preferences-and-reward-models
related: [model-pairrm, paper-llm-blender]
sources:
  - title: PairRM 作者模型卡
    url: https://huggingface.co/llm-blender/PairRM/blob/5b880cc73776ac75a835b3e0bd5169bcb5be013b/README.md
    version: 联合编码与比较约定
---

<script setup>
import PairInspector from '../../.vitepress/theme/components/AnswerPairInspector.vue'
</script>

# 交换回答的位置，奖励模型还选它吗

三盘杯子，每盘四只，碎了一只。请先写下自己的答案，再读下方的英文原题。它还要求给出简短计算过程。默认左边的 B 算出了打碎前的杯子数，右边的 D 只给了一个数字。按一下“交换左右回答”，看分差的正负号和模型选中的字母各有什么变化。

<PairInspector />

## 先定方向，再做平均

杯子题的 B 在左时，分差约为 5.393，D 在左时约为 −3.802。要问“B 平均占多少优势”，先把第二个数改成从 B 看 D 的方向，再取平均，用完整记录得到约 4.597，与界面相同。若先把两次分差各舍入到三位，再用 $[5.393-(-3.802)]/2$ 演算，则得到 4.5975。下载包保留原始精度。模型两次都选 B。可重新数杯子，$3\times4-1=11$；B 给错了数，D 漏了过程。如果两项都要求，四个回答中只有 A 同时满足。[模型怎样得到左右分数](/zh-cn/models/pairrm)

现在两边都选 A。原始差约为 −0.342，而“统一方向的平均优势”显示为零。原因是反向摆放仍是同一个 A 对 A，二次计算取了同一个值相减。理解位置影响要看原始分差。把它从胜场统计里排除，每个回答就只和三个不同的对手交锋。

## 换一道题，先自己列评分条件

维修台的提醒必须同时说清星期一中午开门、下午五点关门，用一句话，也不能凭空加地点。读原句，试着指出 B 漏了什么、C 添加了什么、D 调换了什么。选 B 和 C 检查两个摆法，再与 A 比较。一份回答包含两个时间点，仍可能违反地点要求。界面展示实际送入模型的英文；中文说明帮助核对题意。

选 A 在左、C 在右，展开“核对两端分数和反向结果”。PairRM 合并两个方向后，A 的优势约为 3.540。另一款模型 OpenAssistant 单独给 A 打 −0.572 分，给擅自增加地点的 C 打 −0.468 分，更偏好 C。交换左右，OpenAssistant 仍给 A 和 C 各自原来的分数，减法方向刚好翻转。这里可以比较两款模型各选谁；它们的分差没有共同单位。[OpenAssistant 发布权重与评分示例](https://huggingface.co/OpenAssistant/reward-model-deberta-v3-base/blob/7dab4156e63944834c3aae169c3fe83955672cff/README.md)

下方榜单汇总 PairRM 的结果。“按净分”把每个回答在左侧的原始分差相加，再减去它在右侧的分差。“按胜场”只数它赢了几次。每个回答有六次非自比机会；四个回答合计十二条有向记录。相同榜首有时会掩盖规则的差异。论文图 4 给出两种方法各选一人的例子。[五个候选的净分和胜场](/zh-cn/papers/llm-blender)

## 下载并独立核对

[下载回答顺序 CPU 实验包](/labs/answer-order/answer-order.zip)。解压后进入 answer-order 目录，依次运行：

~~~sh
python -X utf8 run.py --prompt cups
python -X utf8 run.py --prompt hours
python -X utf8 check.py
~~~

第一条命令列出六个无序配对在两个方向上的分差，以及四次自比。最后一条检查分差能否从两端打分还原，并从行、列各算一次，核对整张榜单。包内说明还给出单卡精度对照、多卡按题和候选对分片的实验设计。想更换原题，应重新运行模型；重放程序只读取这两道题的固定输出。[回到偏好数据与奖励模型](/zh-cn/course/10-finetuning/preferences-and-reward-models)

<details class="check-question"><summary>左减右为负时，就代表回答本身一定错了吗？</summary>

负号表示本次比较中右侧的打分较高。要判断内容正确性，还得逐项核对任务和参考答案。

</details>

<details class="check-question"><summary>四个回答做完全比较，一共保存的 16 条里有几条不能计入胜场？</summary>

四条自比，每个回答有一条。其余十二条是六对不同回答各交换一次。

</details>

<details class="check-question"><summary>把 B 和 D 交换后，平均优势怎样变化？</summary>

原始分差从另一次前向读取；统一方向的平均优势则变号。若比较的是同一个回答，统一方向相减为零。

</details>

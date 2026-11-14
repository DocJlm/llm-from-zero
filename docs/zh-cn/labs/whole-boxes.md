---
id: lab-whole-boxes
title: 装箱与平均数实验，答案写完了吗
description: 用同样的 37 和 8，核对两种任务、两种语言和两档预算的八份真实生成，分别计算提取率、字面命中与准确数值命中。
kind: lab
part: 数学推理与评测
hardware: 浏览器或 Python 3.10+ 标准库重放，Q4_K_M 量化模型生成记录来自 CPU
order: 358
sourceChecked: 2026-11-15
code: labs/189-whole-boxes
prerequisites:
  - id: course-scoring-text-and-code
    title: 答案怎样从文本变成分数
    link: /zh-cn/course/14-evaluation-reliability/scoring-text-and-code
related: [model-qwen-math, paper-qwen-math, course-test-time-compute]
sources:
  - title: Qwen2.5-Math-1.5B-Instruct
    url: https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct/blob/aafeb0fc6f22cbf0eaeed126eff8be45b0360a35/README.md
    version: 基础输入约定与模板
  - title: bartowski 的 Q4_K_M 量化发布
    url: https://huggingface.co/bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF/tree/951ed2aea09c43e331c612e74d83e4a23ca98e3b
    version: 固定 CPU 推理权重
---

<script setup>
import BoxInspector from '../../.vitepress/theme/components/BoxAnswerInspector.vue'
</script>

# 装箱与平均数实验，答案写完了吗

有 37 本小册子，每箱最多放 8 本。四箱只能装 32 本，至少要五箱。若改问“37 本书已经放在 8 个箱子里，每箱平均多少本”，答案是 $37/8=4.625$。题目用了相同的两个数，测的却是不同的判断。默认选中中文装箱题。先打开模型原文，找到它停下的最后一个字，再把预算从 128 切到 256。

<BoxInspector />

## 怎样辨认停在半路的解答

两次生成使用同一份题目、同一模板、同一量化权重和贪心解码。短预算运行到第 128 个词元时，中文装箱题还在解释 4 箱为什么不够。长预算用到第 256 个词元，也碰到了长度上限，此时最终方框已经闭合，里面写了 5。停止原因相同，能提取的答案不同。展开原文，能看到模型实际写到了哪一步。[模型、模板与位置预算](/zh-cn/models/qwen-math)

四个固定输入的短输出编号，都与各自长输出的开头完全一致。中文平均数题尤其值得查，在第 123 个生成词元就遇到结束标记，两档预算下的回答相同。给出上限不代表一定用满它。只有真正用到的词元该计入这条回答的生成量。

## 同一个小数，怎样算才算答对

切到“每箱平均册数”，选 256 个词元。两种语言的回答都在方框里写 4.625，参考写成 37/8。如果要求方框文字相同，这两条都未命中。改为准确数值相等，小数可以化为 $4625/1000=37/8$，两条都符合。重放程序使用有理数做比较，只接收这项练习定义的整数、十进制数和分数写法。[文本与数值评分](/zh-cn/course/14-evaluation-reliability/scoring-text-and-code)

在 128 的预算下，四条回答只提到一个完整最终值，这一个数值答对了。于是“已提取答案中的数值命中”为 $1/1$，“全部回答中的数值命中”为 $1/4$。英文平均数题已经写下中间算式，却还没有最终方框。按本题事先约定的输出格式，这条应记为未提取。单看条件命中率会漏掉其他三条回答。[表格中的分母怎样核对](/zh-cn/papers/qwen-math)

## 下载后复算

[下载装箱与平均数 CPU 实验包](/labs/whole-boxes/whole-boxes.zip)。解压，进入 whole-boxes 目录后运行：

~~~sh
python -X utf8 run.py --budget 128
python -X utf8 run.py --budget 256 --case mean_zh
python -X utf8 check.py
~~~

包中保留两档原始记录、模型和量化版本、完整提示、词元编号、停止原因及评分代码。检查脚本还覆盖没有方框、末框截断和分母为零。两道题翻译成两种语言后共四个输入，此处只检验它们的行为。单卡与多卡的扩展设计见包内 README。

<details class="check-question"><summary>长度停止的回答一定提取不到最终值吗？</summary>

可以切到中文装箱题的 256 预算。它因长度上限停止，最后的方框已经闭合。

</details>

<details class="check-question"><summary>短预算的中文平均数题为什么两种规则的结果不同？</summary>

模型给出 4.625，参考文本为 37/8。两串字符不同，化成准确分数后相同。

</details>

<details class="check-question"><summary>把英语和中文两次的平均数都答对，可以算作解决了两个独立数学难题吗？</summary>

这两个输入是同一道数学题的翻译。报告语言差异可以保留两行，分析题目多样性时应按原题分组。

</details>

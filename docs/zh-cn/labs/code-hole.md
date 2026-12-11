---
id: lab-code-hole
title: 代码填空实验，光标后面的变量叫什么
description: 交换两种返回要求、两款分词器与两套填空标记，再比较手写补全和 StarCoder2 量化模型实际生成的一行。
kind: lab
part: 代码与评测
hardware: 浏览器或 Python 3.10+ 标准库重放，量化模型生成记录来自 CPU
order: 355
sourceChecked: 2026-11-15
code: labs/188-code-hole
prerequisites:
  - id: course-tokenizers-bpe
    title: 怎样把文字变成编号：自己做一个 BPE 分词器
    link: /zh-cn/course/05-text-language/tokenizers-and-bpe
related: [model-bigcode, paper-starcoder2, course-scoring-text-and-code]
sources:
  - title: StarCoder2-3B 固定分词器
    url: https://huggingface.co/bigcode/starcoder2-3b/blob/733247c55e3f73af49ce8e9c7949bf14af205928/tokenizer.json
    version: 原始输入编号
  - title: Second State 的 StarCoder2-3B 量化包
    url: https://huggingface.co/second-state/StarCoder2-3B-GGUF/blob/7fca3e2da2ce31df411461e2cb9cae2d2b492f35/README.md
    version: Q4_K_M 生成权重
---

<script setup>
import HoleInspector from '../../.vitepress/theme/components/CodeHoleInspector.vue'
</script>

# 代码填空实验，光标后面的变量叫什么

库房有 2 只杯子，登记表却报损 3 只。一个页面只展示剩余库存，最少显示零。另一个页面用来核账，要显示差额 −1，并提醒账目有问题。这两个小函数开头长得一模一样。先保持手写候选为 `count = cups - broken`，换一下任务，看看右侧的返回语句和三个用例怎样变化。

<HoleInspector />

## 从文件走到模型，再走回来

文件里，缺的一行夹在函数开头与返回语句之间。模型输入里，返回语句出现在中间标记之前。因此可以在末尾继续预测所缺的一行。展开编号明细，默认的 StarCoder2-3B 分词器给前、后、中三个标记分配了 1、3、2。把拼写改成连字符，第一题的整段输入从 22 个编号增加到 37 个。肉眼看到的变动很小，进入编码器前的切分却已经不同。切到 SantaCoder 再试，相应的原生标记换成了连字符。[两代分词器为什么不同](/zh-cn/models/bigcode)

选第二个任务，再把手写候选切到给 `balance` 赋值。三组用例都能返回差额和布尔值，其中 `(-1, True)` 表示需要检查报损单。如果选给 `count` 赋值的那一行，程序可以解析，执行时却找不到名为 `balance` 的变量。高亮行是在屏幕上填回原位置的文本，下面三行来自 Python 实际运行。

光标正好切在一个词中间时，把两边分别分词，再拼起来，编号还和整句一样吗？先对照[光标处的分词例子](/zh-cn/papers/code-llama#_4-光标切开一个词-为什么可能改变问题)，再把[补全输入的排列](/zh-cn/models/seed-code#_4-为什么补中间-要先读后面的代码)画在旁边。最后按[训练时的重排](/zh-cn/papers/seed-coder#_5-补空重排与训练消耗量要对齐)标出每个标签能读到的前文。分词边界和片段次序各会改一次输入。

## 量化模型写了什么

在第一个任务里，使用原生标记的 StarCoder2-3B Q4_K_M 给出 `count = 0`。用 2、3 测它，正确答案确实是 0。再用 12、1，应该返回 11，它仍答 0。这个候选命中 $1/3$ 个用例。若要求三个用例全过，同一个候选就未达标。三个用例都能区分不同情况，分母也要跟着问题选。[代码评测主线](/zh-cn/course/14-evaluation-reliability/scoring-text-and-code)

选择“只给光标左侧”。两道题共享相同前缀，贪心解码也得到同一行。它在已有的四个缩进空格后又多写了一个空格。把原样输出放回文件，会在后续返回行遇到缩进错误，因而没有执行用例。拼错标记的一组则在第一步给出换行，留下空缺。原生标记让模型看见了预期输入结构，语法和功能仍要逐项检验。

这里的六次生成来自第三方发布的 Q4_K_M 量化包，按原版分词器的编号输入；每次最多生成 32 个词元，遇到换行停止。界面中的 SantaCoder 选项用于核对分词。生成栏只切换 StarCoder2 的输入，不会随上方分词器一同改变。实验的两道原创题与论文的三语言基准分别计分。[量化权重来源](https://huggingface.co/second-state/StarCoder2-3B-GGUF/blob/7fca3e2da2ce31df411461e2cb9cae2d2b492f35/README.md) · [原论文的单行评测](/zh-cn/papers/starcoder2)

## 下载后重放

[下载代码填空 CPU 实验包](/labs/code-hole/code-hole.zip)。解压后进入 code-hole 目录。第一条打印模型输入、全部编号和标记覆盖的位置；后两条分别检查手写补全和已保存的模型输出。

~~~sh
python -X utf8 run.py --model starcoder2-3b --case keep --delimiter _
python -X utf8 check.py
python -X utf8 check_generated.py
~~~

包内的 README 说明如何把模型版本、量化方式、采样种子和输出边界纳入单卡或多卡实验。固定分词、固定生成输出以及 Python 重放均能离线检查。

<details class="check-question"><summary>只用 2、3 测第一题，哪一个错误补全会蒙混过关？</summary>

无条件令 count 为 0。还应测正常库存和零破损。

</details>

<details class="check-question"><summary>拼错标记后，为什么还能完整解码出原始文字？</summary>

普通词元的序列同样可以拼出这些字符。能找到相同文字，不代表遇到了一个训练用的标记编号。

</details>

<details class="check-question"><summary>报缩进错误的一组，是否真的执行了三个用例？</summary>

语法检查已经失败，测试记录为空。三个预期用例均未通过，但没有产生三个独立的运行时异常。

</details>

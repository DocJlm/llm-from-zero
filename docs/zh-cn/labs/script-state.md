---
id: lab-script-state
title: 三个关键词，哪两个反例能分出两套程序
description: 用三句展览留言亲自选择关键词和轮换答法，再用标准库穷举 26 种结构，检查完整排序为什么改变了程序的行为。
kind: lab
part: CPU 入门实验
hardware: 浏览器可操作，Python 3.10 以上标准库可离线复算
order: 404
code: labs/200-script-state
sourceChecked: 2026-12-12
prerequisites:
  - id: course-model-and-product
    title: 模型与聊天产品
    link: /zh-cn/course/01-understanding-models/model-and-product
related: [paper-eliza, lab-one-parameter, course-task-state-and-memory, model-gpt-early]
sources:
  - title: Joseph Weizenbaum，ELIZA
    url: https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf
    version: 原论文第 39 页候选顺序、第 40 页重组规则、第 41 页 NEWKEY 和附录三处关键词。
  - title: ELIZA Archaeology Project，历史版本
    url: https://findingeliza.org/versions.html
    version: 区分 1965b 与 1966 年论文。下面使用本书独立编写的三句输入和回复。
---

<script setup>
import ScriptState from '../../.vitepress/theme/components/ScriptState.vue'
</script>

# 三个关键词，哪两个反例能分出两套程序

如果一个人说“参观者喜欢我的展览，前提是开门早”，你会接着问展览，还是问开门时间？下面的程序会在两者中选一个。它只认识三句事先写好的话，没有调用大模型。你可以直接检查它怎样选。

## 划掉第一个词，看看谁接上 {#choose-word}

先看默认的展览留言。英文从左往右读，程序遇到三个关键词，LIKE 是“喜欢”或“像”，MY 是“我的”，IF 是“如果”。每格的数字决定程序先试谁。新词的数字超过之前的最高分就插到最前，否则排到最后。

先预测结果，再勾选“全部按分数排序”。观察最后一行，划线的词为什么没变，深色背景的词却变了？

<ScriptState />

两次排第一的都是 10 分的 LIKE。程序要找的是“像”这个用法，在这三个例子里用 LIKE 前面有没有 IS 等指定的词来判断。默认句没有，LIKE 退出。原先 MY 排在 IF 前面，勾选后两者交换位置。

程序把选中词后面的英文原样留下，遇到 MY 改为 YOUR，把片段嵌进预写的中文问题。选择 MY 后，后面连着“展览、如果、开门早”，程序把它们全带上了，问句读起来很生硬。选择 IF 后，只带上“开门早”这件事。**圈对了关键词，仍可能多带半句话。** 这里故意保留断句的痕迹，方便对照。

## 把一个数从 2 改成 5 {#change-number}

1. 取消两个勾选，选“胸牌坏了”。这句只有 IF 和 MY，记下谁胜出。
2. 勾选“把 MY 从 2 改为 5”。观察两个词的位置。这个 5 来自[论文正文的假设例子](/zh-cn/papers/eliza#two-ranks)，附录的实际取值为 2。
3. 切到“展品像画”。这里 IS 在 LIKE 前面。勾选、取消两种设置，看看哪一个词始终留下。
4. 回到“展览开门早”，取消两个勾选。连点三次“再发同一句”。看第四次发送和第一次有什么不同。

每次改输入或设置都会回到该例的第一句。回复序号按 1、2、3、1 循环时，第四次和第一次的追问完全相同。只有槽位记号在动，选词规则没有调整。要亲眼看见一个数怎样从数据里学出来，接着做[用两行数据训练一个参数](/zh-cn/labs/one-parameter)。要追溯原程序，回到[ELIZA 的分解、重组和记忆](/zh-cn/papers/eliza#which-memory)。这里的问句、轮换次数和固定输入都由本书编写。

## 为什么容易漏掉这个错误 {#two-counterexamples}

把关键词写在三张卡上，各至多用一次。选一张、两张或三张，排出不同顺序。不选空行。没用 LIKE 时，候选就是 MY、IF、MY IF、IF MY，共四种。用到 LIKE 时，只有它一张有一种排法，两张有四种，三张有六种。每一种都分别让 LIKE 通过或退出。总数是

$$
4 + 2(1 + 4 + 6) = 26.
$$

这些是测试程序分支用的**结构**，无须把每一种顺序都造出通顺的英文句子。只有 LIKE 且它退出时，两套程序都转入通用回复。逐行比较最终选中的词，附录优先级下只有以下两行不同。

| 读入顺序 | LIKE 的检查 | 按论文顺序 | 全部排序 |
| --- | --- | --- | --- |
| LIKE、MY、IF | 退出 | MY | IF |
| MY、LIKE、IF | 退出 | MY | IF |

为什么只有这两行？要让两种方法选到不同的词，首先要有三个候选，再让最高的退出，让后两个的先后顺序起作用。MY 必须在 IF 之前，而且 IF 来时 LIKE 已经占了首位。若先读 MY、IF，再读 LIKE，IF 在第二步就超过了 MY，已经抢到了它前面。两种方法最后都会选 IF。

拿按论文排、MY 取 2 作参照。仅改排序有 2 行不同，仅把 MY 换成 5 有 4 行不同，两项都改有 6 行不同。这些差异率只描述本表。26 行的出现频率没有根据真实对话估计，不能拿 24/26 当作聊天正确率。

## 在自己的电脑上复查 {#run-lab}

下载[Lab200 完整实验包](/labs/script-state/script-state.zip)，解压后进入能看到 `labs` 的目录。需要 Python 3.10 或更新版本，全部用标准库。前两条命令各送同一句四次。最后两条命令核对整份结果、运行独立写出的检查。

~~~text
python -B -X utf8 labs/200-script-state/script_state.py --scene exhibit
python -B -X utf8 labs/200-script-state/script_state.py --scene exhibit --sort
python -B -X utf8 labs/200-script-state/script_state.py --check
python -B -X utf8 -m unittest discover -s labs/200-script-state
~~~

第一条的 `steps` 最后一行依次是 LIKE、MY、IF。第二条把 MY 和 IF 调换。再看 `rejected` 中退出的词、`winner` 中胜出的词、`tail` 中截取的文字，最后才看 `replies` 里的问句。比较程序时从第一处不同往下查。若是自己的结果与保存的记录不符，保留原文件，用刚解压的新副本执行 `--check`。本实验每次从空状态开始，中断后可直接重跑。

### 分给几台机器时怎么合并 {#merge-counts}

这个小任务一颗 CPU 就够了。为练习扩大评测时怎样统计，程序按行号从 0 起取余，在一个进程内模拟 1、2、4、8 份。分四份时有 7、7、6、6 行。只改排序的两个分歧恰好都在第三份。先把四份各自的差异率算完再做平均，得到 $(0+0+2/6+0)/4=1/12$。按每行一票，应该先加差异数，再除以总行数，得到 $2/26=1/13$。

若以后把这里的固定程序换成需要 GPU 的模型，先固定输入编号、模型版本、生成设置和判分方法。单卡跑完整表留下每行输出。多卡各接一份完整会话，同一场的四轮保留在一起。按编号合并，查漏号、重复号和每行差异，再加总分子分母。断点恢复只补缺号，若同号结果不同，保留两份查原因。这里的分组结果只能检验合并算术，不能推出显存、吞吐或多卡加速比。

<details>
<summary>只给每种方法测单个关键词，能发现两种排法的区别吗？</summary>

不能。一个词用不着决定先后顺序。即便它退出，剩下的列表也都为空。加到两个词时，最高项退出后只剩一个，仍分不出来。要专门留一条最高项退出、后两项次序可能不同的测试。

</details>

<details>
<summary>两次都选了 MY，为什么还要保存截取到的文字和回复序号？</summary>

两个程序可以选中同一个词，一个只取 EXHIBIT，另一个一直取到 EARLY。即使取到的文字相同，轮换位置也可能不同。分别核对选词、截取、轮换和最终文本，才能知道下一步该查哪条规则。

</details>

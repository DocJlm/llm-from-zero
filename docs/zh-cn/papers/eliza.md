---
id: paper-eliza
title: 带读 ELIZA，程序怎么把你的话接下去
description: 读 1966 年论文的流程图与附录，亲手排三个关键词，找出计算机为什么能换种问法，还能提起刚才谈过的事。
kind: paper
part: 语言模型的历史演进
originalTitle: ELIZA—A Computer Program For the Study of Natural Language Communication Between Man And Machine
originalUrl: https://doi.org/10.1145/365153.365168
order: 403
sourceChecked: 2026-12-12
code: labs/200-script-state/script_state.py
prerequisites:
  - id: course-model-and-product
    title: 模型与聊天产品
    link: /zh-cn/course/01-understanding-models/model-and-product
related: [lab-script-state, model-gpt-early, course-model-parameters-training, course-task-state-and-memory]
sources:
  - title: Joseph Weizenbaum，ELIZA
    url: https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf
    directoryLabel: "论文全文（马里兰大学巴尔的摩县分校存档，PDF）"
    version: Communications of the ACM 第 9 卷第 1 期，1966 年 1 月，第 36–45 页。第 39 页图 2 与第 44–45 页附录对读。
  - title: ELIZA Archaeology Project，版本沿革
    url: https://findingeliza.org/versions.html
    version: 对照 1965b 留存版本与 1966 年论文描述。
  - title: ELIZA Archaeology Project，留存程序
    url: https://github.com/critical-code-studies/ELIZA/blob/9831b35511b59bf9ba0bc9f1a468613a1fbbd12a/sources/ELIZA-1965b.mad
    version: 第 209–378 行，检查关键词、计数器和保存的答复。
  - title: Anthony Hay 转录的 1966 年附录
    url: https://github.com/critical-code-studies/ELIZA/blob/9831b35511b59bf9ba0bc9f1a468613a1fbbd12a/sources/DOCTOR.txt
    version: 转录说明、六处重复行和 IF、MY、LIKE 规则。与原扫描件对照。
---

# 带读 ELIZA，程序怎么把你的话接下去

你说“我的胸牌坏了”。对方问“你的胸牌怎么了？”你把同一句话再说一遍，对方换了一种问法。隔了几轮，对方又提起胸牌。

这个程序究竟学到了什么？先拿三张纸条试试。在第一张上写“你的____怎么了？”，第二张写“你什么时候发现____的？”，第三张留空。把“胸牌坏了”抄在空纸条上，前两张轮着用。只要留下一个指示下次用哪张的记号，你就有办法变换问法。把第三张留到后面再读，还能把谈话拉回胸牌。

1966 年，Joseph Weizenbaum 在论文里介绍了能用文字对话的程序 **ELIZA**。在[开头两页的对话](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=1)里，大写的句子由机器给出。留意最后一次提起男友的地方，再倒回去找人最早在哪一轮提到他。带着这个问题读下去，看看程序必须留下多少东西才能做到这一点。

## 一句话怎样拆成四格 {#four-pieces}

[第 37–38 页](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=2)先讲了一个只听懂几个词的人，怎样借对方的原话回一句听起来合适的话。照这个思路，换成我们自己的句子。假如访客说 `TODAY YOU REALLY HELP ME`，意思是“今天你真帮了我的忙”。

把模式 `(0 YOU 0 ME)` 写在一张纸上。其中两个英文词必须照样出现，0 表示这里可以收下任意多个词，连空着都行。把句子拆开，一处对应一格。

| 格子编号 | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| 要找什么 | 任意长度 | YOU | 任意长度 | ME |
| 实际切到 | TODAY | YOU | REALLY HELP | ME |

回答时把第二人称换为第一人称，再把第三格嵌进问题。中文说出来大致是“你觉得我真的帮了你，是什么让你这么想？”第三格的两个英文词都能带回来。若把模式中第二个 0 改成 1，规定只收一个词，原句就匹配不上。删掉 REALLY 再试，这次恰好放得下。

这是论文用来讲**分解和重组**的简化写法。分解时，数字规定片段有多长。重组时，数字指明取第几格。实际脚本还可能在扫描期间先替换人称。读[第 40 页的四格例子](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=5)时，第一格虽然空着，后面仍从第二格开始数。

## 排在第一的词退出后轮到谁 {#next-key}

一段话里会同时出现几个有规则的词。沿[第 39 页图 2](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=4)的箭头走一遍。程序从左往右找关键词。手里已经有一列候选时，新来的词如果比此前最高分还高，就插到最前面。否则放到最后。这里的“分”是编写脚本时规定的优先级，数大就先试。

试试这句展览留言。英文要按原来的顺序看，中文为了读起来顺，把条件挪到了前面。

> VISITORS LIKE MY EXHIBIT IF IT OPENS EARLY
>
> 如果我的展览开门早，参观者就喜欢它。

从[论文附录的左栏和右栏](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=9)找 IF，再到[下一页左栏](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=10)找 MY 和 LIKE。只看这三个词，按照它们在留言里出现的顺序写下分数。

| 读到 | 做什么 | 先试左边 |
| --- | --- | --- |
| LIKE，10 分 | 放入第一个候选 | LIKE |
| MY，2 分 | 没超过 10，放到最后 | LIKE → MY |
| IF，3 分 | 仍没超过 10，放到最后 | LIKE → MY → IF |

LIKE 有时表示“像”，例如“这件展品像我的画”。附录中的一条规则要在 LIKE 之前找到 AM、IS、ARE 或 WAS 之一。展览留言里没有这样的词。脚本接下来能走到 **NEWKEY**，也就是放弃这个候选，换一个关键词。[第 41 页](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=6)交代了怎样移去队首，再从留下的候选开始。

于是轮到 MY。要是刚才把三个词统统按分数从大到小排，划去 LIKE 之后就会轮到 IF。前者能把话引向“我的展览”，后者把话引向“如果开门早”。两种程序第一步都挑 10 分的词，分歧要等它退出才看得见。[用同一句留言试两次](/zh-cn/labs/script-state#choose-word)。

## 正文的 5 和附录的 2，应该抄哪一个 {#two-ranks}

第 39 页用 MY 举例，假设它会变成 YOUR，优先级为 5。这说明一个词可以同时承担两件事。它换了人称，还要参加关键词竞争。到了第 45 页，附录给的那一份脚本把 MY 写成了 **2**。如果要研究这份脚本，就得用 2。

找一句能分辨两者的输入。只写 MY，两种取值都能胜出。让它和 3 分的 IF 一起出现，例如 `IF MY BADGE BREAKS`。按附录，程序先沿条件往下问。把 MY 改成 5，它就会先取“我的胸牌”这个线索。这个改动可以在[实验的第二个句子](/zh-cn/labs/script-state#change-number)中观察。

纸面还有另一处陷阱。放大第 44 页的 IF 规则，你会看到相邻两行重复，其中还带着结尾的右括号。对照[附录转录说明](https://github.com/critical-code-studies/ELIZA/blob/9831b35511b59bf9ba0bc9f1a468613a1fbbd12a/sources/DOCTOR.txt#L9-L18)，转录者把六处重行做成了注释。我们把这六行逐处对回扫描件，分别数括号。转录稿去除注释后左右各 444 个，恢复这六行会变成左边 454 个、右边 460 个。配平只能排除一类抄写错误，MY 的分数从 2 换成 5 时，括号数完全不变。

## 程序需要记住什么 {#which-memory}

[图 1](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=3)里，一个词下面有好几条分解规则。继续往下，每条分解规则又接着好几种回复。程序可以在某一条规则旁记下上次用了第几种，下次再遇到它就往后走一步。存一个编号足以改变答法，想把早先说过的事带回来，还要另存内容。

读第 41 页的 MEMORY 段。特定关键词居首时，程序还可以把输入加工成一句以后能用的话，排在已有记录的后面。这轮仍照常处理。后来遇到没有关键词的输入，计数器又到了指定状态，手里还有记录，它才会取最早的一条来回应，并把这条移走。开头对话里那次回提，就有了可检查的解释。

**哪一个版本的计数器？** 论文只说需要某个计数状态，并用随机选择描述记忆模板的选择。[留存的 1965b 程序](https://github.com/critical-code-studies/ELIZA/blob/9831b35511b59bf9ba0bc9f1a468613a1fbbd12a/sources/ELIZA-1965b.mad#L249-L325)给出了更具体的另一份实现。LIMIT 从 1 开始，每轮先加 1，到 5 回到 1。检查取出条件时比较的是 4。写入时用输入表末项的散列来选模板，散列可以理解成一套把内容算成小编号的固定办法。[版本整理者](https://findingeliza.org/versions.html)还标明这份留存版本缺少 NEWKEY。不能把它的计数办法和 1966 年的候选处理拼在一起，再说运行过原机。

## 哪一种证据能说明程序学过 {#what-changed}

在[第 42–43 页的讨论](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf#page=7)里，作者追问人会给回答添上多少自己的解释，又把持续交谈与根据所述事实正确推论分开。回到胸牌，第三张纸条让程序能重提它。假如你后来又说胸牌已经修好了，程序还能否判断哪条记录仍然有效？这需要另外出题。

对照现代系统时，先分开查三处。换问法可以查回复编号，重提旧事可以查保存的记录，声称“训练过”则要查训练数据、目标和参数怎样更新。[一个参数的训练](/zh-cn/labs/one-parameter)能看到一次更新。[早期 GPT 的三个阶段](/zh-cn/models/gpt-early)会遇到固定参数、只在输入中换示例的情况。[第十五编的任务状态](/zh-cn/course/15-applications/task-state-and-memory)还要面对更正和撤回。单凭一句流畅的回答，分不出这些途径。

<details>
<summary>把 MY 放到 LIKE 前面，全部排序的错误还看得出来吗？</summary>

可以。只看候选顺序，先读到 MY，接下来 LIKE 创下新高，插到它前面。最后 IF 到来时没有超过 LIKE，排到末尾。仍是 LIKE、MY、IF。若 LIKE 不能使用，论文写法先取 MY，全部排序先取 IF。改成先读 IF 再读 LIKE 最后读 MY，两种方法在 LIKE 退出后都选 IF。

</details>

<details>
<summary>某条规则轮流给出三种回复，第四次又回到第一句。能由此断定系统没用模型吗？</summary>

也不能。这个规律与轮换编号一致，应用仍可能在别的步骤调用模型。先清空轮换记录再重复输入，检查本轮的执行记录和模型请求。实验里能够排除模型调用，是因为可以逐行核对那份只处理三句输入的程序。

</details>

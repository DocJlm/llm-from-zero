---
id: course-python-variables-branches-loops
title: 变量、条件与循环：让程序按步骤做事
description: 用中文学习助手的练习记录，从一条成绩写到多条统计，学会值与变量、条件分支、列表和循环，并亲手检查边界情况。
kind: course
part: 第二编 · 电脑与 Python
order: 203
prerequisites:
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: ./python-install-environments
related:
  - course-files-paths-terminal
  - course-model-parameters-training
  - course-python-functions-dictionaries
  - course-baselines-values-advantages
goals:
  - 分清文字、数字和布尔值，以及赋值与比较
  - 按程序执行顺序追踪变量的值
  - 使用条件分支给练习记录分类
  - 使用列表、索引和循环统计多条记录
  - 检查空列表、边界数值和输入类型错误
sources:
  - title: Python 序列类型的 range 与负步长
    url: https://docs.python.org/3.13/library/stdtypes.html#ranges
    version: Python 3.13 文档，2026-12-27 核对负步长和空范围
  - title: Python 内置函数 reversed
    url: https://docs.python.org/3.13/library/functions.html#reversed
    version: Python 3.13 文档，2026-12-27 核对倒序迭代
  - title: Python 教程 — 非正式介绍
    url: https://docs.python.org/3/tutorial/introduction.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python 教程 — 流程控制
    url: https://docs.python.org/3/tutorial/controlflow.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python 内置函数 input、int、len
    url: https://docs.python.org/3/library/functions.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python 教程 — 错误与异常
    url: https://docs.python.org/3/tutorial/errors.html
    version: Python 3.14 文档，2026-09-19 核查
---

<script setup>
import ReverseRecords from '../../../.vitepress/theme/components/ReverseRecords.vue'
</script>

# 变量、条件与循环：让程序按步骤做事

学习助手留下一条练习记录：“小林做了十道题，答对八道。”现在想让程序显示这条记录，判断是否达到“至少答对八道”的练习目标。等记录多了，再算一共答对多少道、几次达标。

这里暂时不用大模型。记录是我们给定的，判断规则也是我们写的。先把这些确定的步骤写清楚，之后才能看懂读取数据、计算损失和训练模型的代码。

本章只使用 Python 自带功能，不需要安装额外的包。继续使用上一章的 `llm-study` 目录和 `.venv` 环境。

## 先让一条记录显示出来

在 `llm-study` 中新建 `practice_record.py`，保存下面的代码：

```python
learner = "小林"
question_count = 10
correct = 8

print(learner, "做了", question_count, "道题，答对", correct, "道。")
```

Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe practice_record.py
```

macOS / Linux：

```bash
./.venv/bin/python practice_record.py
```

预期显示：

```text
小林 做了 10 道题，答对 8 道。
```

`print` 可以接收多个内容，内容之间用逗号分开。它默认在相邻内容之间加一个空格，所以这里中文句子中会有空格。这是显示格式，不影响记录里的数字。

本章后面的短例子，可以分别替换 `practice_record.py` 的全部内容再运行；不要把所有例子不加区分地接在同一个文件后面。最后会给出一份完整的统计程序。

## 给值起一个名字

看这一行：

```python
correct = 8
```

右边是值 `8`，左边是我们取的名字 `correct`。这条**赋值语句**让名字指向这个值。以后写 `correct`，程序就能找到当前这个名字对应的值。

这样的名字通常叫**变量**。`correct` 在本例里表示答对的题数，`question_count` 表示总题数，`learner` 表示学习者。名字是给读代码的人看的；Python 不会因为变量叫 `correct`，就自动检查它真的是正确答案数。

本书优先用小写英文和下划线起名字。名字不能以数字开头，不能包含空格，也不能使用 `if`、`for` 等已经有语法用途的词。大小写有区别，`correct` 与 `Correct` 是两个名字。也尽量别给自己的变量起 `print`、`input`、`list` 这样的名字，以免遮住已有功能。

Python 通常从上到下执行这些语句。在给名字赋值之前使用它，会出现 `NameError`，意思是程序还不知道这个名字代表什么。

## “8”和 8，看起来像，用起来不同

记录里的信息有不同类型：

| 例子 | 类型名称 | 在本例中的用途 |
|---|---|---|
| `"小林"`、`"8"` | 字符串，`str` | 表示文字；带引号的数字也是文字 |
| `8`、`0`、`-1` | 整数，`int` | 计数；能做整数加减乘法 |
| `0.8`、`12.5` | 浮点数，`float` | 表示比例或带小数的数值 |
| `True`、`False` | 布尔值，`bool` | 表示一个判断成立或不成立 |

**字符串**就是一段文字，可以用英文单引号或双引号括起来；`"小林"` 与 `'小林'` 表示相同内容。布尔值的首字母必须大写，`"False"` 则是五个字母组成的字符串，不是布尔值 `False`。

运行下面的代码：

```python
print(8 + 1)
print("8" + "1")
print(8 / 10)
```

预期是：

```text
9
81
0.8
```

第一行做数字加法，第二行把两段文字接起来，第三行做除法。`+` 的含义取决于操作对象；Python 不会自动替你决定 `"8"` 应该当文字还是数字。

`print("8" + 1)` 会产生 `TypeError`，因为不能直接用这种加法把字符串与整数相加。若只是想显示两者，可以写 `print("答对", 8)`，让 `print` 分别处理各项；若要算数，应先把数字文字转换成数字。

本章的比例只是给定题数的计算。浮点数只能近似表示许多小数，例如计算 `0.1 + 0.2` 时不一定显示恰好 `0.3`。题数继续用整数，避免把近似小数拿来当精确计数。

## 赋值不是一道永久成立的等式

假如更正了一道题，现在答对九道：

```python
correct = 8
correct = correct + 1
print(correct)
```

输出是 `9`。中间那一行的顺序是：先读出右边旧的 `correct`，算出 `8 + 1`，再让左边的 `correct` 对应新值 `9`。它不是数学里要求“某个数等于自己加一”的等式。

再看这个容易猜错的例子：

```python
correct = 8
remaining = 10 - correct
correct = 9
print(remaining)
```

结果仍是 `2`。第二行执行时就已经算出了 `remaining` 的值；第三行修改 `correct`，不会自动重新执行第二行。若希望更新剩余题数，要再执行一次 `remaining = 10 - correct`。

以后看训练代码中的“旧参数减去学习率乘梯度”，也需要按这样的执行顺序理解。

## 比较会得到一个布尔值

目标是至少答对八道：

```python
correct = 8
target = 8
met_target = correct >= target
print(met_target)
```

预期输出 `True`。`>=` 表示“大于或等于”，所以刚好八道也达标。换成 `>`，刚好八道就不会满足条件。

| 比较符号 | 例子 | 结果 |
|---|---|---|
| `==`，是否相等 | `8 == 8` | `True` |
| `!=`，是否不相等 | `8 != 8` | `False` |
| `>`，大于 | `8 > 8` | `False` |
| `>=`，大于或等于 | `8 >= 8` | `True` |
| `<`，小于 | `6 < 8` | `True` |
| `<=`，小于或等于 | `10 <= 10` | `True` |

一个等号 `=` 用来赋值；两个等号 `==` 用来比较。`correct = 8` 会改变变量，`correct == 8` 只计算判断结果。也别用 `is` 代替数值相等比较，本章判断数字相等使用 `==`。

`met_target` 和前面的 `remaining` 一样，记录的是赋值时算出的结果。后面若改变 `correct`，需要重新比较，`met_target` 才会更新。

## 根据结果选择一段代码

只显示 `True` 不够直观，我们希望给出一条提示：

```python
correct = 8
target = 8

if correct >= target:
    print("本次达到练习目标。")
else:
    print("先复习错题，再做一次。")

print("本条记录处理完毕。")
```

`if` 后面是条件，结尾有英文冒号 `:`。条件成立，执行它下面缩进的代码；否则执行 `else` 下面缩进的代码。预期输出：

```text
本次达到练习目标。
本条记录处理完毕。
```

注意最后一行没有缩进，所以它不属于任何一个分支。不论答对几道，程序经过分支后都会执行它。

Python 使用**缩进**划分代码属于哪一层。这里统一缩进四个空格。同一层应对齐，避免混用 Tab 和空格。缩进不只是为了好看；把最后一行缩进到 `else` 下，它就只会在未达标时打印。

### 结果不止两种

我们把“全对”单独列出来：

```python
correct = 10
question_count = 10
target = 8

if correct == question_count:
    print("本次全对。")
elif correct >= target:
    print("本次达标，剩下的错题可以再看一遍。")
else:
    print("先复习错题，再做一次。")
```

`elif` 可以理解成“前面的条件没成立，再检查这个条件”。这条 `if / elif / else` 链只会选中其中一个分支。全对时虽然也满足“至少八道”，但第一个分支已经成立，后面的分支就跳过。

顺序很重要。若把 `correct >= target` 放在最前面，十道全对也会先进入“达标”分支，后面的“全对”分支就轮不到它。连续写两个独立 `if` 又不同：两个条件可以都成立，两个分支也就都执行。

### 输入范围也要检查

总共十道题，却记录答对十一道，程序应该提醒数据有问题。在 Python 中，`or` 表示两个条件至少有一个成立，`and` 表示两个都成立，`not` 将真假取反。

```python
correct = 11
question_count = 10

if correct < 0 or correct > question_count:
    print("答对题数应在 0 到 10 之间。")
else:
    print("题数在允许的范围内。")
```

等于 0 和等于 10 都是有效记录，所以这里使用严格的 `<` 和 `>`。也可以把有效条件写成 `correct >= 0 and correct <= question_count`。检查“是否无效”与检查“是否有效”都可以，分支中的提示要与条件一致。

本章的数字题数由我们按整数提供。这个范围检查只检查大小，不会把一个小数自动变成合法整数。

## 让使用者输入，而不是每次改源码

保存并运行下面的短程序：

```python
raw = input("本次答对几道？请输入 0 到 10 的整数：")
correct = int(raw)
print("再答对一道后是", correct + 1, "道。")
```

程序会停下来等你输入。在终端输入 `8`，再按 Enter，它会显示“再答对一道后是 9 道”。这只是演示转换和加法，还没有检查“再答对一道”是否超过总题数。

`input` 返回的始终是**字符串**。即使键盘输入的是数字 8，`raw` 得到的也是 `"8"`。`int(raw)` 明确要求把这段整数文字转换成整数，之后才能用 `correct + 1` 做数值加法。[input 和 int 的官方说明](https://docs.python.org/3/library/functions.html)分别定义了输入和转换行为。

如果输入 `八`、`8.5` 或直接按 Enter，`int` 无法按这里的规则转换，会抛出 `ValueError` 并停止程序。输入 `11` 则能成功转换成整数，只是超出了题数范围。**能转换与符合业务范围是两项检查。**

不要为了让 `8.5` 也能通过，就先转小数再强行转整数。那会把错误输入悄悄改成另一个数字。整数题数应明确要求整数。

::: details 让输错时也有一句能读懂的提示
下面是一份可直接运行的版本。`try` 先尝试转换；如果发生指定的 `ValueError`，就执行 `except` 下的提示；转换成功时执行最后的 `else`。这个 `else` 与 `try` 对齐，属于异常处理，不属于里面的 `if`。

```python
raw = input("本次答对几道？请输入 0 到 10 的整数：")

try:
    correct = int(raw)
except ValueError:
    print("没能读成整数，请重新运行并输入例如 8 这样的数字。")
else:
    if correct < 0 or correct > 10:
        print("题数超出范围，应在 0 到 10 之间。")
    else:
        print("记录成功，本次答对", correct, "道。")
```

这个版本只处理一次输入，不会自动重新提问。分别输入 `8`、`0`、`10`、`11`、`八`，检查自己是否能预测它走哪条分支。这里仅捕获已知的转换错误，没有把程序中所有错误都吞掉。
:::

### 输错了，能在原地再试一次吗？ {#retry-score}

刚才输入“八”，程序提示重新运行。现在想让它再问一次，答对题数填对就停，连试三次都填错也停。这里的“三次”包括第一次。

先猜两组结果。小林依次输入 `八`、`11`、`0`，第三次能不能计入？小周第一次就输入 `8`，还要不要再按两次回车？

把下面的代码保存为 `retry_score.py`，仍在 `llm-study` 运行。Windows 用 `.\.venv\Scripts\python.exe retry_score.py`，macOS 或 Linux 用 `./.venv/bin/python retry_score.py`。

```python
attempts = 0
accepted = False

while attempts < 3:
    attempts = attempts + 1
    print("第", attempts, "次")
    raw = input("答对几道？")
    try:
        correct = int(raw)
    except ValueError:
        print("请填整数。")
    else:
        if 0 <= correct <= 10:
            accepted = True
            print("已接受", correct, "道。")
            break
        print("题数应在 0 到 10 之间。")

if not accepted:
    print("三次都没填对，没有成绩。")
```

`while` 后面写的是**要不要再做一轮**的条件。每轮开始前都检查一次。小林的过程可以在纸上排成三行。

| 轮前的 attempts | 还能开始吗 | 这次输入 | 发生了什么 |
|---:|---|---|---|
| 0 | 0 小于 3 | 八 | 次数加到 1，转换失败 |
| 1 | 1 小于 3 | 11 | 次数加到 2，整数超出范围 |
| 2 | 2 小于 3 | 0 | 次数加到 3，接受零分，立即离开循环 |

`0 <= correct <= 10` 同时检查上下界，两个端点都包括。条件成立就把 `accepted` 改成 `True`。`break` 让程序立刻离开这一层循环，跳到最后那个没有缩进的 `if`。小周第一次就填对，所以只问一次。[Python 的循环说明](https://docs.python.org/3.14/tutorial/controlflow.html#break-and-continue-statements)里还能看到循环套循环时会退出哪一层。

::: details 如果第三次也填 11，程序靠哪一行停下？
这次没有执行 `break`。第三轮结束再回到 `while`，此时 `3 < 3` 为假。程序不会询问第四次，最后显示“三次都没填对，没有成绩。”。对照小林的结果，没收到有效成绩与确实答对 0 道要分开记。

试着在纸上把次数加一那行移到转换成功后的 `else` 里。一直输入“八”，计数就一直停在 0。原程序把这一步放在转换前，让每次提交都占一次机会。若你改代码时碰到程序不停提问，可以按 Ctrl+C 中断，再检查哪条路漏掉了计数。
:::

## 四条记录，用列表放在一起

现在有四次练习，每次都是十道题，依次答对 8、10、6、0 道。用一个**列表**保存这四个整数：

```python
records = [8, 10, 6, 0]
print(records)
print(len(records))
print(records[0])
print(records[3])
```

预期输出：

```text
[8, 10, 6, 0]
4
8
0
```

方括号 `[]` 和其中的逗号把这些值组织成一个有顺序的列表。`len(records)` 得到元素数量，本例是 4。

`records[0]` 取第一个元素。方括号中的位置编号叫**索引**，从 0 开始：

| 人说的顺序 | 索引 | 答对题数 |
|---|---:|---:|
| 第一次 | 0 | 8 |
| 第二次 | 1 | 10 |
| 第三次 | 2 | 6 |
| 第四次 | 3 | 0 |

最后一个有效的非负索引是“元素数量减一”。`records[4]` 会产生 `IndexError`，因为这里没有第五条记录。空列表写成 `[]`，长度为 0，连索引 0 都没有。

列表不是“只允许装整数”的特殊容器。我们选择统一装整数，是为了让后面的统计有明确含义。把文字 `"未完成"` 混进去，数值比较就需要额外处理；本章先保持每项都是整数题数。

## 让相同操作依次处理每条记录

不用分别写四次 `print`，可以使用 `for` 循环：

```python
records = [8, 10, 6, 0]

for correct in records:
    print("本次答对", correct, "道。")

print("全部记录显示完毕。")
```

刚才收键盘输入时，事先不知道第几次会填对，用 `while` 反复检查条件。现在四条记录已经在列表里，想逐条读完，可以交给 `for`。

`for correct in records` 的意思是：从列表依次取一个元素，让变量 `correct` 对应这个值，然后执行下面缩进的代码。第一次是 8，第二次是 10，再是 6，最后是 0。四次做完，才执行不缩进的最后一行。

变量名 `correct` 不是 Python 规定的，写成其他合法名字也可以；我们选它是为了说明“每次取出来的是答对题数”。循环并没有修改列表中的四个值。

现在累计答对的总数，并数一数几次达标：

```python
records = [8, 10, 6, 0]
target = 8
total_correct = 0
met_count = 0

for correct in records:
    total_correct = total_correct + correct
    if correct >= target:
        met_count = met_count + 1

print("合计答对", total_correct, "道。")
print("达标", met_count, "次。")
```

预期是合计 24 道、达标 2 次。手动跟一下变量的变化：

| 处理到哪条 | 本条 `correct` | 更新后的 `total_correct` | 更新后的 `met_count` |
|---|---:|---:|---:|
| 还没开始 | — | 0 | 0 |
| 第一次 | 8 | 8 | 1 |
| 第二次 | 10 | 18 | 2 |
| 第三次 | 6 | 24 | 2 |
| 第四次 | 0 | 24 | 2 |

处理第四条时，程序把 0 加进 `total_correct`，总数仍是 24。前两条达标时，`met_count` 各加了 1，后两条都让它停在 2。`if` 在循环内部缩进四格，它里面的语句再缩进四格。两层缩进表达了“每条记录都检查一次，符合条件才计数”。

计数器的初始值必须放在循环外。如果把 `total_correct = 0` 写在循环内部，它每次都会先归零，最后只剩最后一条的题数。也不要在循环里一边遍历 `records` 一边随意删改它的成员，那会改变后面要遍历的对象。

## range：需要一串编号时再用它

有时我们需要“做三次”，或者给记录编号，而不是直接遍历已有的值。这时可以用 `range`：

```python
for number in range(3):
    print(number)
```

输出依次为 `0`、`1`、`2`。`range(3)` 从 0 开始，到 3 之前结束，不包括 3。两个参数可以指定起点和终点：

```python
for number in range(1, 4):
    print("第", number, "次练习")
```

这次显示第 1、2、3 次。`range(0)` 一次也不执行；`range(3, 3)` 也是空的。这些边界会直接影响循环次数。[Python 流程控制教程](https://docs.python.org/3/tutorial/controlflow.html)也用这个“包含起点、不包含终点”的约定说明 `range`。

结合索引，可以给四条记录编号：

```python
records = [8, 10, 6, 0]

for index in range(len(records)):
    print("第", index + 1, "次：答对", records[index], "道。")
```

这里 `index` 是 0—3，用来取元素；显示给人看的次数是 `index + 1`，即 1—4。**取列表元素时用索引，显示序号时才加一。**如果写成 `range(len(records) + 1)`，会多出索引 4，最终越界。

只需要每条的值时，前面的 `for correct in records` 更直接；需要位置时，再选择带索引的写法。

### 怎样从最后一条读到第一条 {#read-backwards}

小林想先看最近一次练习。四条记录的索引是 0、1、2、3。倒着读时，第一个要取的是 `records[3]`，最后一个要取的是 `records[0]`。

```python
records = [8, 10, 6, 0]
total = 0

for index in range(len(records) - 1, -1, -1):
    total = total + records[index]
    print(index, records[index], total)
```

先看第一行输出 `3 0 0`。读的是索引 3，答对 0 道，合计还是 0。最后一行是 `0 8 24`。

这里的 `range(3, -1, -1)` 有三个数。从 3 开始，**每次减 1，只在当前数大于停止值 −1 时继续**。所以 0 会被取到，−1 不会。中间的 −1 管在哪里停，最后的 −1 管每次走多远。

保留“四条”，点四次“下一步”。接着换成“停在 0 之前”，预测会少算几道。最后把零分放在最前，仍然停在 0 之前。这次合计能告诉你漏了一条吗？

<ReverseRecords />

::: details 合计都是 24，为什么一边少了一次练习？
第一次漏的是索引 0 上的 8 道，结果只剩 16。把零分放到索引 0，再漏掉它，合计恰好还是 24。可是程序只读了三条。每次十道题，按读到的记录算会得到 `24 / 30`，完整记录应当是 `24 / 40`。

再试“从长度开始”。四条记录的长度是 4，拿 4 直接当索引，第一步就会报 `IndexError`。换成空列表，`range(0, 0, -1)` 连第一步都不会走。只用空列表测试，查不出这个错误。
:::

如果只想把现有的索引倒过来，还可以用 `reversed(range(len(records)))`。以后读到[从最后一步往前算分](/zh-cn/course/11-reinforcement/baselines-values-advantages#reverse-advantage)时，还会看到同一种循环。

## 拼成一份能检查边界的统计程序

在 `llm-study` 新建 `practice_summary.py`，保存这份完整代码：

```python
learner = "小林"
question_count = 10
target = 8
records = [8, 10, 6, 0]

valid_count = 0
total_correct = 0
met_count = 0

print(learner, "的练习记录：")

for index in range(len(records)):
    correct = records[index]

    if correct < 0 or correct > question_count:
        print("第", index + 1, "次：题数无效，不计入统计。")
    else:
        valid_count = valid_count + 1
        total_correct = total_correct + correct

        if correct >= target:
            met_count = met_count + 1

        if correct == question_count:
            print("第", index + 1, "次：全对。")
        elif correct >= target:
            print("第", index + 1, "次：达标。")
        else:
            print("第", index + 1, "次：需要复习错题。")

print("有效记录：", valid_count, "次")
print("合计答对：", total_correct, "道")
print("达标记录：", met_count, "次")

if valid_count > 0:
    total_questions = valid_count * question_count
    print("总体答对比例：", total_correct / total_questions)
else:
    print("没有有效记录，暂不计算答对比例。")
```

Windows 执行 `.\.venv\Scripts\python.exe practice_summary.py`；macOS/Linux 执行 `./.venv/bin/python practice_summary.py`。两种命令都在 `llm-study` 目录运行。

对代码中这四条原始记录，预期输出：

```text
小林 的练习记录：
第 1 次：达标。
第 2 次：全对。
第 3 次：需要复习错题。
第 4 次：需要复习错题。
有效记录： 4 次
合计答对： 24 道
达标记录： 2 次
总体答对比例： 0.6
```

四次练习共四十道题，答对二十四道，比例为 `24 / 40 = 0.6`，也就是 60%。它不同于达标记录的比例：两次达标除以四次记录，是 50%。算比例前要先说明分子和分母各数什么。

全对的一次也属于达标，所以达标计数用一个独立 `if`；显示提示则用 `if / elif / else`，避免同一条同时打印“全对”和“达标”。两个判断承担的任务不同。

这个程序的输入约定是：`question_count` 为正整数，`target` 是 0 到总题数之间的整数，`records` 中每项为整数。它能发现题数越界，但没有包办所有数据检查；如果混入字符串或小数，应先修正数据或另外加入类型校验。

### 改几组数据，才知道程序是否完整

每次只改 `records = ...` 这一行，保存后重新运行：

| 记录 | 应有的观察 |
|---|---|
| `[0, 8, 10]` | 0 有效但未达标；8 达标；10 全对且计入达标，共 3 条有效、2 条达标 |
| `[11, -1, 8]` | 前两条无效；只有 8 参与总数和比例，共 1 条有效，比例 0.8 |
| `[]` | 循环执行 0 次；计数保持 0，不做除法 |
| `[11, -1]` | 两条都无效；同样不做除法 |

最后两组都没有有效记录，可以计入分母的题数是 0。程序走进最后的 `else`，直接显示“没有有效记录”，跳过了计算总题数和比例的两行。再试试 `[0]`：这次有一条有效记录，确实做了十道题，比例是 `0 / 10 = 0.0`。

这里的记录只是 Python 代码里的值。改成键盘输入并不会自动把它保存到文件；关闭程序后若要留住新记录，还需要明确的文件写入操作。

## 不运行也能发现的几种错误

| 写法或现象 | 为什么不对 | 怎样检查 |
|---|---|---|
| `if correct = 8:` | 把赋值写进需要条件的位置 | 相等比较使用 `==` |
| `if correct > 8:` 导致八道未达标 | 把“至少八道”写成了“超过八道” | 先列 7、8、9 三个边界输入 |
| `if correct == 8 or 10:` | `10` 本身被当成条件，并不是再次比较 | 写 `correct == 8 or correct == 10` |
| 循环前没给 `total_correct` 赋值 | 第一次相加时名字还不存在 | 累计之前从 0 开始 |
| 输出只有最后一次的题数 | 可能每一轮都把累计值归零 | 将初始化移到循环前 |
| 结果重复输出四遍 | 汇总打印可能仍缩进在循环内 | 看它与 `for` 是否对齐 |
| `records[len(records)]` | 长度比最后一个非负索引大一 | 先确认非空，再使用长度减一 |
| `IndentationError` 或 `TabError` | 缩进层级缺失或不一致 | 用编辑器显示空白，统一四空格 |

Python 在条件中还会将一些值当作真假：数值 0、空字符串、空列表为假，非零数和非空字符串、列表通常为真。因此错误写法 `correct == 8 or 10` 中，非零整数 `10` 总让整个条件为真；`if "False":` 也会进入分支，因为那是一段非空文字。当前练习尽量写出明确的比较，先看清要问的问题。

## 练习：先预测，再运行

**1. 这段代码最后显示什么？为什么不是两个 5？**

```python
correct = 4
saved = correct
correct = correct + 1
print(correct, saved)
```

::: details 参考解答
显示 `5 4`。第二行使 `saved` 对应当时的整数 4。后来给 `correct` 重新赋值为 5，不会把另一个名字也改成 5。这里讨论的是整数赋值；不要把结论直接扩展成“所有对象都被复制了一份”。
:::

**2. 规则是“全对、达到八道、低于八道”，下面的顺序出了什么问题？**

```python
correct = 10

if correct >= 8:
    print("达标")
elif correct == 10:
    print("全对")
else:
    print("需要复习")
```

::: details 参考解答
十道全对先满足第一项，所以只显示“达标”，不会再检查第二项。应把更具体的全对判断放前面：

```python
correct = 10

if correct == 10:
    print("全对")
elif correct >= 8:
    print("达标")
else:
    print("需要复习")
```

这里假定题数已经通过 0—10 的整数检查；不应拿这个分类片段代替输入验证。
:::

**3. 对 `[8, 10, 6, 0]`，不用索引，数出有几次低于目标八道。空列表时又是多少？**

::: details 参考解答

```python
records = [8, 10, 6, 0]
target = 8
review_count = 0

for correct in records:
    if correct < target:
        review_count = review_count + 1

print(review_count)
```

输出 `2`。改成 `records = []` 后循环不执行，输出 `0`。这两组数据都符合题数约定；若可能有负数，必须先像完整程序那样排除无效值，否则负数也会被算作未达标。
:::

**4. `range(1, 4)`、`range(4)`、`range(4, 4)` 各让循环运行几次？**

::: details 参考解答
分别是 3 次、4 次、0 次。第一组产生 1、2、3；第二组产生 0、1、2、3；第三组没有数。可以分别写一个 `for number in ...: print(number)` 核对。终点不包括在内，不要把数字 4 本身当成每种写法的循环次数。
:::

**5. 完整程序改成 `[10, 11, 0, 8]`，有效记录、达标记录、合计答对和总体比例分别是多少？**

::: details 参考解答
11 超出十题范围，不参与统计。有效记录是 10、0、8，共 3 次；达标 2 次；合计 18 道；分母是 `3 × 10 = 30`，比例为 0.6。不能把无效记录的十道题放进分母，却又从分子里排除十一道，否则统计口径不一致。
:::

接着到[函数与字典](./functions-and-dictionaries)，给每条记录加上字段名，并把这段统计写成可以重复调用的功能。也可以回看[一个参数的训练实验](../../labs/one-parameter)：变量保存当前参数，循环重复计算，条件决定何时显示或检查结果。训练会增加模型和梯度这些内容，但程序仍然按明确的步骤执行。

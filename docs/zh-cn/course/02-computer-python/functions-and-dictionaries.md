---
id: course-python-functions-dictionaries
title: 函数与字典：把练习记录整理清楚
description: 给练习记录加上字段名，把统计过程写成可重复调用的函数，分清返回值、局部变量、可变对象和输入校验。
kind: course
part: 第二编 · 电脑与 Python
order: 204
prerequisites:
  - id: course-python-variables-branches-loops
    title: 变量、条件与循环：让程序按步骤做事
    link: ./variables-branches-loops
related:
  - course-python-text-files-json
goals:
  - 用字典描述一条记录，用列表保存多条记录
  - 用切片取出前两条，用集合判断重复，用列表保留首次出现顺序
  - 区分函数的参数、返回值和屏幕输出
  - 读出函数的简短说明，判断用同一组题数重算会改变什么
  - 说明局部变量与修改传入对象的区别
  - 将校验、统计和显示分开，并检查空记录与无效字段
sources:
  - title: Python 表达式与布尔运算
    url: https://docs.python.org/3.13/reference/expressions.html#boolean-operations
    version: Python 3.13，短路求值和返回的操作数
  - title: Python 分数运算
    url: https://docs.python.org/3.13/library/fractions.html
    version: Python 3.13，整数对、十进制字符串和浮点数三种构造方式
  - title: Python 教程与文档字符串
    url: https://docs.python.org/3.13/tutorial/controlflow.html#documentation-strings
    version: Python 3.13，定义函数与文档字符串两节
  - title: Python 函数式编程指南
    url: https://docs.python.org/3.13/howto/functional.html#introduction
    version: Python 3.13，引言中的输入、结果与副作用
  - title: Python FAQ — 嵌套列表的共享引用
    url: https://docs.python.org/3.12/faq/programming.html#how-do-i-create-a-multidimensional-list
    version: Python 3.12 文档，与本节独立切片和共享容器例题对照
  - title: Python 教程 — 定义函数与默认参数
    url: https://docs.python.org/3/tutorial/controlflow.html#defining-functions
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python 教程 — 列表与字典
    url: https://docs.python.org/3/tutorial/datastructures.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python 教程 — 错误和异常
    url: https://docs.python.org/3/tutorial/errors.html
    version: Python 3.14 文档，2026-09-19 核查
---

# 函数与字典：把练习记录整理清楚

上一章用 `[8, 10, 6, 0]` 保存四次答对的题数。这在“每次十题、同一个学习者”的时候够用。现在多了一次五题的小练习，还想分清是谁做的，单靠一串数字就不方便了。

我们先给数据加上字段名，再把统计代码整理成一个函数。最后留下两个文件：`practice_tools.py` 保存可以复用的功能，`use_practice_tools.py` 给出数据并显示结果。仍然只用 Python 自带功能。

前面的短例子可以分别保存到 `llm-study/functions_demo.py`，每次替换全部内容再运行。Windows 用 `.\.venv\Scripts\python.exe functions_demo.py`，macOS/Linux 用 `./.venv/bin/python functions_demo.py`。后面明确给出其他文件名时，再按对应名字保存，不把所有例子拼成一份程序。

## 一条记录里，不同数字要有不同名字

先看这条记录：

```python
record = {
    "id": "r001",
    "learner": "小林",
    "question_count": 10,
    "correct": 8,
}

print(record["learner"])
print(record["correct"])
```

预期输出是 `小林` 和 `8`，各占一行。

花括号 `{}` 表示这里创建了一个**字典**，类型名为 `dict`。每个冒号左边是**键**，右边是对应的**值**；不同键值对之间用逗号分开。`"correct": 8` 表示键 `"correct"` 对应值 `8`。

这四个字段的约定是：

| 字段 | 本书这个练习里的含义 |
|---|---|
| `id` | 记录编号，在一组记录里必须唯一 |
| `learner` | 学习者姓名或代号 |
| `question_count` | 这一次共有多少道题，必须是正整数 |
| `correct` | 这一次答对多少道，必须是 0 到总题数之间的整数 |

这些字段名是我们为项目约定的，Python 没有内置“练习记录”这种含义。程序、数据文件和后面的校验函数必须使用同一套拼写。

列表用索引找元素，例如 `records[0]`；这个字典用键找值，例如 `record["correct"]`。字典里的 `record[0]` 会查找整数键 `0`，不是“取第一个字段”。本项目统一使用字符串键，便于之后保存成 JSON。

## 读取、修改与缺失字段

字典可以原地更新：

```python
record = {"id": "r001", "correct": 8}

record["correct"] = 9
record["note"] = "重新核对后多对一道。"
print(record["correct"])
print(record["note"])
```

给已有键赋值会替换原值，给新键赋值会增加字段。一个字典中，同一个键只保留一个对应值；不能靠重复写两个 `"correct"` 保存两次成绩，后写的会覆盖前面的。

如果没有 `"note"` 这个键，直接读 `record["note"]` 会报 `KeyError`。对于可有可无的字段，可以这样处理：

```python
record = {"id": "r001", "correct": 8}

print("note" in record)
print(record.get("note", "还没有备注"))
print("note" in record)
```

预期依次为 `False`、`还没有备注`、`False`。`in` 检查键是否存在，`get` 读取对应值；键不存在时返回给定的默认值。**读取默认值不会把这个键补进字典。**

不要把 `record.get("correct", 0)` 当成所有场景都合适的补救。没有记录答对题数，与确实答对零道，意思不同。本章会把 `correct` 设为必填字段，缺失时明确报错。

如果已有 `"note": None`，`get` 会返回已有的 `None`，而不是默认文字。`None` 是 Python 表示“没有具体值”的特殊值，它与零、空字符串、`False` 都不同。

遍历所有键和值，可以写：

```python
record = {"id": "r001", "correct": 8}

for key, value in record.items():
    print(key, "对应", value)
```

`items()` 每次提供一对键和值；`key, value` 把这两个内容分别取出来。当前 Python 的字典保留插入顺序，但我们的统计根据字段名读取，不应要求 `correct` 必须排在第几位。[字典的官方教程](https://docs.python.org/3/tutorial/datastructures.html#dictionaries)进一步说明了键值查询和遍历。

### 哪个数字是答对数？ {#field-order}

收到两份记录，先别看打印顺序。试着猜猜最后两行分别会得到什么。

~~~python
first = {"correct": 8, "question_count": 10}
second = {"question_count": 10, "correct": 8}

print(first == second)
print(list(first.values()))
print(list(second.values()))
~~~

`values()` 按字典的键顺序提供对应的值。`list(...)` 把它们逐个放进列表。两份记录的键值配对相同，所以第一行是 `True`。后面分别是 `[8, 10]` 和 `[10, 8]`。

如果你把第一个数当答对数、第二个数当题数，第二条就会读成“8 题答对了 10 题”。用字段名取数，两条都能读对。

现在按字段名取值。下面把两份记录也放进来，单独保存运行即可。

~~~python
first = {"correct": 8, "question_count": 10}
second = {"question_count": 10, "correct": 8}

for row in [first, second]:
    print(row["correct"] / row["question_count"])
~~~

两行都是 `0.8`。Python 从 3.7 起保证字典按插入顺序遍历。给已有的键换一个值，位置不变。删掉再加回来，它就到了末尾。[字典的顺序规则](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict)解释了这两种操作。以后把一条记录变成模型输入，也要先约定每个位置放哪个字段。

### 一道也没答对，为什么屏幕上写着“未填”？ {#zero-or-missing}

小林做了十道题，一道也没答对。小周还没有交练习。老师要知道谁需要讲解错题。假如两人名下都写着“未填”，老师就找不到小林了。

先运行这段只负责显示的代码。为了看清区别，先从记录里取出答对数，存在 `score` 里。

~~~python
record = {"learner": "小林", "correct": 0}
score = record.get("correct")
print(score or "未填")
~~~

屏幕上会出现 `未填`。这里的 `or` 先看左边。在需要判断真假的地方，数字 0 和 `None` 都算假，所以两者都会让 Python 去取右边的文字。如果左边是 8，Python 就直接把 8 交给 `print`，跳过右边。这种只在有需要时才算下一项的做法叫**短路求值**。

想保留零分，先明确哪种情况要显示“未填”。这张临时名单把没有 `correct` 字段和已经填了 `None` 都当作还没有成绩。把刚才那行打印改成一次明确的判断。

~~~python
for record in [{"correct": 0}, {}, {"correct": None}, {"correct": 8}]:
    score = record.get("correct")
    if score is None:
        print("未填")
    else:
        print(score)
~~~

预期四行依次是 `0`、`未填`、`未填`、`8`。如果还要分清中间两条，就在取值前检查 `"correct" in record`。后面的正式统计要求每条记录都通过校验，不能把未填的成绩混进去。

<details class="check-question">
<summary>把 0 改成带引号的 "0"，原来那行代码会显示什么？</summary>

会显示 `0`。这次传给打印的是一段非空文字，判断时算真。去掉引号，才是整数零。两次显示得很像，实际类型可以用 `print(type(score))` 区分。改成字符串会让后面的题数校验失败。

到了[检索评测的四道题](/zh-cn/course/15-applications/retrieval-answer-evaluation#recall-denominator)，你还会同时看到数字零、文字里的零和空值。漏掉一个零，平均分就会变。

</details>

## 多条记录仍然放进列表

列表中的每个元素，现在是一整个字典：

```python
records = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小林", "question_count": 10, "correct": 10},
]

records.append(
    {"id": "r003", "learner": "小林", "question_count": 10, "correct": 6}
)

print(len(records))
print(records[0]["correct"])
```

输出为 `3` 和 `8`。`append` 在列表末尾加一个元素；换行只是为了看得清楚，括号里的整条字典是添加的对象。

`records[0]["correct"]` 可以拆成两步：先从列表取第一条字典，再从字典取 `correct` 字段。不要把这两种方括号混成一种“按位置查找”。

有些操作会改变对象，有些会产生新结果：

| 操作 | 发生什么 | 返回什么 |
|---|---|---|
| `records.append(record)` | 在原列表末尾加入一条 | `None` |
| `records.pop()` | 从原列表取走最后一条；空列表会报错 | 取走的那条记录 |
| `record.pop("note", None)` | 若有备注字段，就从原字典删除 | 原值，或键不存在时给定的 `None` |
| `record.copy()` | 创建一个新的外层字典 | 新字典 |

所以不要写 `records = records.append(record)`。右边的操作虽然成功添加了记录，返回值却是 `None`；赋值后，名字 `records` 就不再指向原来的列表了。

### 记录编号重复时，怎样保留第一次出现的位置？ {#ordered-record-ids}

假设读到的三个编号依次是 `r003`、`r001`、`r003`。你想回答两个问题：前两条是什么？按第一次出现的顺序，一共见过哪些编号？

```python
ids = ["r003", "r001", "r003"]
first_two = ids[0:2]
seen = set()
ordered = []

for record_id in ids:
    if record_id not in seen:
        seen.add(record_id)
        ordered.append(record_id)

print(first_two)
print(ordered)
print(len(ids), len(seen))
```

`ids[0:2]` 叫**切片**，取索引 0、1 的元素，在索引 2 之前停下。第一行输出是 `['r003', 'r001']`。第二行输出碰巧与第一行相同，但理由不同：循环检查了全部三条，第二次遇见 `r003` 时已经见过，便跳过了它。第三行输出 `3 2`，分别是记录条数和不同编号数。

只把输入改成 `ids = ["r003", "r003", "r001"]`，再猜一次。切片拿到前两个 `r003`，去重后却是 `['r003', 'r001']`。现在能看出取前两条和取首次出现的编号有什么不同了。

`set()` 创建空**集合**，`in` 检查是否已收录，`add` 收录一个元素。集合适合查是否见过同一编号；直接遍历集合时，Python 不保证按第一次出现的顺序输出。这里另用列表保存所需顺序。若编号相同的两条原记录内容有差异，还要保留两条原记录供核查，不能仅凭去重后的编号决定采用哪条。[Python 教程的集合一节](https://docs.python.org/3.12/tutorial/datastructures.html#sets)

<details>
<summary>给周一的清单加一道题，为什么周二也多了一道？</summary>

```python
two_days = [[]] * 2
two_days[0].append("r003")
print(two_days)

separate = [[], []]
separate[0].append("r003")
print(separate)
```

第一行输出 `[['r003'], ['r003']]`。`[[]] * 2` 先创建一个内层空列表，再把指向它的引用放两次。第二行输出 `[['r003'], []]`，因为 `[[], []]` 创建了两个不同的内层列表。类似地，`ids[0:2]` 创建新的外层列表；如果切出的元素本身也是列表，只复制外层仍会共享内层对象。后面用[对象与副本](./classes-and-objects)处理包含多层数据的记录。[Python FAQ 的嵌套列表示例](https://docs.python.org/3.12/faq/programming.html#how-do-i-create-a-multidimensional-list)

</details>

### 同一个人做了两次，为什么只剩一次成绩？ {#group-attempts}

小林第一次答对 8 道，第二次答对 10 道。你想按姓名查成绩。先别运行，猜一下这个程序会打印几个分数。

```python
records = [
    {"id": "r001", "learner": "小林", "correct": 8},
    {"id": "r002", "learner": "小林", "correct": 10},
]

by_name = {}
for record in records:
    name = record["learner"]
    by_name[name] = record["correct"]

print(by_name["小林"])
```

只会打印 `10`。第二次写入时，字典里已经有“小林”这个键，原来的 `8` 就被替换了。原列表里的两条记录仍在。把上面两条记录交换位置再跑一次，屏幕上就只剩 `8`。程序保留的是**最后读到的值**，它甚至没有比较过分数。

<details>
<summary>怎样用一个名字查到两次记录？</summary>

保留上面的 `records` 列表，把从 `by_name = {}` 开始的部分换成下面这几行。

```python
by_name = {}
for record in records:
    name = record["learner"]
    if name not in by_name:
        by_name[name] = []
    by_name[name].append(record)

for record in by_name["小林"]:
    print(record["id"], record["correct"])
```

按原顺序运行，两行分别是 `r001 8` 和 `r002 10`。第一次遇到小林时，先给他一个空列表。第二次遇到他时，跳过建列表那一行，接着往已有列表里放。试着把 `append` 那一行再向右缩进四个空格，让它归到 `if` 里面。这次会漏掉哪一条？

只剩第一条。第二次条件不成立，追加也被跳过了。

</details>

这个小例子只有一个叫小林的人。遇到重名同学，要给每个人一个学员编号。**按人查**时，一个学员编号可以对应多次练习。**按次查**时，同一个记录编号又出现了，就先停下来核对。后面写校验函数时会用到这条约定。

同样的问题还会出现在训练记录中。学到[第 1706 课的设备用量表](/zh-cn/course/17-independent-research/linking-results-runs-and-resources#allocation-keys)时，可以再看一次分组字段选错的代价。

## 不想抄第二遍，就给这段计算取个名字

比如两次都需要算还差多少题：

```python
def remaining_questions(correct, question_count):
    remaining = question_count - correct
    return remaining


first = remaining_questions(8, 10)
second = remaining_questions(4, 5)
print(first, second)
```

预期输出 `2 1`。`def` 开始定义一个**函数**，其后是函数名、括号和冒号。下面缩进的语句是函数体。定义时先把这些操作记下来，执行到函数调用时才运行它们。

括号里的 `correct` 和 `question_count` 是函数的**参数**。调用 `remaining_questions(8, 10)` 时，8 对应 `correct`，10 对应 `question_count`。这些是程序函数的输入，不是模型训练中调整的权重。

`return` 把计算结果交还给调用方，并结束这一次函数调用。外面的 `first` 接住返回的 2，`second` 接住另一次返回的 1。两个结果可以继续参与计算，或者以后保存进文件。

### 同一组题数再算一次，会改变什么？ {#repeat-calculation}

把刚才的函数交给另一位同学。他看到两个整数参数，怎样知道返回的 2 指什么？可以把一句说明放在函数体的第一行，再按名字传入参数。

```python
def remaining_questions(correct, question_count):
    """返回这次练习离全对还差的题数。"""
    return question_count - correct


print(remaining_questions.__doc__)
print(remaining_questions(question_count=10, correct=8))
```

第一行输出“返回这次练习离全对还差的题数。”，第二行输出 `2`。函数体开头的字符串叫**文档字符串**（docstring）。通常运行 Python 时，用函数名加 `.__doc__` 就能读取它，两边各有两个下划线。`correct=8` 这种写法按参数名传值。漏掉必填参数或给同一个参数传两遍，都会引起 `TypeError`。[Python 教程的文档字符串](https://docs.python.org/3.13/tutorial/controlflow.html#documentation-strings)

试着连续调用两次 `remaining_questions(8, 10)`。两次都得到 2，调用本身也没有打印、改动原记录或写文件。这里能从函数体看出，结果完全取决于传入的两个整数。这种计算叫**纯函数**。调用外面的 `print` 负责把结果送到屏幕，函数里只需做减法。[Python 函数式编程指南的引言](https://docs.python.org/3.13/howto/functional.html#introduction)

<details>
<summary>如果在 return 前加一行打印，两次都返回 2，还算纯函数吗？</summary>

在 `return` 前加上同样缩进的 `print("正在计算")`，再调用两次。每次的返回值仍然是 2，屏幕上却多出两行文字。调用对外界造成的这种变化叫**副作用**。想让同一份计算既能给终端用、又能给网页用，可以让调用方决定在哪里显示结果。

</details>

### print 和 return 做的事不同

下面这段故意只打印，没有返回计算结果：

```python
def show_remaining(correct, question_count):
    print(question_count - correct)


answer = show_remaining(8, 10)
print("接到的返回值：", answer)
```

预期输出：

```text
2
接到的返回值： None
```

函数正常结束但没有执行带结果的 `return`，就返回 `None`。看见屏幕上有 2，不等于变量 `answer` 得到了 2。

本章的统计函数只返回数据。调用它的程序再决定是显示中文报告，还是把数据交给其他功能。这样同一份统计不会被固定的打印格式限制。

## 函数里的名字，通常只在这次调用中使用

```python
remaining = 100


def remaining_questions(correct, question_count):
    remaining = question_count - correct
    return remaining


print(remaining_questions(8, 10))
print(remaining)
```

输出为 `2` 和 `100`。函数内部的 `remaining` 是**局部变量**，与外面的同名变量不是同一次赋值。每次调用各自使用自己的局部名字。

这不代表函数接到的所有东西都会自动复制。整数重新赋值和修改列表、字典，是两种不同操作：

```python
def correct_one_more(record):
    record["correct"] = record["correct"] + 1


original = {"correct": 8}
correct_one_more(original)
print(original["correct"])
```

这次输出 9。调用时，里面的 `record` 和外面的 `original` 指向同一个字典；修改字典内容，外面也能看见。局部名字并没有隔离那个对象。

如果统计函数只需要读取记录，就避免在内部顺手改写题数、补字段或重排原列表。需要修正数据时，把修正规则作为单独操作写清楚。

::: details copy 只复制到哪一层
下面的列表副本有自己的外层列表，但里面仍然装着同一个字典：

```python
records = [{"correct": 8}]
copied = records.copy()
copied[0]["correct"] = 9
print(records[0]["correct"])
```

输出 9。这叫**浅复制**。同理，`record.copy()` 可以隔开外层字段的增删替换，但如果字段值还是列表或字典，里面的对象仍可能共享。不要仅凭调用了 `copy`，就认定整份嵌套数据完全独立。
:::

## 默认参数给出常用设置

上一章每次都是十题，直接比较“是否答对八道”。现在题量可以不同，我们把目标改成“答对比例至少 0.8”：八道对十道达标，四道对五道也达标。

```python
def meets_target(correct, question_count, target_rate=0.8):
    return correct / question_count >= target_rate


print(meets_target(8, 10))
print(meets_target(8, 10, target_rate=0.9))
```

输出为 `True` 和 `False`。调用时没有提供 `target_rate`，就使用默认值 0.8；需要其他标准时，明确传入。

这个短函数暂时假定总题数为正数、题数合法，完整版本会先校验。默认值适合数字、字符串等不需要原地改动的对象；不要随手把空列表写成默认值，再在函数里不断追加。

::: details 为什么 `records=[]` 容易积累上一次调用的数据
函数定义时创建的默认列表，会被省略该参数的各次调用共用。

```python
def collect(value, records=[]):
    records.append(value)
    return records


print(collect(8))
print(collect(10))
```

输出先是 `[8]`，再是 `[8, 10]`。如果想让每次省略参数时都建立新列表，可以这样写：

```python
def collect(value, records=None):
    if records is None:
        records = []
    records.append(value)
    return records


print(collect(8))
print(collect(10))
```

这次分别得到 `[8]` 和 `[10]`。`is None` 用来判断特殊值 `None`，不同于拿 `is` 比较数值是否相等。若主动传入一个已有列表，函数仍会按设计修改那个列表。
:::

## 先约定坏数据怎么处理

我们选择：**发现一条无效记录就停止本次汇总，报告问题，不悄悄把它当零分，也不悄悄跳过。**这与上一章展示的“跳过题数越界记录”是不同的处理规则。本章准备把统计结果保存下来，因此宁愿先修正输入，再生成完整报告。

`raise` 可以主动报告异常。例如 `raise ValueError("总题数必须大于 0")` 会停止当前流程，除非外层代码明确捕获它。类型不符合约定时用 `TypeError`；类型正确但值不合法时用 `ValueError`。

类型也要检查。`"8"` 是字符串，`8.5` 是小数，都不应直接作为答对题数。Python 中布尔值还具有整数的一些行为，但记录成 `True` 并不是答对一道，所以这里用 `type(value) == int` 要求题数的实际类型就是整数。

姓名与编号要求非空字符串。`text.strip()` 返回去掉两端空白后的新字符串；若结果为 `""`，原内容就没有有效文字。这个检查不会主动修改原字符串。

## 把功能保存为 practice_tools.py

在 `llm-study` 中新建 `practice_tools.py`，把下面的完整代码放进去。它只定义功能，直接运行时没有报告输出，这是正常的。

先手算一次达标线。假如要答对八成，做 10 题至少答对 8 题，做 11 题至少答对几题？八成就是五分之四。用 8 乘 5 得到 40，比 11 乘 4 得到的 44 小。答对 9 题才够。

代码里用 Python 自带的 `Fraction` 做这件事。`Fraction(8, 11)` 表示十一分之八，`Fraction("0.8")` 表示五分之四。比较两个分数就能判断这次是否达标。最后给人看的总体比例仍然用除法算。

```python
def validate_record(record):
    if type(record) != dict:
        raise TypeError("每条记录必须是字典")

    required = ["id", "learner", "question_count", "correct"]
    for key in required:
        if key not in record:
            raise ValueError("缺少字段：" + key)

    for key in ["id", "learner"]:
        if type(record[key]) != str:
            raise TypeError(key + " 必须是字符串")
        if record[key].strip() == "":
            raise ValueError(key + " 不能为空")

    for key in ["question_count", "correct"]:
        if type(record[key]) != int:
            raise TypeError(key + " 必须是整数，不能是布尔值或数字字符串")

    if record["question_count"] <= 0:
        raise ValueError("question_count 必须大于 0")
    if record["correct"] < 0 or record["correct"] > record["question_count"]:
        raise ValueError("correct 必须在 0 到 question_count 之间")


def validate_records(records):
    if type(records) != list:
        raise TypeError("记录集合必须是列表")

    seen_ids = {}
    for index in range(len(records)):
        record = records[index]
        try:
            validate_record(record)
        except (TypeError, ValueError) as error:
            raise ValueError("第 " + str(index + 1) + " 条记录：" + str(error))

        record_id = record["id"]
        if record_id in seen_ids:
            raise ValueError("记录编号重复：" + record_id)
        seen_ids[record_id] = True


def summarize(records, target_rate=0.8):
    from fractions import Fraction

    if type(target_rate) not in [int, float]:
        raise TypeError("target_rate 必须是数字，不能是布尔值")
    if not (target_rate >= 0 and target_rate <= 1):
        raise ValueError("target_rate 必须在 0 到 1 之间")
    validate_records(records)

    threshold = Fraction(str(target_rate))
    total_correct = 0
    total_questions = 0
    met_count = 0

    for record in records:
        total_correct = total_correct + record["correct"]
        total_questions = total_questions + record["question_count"]
        score = Fraction(record["correct"], record["question_count"])
        if score >= threshold:
            met_count = met_count + 1

    accuracy = None
    if total_questions > 0:
        accuracy = total_correct / total_questions

    return {
        "record_count": len(records),
        "total_correct": total_correct,
        "total_questions": total_questions,
        "met_count": met_count,
        "accuracy": accuracy,
    }
```

三个函数各做一件事：`validate_record` 检查单条字段，`validate_records` 检查列表和重复编号，`summarize` 在校验通过后计算结果。前两个成功时没有显式 `return`，会正常返回 `None`；失败时则抛出异常。**“没有返回具体值”和“失败”不能画等号。**

<details>
<summary>已经有数字 0.8，为什么还要用 str？</summary>

我们约定用 `str(target_rate)` 显示的十进制数当门槛。`str(0.8)` 得到 `"0.8"`，把这段文字交给 `Fraction` 就得到 `4/5`。如果直接把浮点数 `0.8` 交给它，得到的分数会比五分之四大一点。这样，正好答对 8 道的十题练习反而会被判成未达标。

这个约定有个边界。传进函数的小数如果已经丢了末尾几位，`str` 无法把它们找回来。想看看另一个方向的舍入会怎样影响判断，可以试试[差一道题的实验](/zh-cn/labs/practice-audit#one-short)。

</details>

集合校验里，`except (TypeError, ValueError) as error` 表示捕获这两种预期的数据错误，并把错误对象命名为 `error`。`str(error)` 取得可读文字，`str(index + 1)` 把记录序号转成文字，组成更容易定位的消息。它不是忽略错误，下一行会带着记录位置重新报告。

`seen_ids` 是用于查重的字典。每处理一条合法记录就登记它的编号，下一条先检查是否已出现。这里的重复按字符串精确相等判断；`r001` 和 `R001` 不会被当成相同编号。项目应选择统一的编号规则。

校验只约束这四个必填字段。额外字段可以保留，但没有参与统计，也没有因此自动通过自己的业务检查。比如添加一个备注列表，不会改变 `total_correct`，也不能据此宣称备注内容一定正确。

## 在另一个文件里调用它

同一目录中新建 `use_practice_tools.py`：

```python
from practice_tools import summarize

records = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小林", "question_count": 10, "correct": 10},
    {"id": "r003", "learner": "小林", "question_count": 10, "correct": 6},
    {"id": "r004", "learner": "小林", "question_count": 10, "correct": 0},
]

result = summarize(records)
print("记录数：", result["record_count"])
print("答对题数：", result["total_correct"])
print("总题数：", result["total_questions"])
print("达标次数：", result["met_count"])
print("总体答对比例：", result["accuracy"])
```

`from practice_tools import summarize` 从同目录的 `practice_tools.py` 取出名为 `summarize` 的功能。导入时不写 `.py`。这种可以按名字导入的文件就是一种 Python **模块**。这次不需要 pip，因为模块是我们自己写在项目里的。

Windows 运行 `.\.venv\Scripts\python.exe use_practice_tools.py`；macOS/Linux 运行 `./.venv/bin/python use_practice_tools.py`。预期输出：

```text
记录数： 4
答对题数： 24
总题数： 40
达标次数： 2
总体答对比例： 0.6
```

函数返回一个字典，调用方用字段名取结果。下次想显示百分比，或把结果写入文件，不必再抄一遍累计代码。

如果提示找不到 `practice_tools`，先检查两个文件是否真的放在同一目录、文件名是否多了 `.txt`，再检查运行的是不是当前这一份脚本。不要为此去网上安装同名包。

## 换题量后，总体比例要重新想清楚

一条记录答对 8/10，另一条答对 1/5。总共答对九道、做了十五道，整体比例是 0.6。直接把两次比例平均，会得到 `(0.8 + 0.2) / 2 = 0.5`，它回答的是“每次练习的平均比例”，不是“所有题目中答对的比例”。

我们的 `summarize` 选择前一个口径，返回 `total_correct / total_questions`。达到目标则按每条自己的题量判断。混合不同学习者时，它会汇总所有人；若要某个人的报告，应先筛选记录，别把总报告写成某个人的成绩。

例如筛出小林的记录：

```python
from practice_tools import summarize

records = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小周", "question_count": 5, "correct": 1},
]

selected = []
for record in records:
    if record["learner"] == "小林":
        selected.append(record)

print(summarize(selected)["accuracy"])
```

预期为 0.8。这里的数据由本章给定并符合约定；读取外部数据时，应先校验，再访问字段筛选。`selected` 是新列表，里面仍引用原来的记录字典；本例只读取它们。

空列表得到记录数 0、两个总数 0、达标次数 0，`accuracy` 为 `None`。这表示没有题目可计算比例，区别于确实做过题但一道都没答对的 0.0。

## 练习与核对

**1. 函数里只 `print(2)`，外面写 `value = function()`，`value` 就会是 2 吗？怎样修正？**

::: details 参考解答
不会，没有显式返回结果时会得到 `None`。希望调用方拿到数值，就在函数里使用 `return 2`，外面再按需要 `print(value)`。一个函数也可以既打印又返回，但应清楚两者的用途；这里将它们分开，方便复用和检查。
:::

**2. 在 `use_practice_tools.py` 的记录中分别制造以下一种错误，预期应怎样处理？**

- 删除一条记录的 `correct` 字段。
- 把 `correct` 改成字符串 `"8"`、布尔值 `True` 或小数 `8.0`。
- 把 `question_count` 改成 0。
- 把第二条的编号也改成 `r001`。

::: details 参考解答
都应停止汇总并报告错误。前三组会指出第几条记录和字段问题；重复编号会报告 `记录编号重复：r001`。即使 `8.0` 数学上等于 8，类型仍不满足本章的“整数题数”合同。程序没有擅自将字符串、布尔值或浮点数转换成题数。
:::

**3. 一次 8/10，另一次 1/5。用函数核对总体答对比例与达标次数，再将目标改成 0.9。**

::: details 参考解答

```python
from practice_tools import summarize

records = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小林", "question_count": 5, "correct": 1},
]

print(summarize(records))
print(summarize(records, target_rate=0.9))
```

两次报告的总体比例都是 0.6；默认目标 0.8 时达标 1 次，目标 0.9 时达标 0 次。目标改变影响分类，不改变已经答对的题数。若传入目标 -0.1、1.1 或 `"0.8"`，函数应报告无效参数。
:::

**4. 筛选记录时，怎样保证原列表没有被删掉任何一项？新列表与原字典是否完全独立？**

::: details 参考解答
建立 `selected = []`，遍历原列表，把符合条件的字典追加进去，不在遍历时删改原列表。这样原列表的成员不变。但两个列表可能引用同一批字典；通过 `selected[0]["correct"] = 9` 修改字典，原列表中的对应记录也会变化。只读筛选不需要复制所有对象，需要修改时则明确设计复制范围。
:::

保留这两个文件。接着在[文本文件与 JSON](./text-files-and-json)中把记录放进数据文件，用刚才的校验和统计函数读入、检查，再写出报告。

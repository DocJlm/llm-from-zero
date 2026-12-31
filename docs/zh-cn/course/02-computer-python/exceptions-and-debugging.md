---
id: course-python-exceptions-debugging
title: 异常与调试：从报错找到出错的那一步
description: 读懂调用栈，区分语法错误、异常和算错结果，用小输入、检查点与调试器定位学习助手的问题，并把修复留下来。
kind: course
part: 第二编 · 电脑与 Python
order: 206
prerequisites:
  - id: course-python-text-files-json
    title: 文本文件与 JSON：把练习记录保存下来
    link: ./text-files-and-json
related:
  - course-python-functions-dictionaries
  - course-python-variables-branches-loops
  - course-python-classes-objects
goals:
  - 顺着异常类型、消息和调用栈定位错误
  - 把报错缩成能重复运行的小例子
  - 在合适的位置捕获异常，保留失败原因
  - 用打印、断言和调试器核对程序状态
  - 从日志判断空报告出在哪一步，并把诊断信息和报告分别读回
  - 区分计算正确、输入合法与程序没有报错
sources:
  - title: Python 函数定义与调用
    url: https://docs.python.org/3.13/reference/compound_stmts.html#function-definitions
    version: Python 3.13，定义函数时和调用函数时各做什么
  - title: Python 日志入门与严重级别
    url: https://docs.python.org/3.13/howto/logging.html#basic-logging-tutorial
    version: Python 3.13，基础教程与在消息中加入变量
  - title: Python 日志的输出流
    url: https://docs.python.org/3.13/library/logging.handlers.html#streamhandler
    version: Python 3.13，StreamHandler 的默认输出
  - title: Python 教程 — 错误和异常
    url: https://docs.python.org/3/tutorial/errors.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python pdb 文档
    url: https://docs.python.org/3/library/pdb.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python assert 语句
    url: https://docs.python.org/3/reference/simple_stmts.html#the-assert-statement
    version: Python 3 文档
---

# 异常与调试：从报错找到出错的那一步

学习助手昨天还会输出成绩，今天换了一份文件就停了。屏幕上有十几行英文，其中出现了几个文件名。先别重装 Python，也别把整段程序重写。我们需要确定：它读到了什么，又在哪一步做不下去。

上一章已经用 `try` 和 `except` 给文件错误加上提示。本章把这件事展开。保留同目录里的 `practice_tools.py` 和 `practice_io.py`；它们分别来自[函数与字典](./functions-and-dictionaries)和[文本文件与 JSON](./text-files-and-json)。本章不安装额外依赖。

注明文件名的代码保存到 `llm-study` 对应文件；其他独立短例子可以放进 `debug_demo.py`，每次替换文件内容。运行方式仍是：

```powershell
# Windows PowerShell，在 llm-study 中运行
.\.venv\Scripts\python.exe debug_demo.py
```

```bash
# macOS / Linux，在 llm-study 中运行
./.venv/bin/python debug_demo.py
```

运行其他文件时，把最后的文件名换掉。有几段会故意报错，正文会提前说明；看到预定的错误就是完成了这一步观察。

## 先分清“写不通”“运行失败”和“算错了”

第一种问题，Python 连代码怎样分组都认不出来。例如下面缺了冒号，**这是故意写错的例子**：

```python
correct = 8
if correct >= 8
    print("达标")
```

通常会得到 `SyntaxError`，也就是语法错误。对于这个文件，Python 在执行前的解析阶段就失败了。箭头指向它发现问题的位置；真正要修正的地方有时在上一行，比如上一行漏了右括号。加上冒号后再运行。

第二种问题，代码的写法可以解析，某一步却没有有效结果。例如把 8 除以 0，或者打开一个不存在的文件。这些运行过程中的失败会产生**异常**。异常带有类型和消息；除零是 `ZeroDivisionError`，找不到文件通常是 `FileNotFoundError`。

第三种问题最容易被忽略：程序没有报错，却回答了另一个问题。两次练习分别答对 8/10 和 1/5。如果要统计所有题目中的答对比例，答案是 `9 / 15 = 0.6`；直接平均两次比例却得到 0.5。Python 完成了每一步计算，也不会知道我们选错了统计口径。

所以，“成功运行”只是检查的一项。我们还得知道输入是什么、预期答案是什么，并核对中间过程。

## 沿着报错往回找

新建 `broken_report.py`，放入这段完整程序。它故意把 `correct` 写成了字符串：

```python
def accuracy(record):
    return record["correct"] / record["question_count"]


def make_report(record):
    return {"accuracy": accuracy(record)}


record = {"id": "r001", "learner": "小林", "question_count": 10, "correct": "8"}
print(make_report(record))
```

运行后，报错最后一行应含有：

```text
TypeError: unsupported operand type(s) for /: 'str' and 'int'
```

这里的 `/` 想对一个字符串和一个整数做除法。Python 没有替我们猜“字符串 8 应该先转成整数”。报错上方以 `Traceback` 开头的部分叫**调用栈回溯**，记录这次失败经过了哪些调用：

```text
文件顶层的 print(make_report(record))
    → make_report 中的 accuracy(record)
        → accuracy 中的 record["correct"] / record["question_count"]
```

这是调用关系示意，不是完整错误输出。实际回溯还会给文件路径、行号和源码行；不同 Python 版本的指示箭头可能不同。

读它时可以先看最后一行的异常类型和消息，再看最后一个属于自己代码的出错位置，最后沿调用顺序向上找输入。这里出错的是除法，原因却在字典中 `"8"` 的类型。只盯着除号改算法，解决不了输入问题。

把 `"8"` 改为整数 `8`，预期输出 `{'accuracy': 0.8}`。但如果数据来自外部文件，我们不能靠手改每次输入；应该先调用已经写好的校验函数，让错误在更接近输入的地方被发现：

```python
from practice_tools import validate_record

record = {"id": "r001", "learner": "小林", "question_count": 10, "correct": "8"}
validate_record(record)
```

这个例子仍然故意失败，消息应说明 `correct` 必须是整数。失败更早、位置更清楚，是一种改进。未经业务约定就把所有值传给 `int()`，可能把 `8.9` 截成 `8`，把 `True` 变成 `1`，也可能掩盖上游格式问题。

## 把问题缩到一条记录

如果十万条记录里有一条坏记录，调试时不必每次读完十万条。根据校验消息找到相关行，复制出最小的一条；保留仍能触发问题的字段，把它放进一个独立脚本。

一个有用的报错描述至少能让别人重做这三件事：看到输入，运行同一条命令，对比预期与实际。例如“下面一条 JSON 记录的 `correct` 是字符串，我预期拒绝它，但程序把它计入总分”，比“Python 好像坏了”容易调查。涉及真实学习者时，用虚构姓名和内容保留同样的字段与类型即可。

如果两个看起来相同的输入行为不同，可以先看类型和字符串的可见表示：

```python
raw = "8\n"
print(raw)
print(repr(raw))
print(type(raw))
print(int(raw))
```

`print(raw)` 会真的换行，`repr(raw)` 则显示类似 `'8\n'` 的表示，让换行看得见。`type(raw)` 显示它是 `str`；最后一行是 8，因为 `int` 可以接受首尾空白。`repr` 是检查值的工具，不是 JSON 编码器，也不是拿来重新执行的数据格式。

需要观察哪些值，就打印哪些值。例如在求和后临时写 `print(total_correct, total_questions)`，可以检查分子、分母。打印整份大型数据通常只会把线索淹没。问题定位后，删除临时打印，或者保留为明确的检查程序，避免正式输出里混入调试内容。

## `try` 只包住准备处理的那一步

下面允许使用者输入题数。如果输入的是“三道”，程序给出可理解的提示；如果转换成功，再检查范围：

```python
raw = input("这次做了几道题？")

try:
    question_count = int(raw)
except ValueError:
    print("请输入整数，例如 10。")
else:
    if question_count <= 0:
        print("题数必须大于 0。")
    else:
        print("记录题数：", question_count)
```

这里有三条路径：

| 输入 | 转换过程 | 输出 |
|---|---|---|
| `10` | 转成整数 10 | 记录题数：10 |
| `0` | 转换成功，但不符合业务范围 | 题数必须大于 0 |
| `三道` | `int` 抛出 `ValueError` | 请输入整数 |

`except ValueError` 处理 `try` 块中匹配这一类型的异常；`else` 只在该 `try` 块正常结束时执行。`else` 内部的新错误不会被前面的这个 `except` 捕获。把转换和后续业务分开，更容易看清究竟哪一步失败。

前面的文件程序用过 `except (OSError, UnicodeError, ValueError, TypeError)`，括号表示捕获其中任意一种。它适合放在程序入口：明确处理可预期的文件或输入错误，再以失败状态退出。它不适合不加区分地套在每一行外面。

特别要避开这样的思路：“只要报错，就返回空列表。”找不到文件和确实没有记录是两种情况。若都返回 `[]`，后面的程序会认真生成一份“零条记录”的成功报告，让人误以为读取成功。

`except Exception` 能捕获很多常见异常，也可能把自己的拼写错误和程序缺陷一起接住。裸写 `except:` 范围更宽，连键盘中断等也会接住。初学时优先列出确实打算处理的异常；意料之外的问题让回溯保留下来，才有线索可查。

## 重新报告时，保留原来的原因

模块内部知道 JSON 怎么读取，使用者更关心“哪份练习记录读失败了”。两种信息都值得保留。新建 `explain_load.py`：

```python
from pathlib import Path
from practice_io import load_records_json


def load_with_context(path):
    try:
        return load_records_json(path)
    except (OSError, UnicodeError, ValueError, TypeError) as error:
        raise ValueError("无法加载练习记录：" + str(path)) from error


path = Path(__file__).resolve().parent / "data" / "practice.json"
records = load_with_context(path)
print("加载条数：", len(records))
```

输入沿用上一章的数据，正常时预期为 4 条。`raise` 是主动抛出异常；`from error` 明确把原异常作为这次异常的原因。文件不存在时，回溯会先显示找不到文件，再说明这一原因导致了我们补充的加载失败。这样不会只剩一句含糊的“处理失败”。

本例的外层异常统一成 `ValueError`，适合演示补充上下文。如果调用者需要分别处理“文件不存在”和“内容有问题”，可以保留原类型：在 `except` 中记录上下文后只写 `raise`，它会重新抛出正在处理的异常；或者分别设计接口。不要在一个函数里随意改变错误种类，却不告诉调用者。

异常被抛出后，当前函数不会继续执行到正常的 `return`。如果上层没有合适的 `except` 接住它，它会继续向调用者传播，最终导致程序失败退出。

## 收尾工作与成功结果分开

`finally` 表达的是“离开这段处理前要做的收尾”。下面故意触发一次失败，但已经在外层接住，所以整段可以运行完：

```python
def try_one_record():
    try:
        print("开始检查")
        raise ValueError("演示用的坏记录")
    finally:
        print("结束本次检查")


try:
    try_one_record()
except ValueError as error:
    print("没有生成报告：", error)
```

输出顺序是“开始检查”“结束本次检查”“没有生成报告”。`finally` 被执行不表示任务成功。通常的异常传播或 `return` 也会经过它，但进程被强制终止、机器断电等情况不能依赖 Python 完成收尾。不要在 `finally` 里写一个新的 `return` 把原本的错误盖掉。

对于文件句柄，上一章的 `with open(...)` 已经承担关闭文件的收尾工作；通常不需要再写一份手动关闭的 `finally`。[Python 异常教程](https://docs.python.org/3/tutorial/errors.html)进一步说明了异常传播与资源清理的关系。

## 没有报错的程序，也要有可核对的答案

把下面代码保存为 `check_summary.py`，与 `practice_tools.py` 同目录：

```python
from practice_tools import summarize

if not __debug__:
    raise RuntimeError("断言已关闭，请用普通模式运行 check_summary.py")

records = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小林", "question_count": 5, "correct": 1},
]
result = summarize(records)

assert result["total_correct"] == 9, "答对题数不对"
assert result["total_questions"] == 15, "总题数不对"
assert abs(result["accuracy"] - 0.6) < 1e-12, "总体比例不对"
assert summarize([])["accuracy"] is None, "空记录不应被当作零分"
print("四项检查通过")
```

`assert 条件, 消息` 叫**断言**。条件为假时抛出 `AssertionError`，消息说明这项检查在保护什么。`abs` 取得绝对值；`1e-12` 表示十的负十二次方，这里允许浮点运算带来极小的舍入差异。它不是适用于所有数值实验的通用阈值，只适合这组很小的确定性计算。

这些检查把问题变成了可以重复的证据。若有人以后把“总答对数除以总题数”改成“每次比例的平均值”，第三项就会失败。不要只测试四次练习恰好都做十道题的情况，那样两种公式会得到同样的结果，错误仍藏着。

为什么开头先看 `__debug__`？试着在练习副本里把第三项预期的 `0.6` 改成 `0.5`。照常运行，应该看到 `AssertionError: 总体比例不对`。在运行命令的 `check_summary.py` 前面加上 `-O` 再试，程序会在开头提示“断言已关闭”。最后把预期改回 `0.6`，去掉 `-O`，确认重新看到“四项检查通过”。

Python 在普通模式下将 `__debug__` 设为真。启用优化模式后，这个值为假，解释器还会移除普通的 `assert` 语句。倘若省掉开头的保护，四项检查都被跳过，最后那句 `print` 却仍会执行。对外部数据的校验需要在两种模式下都生效，所以 `validate_record` 用 `if` 和 `raise` 明确拒绝坏数据。详见 [assert 语句文档](https://docs.python.org/3/reference/simple_stmts.html#the-assert-statement)。

### 返回了整数，题数就算对了吗？ {#type-or-count}

现在检查一个更小的函数。每页最多放 4 道练习题，0 题不用开页，最后一页放不满也要算一页。先看一个故意写错的版本。把整段放在一个新文件 `check_pages.py` 中，运行前先猜哪条检查会拦住它。

~~~python
def pages(count):
    return 1


if not __debug__:
    raise RuntimeError("请用普通模式运行检查")

assert type(pages(4)) is int, "返回值应是整数"
assert pages(4) == 1, "刚好一页"
assert pages(5) == 2, "多出一题需要新页"
~~~

第一条只问结果是不是整数。第二条确实比较了数值，可四道题恰好要一页。常量 1 能过这两关，第三条才会报错。除了第 5 题，还有哪个更小的输入能让这个函数露出问题？

<details class="check-question"><summary>先检查空清单，再试整页的两侧</summary>

0 题需要 0 页，原函数却总是返回 1。把上面的函数换成下面这版，再把原来的三条检查保留下来。这里约定输入是已经检查过的非负整数。

~~~python
def pages(count):
    full = count // 4
    if count % 4 == 0:
        return full
    return full + 1


assert pages(0) == 0
assert pages(3) == 1
assert pages(8) == 2
assert pages(9) == 3
~~~

`//` 算出能装满几页，`%` 看还有几道。把 8 和 9 连起来查，是为了发现“每次都额外加一页”这样的错误。再把正确函数故意改成只返回 `full`，看看哪条检查能指出最后那一页丢了。测试能不能抓到你担心的错误，比单数有几条测试更有用。

</details>

### 写了两项检查，怎么只运行了一项？ {#missing-test-call}

小林把分页检查拆成两个函数。一个检查刚好装满一页，另一个检查多出一题。他说，自己已经写了两条断言，运行也没报错，应该可以交给同学用了。

新建 `check_calls.py`，把下面的代码完整放进去。先猜终端会打印哪几行，再按照本章开头的命令，把文件名换成 `check_calls.py` 运行。

~~~python
if not __debug__:
    raise RuntimeError("请用普通模式运行检查")


def pages(count):
    return count // 4


def check_full():
    print("检查整页")
    assert pages(4) == 1


def check_extra():
    print("检查多出的一题")
    assert pages(5) == 2, "第五题没地方放"


check_full()
print("检查结束")
~~~

先别改 `pages`。看输出里有没有“检查多出的一题”。如果没有，该在哪一行补上什么？

<details class="check-question"><summary>让第二条断言真的跑一次</summary>

第一次只打印“检查整页”和“检查结束”。读到 `def check_extra():` 时，Python 记下了这个函数。要执行缩进里的打印和断言，还得调用它。

在文件末尾的 `check_full()` 和 `print("检查结束")` 之间，顶格加一行 `check_extra()`。再运行一次。现在两项检查的名字都会出现，接着报出 `AssertionError: 第五题没地方放`。最后一句没有机会执行。

五道题除以四，能装满一页，还余一道。把 `pages` 里的那一行换成 `return (count + 3) // 4`，保留两次调用。再运行时，三行提示才会依次出现。

为什么加 3？把题数除以 4，余数只可能是 0、1、2、3。余数是 0 时，加 3 还凑不成新的一页。余数是 1、2、3 时，加 3 恰好多算一页。试试 0 题和 8 题，看看有没有多开一页。

</details>

以后看到“检查结束”，先找找这句话前面调用了哪些函数，再问每个函数拿什么输入检查了什么结果。到了[给模型写出的代码打分](/zh-cn/course/14-evaluation-reliability/scoring-text-and-code#_6-代码分数从哪些测试来)时，也要先确认每段代码究竟跑了哪几道题。

## 让程序停住，看下一行会做什么

如果变量经过几步修改后才出错，可以使用**调试器**。它能暂停程序，让我们查看当前变量，再决定执行下一行还是进入某个函数。Python 自带 `pdb`，不需要额外安装。

新建 `step_summary.py`：

```python
def total_rate(records):
    total_correct = 0
    total_questions = 0
    for record in records:
        total_correct = total_correct + record["correct"]
        total_questions = total_questions + record["question_count"]
    return total_correct / total_questions


records = [
    {"correct": 8, "question_count": 10},
    {"correct": 1, "question_count": 5},
]
print(total_rate(records))
```

这是专门观察计算过程的缩小例子，输入由我们固定给出。它省略了外部数据校验和空列表处理，不能替换正式的 `summarize`。

启动时给 Python 加上 `-m pdb`：

```powershell
.\.venv\Scripts\python.exe -m pdb step_summary.py
```

```bash
./.venv/bin/python -m pdb step_summary.py
```

出现 `(Pdb)` 后，输入的是调试器命令，不是 PowerShell 或 Bash 命令。依次尝试：

```text
b total_rate
c
n
p total_correct
n
p total_questions
c
q
```

`b total_rate` 在这个函数设置断点；`c` 继续，直到断点或程序结束。停在函数第一条赋值语句时，这条语句还没有执行，先输入 `n` 执行一行，再用 `p total_correct` 查看，应该得到 0。再执行一个 `n`，查看 `total_questions`，也应该得到 0。第二个 `c` 让余下计算完成，打印 0.6；程序结束后 `pdb` 可能停回准备重启的位置，`q` 退出调试器。

这一次函数在文件中的定义还没执行，也能用 `b total_rate` 找到它：`pdb` 会尝试按当前源码中的函数名定位。若修改文件后断点定位失败，可以输入 `l` 查看源码，并用 `b 行号` 设在函数第一条语句上。

另一个常用命令是 `s`：下一步若是函数调用，就尝试进入函数；`n` 通常执行完该调用再停在当前函数的下一行。先从自己这几行代码开始，不必马上钻进标准库内部。用 `h` 查看帮助。[pdb 官方文档](https://docs.python.org/3/library/pdb.html)列出了完整命令。

## 常见现象与下一步检查

| 现象 | 先检查什么 |
|---|---|
| `NameError` | 名字是否拼错，赋值分支是否执行，局部变量是否被拿到函数外使用 |
| `KeyError: 'correct'` | 输入是否缺字段；访问前是否执行校验 |
| `TypeError` 指向加法或除法 | 两侧实际类型，是否混进数字字符串或 `None` |
| `FileNotFoundError` | 报错中的完整路径，与文件实际位置是否一致 |
| `ModuleNotFoundError` | 导入的模块是否在项目中，当前使用哪个 Python；自写模块不要靠安装同名包解决 |
| 结果为空但没有错误 | 是否把读取失败吞掉后返回了 `[]`，筛选条件是否把所有记录排除 |
| 改了文件但现象没变 | 是否保存，运行命令指向哪份文件，是否还有另一个同名副本 |

看到错误后先留下能复现的输入，再做一项修改、重新运行。一次改五个地方，即使好了，也很难知道哪项改变起了作用。

## 练习与核对

**1. 一条记录缺了 `correct`，应该自动补成 0，让程序继续吗？**

::: details 参考解答
当前数据合同下不应该。缺失表示不知道答对多少题，0 表示明确一道也没答对。应让校验指出缺失字段，修正数据来源。只有业务明确允许某种默认值，并记录这种处理时，才能采用另一种规则。
:::

**2. 在 `broken_report.py` 中，为什么错误发生在除法处，修复却在字典里？**

::: details 参考解答
除法处第一次要求这个值具有可计算的数字类型，但错误值是在调用之前准备的。沿着调用栈查看输入，就能从“失败发生在哪里”继续找到“错误数据从哪里来”。固定例子将 `"8"` 改成 `8` 即可；外部文件应按约定校验，而不是让除法自行猜类型。
:::

**3. 给检查程序增加一项：布尔值 `True` 不能作为答对题数。**

::: details 参考解答
新建 `check_bool.py`：

```python
from practice_tools import validate_record

record = {"id": "r003", "learner": "小林", "question_count": 10, "correct": True}
try:
    validate_record(record)
except TypeError:
    print("通过：布尔值被拒绝")
else:
    raise AssertionError("应拒绝布尔值，实际却通过了")
```

这里显式抛出的 `AssertionError` 不依赖 `assert` 语句是否被优化移除。若意外出现另一种异常，程序仍然会失败，提醒我们检查失败原因，而不是把“任何报错”都算作检查通过。
:::

**4. `try` 中没有异常，`else` 中出现 `NameError`，前面写了 `except ValueError`，会处理它吗？**

::: details 参考解答
不会。异常类型不匹配，而且这个异常也不来自该 `try` 块。应修正变量名，或在确实有恢复办法的位置处理对应错误。把所有代码扩大包进一个宽泛的 `except` 只是让它更难被发现。
:::

**5. 只检查 `result["accuracy"] == 0.6`，够不够证明统计程序正确？**

::: details 参考解答
不够。至少还要核对总题数、总答对数、空输入，以及不同题量下的口径。一个错误程序可能恰好在这组输入上给出 0.6。检查应针对我们担心的错误设计，而不是只重复一条熟悉的输入。
:::

## 空报告出在哪一步？ {#empty-report-log}

同学收到一份准确率为 `null` 的报告。是原本就没有记录，还是读到了记录、筛选后才变空？只看最终比例分不清。让程序在这两个位置各记一个数量，就能缩小查找范围。

在已有 `practice_tools.py` 的目录新建 `report_log.py`。以下两条记录都是虚构的。每次用新的 Python 进程运行脚本，让开头的日志设置生效。

```python
import json
import logging

from practice_tools import summarize, validate_records

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

records = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小周", "question_count": 5, "correct": 1},
]
wanted = "小齐"

validate_records(records)
logger.info("输入通过校验，共 %d 条", len(records))
selected = []
for row in records:
    if row["learner"] == wanted:
        selected.append(row)

if selected:
    logger.info("筛选命中 %d 条", len(selected))
else:
    logger.warning("筛选命中 0 条")
print(json.dumps(summarize(selected), ensure_ascii=False))
```

在 `llm-study` 里运行 `python -X utf8 report_log.py`。本节命令中的 `python` 指刚才用的解释器。如果没有激活环境，Windows 把它换成 `.\.venv\Scripts\python.exe`，macOS 或 Linux 换成 `./.venv/bin/python`，下面引号里的命令也同样替换。终端中会看到 `INFO 输入通过校验，共 2 条` 和 `WARNING 筛选命中 0 条`。报告里的 `record_count` 是 0，`accuracy` 是 `null`。第一条消息证明两条输入通过了校验，第二条把范围缩小到姓名筛选。零条命中是这里允许的结果，程序会继续生成报告。

**日志**记录程序运行中的事件。`getLogger(__name__)` 取出以当前模块命名的记录器。`basicConfig` 设定最低级别和显示格式，这里每行先显示级别，再显示消息。`info` 记正常步骤，`warning` 标出值得留意的情况。`%d` 处会填入后面给出的整数。这里只有阶段和数量，已经够排查。把整行记录或搜索的姓名写进去，会让拿到日志的人也看到这些内容。[Python 日志入门](https://docs.python.org/3.13/howto/logging.html#basic-logging-tutorial)

终端默认把两个输出通道都显示在屏幕上。这里 `print` 把 JSON 送到**标准输出**，这个日志设置把事件送到**标准错误**。标准错误也能承载正常运行的诊断信息。想亲眼分开它们，可从已配置好 Python 的终端运行下面相应的一行。请先挑两个尚未使用的文件名，重定向会覆盖同名文件。[Python 的日志输出流](https://docs.python.org/3.13/library/logging.handlers.html#streamhandler)

- Windows 的 PowerShell 或命令提示符：`cmd /d /c "python -X utf8 report_log.py > report.json 2> events.txt"`。由命令提示符处理引号里的两次重定向。
- macOS 或 Linux：`python -X utf8 report_log.py > report.json 2> events.txt`。若你的解释器命令是 `python3`，用它替换开头的 `python`。

在 `llm-study` 打开 `report.json` 能读到统计字段，打开 `events.txt` 能找回那两行事件。两个文件都用 UTF-8 读取。留意这里还会有一份旧报告 `data/report.json`。它是上一章的文件，看到 4 条记录时，先核对自己打开的是哪一份。

<details>
<summary>只想看值得留意的事件，会改变准确率吗？</summary>

仍然筛“小齐”，把开头的 `level=logging.INFO` 改为 `level=logging.WARNING`，保存后重新运行。日志只剩“筛选命中 0 条”，JSON 报告中的准确率仍然是 `null`。再将 `wanted` 改为“小林”，此时日志为空，报告却有 1 条记录、答对 8/10，准确率为 0.8。恢复 `INFO`，就能再次看见输入 2 条、筛选命中 1 条的过程。

</details>

### 改回 INFO，怎么还只有警告？ {#first-log-setting}

筛选“小齐”，保留原来的 `INFO` 设置。现在把 `report_log.py` 另存成 `two_settings.py`，在原来的 `logging.basicConfig(...)` **正上方**加一行：

~~~python
logging.basicConfig(level=logging.WARNING, format="先设置 %(levelname)s %(message)s")
~~~

用新进程运行 `python -X utf8 two_settings.py`。如果后写的设置能覆盖前面的设置，就应该重新看到两条事件。实际会看到几条？哪一行设置生效了？

<details><summary>用消息的开头认出哪一次设置生效</summary>

只有一条事件，开头是“先设置”，整行是 `先设置 WARNING 筛选命中 0 条`。标准输出里的 JSON 仍然是零条记录，准确率仍然是 `null`。少的是一行日志，输入校验照常执行。

原因藏在第一次调用里。它给总管日志的**根记录器**装上了一个负责输出消息的处理器。等到第二次调用，处理器已经在了，`basicConfig` 按默认规则保留原来的设置。这里既保留了只显示警告及更高级别的门槛，也保留了带“先设置”的格式。[Python 对 basicConfig 的说明](https://docs.python.org/3.13/library/logging.html#logging.basicConfig)

交换两行设置的位置，保存，再开一个进程。这一次先配置 `INFO`，两条事件都会出现，开头也都没有“先设置”。如果只是在 [Notebook 里重新执行同一格](./notebooks-and-scripts#log-in-kernel)，还得看这个内核以前运行过什么。

</details>

[第 204 节的纯函数例子](./functions-and-dictionaries#repeat-calculation)把计算和显示分开。这里沿用同一做法，`summarize` 负责算报告，调用它的脚本决定记录哪些事件。

接着在[类与对象](./classes-and-objects)中为两位学习者分别维护记录，也用这些检查办法确认他们的数据没有混在一起。

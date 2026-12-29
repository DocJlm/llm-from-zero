---
id: course-python-classes-objects
title: 类与对象：让每个人有一本独立的练习记录
description: 从两位学习者的独立记录出发，理解类、实例、属性、方法与 self，区分对象共享和数据复制，写出可校验、可保存的记录本。
kind: course
part: 第二编 · 电脑与 Python
order: 207
prerequisites:
  - id: course-python-exceptions-debugging
    title: 异常与调试：从报错找到出错的那一步
    link: ./exceptions-and-debugging
related:
  - course-python-functions-dictionaries
  - course-python-text-files-json
  - course-python-git-reading-projects
goals:
  - 看懂类定义、创建实例与方法调用
  - 解释 self、实例属性和局部变量的不同
  - 为不同学习者维护独立状态
  - 明确传入记录、返回快照与内部状态之间的复制边界
  - 把对象中的普通数据交给已有 JSON 读写函数
sources:
  - title: Python 教程 — 类
    url: https://docs.python.org/3/tutorial/classes.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python copy 文档
    url: https://docs.python.org/3/library/copy.html
    version: Python 3.14 文档，2026-09-19 核查
---

# 类与对象：让每个人有一本独立的练习记录

小林和小周都开始使用学习助手。我们已经会把他们的记录放在一个列表里，按 `learner` 筛选后分别统计。这种写法没有错。

现在每个人还需要不断添加练习、检查重复编号、查看成绩、导出记录。如果到处传入“姓名加列表”，很容易把小周的新练习加到小林的列表里。我们可以把一个人的姓名、记录，以及操作这些记录的函数放在一起，形成一个“练习记录本”。

本章学习的**类**就是定义这种对象的一种方式。先从几行能运行的代码理解它，再把前面已经写好的校验、统计和文件保存接起来。类不会替代字典，也不会自动让程序更快；它解决的是“这份状态由谁维护、通过哪些操作改变”的组织问题。

保留上一章的 `practice_tools.py` 和 `practice_io.py`。注明文件名的代码按名保存；其他短例子可以放进 `class_demo.py`，每次替换内容。Windows 在 `llm-study` 中运行 `.\.venv\Scripts\python.exe class_demo.py`，macOS/Linux 运行 `./.venv/bin/python class_demo.py`。

## 先创建两本最简单的记录本

这段可以独立运行：

```python
class SimpleBook:
    def __init__(self, learner):
        self.learner = learner
        self.records = []

    def add(self, record):
        self.records.append(record)


lin = SimpleBook("小林")
zhou = SimpleBook("小周")
lin.add({"correct": 8, "question_count": 10})

print(lin.learner, len(lin.records))
print(zhou.learner, len(zhou.records))
```

预期输出：

```text
小林 1
小周 0
```

`class SimpleBook:` 定义了一个类，描述如何初始化记录本、有哪些操作。`SimpleBook("小林")` 创建一个具体的记录本，我们把它叫作这个类的**实例**；实例也是对象。`lin` 是指向这个对象的变量名，`zhou` 指向另一个对象。

Python 中的字符串、列表和字典本来也是对象。“对象”并不专指我们新写的类。这里是在定义一种适合当前任务的新类型。

`__init__` 两边各有两个下划线，是 Python 约定的特殊方法名。通常调用类创建实例时，Python 会接着调用它，初始化这个实例。它不需要返回新对象，不要在里面写 `return {…}`。更严格地说，分配实例与初始化实例是不同环节；这章只需要负责初始化。

`self.learner` 和 `self.records` 叫作这个实例的**属性**。点号表示访问对象中的一个名字：可以是保存数据的属性，也可以是下一段要讲的方法。

## `self` 指的是这次操作的哪一本

类里面定义的函数，经由实例调用时通常叫**方法**。`lin.add(...)` 中的 `add` 就是一个方法。

看定义时有两个参数：

```text
def add(self, record):
```

调用时却只显式传了一个记录。另一个参数由 Python 提供：它会把点号前面的 `lin` 作为 `self` 传进去。因此，这次方法里的 `self.records` 就是小林那本记录本的列表。

对于这里的普通实例方法，可以把：

```text
lin.add(record)
```

理解成：

```text
SimpleBook.add(lin, record)
```

`self` 是惯用名字，不是凭空获取所有对象的特殊变量。写在方法定义的第一个参数位置、由调用传入，才有这个意义。忘记写第一个参数，往往会出现“传入的参数比定义多”的 `TypeError`。

再区分一个容易混淆的地方：`records = []` 是当前函数里的局部名字；`self.records = []` 是把列表保存为实例属性。前者在后续另一次方法调用里不能直接按名字取得；后者只要这个实例仍然可访问，就能通过它访问。

## 看起来分开了，为什么记录仍会串在一起

下面是故意写错的版本，可以运行并观察共享现象：

```python
class SharedBook:
    records = []

    def add(self, record):
        self.records.append(record)


lin = SharedBook()
zhou = SharedBook()
lin.add({"correct": 8, "question_count": 10})

print(len(lin.records))
print(len(zhou.records))
print(lin.records is zhou.records)
```

预期为 `1`、`1`、`True`。这次 `records = []` 直接写在类的定义体里，只建立了一份**类属性**。两个实例都没有自己的同名属性，访问时就找到了类上那一份列表，`append` 修改的也是那一份。

`is` 检查两个引用是否指向同一个对象；它与比较内容是否相等的 `==` 不同。两个分别创建的空列表可以内容相等，却不是同一个列表。

修复方法就是最初的写法：在 `__init__` 中执行 `self.records = []`，让每次初始化都创建一个新列表。类属性可以用于确实要共同使用的常量等信息，但不应误把“每个人自己的练习”放在公共列表里。这一点在 [Python 类教程](https://docs.python.org/3/tutorial/classes.html)中也有专门的说明。

还有一种共享不是类造成的：

```python
first = {"learner": "小林", "correct": 8}
second = first
second["correct"] = 9
print(first["correct"])
print(first is second)
```

结果是 `9` 和 `True`。赋值并没有复制字典。对于自定义实例同样如此：`another_name = lin` 只是再给同一本记录本一个名字。

## 给记录本约定清楚的操作

简化版还允许把任何值塞进去。现在使用我们已经写好的字段校验，并约定以下行为：

- 一本记录本只属于一个学习者，添加记录时姓名必须精确匹配。
- 同一本中编号不能重复；不同学习者各自的记录本可以使用相同编号。
- 添加失败时保留原来的内容，不先添加再补检查。
- 添加时复制输入，查看记录时返回副本，避免调用方无意修改内部记录。

最后一条要注意复制的深度。`record.copy()` 只复制外层字典；若备注里还有一个列表，内层列表仍可能共享。本例使用标准库 `copy` 的 `deepcopy`，递归复制这里的字典、列表和普通值。它有时间与内存开销，也不是“所有 Python 对象都能安全、完整复制”的保证；文件句柄等对象需要另外设计。[copy 文档](https://docs.python.org/3/library/copy.html)解释了两种复制的差异。

新建 `practice_book.py`，与 `practice_tools.py` 放在同一目录：

```python
from copy import deepcopy
from practice_tools import validate_record, summarize


class PracticeBook:
    def __init__(self, learner):
        if type(learner) != str:
            raise TypeError("学习者姓名必须是字符串")
        if learner.strip() == "":
            raise ValueError("学习者姓名不能为空")
        self._learner = learner
        self._records = []

    def learner_name(self):
        return self._learner

    def add(self, record):
        validate_record(record)
        if record["learner"] != self._learner:
            raise ValueError("记录中的学习者与这本记录本不一致")
        for saved in self._records:
            if saved["id"] == record["id"]:
                raise ValueError("记录编号重复：" + record["id"])
        copied = deepcopy(record)
        self._records.append(copied)

    def record_count(self):
        return len(self._records)

    def summary(self, target_rate=0.8):
        return summarize(self._records, target_rate=target_rate)

    def snapshot(self):
        return deepcopy(self._records)
```

这次 `_learner` 和 `_records` 前面各有一个下划线。它是给使用者的约定：“这是内部状态，请通过方法操作。”Python 并没有禁止外面写 `book._records.append(...)`。我们的有效性保证建立在调用者遵守接口的前提上，下划线不是防止恶意修改的安全措施。

逐项看这些方法的输入和输出：

| 方法 | 输入 | 返回与状态变化 |
|---|---|---|
| `PracticeBook(learner)` | 非空姓名字符串 | 创建一本空记录本 |
| `learner_name()` | 无额外参数 | 返回姓名，不修改记录 |
| `add(record)` | 一条符合原约定的字典 | 成功后添加副本，正常返回 `None`；失败时抛出异常 |
| `record_count()` | 无额外参数 | 返回记录条数 |
| `summary(target_rate)` | 达标比例，默认 0.8 | 返回新统计字典，复用原统计口径 |
| `snapshot()` | 无额外参数 | 返回记录列表的深复制副本 |

`copied = deepcopy(record)` 放在 `append` 前。如果复制阶段失败，记录也尚未添加。`summary` 把统计工作交给原来的函数，不在类中再抄一套公式。

姓名检查没有悄悄去掉两端空格：`strip()` 这里只判断是否全是空白。如果一本的姓名是 `"小林"`，传入 `" 小林 "` 会被视为不一致。是否统一清理姓名应是数据准备的明确规则，不应在不同地方各自猜测。

编号通过遍历已有记录查重，写法容易核对。已有 100 条时，一次添加最多检查 100 条；逐条添加大量记录，累计查重次数会增长得很快。本章的小记录本足够使用，不能据此推断它适合装下全部训练语料。更大数据需要索引、批量校验等另外设计。

## 两个人使用同一套方法

新建 `use_practice_book.py`：

```python
from practice_book import PracticeBook

lin = PracticeBook("小林")
zhou = PracticeBook("小周")

for record in [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小林", "question_count": 10, "correct": 10},
    {"id": "r003", "learner": "小林", "question_count": 10, "correct": 6},
    {"id": "r004", "learner": "小林", "question_count": 10, "correct": 0},
]:
    lin.add(record)

zhou.add({"id": "r001", "learner": "小周", "question_count": 5, "correct": 1})

print(lin.learner_name(), lin.record_count(), lin.summary()["accuracy"])
print(zhou.learner_name(), zhou.record_count(), zhou.summary()["accuracy"])
print("空记录：", PracticeBook("小陈").summary()["accuracy"])
```

预期输出：

```text
小林 4 0.6
小周 1 0.2
空记录： None
```

`lin.summary()["accuracy"]` 可以分成两步读：先调用 `summary()` 得到统计字典，再从字典里取 `accuracy` 字段。`PracticeBook("小陈").summary()` 也是先创建实例，再对它调用方法。

小林和小周都用 `r001`，在各自记录本内合法。若直接把两本的快照拼成一个列表，原来的 `validate_records` 会拒绝重复编号；跨人汇总时需要全局唯一编号，或明确定义“姓名加编号”作为另一种键。局部没有重复，不代表合并后也没有重复。

## 检查“复制了”到底保护了什么

新建 `check_book_copy.py`：

```python
from practice_book import PracticeBook

book = PracticeBook("小林")
record = {
    "id": "r001",
    "learner": "小林",
    "question_count": 10,
    "correct": 8,
    "notes": ["复习循环"],
}
book.add(record)

record["correct"] = 0
record["notes"].append("这句只加在外部输入上")
view = book.snapshot()
view[0]["correct"] = 1
view[0]["notes"].append("这句只加在返回副本上")

print(book.summary()["total_correct"])
print(book.snapshot()[0]["notes"])
print(record["correct"], view[0]["correct"])
```

预期为 `8`、`['复习循环']`，最后一行为 `0 1`。外部原字典和返回副本都变了，记录本内的内容仍是添加时那一份。额外的 `notes` 字段只用来观察嵌套列表复制；原校验函数并没有验证备注的业务含义。

这也带来一个看似反直觉的结果：修改 `snapshot()` 的结果并不会更新记录本。这是我们有意选择的接口。如果需要更正成绩，应另写一个明确的修改方法，先校验、查找目标，再替换，而不是依赖外部偷偷修改共享字典。

类封装了操作方式，却不会自动持久化。关掉程序后，`book` 中新增的内容同样会消失，仍然要保存文件。

## 保存的是数据，恢复时重新建立对象

上一章的 JSON 函数处理列表与字典。直接将 `PracticeBook` 实例交给 `json.dumps`，默认会抛出 `TypeError`；Python 不知道我们希望怎样表示这个自定义对象。

新建 `save_practice_book.py`，复用 `practice_io.py` 中已有的函数：

```python
from pathlib import Path
from practice_book import PracticeBook
from practice_io import save_records_json, load_records_json

book = PracticeBook("小林")
book.add({"id": "r001", "learner": "小林", "question_count": 10, "correct": 8})

data_dir = Path(__file__).resolve().parent / "data"
data_dir.mkdir(exist_ok=True)
path = data_dir / "book-example.json"
save_records_json(path, book.snapshot())

restored = PracticeBook("小林")
for record in load_records_json(path):
    restored.add(record)

print(restored.learner_name(), restored.record_count())
print(restored.summary()["accuracy"])
```

预期为 `小林 1` 和 `0.8`。`mkdir(exist_ok=True)` 创建数据目录；如果同名目录已经存在，则允许继续。它不会替代一个同名普通文件。此例会写入或覆盖专用的 `book-example.json`，不修改前面保存的 `practice.json`。

过程是“对象中的普通数据 → JSON 文件 → 普通数据 → 重新创建对象并添加”。文件不会替我们记住方法的代码，也不会自动产生一个 `PracticeBook` 实例。

这里恢复时明确写了 `"小林"`。如果保存的是空列表，文件本身没有任何姓名，因此无法只靠它判断空记录本属于谁。需要完整保存空记录本身份时，应设计另一份带 `learner` 与 `records` 两个字段的外层结构，并为它写校验；不要从第一条记录猜姓名，因为第一条可能不存在。

### 改完类，原来的记录本会跟着变吗？ {#old-object}

有人给记录本增加了一条提醒，把定义类的代码重新运行了一次。用新建的本子试，提醒变了。拿改动前建好的那本试，却还是老样子。

在一个单独的文件里试下面的代码。这里写了两次 `Reminder`，模拟在同一个 Python 进程中先后运行两个版本。

~~~python
class Reminder:
    def message(self):
        return "核对总题数"


old = Reminder()


class Reminder:
    def message(self):
        return "先核对编号，再核对总题数"


new = Reminder()
print(old.message())
print(new.message())
print(type(old) is type(new))
~~~

第一行仍是“核对总题数”，第二行才有新提醒。最后一行打印 `False`。这里的 `is` 检查两边指的是否为同一个对象，`type(old)` 取出旧实例所属的类。

每次执行[类的定义](https://docs.python.org/3.13/tutorial/classes.html#class-definition-syntax)，Python 都会创建一个类对象。第二次执行后，名字 `Reminder` 指向新类。早先创建的 `old` 仍属于先前的类。两行代码里的类名拼写相同，运行时却已经有两个类对象了。

在[分格运行代码的 Notebook](./notebooks-and-scripts#last-run)里，改了类定义以后，先保留需要的记录，再运行创建实例的步骤。如果只改定义就直接拿旧实例测试，可能一直在试旧方法。

## 什么时候仍然用函数和字典

一次读取文件、计算报告、退出的程序，原来的函数通常已经很清楚。不断维护每个人的状态，并且需要限制改变方式时，记录本对象更合适。

不要仅因为“更像正式项目”就把所有函数套进类。这里值得形成一个类，是因为姓名与记录属于同一个实例，方法共同维护这些状态。而 `summarize(records)` 只根据输入计算结果，没有必要为了复用而再包一层只有一个方法的对象。

读别人的类时，可以先找这三处：初始化把什么保存在 `self` 上，哪些方法会修改它，哪些方法只读并返回结果。大型模型代码也会采用类来组织组件；理解“保存了什么状态、一次调用改变了什么”，比先记住大量类名更有用。

## 练习与核对

**1. 写 `other = book` 后，通过 `other.add(...)` 添加记录，`book` 的条数会变吗？**

::: details 参考解答
会。两者指向同一个实例，赋值没有创建第二本。可以用 `other is book` 核对。若要一本独立副本，可创建新实例，再把 `book.snapshot()` 中的记录逐条添加；这也会重新执行校验。
:::

**2. 用代码核对：重复编号、错姓名、非法分数都不会改变原条数。**

::: details 参考解答
新建 `check_book_errors.py`：

```python
from practice_book import PracticeBook

book = PracticeBook("小林")
book.add({"id": "r001", "learner": "小林", "question_count": 10, "correct": 8})
bad_records = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 9},
    {"id": "r002", "learner": "小周", "question_count": 10, "correct": 9},
    {"id": "r003", "learner": "小林", "question_count": 10, "correct": 11},
]

for record in bad_records:
    before = book.snapshot()
    try:
        book.add(record)
    except ValueError as error:
        if book.snapshot() != before:
            raise AssertionError("拒绝记录时改动了原内容")
        print("已拒绝：", error)
    else:
        raise AssertionError("这条记录应该被拒绝")

print("剩余条数：", book.record_count())
```

预期拒绝三次，最后仍为 1 条。除了条数，也比较完整快照，避免出现“长度没变，但已有记录被覆盖”的另一种错误。
:::

**3. 在类中添加 `find(record_id)` 方法：找到时返回该记录的副本，找不到时返回 `None`。**

::: details 参考解答
把下面的方法加入 `PracticeBook` 内，与其他 `def` 保持相同缩进；这是需要放入类体的方法片段，不能单独作为完整脚本运行：

```python
    def find(self, record_id):
        if type(record_id) != str:
            raise TypeError("记录编号必须是字符串")
        for record in self._records:
            if record["id"] == record_id:
                return deepcopy(record)
        return None
```

匹配后立即返回副本；遍历完仍未匹配才返回 `None`。然后新建 `check_book_find.py`：

```python
from practice_book import PracticeBook

book = PracticeBook("小林")
book.add({
    "id": "r001", "learner": "小林", "question_count": 10,
    "correct": 8, "notes": ["复习循环"],
})
found = book.find("r001")
if found is None:
    raise AssertionError("没有查到已添加的记录")
found["correct"] = 0
found["notes"].append("只写在查询结果里")
if book.summary()["total_correct"] != 8:
    raise AssertionError("改查询结果影响了成绩")
if book.snapshot()[0]["notes"] != ["复习循环"]:
    raise AssertionError("改查询结果影响了原备注")
if book.find("missing") is not None:
    raise AssertionError("不存在的编号应返回 None")
print("查询检查通过")
```

先排除没找到的情况，再操作字典。现在试着把方法里的 `return deepcopy(record)` 暂时换成 `return record.copy()`。把成绩改成 0 只替换了外层字典里的一个值，这一关能过。接着给备注追加一句话，原记录也跟着变了。第二关报告“改查询结果影响了原备注”。把方法改回深复制，确认两关都能通过。

两段练习都用 `if` 和 `raise` 明确报告失败，启用优化模式时也会检查，原因见[上一节的断言实验](./exceptions-and-debugging#没有报错的程序-也要有可核对的答案)。这里把空字符串也视为查不到的编号。如果业务要求拒绝空字符串，可以另加校验并写明规则。
:::

**4. 为什么 `deepcopy`、JSON 保存和字段校验不能互相替代？**

::: details 参考解答
复制解决内存中的共享问题；JSON 保存解决数据如何写成可交换的文字；字段校验检查数据是否符合约定。一份错误记录可以被成功复制，一份 JSON 可以语法正确但题数为负，一个可以深复制的对象也未必能被默认 JSON 编码器处理。每一步负责的条件不同。
:::

**5. 类属性是否一律不能使用列表？**

::: details 参考解答
不是。如果确实要让所有实例共同使用并修改同一份列表，它可以表达这种设计。但共享状态会让一个实例的操作影响其他实例，需要非常明确的规则。这里要求每位学习者独立，所以在 `__init__` 里创建实例自己的列表。
:::

现在文件中仍然保存普通记录，统计仍然复用原函数，记录本负责维护单个学习者的状态。以后修改其中一部分时，先核对这一部分承诺的行为，就不必把整个程序推倒重写。

接着[用 Git 保存并比较两个版本](./git-and-reading-projects)。下一课另建一个练习目录，只带走 `practice_tools.py` 和 `practice_io.py`。记录本仍留在这里，看看只用两个模块能不能生成报告。

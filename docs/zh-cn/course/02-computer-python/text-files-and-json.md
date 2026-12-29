---
id: course-python-text-files-json
title: 文本文件与 JSON：把练习记录保存下来
description: 让学习助手从 UTF-8 文件读取记录，校验 JSON 和 JSONL，再保存副本与统计报告，理解文件错误、数据错误和序列化边界。
kind: course
part: 第二编 · 电脑与 Python
order: 205
prerequisites:
  - id: course-python-functions-dictionaries
    title: 函数与字典：把练习记录整理清楚
    link: ./functions-and-dictionaries
related:
  - course-files-paths-terminal
  - course-python-variables-branches-loops
  - course-python-exceptions-debugging
goals:
  - 用 pathlib 构造路径，并明确从哪个目录找文件
  - 区分字符串、UTF-8 字节与文件内容
  - 用 open 和 with 读写文本，说明不同打开模式
  - 区分 JSON 语法正确与练习记录符合约定
  - 分辨缺失值与占位字符串，说明一道问答题能否评分
  - 加载、校验并保存 JSON 和 JSONL，定位坏记录而不默默丢弃
sources:
  - title: Datawhale 李宏毅机器学习 HW7 问答作业
    url: https://github.com/datawhalechina/leedl-tutorial/tree/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW7_Bert
    version: 固定提交 42006a0，核测试答案三字段、训练字符边界及提交题号
  - title: Python pathlib 文档
    url: https://docs.python.org/3/library/pathlib.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python json 文档
    url: https://docs.python.org/3/library/json.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python 教程 — 输入与输出
    url: https://docs.python.org/3/tutorial/inputoutput.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: JSON Lines 格式说明
    url: https://jsonlines.org/
    version: 2026-09-19 核查
---

# 文本文件与 JSON：把练习记录保存下来

上一章的记录写在 Python 源码里。想增加一条练习，就得修改程序；程序中新建的字典，如果没有另行保存，运行结束后也不会自动变成一份文件。

现在把程序和数据分开。程序负责读取、校验和统计，数据文件保存“小林这次做了几题、答对几题”。同一段程序可以处理多份记录，原始输入也能保留下来复查。

本章沿用上一章的 `practice_tools.py`，其中已有 `validate_record`、`validate_records` 和 `summarize`。如果还没有这个文件，先完成[函数与字典](./functions-and-dictionaries)中的完整代码；本章不需要安装额外的包。

每段注明文件名的完整程序，按该名字保存。没有另行指定文件名的短例子，可以单独放进 `llm-study/json_demo.py`，用环境中的 Python 运行；每次替换代码，不要和文件操作主程序混在一起。

## 先把两行笔记写到明确的位置

在 `llm-study` 新建 `text_demo.py`：

```python
from pathlib import Path

folder = Path(__file__).resolve().parent
data_dir = folder / "data"
data_dir.mkdir(exist_ok=True)

notes_path = data_dir / "practice-notes.txt"
notes_path.write_text("小林完成了第一次练习。\n答对八道，准备复习错题。\n", encoding="utf-8")

text = notes_path.read_text(encoding="utf-8")
print(text, end="")
```

Windows 在项目目录执行 `.\.venv\Scripts\python.exe text_demo.py`；macOS/Linux 执行 `./.venv/bin/python text_demo.py`。预期显示：

```text
小林完成了第一次练习。
答对八道，准备复习错题。
```

同时，`data` 文件夹里会多出 `practice-notes.txt`。这是本章的演示输出；再次运行会覆盖这个文件的内容，不要把需要保留的个人笔记放到这个同名位置。

逐步看路径部分：`__file__` 是当前脚本的位置，`resolve().parent` 取得其所在目录。`folder / "data"` 用路径对象连接目录名；再接一个文件名，就得到 `notes_path`。这里只构造路径时不会创建文件，直到调用 `mkdir` 或写入方法才会实际改变磁盘内容。

`mkdir(exist_ok=True)` 创建目录，若同名目录已经存在则允许继续；如果同名位置其实是普通文件，仍会报错。`exist_ok` 不表示忽略一切文件错误。

这样从上一层运行 `llm-study/text_demo.py` 时，数据仍相对于脚本查找，不会意外写到终端当前所在的目录。`Path("data")` 则会从当前工作目录出发，两者不同。[pathlib 文档](https://docs.python.org/3/library/pathlib.html)说明了这些路径与读写操作。

## 中文为什么需要 encoding

Python 中的字符串是文字；文件在磁盘上保存的是字节。**编码**决定文字怎样变成字节，读取时则按对应编码还原文字。UTF-8 是一种常用的 Unicode 编码，本项目自己的文本文件统一用它。

```python
text = "小林"
encoded = text.encode("utf-8")

print(len(text))
print(len(encoded))
print(encoded.decode("utf-8"))
```

输出依次是 `2`、`6`、`小林`。这两个汉字在这里是两个 Unicode 码点，UTF-8 编码后占六个字节。`encode` 得到的类型是 `bytes`，`decode` 按给定编码还原字符串。

字节数、字符串长度和模型 token 数是三个不同量。Python 的 `len(text)` 数 Unicode 码点；某些组合字符或表情看起来只有一个图形，却可能由多个码点构成。模型的分词还需要具体分词器，不能从这里的 2 或 6 直接得出 token 数。

指定 `encoding="utf-8"`，是明确告诉读写函数怎样处理文字。若文件实际不是 UTF-8，可能出现 `UnicodeDecodeError`；不要随手用 `errors="ignore"` 抹掉无法读取的内容，那可能把名字、标点或数据悄悄删掉。

第一章提过，有些旧工具会写入 UTF-8 的开头标记 BOM。确知文件带这个标记时，可用 `utf-8-sig` 兼容读取，再以普通 UTF-8 保存。本章自己生成的文件不加 BOM。改编码选项也不能把图片、模型权重这类二进制文件变成可读中文。

代码里的 `\n` 表示换行，源码中是反斜杠和字母 n 两个字符，解释后写入的是换行字符。在普通文本模式下，读取工具还可能统一 Windows 的 `\r\n` 等换行表示，所以“读出来的文字一样”与“文件每个字节都一样”也不是同一件事。

## open 把文件交给程序，with 负责结束使用

`read_text` 和 `write_text` 适合短文件。需要逐行读取，或者更明确地控制打开方式时，可以使用 `open` 与 `with`。

在刚才的 `text_demo.py` 运行后，将下面的代码保存为 `read_text_lines.py`：

```python
from pathlib import Path

notes_path = Path(__file__).resolve().parent / "data" / "practice-notes.txt"

with open(notes_path, "r", encoding="utf-8") as handle:
    for line in handle:
        print(line, end="")
```

`open` 按给定方式打开文件，返回一个供读写使用的文件对象，这里命名为 `handle`。`with` 下面缩进的代码执行期间使用它；离开这个代码块时，即使中间抛出异常，也会关闭文件。它不是把异常自动忽略。

每次循环取到一行，行末通常已经带换行，所以用 `end=""` 避免再添一个空行。不要为了消除多余空行，对所有原文都随手 `strip()`；它还会删除两端空格，而这些空格有时属于数据。

| 打开模式 | 含义 | 需要记住的边界 |
|---|---|---|
| `"r"` | 读取 | 文件不存在时报错 |
| `"w"` | 写入 | 文件已有内容时，打开就会清空；尚未执行 `write` 也一样 |
| `"a"` | 在末尾追加 | 不替你补换行，也不检查追加后格式是否合法 |
| `"x"` | 创建新文件并写入 | 同名文件已存在时报 `FileExistsError`，可用于防止覆盖 |

`open(path, ...)` 和 `path.open(...)` 都可以使用 `Path` 路径。下文使用前一种写法，读写代码中的目录仍由 `Path` 负责构造。

## 把字典变成一段能交换的文字

如果把 `print(record)` 的输出直接复制到文件，它很像数据，却未必是其他程序能识别的格式。例如 Python 打印字典经常使用单引号，布尔值写 `True`。

我们选择 **JSON**，全称 JavaScript Object Notation。它是一种文本数据格式，很多语言都能读写，不要求使用 JavaScript 编程。

```python
import json

record = {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8}
text = json.dumps(record, ensure_ascii=False)
restored = json.loads(text)

print(text)
print(restored["learner"])
print(restored == record)
```

预期第一行是双引号组成的 JSON 文字，姓名直接显示为中文；第二行是 `小林`，第三行是 `True`。

`json.dumps` 把可表示的数据转换成 JSON 字符串，叫**序列化**；`json.loads` 从字符串解析出 Python 数据，叫**反序列化**。它们末尾的 `s` 可以记成 string。另有 `json.dump`、`json.load`，直接对已经打开的文件对象进行写入、读取。

| Python 数据 | JSON 中的表示 | 读回来 |
|---|---|---|
| 字典 `dict` | 对象，例如 `{"correct": 8}` | 字典 |
| 列表 `list` | 数组，例如 `[8, 10]` | 列表 |
| 字符串 | 双引号文字 | 字符串 |
| 整数、有限浮点数 | 数字 | 通常分别为整数、浮点数 |
| `True`、`False` | `true`、`false` | 布尔值 |
| `None` | `null` | `None` |

`ensure_ascii=False` 让中文直接保留在输出字符串中。默认情况下，中文可能写成 `\u5c0f` 这样的转义，仍可以正确读回来；这个选项改变可读形式，不负责文件的 UTF-8 编码。编码仍由 `open(..., encoding="utf-8")` 等读写步骤决定。

JSON 不使用 Python 的单引号，不支持注释，也不允许最后一项后面留一个多余逗号。不要用 `eval` 读取“看起来像字典”的外部文字；`eval` 是执行表达式的工具，JSON 解析应使用专门的 `json` 模块。[官方 json 文档](https://docs.python.org/3/library/json.html)列出了类型转换和解析行为。

### 同样写着 null，这道题有参考答案吗？ {#missing-answer}

用 Python 交互窗口做个小试验。先输入 `import json`，再输入下面两行，各按一次回车。

1. `json.loads('null') is None` 得到 `True`。外层单引号包住要解析的文字，里面的 JSON 值是 `null`。
2. `json.loads('"null"') is None` 得到 `False`。这次交给 JSON 解析器的文字还带着一对双引号，解析出来的是四个字母组成的字符串。用 `len(json.loads('"null"'))` 可以数到 4。

这点差异会改变评测结果。一份中文阅读理解作业给出问题和一段原文，答案用**答案文字、起始位置、结束位置**三个字段表示。先用“今天下雨”试一下：如果起点和终点都是 2，从 0 数起，要取的是第三个字“下”。训练数据的终点也算在答案里，用 `段落[起点:终点 + 1]` 可以取回全部 31,690 条训练答案。[作业与固定版本数据](https://github.com/datawhalechina/leedl-tutorial/tree/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW7_Bert)

<details>
<summary>测试文件有 4,957 道题，单查 None 会多算多少条参考答案？</summary>

其中 3,493 题的三个答案字段都是 JSON 的 `null`。另外 1,464 题的三个字段都是字符串 `"null"`。只检查“答案文字不是 `None`”，就会把后面 1,464 题误算成有参考答案。它们的起点和终点也都是文字，无法在原段里定位答案。

拿到 4,957 行预测，可以逐个核对题号，也可以查预测文字是否出现在原段里。要计算“预测与参考答案完全相同”的比例，还得有可用的参考答案。这份测试文件里可评分的题数为零，准确率应记为“无法计算”。其他数据集可能真的在问单词 `null` 的拼写，判断时要看它自己的字段约定。

</details>

## 并不是所有 Python 对象都能保存成 JSON

`Path` 路径对象、打开的文件对象、字节 `bytes`、集合、函数和普通自定义对象，都不能直接交给默认的 `json.dumps` 就期待它保存内部状态。后面遇到的张量，也通常需要先确定要保存的是数值列表、统计摘要还是专用二进制文件。

下面会明确报告 `TypeError`，因为 `Path` 不是默认支持的 JSON 值：

```python
import json
from pathlib import Path

try:
    json.dumps({"source": Path("data/practice.json")})
except TypeError as error:
    print("不能直接保存：", error)
```

如果业务只需要路径文字，可以明确写成 `{"source": "data/practice.json"}`。别对所有对象一概使用 `str()`：例如把一整个字典转成文字，读回来就只有字符串，原来的字段结构丢了。

JSON 对象的键是字符串。Python 的某些非字符串字典键会在输出时被转换成字符串，因此不能假定任意对象往返后都与原对象完全相同。Python 元组也通常编码成 JSON 数组，读回来是列表。本项目的练习记录只用字符串键。

标准 JSON 不包含 NaN 和正负无穷。Python 的 `json` 模块默认对这些值较宽容；保存时我们明确设置 `allow_nan=False`，遇到它们就报错，避免写出其他工具无法接受的数字。读取已有文件时，本章的加载器沿用标准库的默认解析行为，字段校验会拒绝题数中的这类值；额外字段中的值仍需按自己的数据合同另查。

## 建立一份真实的数据文件

如果项目里已有 `data` 文件夹，沿用它。用纯文本编辑器将下面内容保存为 UTF-8 的 `data/practice.json`，保存选项里如有“带 BOM”和“不带 BOM”，这里选不带 BOM。

```json
[
  {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
  {"id": "r002", "learner": "小林", "question_count": 10, "correct": 10},
  {"id": "r003", "learner": "小林", "question_count": 10, "correct": 6},
  {"id": "r004", "learner": "小林", "question_count": 10, "correct": 0}
]
```

这是一个 JSON 数组，里面有四个对象；解析后对应“列表里装四个字典”。最后一条记录后面没有逗号。此时目录应是：

```text
llm-study/
├── .venv/
├── practice_tools.py
├── use_practice_tools.py
└── data/
    └── practice.json
```

不需要从网络下载练习数据，这四条就是完整输入。我们随后写出的副本与报告使用另外的文件名，便于保留这份原始记录。

### JSON 语法正确，记录也可能不正确

下面三种内容都能是语法正确的 JSON，但不符合练习记录约定：

| 数据问题 | 为什么还要校验 |
|---|---|
| 整个文件写成一个对象，而不是列表 | 格式允许对象，但当前加载器要求记录集合为列表 |
| 字段 `correct` 缺失，或者值是 `"8"` | 缺少必要信息，或文字类型不能直接参与题数统计 |
| `correct` 为 `true`，或者为 11 而总题数是 10 | JSON 布尔值可以解析，但不符合整数题数；超出范围也不合法 |

因此流程有三步：先按编码读出文字，再按 JSON 语法解析，最后检查它是否符合项目字段和数值约定。错误在哪一步，就应该修哪一步。

同一 JSON 对象也不应该重复写同名字段。Python 标准库默认保留后一个同名键的值，本章代码没有额外检测源文本中的重复键。它与上一章检查“两条记录的 id 重复”是两件事；人工编辑文件时要分别检查。

## JSONL：一行就是一条记录

如果记录数量增加，可以让每条记录独占一行，这叫 **JSON Lines**，常用扩展名 `.jsonl`，也常简称 JSONL。

同样四条数据，写成 JSONL 是：

```jsonl
{"id": "r001", "learner": "小林", "question_count": 10, "correct": 8}
{"id": "r002", "learner": "小林", "question_count": 10, "correct": 10}
{"id": "r003", "learner": "小林", "question_count": 10, "correct": 6}
{"id": "r004", "learner": "小林", "question_count": 10, "correct": 0}
```

外面没有整体的 `[]`，各行之间也不加逗号。每行单独交给 `json.loads` 都应能解析成一条记录。整个文件一起交给 `json.load`，则会因为后面还有别的独立 JSON 值而报错。

JSONL 适合逐行读取和定位坏记录。不过，一条记录中的文字如果包含换行，序列化时应写成字符串内的 `\n` 转义，不应把同一条对象直接排版成多行。不要对 JSONL 的每条记录使用多行 `indent=2` 格式。

[JSON Lines 格式说明](https://jsonlines.org/)要求每行是有效 JSON 值并使用 UTF-8。我们的项目进一步要求每行是练习记录对象。空白行不算记录，本章选择遇到空白行就报行号；正常的文件末尾换行不会额外产生一条空白记录。

## 写出可复用的加载和保存函数

在项目目录新建 `practice_io.py`，放入下面完整代码。它复用上一章的校验函数，不在文件读写处另造一套“哪些字段算合法”的规则。

```python
import json

from practice_tools import validate_record, validate_records


def load_records_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        records = json.load(handle)
    validate_records(records)
    return records


def save_records_json(path, records):
    validate_records(records)
    text = json.dumps(records, ensure_ascii=False, indent=2, allow_nan=False)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text + "\n")


def load_records_jsonl(path):
    records = []
    seen_ids = {}

    with open(path, "r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if line.strip() == "":
                raise ValueError("第 " + str(line_number) + " 行是空白行")
            try:
                record = json.loads(line)
                validate_record(record)
            except (TypeError, ValueError) as error:
                raise ValueError("第 " + str(line_number) + " 行：" + str(error))

            record_id = record["id"]
            if record_id in seen_ids:
                raise ValueError(
                    "第 " + str(line_number) + " 行的编号 " + record_id
                    + " 已在第 " + str(seen_ids[record_id]) + " 行出现"
                )
            seen_ids[record_id] = line_number
            records.append(record)

    return records


def save_records_jsonl(path, records):
    validate_records(records)
    lines = []
    for record in records:
        lines.append(json.dumps(record, ensure_ascii=False, allow_nan=False))

    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for line in lines:
            handle.write(line + "\n")
```

先看保存顺序：**校验所有记录，完成序列化，最后才用 `"w"` 打开目标文件。**这样，缺字段或者备注里混入一个不能序列化的对象，不会先把已有输出文件清空再报错。`allow_nan=False` 同样在真正打开目标文件之前检查数值表示。

这仍不是“写入保证永远成功”。磁盘空间不足或程序在写入途中中断，输出仍可能不完整。这里先使用单进程的小文件，保留原始输入，再重新生成副本；它不是多人同时写入的数据库。

`enumerate(handle, start=1)` 为读出的各行附上行号；`line_number, line` 分别接住编号和文本，与上一章取出键值对的写法类似。JSON 解析失败会产生 `JSONDecodeError`，它属于 `ValueError`，所以这里的异常处理也能捕获语法错误，并附上原文件行号。

`seen_ids` 还记录首次出现的行号。如果第七行重复了第二行的 id，错误消息就能同时给出两个位置。合法空文件作为 JSONL 会读成空列表；空白行则是另一回事。

这个版本虽然逐行读取 JSONL，最后仍把所有记录放进 `records` 列表，查重也保存了全部编号，所以内存仍随记录数量增加。不能因为用了 `for line in handle`，就宣称整个程序只需要一行数据的内存。

两个保存函数会覆盖目标路径；它们不自动创建父目录。调用方需要先准备好 `data` 目录并选择输出文件名。如果确实要求禁止覆盖，可将打开模式改成 `"x"`，并处理同名文件已存在的情况。

## 串起读取、校验、汇总和保存

在项目目录新建 `practice_files.py`：

```python
import json
from pathlib import Path

from practice_io import (
    load_records_json,
    load_records_jsonl,
    save_records_json,
    save_records_jsonl,
)
from practice_tools import summarize

folder = Path(__file__).resolve().parent
data_dir = folder / "data"

try:
    records = load_records_json(data_dir / "practice.json")
    report = summarize(records)

    save_records_json(data_dir / "practice-copy.json", records)
    save_records_jsonl(data_dir / "practice-copy.jsonl", records)

    report_text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    (data_dir / "report.json").write_text(report_text + "\n", encoding="utf-8")

    print("输入记录数：", len(records))
    print("总体答对比例：", report["accuracy"])
    print("JSON 副本一致：", load_records_json(data_dir / "practice-copy.json") == records)
    print("JSONL 副本一致：", load_records_jsonl(data_dir / "practice-copy.jsonl") == records)
except (OSError, UnicodeError, ValueError, TypeError) as error:
    raise SystemExit("处理失败：" + str(error))
```

Windows：

```powershell
.\.venv\Scripts\python.exe practice_files.py
```

macOS / Linux：

```bash
./.venv/bin/python practice_files.py
```

预期输出：

```text
输入记录数： 4
总体答对比例： 0.6
JSON 副本一致： True
JSONL 副本一致： True
```

`data` 中还应出现两个数据副本和 `report.json`。前两者仍是练习记录，报告则是 `summarize` 返回的结果字典。不要用要求“列表里装练习记录”的 `load_records_json` 去加载报告字典；JSON 格式相同，不代表业务结构相同。

最后两次比较核对的是解析后的数据是否相等，不是两种文件格式的字节完全相同。缩进、换行和中文转义方式不同，都可能表达相同的 JSON 数据。

程序末尾捕获了预期的文件访问、编码、数据值和类型错误。`SystemExit` 结束脚本，并将错误消息显示出来；这种带消息的退出会提供非零退出码，让调用它的终端或其他程序知道本次处理失败。它不会把错误当作成功报告继续往下运行。

再次运行会重新生成三个输出文件，原始 `practice.json` 不会被这个程序覆盖。

### 改坏第二行，怎么一运行又好了？ {#check-copy}

打开刚生成的 `data/practice-copy.jsonl`。假如把第二行的答对题数 `10`改成带引号的 `"10"`，然后再运行 `practice_files.py`，你可能仍会看见“JSONL 副本一致”。先找一下程序里写副本和读副本的两行，哪行在前？

做个单独的检查。把完好的 `practice-copy.jsonl` 另存为同目录的 `check-lines.jsonl`。在这份新文件的第二行，只改 `"correct"` 对应的值，把整数 `10` 改成字符串 `"10"`。保存后在项目目录新建 `check_lines.py`。

```python
from pathlib import Path
from practice_io import load_records_jsonl

path = Path(__file__).resolve().parent / "data" / "check-lines.jsonl"
try:
    records = load_records_jsonl(path)
except ValueError as error:
    print("请检查文件：", error)
else:
    print("读到", len(records), "条记录。")
```

运行这份只读文件的程序。再把第二行改成一个空行，保留第三、四行。最后用原副本的第二行恢复它，分别运行一次。每次都在同一处失败吗？

::: details 对照三次结果
第一次，JSON 语法能读通，题数类型校验在第 2 行失败。第二次，程序直接指出第 2 行是空白行，连这行的 JSON 解析都没开始。第三次，应该读到 4 条记录。

原来的 `practice_files.py` 先从 `practice.json` 重新生成副本，随后才读回它。即便手改过旧副本，也会被刚写进去的内容替换。这次把要查的文件另取名字，检查程序只读它，才能保留出错现场。
:::

## 从错误消息找回出错的那一步

| 错误或现象 | 所处步骤 | 可检查的具体事情 |
|---|---|---|
| `FileNotFoundError` | 打开文件 | 是否创建了 `data/practice.json`，名字是否多了 `.txt`，运行的脚本在哪 |
| `PermissionError` | 文件访问 | 目录是否可写、目标是否被限制；不是 JSON 标点问题 |
| `UnicodeDecodeError` | 字节解码 | 文件真实编码是什么，是否误拿二进制文件当文本 |
| `JSONDecodeError`，提示行号/列号 | JSON 解析 | 双引号、冒号、逗号、括号是否配对；是否把 JSONL 当完整 JSON |
| “记录集合必须是列表” | 结构校验 | 文件最外层是不是数组 `[]`，是否误读报告对象 |
| “第 2 条记录：缺少字段” | 单条字段校验 | 是哪个必填键缺失，拼写是否统一 |
| “correct 必须是整数” | 类型校验 | 是否写成 `"8"`、`8.0` 或 `true` |
| “记录编号重复”或两个行号 | 集合校验 | 是不是复制记录时忘了换 id，还是同一次记录被重复导入 |

如果 JSON 错误发生在文件末尾，可能是少了最后的 `]`，也可能是文件根本没有写完整。保留原始文件，先定位问题，别用删除最后一行这样的办法盲目让解析器通过。

## 练习与参考解答

**1. 为什么用 `str(record)` 保存字典，再用 `json.loads` 读取，可能报错？**

::: details 参考解答
`str` 得到的是 Python 对象的文字表示，可能使用单引号和 `True`、`None` 等写法；JSON 要求对应的双引号、`true`、`null`。应使用 `json.dumps` 生成 JSON，而不是手写替换引号。字符串中的引号、换行等内容也需要由序列化工具正确转义。
:::

**2. `practice.json` 写成 `[]`、空文件、缺少 correct 的一条记录，这三种情况分别怎样处理？**

::: details 参考解答
`[]` 是合法的空记录集合，报告计数为零、总体比例为 `None`，写入 JSON 报告后该值表示为 `null`。空文件连一个 JSON 值都没有，会在语法解析阶段失败。缺少 `correct` 的记录可以语法正确，但在字段校验时失败，不应自动补成零分。
:::

**3. JSONL 的第二行只有空格，第三行是好记录。当前加载器会跳过第二行继续吗？**

::: details 参考解答
不会，本章约定空白行是错误，加载器在第二行就抛出带行号的异常。这样不会出现“文件里有问题，但输出报告好像全部成功”的情况。若业务另有跳过规则，必须记录跳过数量和原因，不能仅写一个 `except: pass` 隐藏它。
:::

**4. 为什么 `save_records_json` 不在函数第一行就用 `"w"` 打开目标？**

::: details 参考解答
`"w"` 在打开已有文件时就会清空内容。如果随后才发现记录缺字段或包含不可序列化对象，旧文件已经丢失。本例先把数据校验和转换完成，再开始写入，避免这类数据错误破坏已有输出；文件写入期间发生的系统错误则属于另一类问题。
:::

**5. 把练习备注设为包含真正换行的字符串，JSONL 能保持一条记录只占一行吗？**

::: details 参考解答
可以。新建 `newline_note.py`，与两个模块放在同一目录：

```python
from pathlib import Path
from practice_io import save_records_jsonl, load_records_jsonl

records = [
    {
        "id": "r005",
        "learner": "小林",
        "question_count": 5,
        "correct": 4,
        "note": "第一行备注\n第二行备注",
    }
]

path = Path(__file__).resolve().parent / "data" / "newline-note.jsonl"
save_records_jsonl(path, records)
restored = load_records_jsonl(path)
print(restored[0]["note"])
print(len(path.read_text(encoding="utf-8").splitlines()))
```

运行前确认 `data` 目录已存在。预期先打印两行备注，最后打印 `1`。字符串内的换行在 JSON 文件里用 `\n` 转义，文件仍是一行；解析后才恢复为字符串中的实际换行。`splitlines()` 把文件文字按实际行界分开，本例用其长度核对物理行数。
:::

现在这份学习记录有了完整去向：文件中的字节先还原为文字，JSON 解析出列表和字典，校验函数检查字段，统计函数计算结果，最后再保存为数据副本与报告。模型训练的数据准备也要说明这几步分别做了什么；仅仅“能读取文件”，还不足以说明读到的是正确数据。

遇到读取失败或统计结果不对时，可以接着读[异常与调试](./exceptions-and-debugging)，沿着报错和输入找到出问题的那一步。

---
id: lab-practice-audit
title: 做一个练习记录检查器：从数据文件到可信的报告
description: 用标准库把 JSONL 校验、参数配置、姓名筛选和加权统计串起来，故意运行坏数据，核对错误定位、退出码与输出保护。
kind: lab
part: CPU 编程综合实验
order: 104
prerequisites:
  - id: course-python-command-config
    title: 命令行与配置：换一次实验，不改一遍源码
    link: /zh-cn/course/02-computer-python/command-line-and-config
related:
  - course-python-text-files-json
  - course-python-functions-dictionaries
  - course-python-exceptions-debugging
  - course-evidence-evaluation
hardware: Python 3.10+ 标准库；CPU，无外部依赖、网络或模型下载
code: labs/04-practice-audit/audit.py
sources:
  - title: Python 浮点数运算的误差和表示
    url: https://docs.python.org/3.13/tutorial/floatingpoint.html
    version: Python 3.13，二进制近似和显示精度
  - title: Python json — 数字与重复字段的解析行为
    url: https://docs.python.org/3/library/json.html#standard-compliance-and-interoperability
    version: 2026-09-19 核查 parse_constant、object_pairs_hook 与默认行为
---

<script setup>
import RecordWeights from '../../.vitepress/theme/components/RecordWeights.vue'
</script>

# 做一个练习记录检查器：从数据文件到可信的报告

学习助手收到一份练习记录。它先要知道：这份文件能否正确读取，有没有重复编号，题数是否合理，最后的“答对比例”究竟怎么算。

这个实验把前面学过的文件、字典、函数、模块、异常和命令行组合起来。程序只做数据校验与统计，没有调用或训练模型。输入与代码都随本书提供，不需要自己补齐缺失模块。

## 先看完整输入

已经在[命令行与配置](../course/02-computer-python/command-line-and-config#audit-directory)用过检查器，就留在原来的目录。还没有代码时，可以[下载前四个入门实验](/labs/first-four-labs/first-four-labs.zip)并解压。两种包都包含相同的检查器、配置、四条练习记录和两份坏数据。在能看到 `labs` 文件夹的那一层打开终端。

打开 `labs/04-practice-audit/data/practice.jsonl`。这是为本实验新编写的四条虚构记录，包含两位学习者；它与前面章节四条都属于小林的样例不同。

```jsonl
{"id":"r001","learner":"小林","question_count":10,"correct":8}
{"id":"r002","learner":"小林","question_count":10,"correct":10}
{"id":"r003","learner":"小周","question_count":5,"correct":1}
{"id":"r004","learner":"小周","question_count":15,"correct":9}
```

先手算三个结果：

- 全部记录：答对 $8+10+1+9=28$ 题，总共 $10+10+5+15=40$ 题，比例为 $28/40=0.7$。
- 小林：$18/20=0.9$。
- 小周：$10/20=0.5$。

按每次练习达到 `0.8` 算达标，小林两次都达标，小周两次都没达标。“达标次数”和“所有题目的答对比例”是两个不同指标。

## 文件分工与运行方法

实验目录中有：

```text
labs/04-practice-audit/
├── audit.py                  入口、命令选项、配置合并、记录筛选
├── practice_tools.py         字段检查与统计
├── practice_io.py            JSONL读取与报告保存
├── test_audit.py             自动检查
├── configs/default.json     默认输入与达标比例
└── data/
    ├── practice.jsonl        合法样例
    ├── duplicate-id.jsonl    故意重复编号
    └── invalid-type.jsonl    故意把答对题数写成布尔值
```

在**本书仓库根目录**运行：

```shell
python -X utf8 --version
python -X utf8 labs/04-practice-audit/audit.py --help
python -X utf8 labs/04-practice-audit/audit.py
```

需要 Python 3.10 或更新的 Python 3，其他全部使用标准库。解释器命令按自己的环境替换，`-X utf8` 保持在脚本路径前。看到 `>>>` 时说明你在 Python 交互窗口，不是在运行这些命令的终端。

最后一条应输出：

```json
{
  "input_file": "practice.jsonl",
  "input_record_count": 4,
  "learner": null,
  "target_rate": 0.8,
  "summary": {
    "record_count": 4,
    "total_correct": 28,
    "total_questions": 40,
    "met_count": 2,
    "accuracy": 0.7
  }
}
```

`input_record_count` 是输入中通过校验的记录数；`summary.record_count` 是筛选后参与统计的记录数。当前没有筛选，所以二者都为 4。`learner: null` 表示未限定姓名。

这些数字可由原始四行逐项复算。程序输出与手算一致，是本实验的一项检查，不代表它对任意输入都没有缺陷；后面还要试边界和错误情况。

## 把设置与计算逻辑分开

保持源码不变，运行：

```shell
python -X utf8 labs/04-practice-audit/audit.py --learner 小林
python -X utf8 labs/04-practice-audit/audit.py --learner 小周
python -X utf8 labs/04-practice-audit/audit.py --target-rate 0
```

前两条的输入记录数仍为 4，参与统计的记录数变为 2，总体比例分别为 0.9 和 0.5。最后一条的达标次数变为 4，答对比例仍是 0.7。

### 交换两个门槛，答对的题会变少吗？ {#two-thresholds}

继续在能看到 `labs` 的目录操作。下面两行只交换两个门槛的顺序。先猜哪一行会把小周答对 9 道、共 15 道的记录算成达标。

```shell
python -X utf8 labs/04-practice-audit/audit.py --target-rate 0.9 --target-rate 0.5
python -X utf8 labs/04-practice-audit/audit.py --target-rate 0.5 --target-rate 0.9
```

| 报告字段 | 第一行 | 第二行 |
| --- | ---: | ---: |
| 实际门槛 `target_rate` | 0.5 | 0.9 |
| 达标记录数 `summary.met_count` | 3 | 1 |
| 答对题数 `summary.total_correct` | 28 | 28 |
| 答对比例 `summary.accuracy` | 0.7 | 0.7 |

小周这次答对的比例为 0.6，所以只有第一行把它算成达标。另一个变化来自小林的 8/10。两次处理的都是同样四条记录。回到[选项为什么会被覆盖](../course/02-computer-python/command-line-and-config#twice-rate)，可以查到哪一步决定了门槛。

<details class="check-question"><summary>那么，第一个值写错也无所谓吗？</summary>

把第一行开头那个 `0.9` 分别换成 `xyz` 和 `1.2`，第二个值仍用 `0.5`。前者转不成小数，解析器当场报错，退出码是 2。后者可以转成小数，随后被覆盖。检查器核对范围时看到的是 0.5，所以会正常输出报告。

若把 `1.2` 放在最后，检查器就会报告门槛越界，退出码是 1。这里的先后顺序也解释了为什么要保存原始命令。只看成功报告里的 0.5，无法判断前面有没有多写一个值。

</details>

打开 `audit.py`，在 `build_report` 函数里找到下面几行。它们用到了调用方传入的 `settings` 和文件开头导入的函数。先在原文件中对照阅读，运行时仍用上面的完整命令。

```python
records = load_records_jsonl(settings["input"])
selected = records
if settings["learner"] is not None:
    selected = [record for record in records if record["learner"] == settings["learner"]]
summary = summarize(selected, settings["target_rate"])
```

中括号中的写法叫列表推导式。它等价于新建空列表、遍历 `records`、把符合姓名条件的记录逐条追加进去；这里没有修改原始记录。

先读取并校验全部记录，再筛选、统计。这个顺序很重要：如果先跳过不属于小林的行，小周那一行的坏数据可能永远被藏起来，报告却看起来像整份文件都没有问题。

这里匹配姓名使用精确字符串比较。`小林` 与 ` 小林 ` 并不相同；程序不会擅自去掉记录里的空格或改变编号大小写。字段是否非空与是否需要进一步规范化，是不同的检查。

## 差一道题，为什么报告仍显示 0.8？ {#one-short}

小林答对 8 道，总共 10 道，刚好达标。少答对一道会怎样？这次把题数故意放得很大，让你看清计算机在哪一步抹去了差别。只需一行记录，程序不会真的生成这么多道题。

在解压后能看到 `labs` 的目录新建 `edge.jsonl`，按 UTF-8 保存下面一行。总题数是 1 后面跟 17 个零。要答对八成，需要 8 后面跟 16 个零。这条记录恰好少答对一道。

```jsonl
{"id":"edge","learner":"小林","question_count":100000000000000000,"correct":79999999999999999}
```

```shell
python -X utf8 labs/04-practice-audit/audit.py --input edge.jsonl --target-rate 0.8
```

先记下 `accuracy` 和 `met_count`。下一次只多答对一道，猜猜哪个数会变。把 `correct` 改成 `80000000000000000`，保存后再运行同一条命令。

<details>
<summary>核对两次报告</summary>

两次的 `accuracy` 都是 **0.8**。再看达标次数 `met_count`。

- 差一道，记 **0 次**。
- 刚够八成，记 **1 次**。

这里只统计了一次练习。两次除法的精确结果相差 $1/10^{17}$，转成浮点数时都落到同一个值。只看 `accuracy` 就分不出来了。

跟着[统计函数](/zh-cn/course/02-computer-python/functions-and-dictionaries#把功能保存为-practice-tools-py)的分数比较手算一遍。把答对题数乘 5，总题数乘 4。第一次左边比右边小 5，第二次刚好相等。判断时直接用整数构成的分数，就能保住这一题的差别。

这里按报告的 `target_rate` 所显示的十进制数设门槛。若命令行或配置中的小数在读入时已经发生舍入，这一步也无法恢复原来多写的几位。

</details>

## 故意给它两份坏数据

先运行重复编号样例：

```shell
python -X utf8 labs/04-practice-audit/audit.py --input labs/04-practice-audit/data/duplicate-id.jsonl
```

预期失败消息会指出：第 2 行的 `r001` 已在第 1 行出现。退出码为 1，标准输出没有成功报告。

再运行类型错误样例，并且只要求看小林：

```shell
python -X utf8 labs/04-practice-audit/audit.py --input labs/04-practice-audit/data/invalid-type.jsonl --learner 小林
```

它仍应失败，指出第 2 行 `correct` 的类型问题。那条坏记录属于小周，筛选条件没有把它掩盖掉。

### 行号怎样加上去

假如你只看到“correct 必须是整数”，在几千行记录里怎么找到它？打开 `labs/04-practice-audit/practice_io.py`，看 `load_records_jsonl`。它在读每一行时就记下行号，出错时把行号连同原因一起交给调用者。

可以先不读文件。把上一份坏数据中的两个 `correct` 值单独取出来，在新文件 `show_line.py` 中运行这个小例子。

```python
import json

def check_rows(lines):
    for line_number, line in enumerate(lines, start=1):
        try:
            record = json.loads(line)
            if type(record["correct"]) is not int:
                raise TypeError("correct 必须是整数")
        except (TypeError, ValueError) as error:
            raise ValueError(f"第 {line_number} 行：{error}") from error

try:
    check_rows(['{"correct":8}', '{"correct":true}'])
except ValueError as problem:
    print(problem)
    print(type(problem.__cause__).__name__)
```

运行 `python show_line.py`，第一行输出 `第 2 行：correct 必须是整数`，第二行输出 `TypeError`。JSON 的 `true` 读入后是 Python 的布尔值 `True`。这里检查它的类型，不把“是”当作答对一道题。

`enumerate` 从 1 开始数行。内层的 `except` 拿到原始错误，字符串前的 `f` 让 Python 把行号和错误填进文字。写上 `from error`，外层就能通过 `__cause__` 找回原始错误。把第二条换成 `'{"correct":}'` 再运行，行号不变，原因会变成 `JSONDecodeError`，这次在读取 JSON 时就失败了。

这个小例子只检查给定字段的类型。下载包里的程序还检查字段是否齐全、范围是否合理、编号是否重复等。

当前版本遇到第一处错误就停止，并不一次列出文件里的所有问题。编码错误或文件打不开时，也未必能提供同样精确的数据行号，不要把每种错误都当成 JSON 标点错误。

## 这次比简单 JSON 加载器多查了什么

前面章节介绍过，Python 默认 JSON 解析会接受某些扩展行为。这个综合实验明确收紧了合同：

- 同一个 JSON 对象里重复字段名，例如同时出现两次 `correct`，直接报错。
- 拒绝 `NaN`、`Infinity` 和 `-Infinity`。
- 对小数文本转换后的值检查是否有限，避免像 `1e999` 这样的数超出浮点表示范围后成为无穷。

重复字段和重复记录编号是两类问题。前者发生在一个对象内部，后者发生在不同行之间。

JSON 解析器提供了接入检查函数的接口。`object_pairs_hook` 让程序在同名键被默认覆盖前看到键值对；`parse_constant` 处理特殊常量，`parse_float` 处理浮点数字文本。本实验的 `parse_json` 把这三个检查交给标准库，仍然没有执行文件中的文字。[Python JSON 解析行为](https://docs.python.org/3/library/json.html#standard-compliance-and-interoperability)

这不表示数据质量问题全解决了。工具没有判断“小林是否真的做过这些题”，也没有检查额外备注是否真实；它只核查已经公开写出的结构、类型、范围与重复规则。

## 空输入与零分不是同一个结果

如果筛选一个不存在的姓名：

```shell
python -X utf8 labs/04-practice-audit/audit.py --learner 不存在的姓名
```

程序成功结束，输入有 4 条，选中 0 条。总题数为 0，`accuracy` 是 `null`，表示没有题目可计算比例。不能写成 0%，否则读者会误以为有人做了题但全部答错。

真正的空 JSONL 文件也可以表示零条记录。只有空格的一行则不是合法记录，本项目会报告该行错误。文件最后正常的换行不等于多出一条空白记录。

## 保存报告时，不覆盖已有文件

默认只在终端显示结果。需要保存时，先在仓库根目录用文件管理器创建 `labs/runs` 目录，再运行：

```shell
python -X utf8 labs/04-practice-audit/audit.py --output labs/runs/practice-report.json
```

父目录已经存在且目标文件尚不存在时，会新建一份 UTF-8 JSON，并在终端显示同样内容。再次使用同一个输出路径会失败，已有文件应保持原样。

保存函数使用 `"xb"`：`x` 表示只能创建新文件，`b` 表示写字节。程序先把报告编码成 UTF-8 字节，再打开目标，避免编码失败时先留下一个空文件。

这还不是完整的事务写入。磁盘故障或进程中断仍可能留下部分文件；不要把它当成多人同时修改的数据库。在这个小实验中，保留输入，换一个新文件名重新生成报告即可。

如果输入本身错误，程序不会生成成功报告，也不应创建指定输出文件。可以在测试里核查这项行为，而不是只看终端上有没有报错。

## 从另一个目录再运行一次

复制 `audit.py` 的绝对路径，在终端切到另一个自己的练习目录，再运行：

```text
python -X utf8 "你复制的完整路径/audit.py"
```

上面是路径位置的示意，要换成真实路径，不要把“你复制的完整路径”原样输入。默认仍应找到脚本旁的配置与四条记录。

接着思考：如果加上 `--input data/practice.jsonl`，它会从哪里找？答案是新的当前目录。命令行相对路径和配置内部相对路径的规则不同，已经在[命令行与配置](../course/02-computer-python/command-line-and-config)中说明。

## 运行针对行为的检查

回到能看见 `labs` 的目录运行。

```shell
python -X utf8 -m unittest discover -s labs/04-practice-audit -p "test_*.py" -v
```

这里用 Python 自带的 `unittest`。`discover` 按给定目录和文件名模式找到检查文件；`-v` 显示每组检查的名称。本版应该看到 `Ran 12 tests`，最后一行是 `OK`。试着在输出里找 `test_one_short_is_not_a_pass_even_if_accuracy_rounds_up` 和 `test_decimal_target_as_shown_in_the_report`。前者检查差一道题时会不会误判达标，后者把写法不同的门槛交给命令行，核对最终采用的值。

其中几项值得自己打开看：

| 检查 | 为什么需要它 |
|---|---|
| 8/10 与 1/5 汇总为 9/15，而不是两比例平均 | 防止统计口径悄悄变化 |
| 在另一个工作目录运行默认命令 | 防止程序意外依赖启动位置 |
| 命令行零值能覆盖配置 | 防止把合法的零当成没有设置 |
| 筛选小林时仍拒绝小周的坏记录 | 防止筛选掩盖输入错误 |
| 失败时没有成功输出，已有报告内容不变 | 防止错误被包装成成功或破坏已有结果 |

测试在临时目录中创建自己的文件，不需要修改你的个人记录。测试通过只覆盖这些明确行为，不代表程序自动适合任意规模或业务。

## 拆开一行会多出一次达标吗 {#split-one-record}

小林第一次答对了 8 道，恰好达到 80%。假如她中途休息，前五题和后五题各记一次，老师会在达标栏里打几个勾？

先选 `r001`，让前一条分到 5 题、答对 4 题。再把答对数从 4 推到 5。看清楚后一条少了什么。下面模拟如何分配原来的计数，不会改动你的文件。

<RecordWeights mode="split" />

在下载包里也试一遍。复制 `labs/04-practice-audit/data/practice.jsonl`，把副本命名为 `split.jsonl`，放在原文件旁。只把副本的第一行替换成下面两行，后面三行原样保留。

~~~jsonl
{"id":"r001a","learner":"小林","question_count":5,"correct":4}
{"id":"r001b","learner":"小林","question_count":5,"correct":4}
~~~

在能看到 `labs` 的目录里运行下面的命令。再把两行末尾的 `correct` 分别改成 5 和 3，重新运行。对照报告中的 `total_questions`、`total_correct`、`accuracy` 和 `met_count`。

~~~shell
python -B -X utf8 labs/04-practice-audit/audit.py --input labs/04-practice-audit/data/split.jsonl
~~~

<details class="check-question"><summary>为什么正确率没变，达标次数却变了？</summary>

两张小卷都答对 4 题时，每张刚好 80%，都达标。改成前一张 5 题全对、后一张只对 3 题，只有前一张达标。再加上原本答对 10 题的 `r002`，全表达标次数从 3 次变成 2 次。两份报告仍然都是 40 题答对 28 题。

</details>

<details class="check-question"><summary>逐次平均和按题平均会一起变化吗？</summary>

原来逐次平均是 $(80+100+20+60)/4=65$，单位是百分数。拆成两次各对四题后，逐次平均是 $(80+80+100+20+60)/5=68$。如果第一条全对、第二条对三题，前两项改为 100 和 60，平均仍是 68%。按题算，三份报告都是 70%。网页额外展示了逐次平均，命令行的 `accuracy` 按题计算。

还可以选 `r004`，把 9 道对题全放到前 9 题，后 6 题全错。达标次数增至 3 次，逐次平均却降到 60%。每次练习长短不同，两种平均就给了每道题不同的分量。

</details>

<details class="check-question"><summary>只有原始四行，能知道小林先做对了哪几题吗？</summary>

不能。原记录只写了题数和答对数，两种分法都说得通。若要追查休息前后的表现，先记题号、作答次序和分段位置。不能拿刚才构造的两行补写小林的真实经历。

</details>

到[一次回答里的多条断言](./factuality-units)再试一次。那里的问题换成了每张卡是否至少有一条错，依然要先说清楚一行代表什么。

这道题还可以换成查答案。把每行看作一份回答，把一行里的题目看作回答中可单独核实的说法。[每份回答六条断言的两组算例](/zh-cn/models/gpt6-factuality#保持每份六条-能不能摆出那四个数)里，错的说法变少了，受影响的回答却变多了。再去[图例里认一次分母](/zh-cn/papers/gpt62-system-cards#read-the-legend)，看哪根柱子把整份回答算作一个单位。那里只要错一条就计入，和这里的八成达标线用法不同。

## 做完后留下什么

保留原始四行数据、一条实际运行命令和对应报告，再写两句说明：本次统计哪些记录，用什么达标标准。另记一次故意失败的输入及行号。

如果要扩展，可以先增加“按学习者分别汇总”，但先手算新样例的结果，再修改函数。不要一口气接数据库、聊天模型和网页界面；这样出了问题，才知道新增的哪一步需要检查。

本程序最后保存了全部记录和已见编号，内存随文件大小增长。后面处理训练语料时，还要学习流式处理、分块、去重和数据划分；这个小工具提供的是能追踪输入到报告的第一条完整路径。

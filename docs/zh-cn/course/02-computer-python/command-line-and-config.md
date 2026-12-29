---
id: course-python-command-config
title: 命令行与配置：换一次实验，不改一遍源码
description: 用 argparse 接收学习者和达标比例，把重复设置放进 JSON，明确命令覆盖、路径基准、帮助信息与退出状态。
kind: course
part: 第二编 · 电脑与 Python
order: 209
prerequisites:
  - id: course-python-git-reading-projects
    title: Git 与项目阅读：保存一次能解释清楚的改动
    link: ./git-and-reading-projects
related:
  - course-python-functions-dictionaries
  - course-python-text-files-json
  - course-python-exceptions-debugging
  - lab-practice-audit
goals:
  - 用命令行选项改变程序输入，不修改计算逻辑
  - 区分选项名称、选项值、类型转换和布尔开关
  - 解释命令行、配置文件和程序默认值的优先顺序
  - 正确定位配置和数据路径，并读懂程序退出码
sources:
  - title: Python sys.argv
    url: https://docs.python.org/3/library/sys.html#sys.argv
    version: 2026-12-10，核对脚本收到的参数列表及第 0 项的含义。
  - title: PowerShell about_Quoting_Rules
    url: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_quoting_rules
    version: 2026-12-10，核对带空格参数的引号规则。
  - title: Python — Argparse Tutorial
    url: https://docs.python.org/3/howto/argparse.html
    version: 2026-09-19 核查位置参数、命名选项、类型与开关；代码使用 Python 3.10+ 接口
  - title: Python argparse — default and type
    url: https://docs.python.org/3/library/argparse.html#default
    version: 2026-09-19 核查 None 默认值与类型转换规则
---

# 命令行与配置：换一次实验，不改一遍源码

现在的练习报告已经能运行。如果想把“八成算达标”改成“九成算达标”，你可以打开源码，把 `0.8` 改成 `0.9`。

改一次没问题。但要连续比较十个设置，再换一份数据，你很容易忘记哪次改了什么，或者把计算逻辑也改错。更方便的做法是让程序接收设置：源码说明怎样计算，命令说明这次用什么条件。

先看一条完整命令，暂时不用运行。它请检查器只看小林的记录，按九成算达标。

```shell
python -X utf8 labs/04-practice-audit/audit.py --learner 小林 --target-rate 0.9
```

命令里的这些值是**运行参数**。它们与模型里通过训练更新的“模型参数”不是一回事；同一个词，需要看它指的是哪一层。

本章先写一个独立小程序，再看配置如何接入现成检查器。命令中的 `python` 应是前面确认过的解释器；也可以换成虚拟环境解释器路径、`python3` 或 Windows 的 `py -3`。`-X utf8` 是 Python 自身的选项，启用 UTF-8 模式，放在脚本路径前；它尤其便于跨终端读取中文输出。

## 先让一个程序认识两个选项

在自己的 `llm-study` 目录中，新建 `options_demo.py`：

```python
import argparse

parser = argparse.ArgumentParser(description="查看本次练习报告的设置")
parser.add_argument("--learner", default="全部", help="准备查看的姓名")
parser.add_argument("--target-rate", type=float, default=0.8, help="达标比例，0到1")
parser.add_argument("--show-config", action="store_true", help="显示额外的设置说明")
args = parser.parse_args()

if not 0 <= args.target_rate <= 1:
    parser.error("--target-rate 必须在 0 到 1 之间")

print("准备查看：", args.learner)
print("达标比例：", args.target_rate)
if args.show_config:
    print("本程序只显示设置，还没有读取练习数据。")
```

在这个文件所在目录运行：

```shell
python -X utf8 options_demo.py
python -X utf8 options_demo.py --learner 小林 --target-rate 0.9
python -X utf8 options_demo.py --show-config
python -X utf8 options_demo.py --help
```

第一条使用默认姓名“全部”和比例 `0.8`。第二条显示“小林”和 `0.9`。第三条多显示一句说明。第四条展示选项用途并退出，不会继续打印报告设置。

`argparse` 属于标准库，无需安装。`ArgumentParser` 创建一个解析器对象，`add_argument` 告诉它接受哪些选项，`parse_args` 读取这次命令并返回保存结果的对象。默认的 `--help` 就是解析器提供的功能。[argparse 入门文档](https://docs.python.org/3/howto/argparse.html)

命令里写 `--target-rate`，Python 里通过 `args.target_rate` 取值。这里把选项名中的短横线换成下划线，才适合作为属性名。

### 选项名与选项值分开看

```text
--learner 小林
    ↑      ↑
  选项名  选项值
```

`--learner` 本身可以不写，程序会使用默认值；但一旦写了它，就需要后面的姓名。只写 `--learner` 会报缺少选项值。

如果一个值中含空格，用引号把它包成一个参数：

```shell
python -X utf8 options_demo.py --learner "小林 同学"
```

这一对引号圈定的是姓名。回想[终端与命令解释器](./files-paths-terminal)的分工。终端窗口显示你键入的文字，PowerShell 或 Bash 这样的命令解释器（shell）按自己的规则读这行命令。这里给姓名加上英文直引号，Python 就会收到一个含空格的值。只给这个值加引号，保留程序名与各个选项之间的分隔。

想亲眼确认，可以在同一目录新建 `show_args.py`。下面两行把脚本名后面的参数列出来。

```python
import sys
print(sys.argv[1:])
```

`sys.argv` 是 Python 脚本收到的参数列表。第 0 项是脚本名，`[1:]` 从第 1 项取到末尾。用同一个姓名试两遍。

```shell
python -X utf8 show_args.py --learner "小林 同学"
python -X utf8 show_args.py --learner 小林 同学
```

```text
['--learner', '小林 同学']
['--learner', '小林', '同学']
```

第一行有两个元素。第二行有三个，`同学` 单独占了一项。现在把脚本名换回 `options_demo.py`。第一条会显示完整姓名。第二条里，`--learner` 用掉了紧跟着的 `小林`，剩余的 `同学` 没有对应的位置。解析器会在标准错误中指出多出的参数，程序以退出码 2 结束。后面会练习如何查看退出码。

可以对照 [Python 的参数列表](https://docs.python.org/3/library/sys.html#sys.argv)和 [PowerShell 的引号规则](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_quoting_rules)查这两步。

还有一种叫**位置参数**。例如复制命令的来源路径和目标路径按位置区分，而不是靠 `--source` 等名字。我们这个小工具使用命名选项，便于读者在运行记录中直接看出含义。

## 类型转换和取值范围是两道检查

脚本从参数列表中读到的是字符串。`type=float` 让解析器把 `"0.9"` 转成小数 `0.9`。

尝试以下两条命令：

```shell
python -X utf8 options_demo.py --target-rate hello
python -X utf8 options_demo.py --target-rate 1.2
```

第一条连小数都不能转换，会在解析阶段失败。第二条可以转换成浮点数，但不符合“比例在 0 到 1 之间”的业务约定，会在后面的条件检查失败。

同样，`type=int` 不能代替“题数必须大于零”，`type=Path` 不能证明文件存在。把文字转成某种对象，只完成了一部分工作。

上面的范围判断也会拒绝 `nan` 这样的特殊浮点值，因为它无法满足大小范围条件。我们不把它当成“没有设置”；没有设置与设置了非法值需要分开。

## 布尔开关不需要再跟一个 True

`--show-config` 只表达“开”或“不开”，所以用了 `action="store_true"`。出现这个开关时，值为 `True`；不出现时为 `False`。

正确：

```shell
python -X utf8 options_demo.py --show-config
```

不符合本程序定义的写法：

```shell
python -X utf8 options_demo.py --show-config true
```

后面的 `true` 多出来了，并不是开关需要的值。也不要简单写 `type=bool` 来解析文字真假：Python 中非空字符串 `"False"` 的布尔转换仍为真。[argparse 的类型说明](https://docs.python.org/3/library/argparse.html#type)

### 同一个选项写两次，报告会用哪一个？ {#twice-rate}

你复制了昨天的命令，想把达标比例从 0.9 改成 0.5，顺手把新选项加到了末尾。先用上面的小程序试一次。

```shell
python -X utf8 options_demo.py --target-rate 0.9 --target-rate 0.5
```

程序显示 `0.5`。想象有一张表，`target_rate` 只占一格。第一次读到选项，往里填 0.9。第二次又填到同一格，最后读到的就是 0.5。这里用的是 [argparse 默认的保存方式](https://docs.python.org/3.13/library/argparse.html#action)。有些程序会把多次输入收集成列表，也有程序会拒绝重复，先看它怎么定义这个选项。

现在试试只写名字的前一半。

```shell
python -X utf8 options_demo.py --target 0.5
```

这份小程序也接受。它默认允许[没有歧义的长选项缩写](https://docs.python.org/3.13/library/argparse.html#allow-abbrev)。今天只有 `--target-rate` 以这些字母开头，明天若增加 `--target-count`，同样的命令就有两种解释。后面要用的练习记录检查器在创建解析器时写了 `allow_abbrev=False`，因此要求把选项名写完整。

**保留实验命令时，把旧值替换掉，每个这样的选项只写一次。** 运行后再从输出看实际采用的值。稍后可以在[练习记录检查器里互换两个门槛](../../labs/practice-audit#two-thresholds)，看看哪些报告数字会变。

## 从演示程序换到检查器 {#audit-directory}

刚才的 `options_demo.py` 只打印选项。现在要读真正的文件。一直跟着做的同学手里可能有两个目录，`llm-study` 里放着自己的小程序，`llm-git-practice` 里放着报告的两个版本。它们里面都没有自动多出一个 `labs` 目录。

1. 已有全书仓库或解压过入门包，可以直接找 `labs/04-practice-audit/audit.py`。还没有时，[下载本课与下一课的共用包](/labs/notebook-state/notebook-state.zip)，解压后打开 `notebook-state`。
2. 在**能看到 `labs` 的那一层**打开终端。Windows 用 `Get-ChildItem .\labs\04-practice-audit`，macOS 或 Linux 用 `ls ./labs/04-practice-audit`，看看有没有 `audit.py`、`configs` 和 `data`。
3. 用刚才核对过的 Python 3.10 或更新版本运行本课开头的命令。这次只用标准库。如果新终端里没有 `python`，用已确认的 `py -3` 或 `python3`。这里不需要复制上一个项目的 `.venv`。

先看 `input_record_count`，再找 `summary` 里的 `record_count`。明明读了 4 条，为什么报告里只剩 2 条？九成达标，到底有几次达标？

::: details 对照原文件，按每一次练习判分
打开 `labs/04-practice-audit/data/practice.jsonl`。前两行属于小林，分别答对 8/10 和 10/10。后两行属于小周。四行都要校验，筛选后只统计小林的两行。

小林合计答对 18/20，总体比例恰好是 0.9。逐次看，只有第二次够九成，所以 `met_count` 是 1。把门槛换成 0.8，两次都能达标，总体比例仍是 0.9。

前面自己写的四条记录都属于小林，总共答对 24/40。这次包里的四条记录合计是 28/40。两份文件都叫练习记录，读到的内容有差别。
:::

## 一组经常一起使用的设置，放进配置文件

如果每次都要指定同一份数据和达标比例，可以保存为 JSON。例如检查器自带的 `configs/default.json` 是：

```json
{
  "input": "../data/practice.jsonl",
  "target_rate": 0.8
}
```

这只是普通数据，不是 Python 代码。程序需要自己读取、解析和检查它，`argparse` 不会自动理解这份 JSON。

下面涉及解析器和路径的 Python 片段只解释检查器的写法，省略了其他步骤。留在刚才的终端里运行完整命令即可。

这个检查器约定配置只接受 `input` 和 `target_rate`。如果误写成 `target_arte`，程序会报未知字段，而不是悄悄忽略，然后用另一个数继续运行。配置文件最外层必须是一个对象，输入路径必须是非空字符串，比例也必须合法。

程序运行前先校验配置本身，再处理命令行覆盖。即使命令里另给了一个合法比例，错误的配置格式仍然会被报告；这样不会把本来有问题的配置藏起来。

### 谁覆盖谁，要写成明确规则

本实验的达标比例按下面顺序决定：

1. 命令里提供了 `--target-rate`，使用这个值。
2. 否则，配置里提供了 `target_rate`，使用配置值。
3. 配置也没给这个字段，才使用程序默认的 `0.8`。

为了区分“命令没给”和“命令给了 0”，检查器里的命令行选项没有把默认值直接写成 `0.8`，而是保留 `None`：

```python
parser.add_argument("--target-rate", type=float)
```

合并时明确判断：

```python
configured_rate = config.get("target_rate", 0.8)
if args.target_rate is None:
    rate = configured_rate
else:
    rate = args.target_rate
```

不要写成 `rate = args.target_rate or configured_rate`。因为 `0.0` 在真假判断中是假，合法的命令行零值会因此被错误覆盖。下面这个命令正好可以检查这种错误：

```shell
python -X utf8 labs/04-practice-audit/audit.py --target-rate 0
```

按我们的定义，零也是合法门槛。示例中四条记录都达到它，但答对题数和总体答对比例不因此变化。

## 路径从哪里开始，必须约定清楚

检查器目录是：

```text
labs/04-practice-audit/
├── audit.py
├── practice_io.py
├── practice_tools.py
├── configs/
│   └── default.json
└── data/
    └── practice.jsonl
```

默认配置中的 `../data/practice.jsonl` 从 `configs` 所在位置出发：先回上一层，再进入 `data`。无论终端当前在哪，只要使用的还是这份配置，默认数据仍指向同一个位置。

对应的计算是：

```python
config_path = args.config.resolve()
input_path = (config_path.parent / config["input"]).resolve()
```

但命令行直接给出的路径，本实验约定从**当前工作目录**出发：

```python
if args.input is not None:
    input_path = args.input.resolve()
```

两套规则不是 Python 自动替你决定的，是这个程序公开的约定。其他项目可能不同，阅读 README 时要核对。

默认配置文件本身从脚本位置查找：

```python
FOLDER = Path(__file__).resolve().parent
```

所以从别的目录用 `audit.py` 的绝对路径运行，仍可以找到自带配置。反过来，若在命令行写了一个相对 `--config` 路径，它就按终端当前目录解释。

## 看报告，也看程序有没有成功退出

程序把正常结果写到**标准输出**，把错误消息写到**标准错误**。平时终端可能把两者都显示在同一个窗口，但其他程序可以分别接收它们。

此外，程序结束时会返回一个小整数，叫**退出码**。本检查器约定：

| 退出码 | 含义 |
|---:|---|
| 0 | 本次处理成功；帮助信息正常显示并退出也是 0 |
| 1 | 配置、文件、数据校验或保存失败 |
| 2 | 命令行选项解析失败，例如选项名拼错或小数值无法转换 |

退出码的具体约定依程序而定，不能把这张表当所有软件的通用分类。对本实验，先运行一条命令，再立即查看：

Windows PowerShell：

```powershell
$LASTEXITCODE
```

macOS / Linux 常见 shell：

```bash
echo $?
```

中间不要再执行另一个外部程序，否则看到的可能已经是另一个程序的状态。输出了一行字也不代表成功；例如错误消息同样会显示文字。

### 同一个 1.2，为什么两次退出码不同？ {#exit-code}

在 `llm-study` 运行过的 `options_demo.py --target-rate 1.2` 会让解析器报错。在能看见 `labs` 的目录里试下面三条，每次只运行一条，立刻查看退出码，再试下一条。

```shell
python -X utf8 labs/04-practice-audit/audit.py --target-rate hello
python -X utf8 labs/04-practice-audit/audit.py --target-rate 1.2
python -X utf8 labs/04-practice-audit/audit.py --target-rate 0
```

::: details 依次应该得到 2、1、0
`hello` 不能转换为小数，解析选项就失败了。第二条的 `1.2` 能转成小数，随后检查器在合并设置时才发现数值越界，报告处理失败。前面的小程序则直接调用 `parser.error` 报告越界，因此它遇到 `1.2` 也返回 2。

第三条的 0 合法。这次没有指定姓名，4 条记录全部达标。核对一下报告中还有没有 28 道答对、40 道总题数。
:::

## 保留本次实际设置

实验报告除了统计值，还应该说明本次采用了什么条件。检查器会写入实际 `target_rate` 和筛选的 `learner`。当命令覆盖配置时，报告显示覆盖后的值。

不过，仅有一个报告文件还不足以完全复查。报告中的输入文件名可能与别人的同名文件内容不同。至少要一起保留输入数据、配置、命令与代码版本；以后训练模型，还会增加权重版本、随机设置等条件。

随机种子是控制某些随机过程起点的设置，不是保证所有软件、设备都得到完全相同结果的按钮。当前检查器没有随机抽样或训练，不需要凭空添加一个 seed 选项。

## 练习

### 1. 默认值、配置值和命令值分别是 0.8、0.9、0，最后用哪个

<details><summary>展开解答</summary>

按本实验规则用 0。判断是否提供命令值时检查 `is None`，不能把零误判成“没有提供”。

</details>

### 2. `--target-rate 0.9` 能解析，为什么配置中的 `"target_rate": "0.9"` 却报错

<details><summary>展开解答</summary>

命令行值原本是文字，解析器按 `type=float` 转换。JSON 自己有数字类型，配置约定要求直接写 `0.9` 而不是带引号的字符串。两个入口各有明确合同，不自动对所有数据做宽松猜测。

</details>

### 3. 在配置中写 `"input": "../data/practice.jsonl"`，换终端目录后会指向另一个文件吗

<details><summary>展开解答</summary>

只要仍使用同一份配置，在本实验中不会，因为这个相对路径从配置所在目录出发。命令行直接写的相对 `--input` 则会受当前目录影响。

</details>

### 4. 只想检查参数是否认识，能否用 `--help` 判断数据一定正确

<details><summary>展开解答</summary>

不能。`--help` 显示选项并正常退出，没有执行后面的数据读取和校验。它证明程序能启动到参数解析这一步，不证明完整处理流程成功。

</details>

### 5. 配置中把比例写成 `true`，是否等价于数字 1

<details><summary>展开解答</summary>

不等价于本项目允许的配置。JSON 的 `true` 解析为 Python 布尔值，检查器明确拒绝它作为比例。Python 中布尔值具有一些整数行为，不表示业务数据应把二者混用。

</details>

接着完成[练习记录检查器实验](../../labs/practice-audit)，把命令、配置、校验和报告放在一起跑一遍。那一页会故意给你两份坏数据，检查程序能否说清错误发生在哪里。

跑完检查器，想象一下，你能把程序分两段运行。第一段读入配置，第二段根据读到的值生成报告。你改了配置文件里的比例，只重跑第二段，报告会用新比例吗？下一课用 [Notebook 和脚本](./notebooks-and-scripts)追踪程序到底读到了哪一次的值。

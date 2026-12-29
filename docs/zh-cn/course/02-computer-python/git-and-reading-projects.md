---
id: course-python-git-reading-projects
title: Git 与项目阅读：保存一次能解释清楚的改动
description: 在独立练习目录中建立本地仓库，区分文件、暂存区和提交，再沿运行入口、调用关系、数据与检查程序读懂一个学习助手项目。
kind: course
part: 第二编 · 电脑与 Python
order: 208
prerequisites:
  - id: course-python-classes-objects
    title: 类与对象：让每个人有一本独立的练习记录
    link: ./classes-and-objects
related:
  - course-files-paths-terminal
  - course-python-install-environments
  - course-python-text-files-json
  - course-python-exceptions-debugging
goals:
  - 在独立目录中建立本地 Git 仓库并完成提交
  - 区分工作区、暂存区、提交和远程仓库
  - 检查每次将要保存的改动，理解撤回暂存与丢弃文件改动的不同
  - 使用分支保存一种可比较的实验方案
  - 从入口和数据流阅读项目，核对运行条件与结果
sources:
  - title: Pro Git — Installing Git
    url: https://git-scm.com/book/en/v2/Getting-Started-Installing-Git
    version: 2026-09-19 核查
  - title: Git commit 命令文档
    url: https://git-scm.com/docs/git-commit
    version: Git 2.55.0 文档，2026-09-19 核查
  - title: Git diff 文档
    url: https://git-scm.com/docs/git-diff
    version: 2026-09-19 核查
  - title: Git restore 文档
    url: https://git-scm.com/docs/git-restore
    version: 2026-09-19 核查
  - title: Git switch 文档
    url: https://git-scm.com/docs/git-switch
    version: 2026-09-19 核查
  - title: Git ignore 文档
    url: https://git-scm.com/docs/gitignore
    version: 2026-09-19 核查
  - title: Git merge 文档
    url: https://git-scm.com/docs/git-merge
    version: 2026-12-10，核对非重叠修改与合并提交前暂停。
  - title: Git status 的短格式
    url: https://git-scm.com/docs/git-status
    version: 2026-12-10，核对普通已跟踪文件的两列状态。
  - title: Git revisions 的冒号路径
    url: https://git-scm.com/docs/gitrevisions
    version: 2026-12-10，核对 HEAD 与暂存区的文件读取写法。
  - title: git clone 的历史深度、对象过滤和初始目录
    url: https://git-scm.com/docs/git-clone
    version: 2026-12-26，核对 depth、filter 与 sparse 的不同作用。
  - title: git sparse-checkout 的目录选择
    url: https://git-scm.com/docs/git-sparse-checkout
    version: 2026-12-26，核对默认目录模式、set、add、list 和缩小范围时忽略文件的处理。
  - title: Python __main__ 文档
    url: https://docs.python.org/3/library/__main__.html
    version: Python 3.14 文档，2026-09-19 核查
---

<script setup>
import GitVersions from '../../../.vitepress/theme/components/GitVersions.vue'
</script>

# Git 与项目阅读：保存一次能解释清楚的改动

你刚把学习助手的输出改成百分比，又发现空记录时报错。应该退回哪个版本？如果文件名已经变成 `report-最终版-再改2.py`，光凭名字很难回答。

**Git** 用来记录文件版本。我们可以保存“输入校验已经通过”的一版，再做修改，查看到底改了哪几行。它不会判断算法正确，也不会代替数据备份，但可以让一次修改有清楚的前后关系。

这一章新建一个独立的小项目，把前面已经会的 JSON 加载和统计放进去。先亲手保存几个版本，再用同一个项目练习阅读入口、调用关系和检查程序。

## 先确认命令可用，再选一个空目录

在终端运行：

```shell
git --version
```

能看到 `git version ...` 就说明当前终端可以找到 Git。下面使用 `git switch`、`git restore` 和 `git init -b`，需要 Git 2.28 或更新版本。没有安装时，按系统选择：

- **Windows**：从 [Git for Windows 官网](https://gitforwindows.org/)获取安装程序，使用当前稳定版。安装完成后重新打开 PowerShell，再核对 `git --version`。
- **macOS**：先运行 `git --version`；系统可能提示安装 Xcode 命令行工具，按提示完成后重试。
- **Ubuntu / Debian**：可在终端运行 `sudo apt update`，再运行 `sudo apt install git`。其他 Linux 发行版使用各自的软件包管理器。

这些是 [Git 官方安装说明](https://git-scm.com/book/en/v2/Getting-Started-Installing-Git)列出的常见安装路径。Git 不是 Python 包，不需要用 `pip install git` 来完成这里的安装。

用文件管理器在个人目录中新建一个空文件夹 `llm-git-practice`，不要放进已有项目的目录里。如果同名目录已经存在，另选新名字，并同步替换下面的路径。也不要把原 `llm-study` 整个复制过来；这次只放入明确列出的练习文件。

Windows PowerShell 进入目录并确认位置：

```powershell
Set-Location (Join-Path $HOME "llm-git-practice")
Get-Location
Get-ChildItem -Force
```

macOS/Linux：

```bash
cd "$HOME/llm-git-practice"
pwd
ls -a
```

确认显示的确实是新目录，里面没有已有项目或 `.git`，再继续。后面所有 Git 命令都在这个目录中运行，三个系统写法相同。

## Git 在哪里保存历史

运行：

```shell
git init -b main
git config --local user.name "学习者"
git config --local user.email "learner@example.com"
git status
```

第一行创建本地仓库，初始分支名为 `main`；目录中会出现 `.git`，历史和其他版本管理信息保存在这里。后两行设置当前仓库的提交署名，`--local` 表示仅对这一仓库生效。示例邮箱用于本地练习；署名会写进提交，正式项目应使用自己希望公开的署名与邮箱。

设置署名不等于登录 GitHub。**Git 是版本管理工具，GitHub 是托管 Git 仓库的一种网站服务。** 这里所有提交都在本地发生，`git commit` 不会自动上传文件。[git init](https://git-scm.com/docs/git-init)和 [git config](https://git-scm.com/docs/git-config)文档分别说明这两步的作用。

`git status` 现在应说明处于 `main`，还没有提交。输出语言、提示文字可能因安装而异，不必逐字相同。

## 放入一份真的能运行的小项目

项目文件如下：

```text
llm-git-practice/
├── .gitignore
├── README.md
├── practice_tools.py
├── practice_io.py
├── report.py
├── check_report.py
└── data/
    └── practice.json
```

把[函数与字典](./functions-and-dictionaries)中完整的 `practice_tools.py`、[文本文件与 JSON](./text-files-and-json)中完整的 `practice_io.py` 复制到这里。只复制这两个源文件，不复制旧环境。它们都只依赖 Python 标准库，不需要额外安装第三方包。

在编辑器中新建 `.gitignore`，注意名字前面的点，也不要保存成 `.gitignore.txt`：

```text
.venv/
__pycache__/
*.pyc
/data/private/
/runs/
.env
```

这份文件告诉 Git，默认忽略未被跟踪的虚拟环境、Python 缓存、私有数据目录、运行产物目录和 `.env` 文件。`*.pyc` 中的 `*` 可以匹配一段名字；`/runs/` 前面的斜杠表示本仓库根目录下的这个目录。

忽略规则不是加密，也不会把已经提交过的文件从历史中抹去。源代码、小型虚构样例和运行说明适合记录；个人数据、访问密钥、大型模型权重应有另外的管理方式。不要把训练产物全塞进 Git，指望它代替模型存储。[gitignore 文档](https://git-scm.com/docs/gitignore)明确区分了已跟踪文件与未跟踪文件的处理。

`README.md` 先写两段文字：

```markdown
# 练习记录统计

这个小项目读取 data/practice.json，检查字段后统计练习结果。

使用 Python 3，只依赖标准库。在本目录用已经确认的 Python 解释器运行下面两条命令。第一条显示报告，第二条检查统计口径。

    python report.py
    python check_report.py
```

README 是项目入口说明，通常用 Markdown 编写；这里的 `#` 表示一级标题。

新建 `data` 文件夹，保存 `data/practice.json`：

```json
[
  {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
  {"id": "r002", "learner": "小林", "question_count": 10, "correct": 10},
  {"id": "r003", "learner": "小林", "question_count": 10, "correct": 6},
  {"id": "r004", "learner": "小林", "question_count": 10, "correct": 0}
]
```

`report.py` 内容如下：

```python
from pathlib import Path
from practice_io import load_records_json
from practice_tools import summarize


def main():
    path = Path(__file__).resolve().parent / "data" / "practice.json"
    records = load_records_json(path)
    result = summarize(records)
    print("记录数：", result["record_count"])
    if result["accuracy"] is None:
        print("没有题目可计算比例")
    else:
        print("总体答对比例：", result["accuracy"])


if __name__ == "__main__":
    main()
```

最后两行是新的写法，下文会解释。先把完整程序保存好。

`check_report.py` 内容如下：

```python
from practice_tools import summarize

if not __debug__:
    raise RuntimeError("断言已关闭，请用普通模式运行 check_report.py")

records = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小林", "question_count": 5, "correct": 1},
]
result = summarize(records)
assert result["total_correct"] == 9
assert result["total_questions"] == 15
assert abs(result["accuracy"] - 0.6) < 1e-12
assert summarize([])["accuracy"] is None
print("检查通过")
```

按照[安装 Python 与隔离依赖](./python-install-environments)的方法，在**新目录里**建立 `.venv`。如果沿用本书的 Python 3.14，Windows 使用 `py -V:3.14 -m venv .venv`，macOS 使用 `python3.14 -m venv .venv`，Ubuntu 使用已核对版本的 `python3 -m venv .venv`。如果前文选用了其他已安装版本，就使用当时已经核对的解释器命令创建环境。

Windows 运行：

```powershell
.\.venv\Scripts\python.exe report.py
.\.venv\Scripts\python.exe check_report.py
```

macOS/Linux 运行：

```bash
./.venv/bin/python report.py
./.venv/bin/python check_report.py
```

第一条应输出 4 条记录、总体答对比例 0.6。第二条应输出“检查通过”。如果导入失败，核对两个被复制的源文件是否与脚本同目录。若提示断言已关闭，按[断言实验](./exceptions-and-debugging#没有报错的程序-也要有可核对的答案)改用普通模式。

两个程序都能算出 0.6，输入却不同。报告读文件，算的是 24/40。检查程序在自己的代码里写了两条记录，算的是 9/15。它能检查统计公式，无法替你判断磁盘上那四条记录是否正确。先让这两个程序都能运行，再保存第一版。

## 文件保存了，为什么还要 `add` 和 `commit`

Git 中有三个需要分开的地方：

| 名称 | 放的是什么 | 本例中怎样改变它 |
|---|---|---|
| 工作区 | 编辑器里实际读写的文件 | 保存 `report.py` |
| 暂存区，也叫索引 | 准备进入下一次提交的文件版本 | `git add report.py` |
| 提交 | 已记录的一次项目快照及说明 | `git commit -m "说明文字"` |

`add` 记录的是执行该命令时的文件内容。之后再修改文件，并不会自动改变刚刚暂存的版本。这样的中间步骤让我们有机会检查“这一版到底准备保存什么”。

运行：

```shell
git status --short
git add .gitignore README.md practice_tools.py practice_io.py report.py check_report.py data/practice.json
git diff --staged
```

第一次查看时，`??` 表示未跟踪的文件。暂存后，`git diff --staged` 显示即将提交的内容。首次提交时相当于和空项目比较，因此都是新增内容。输出进入分页界面时，按 `q` 退出，返回终端再输下一条命令。

核对只有刚才的七个文件后提交：

```shell
git commit -m "加入练习记录统计与检查"
git status
git log --oneline -3
```

`-m` 后面是提交说明。它应该说明实际改了什么，不必写“update”后再靠记忆猜。这里没有使用编辑器交互输入提交消息，便于直接运行。

提交完成后，`status` 应显示工作区干净；`.venv` 和缓存仍然在磁盘上，但被忽略，不妨碍这个状态。`log --oneline -3` 显示最多三条最近提交，当前只有一条。前面的短字符串是提交标识，与你这里的结果不必相同。

按照 [git commit 文档](https://git-scm.com/docs/git-commit)，提交保存的是索引中的内容。这件事值得用下一节亲自核对一次。

## 同一个文件可以同时有两份未提交的变化

在 `README.md` 最后新加一段：

```text
空记录不会当作零分。
```

保存后运行：

```shell
git diff -- README.md
git add README.md
```

接着在同一个文件最后再加一段，保存，但先别再次 `add`：

```text
坏记录会报告错误。
```

现在分别查看：

```shell
git status --short
git diff --staged -- README.md
git diff -- README.md
```

在这个精确顺序下，`status --short` 对 README 应显示 `MM`。两个位置分别表示暂存区相对最近提交有改动、工作区相对暂存区也有改动。

`--staged` 的差异应包含“空记录”那一段；不带 `--staged` 的差异应包含“坏记录”那一段。`--` 把后面的文件路径与前面的命令选项分开。[git diff 文档](https://git-scm.com/docs/git-diff)详细列出了这些比较对象。

现在提交：

```shell
git commit -m "说明空记录处理"
git show HEAD:README.md
git status --short
```

`HEAD` 在这里指当前分支最近的提交。`HEAD:README.md` 表示读取该提交里的 README。你应能看到“空记录”，看不到“坏记录”，因为后者尚未暂存。这条命令只是显示历史中的文件内容，不覆盖工作区文件。当前工作区里的 README 仍保留两段文字。

## 撤回暂存，不等于丢掉改动

先暂存剩下那一段，然后练习撤回暂存：

```shell
git add README.md
git restore --staged README.md
git status --short
git diff -- README.md
```

`git restore --staged` 默认用 `HEAD` 对应版本恢复暂存区，工作区文件保持不变。“坏记录”那一段仍在编辑器里，也能在未暂存的差异中看到。

确认这是要保存的改动，再完成第三次提交：

```shell
git add README.md
git commit -m "说明坏记录处理"
git status
```

请把 `git restore --staged README.md` 与 `git restore README.md` 分开记。**不带 `--staged` 的后者默认用暂存区内容覆盖工作区文件，会丢弃相应的未暂存修改。** 在没有其他副本时，这部分内容未必能靠 Git 找回。只有已经查看差异、明确准备舍弃的文件才使用它；本章主线不需要执行这一操作。[restore 文档](https://git-scm.com/docs/git-restore)给出了源与目标的具体规则。

同样，`git diff` 没有输出不表示目录里什么都没改：新建但未跟踪的文件不会自动进入普通差异视图，要结合 `git status` 一起看。

## 明明改回了原样，为什么还能提交

给第一条练习补上两道漏记的题，答对数仍是 8。把 `question_count` 从 10 改为 12，保存并暂存。随后发现这两道题属于下次练习，于是把 12 改回 10，保存后没有再暂存。现在直接提交，会记下几道题？

下面已经停在最后一步。先看三处数字，点“提交暂存内容”，再看哪一处变了。点“从头试”可以从三个 10 开始，依次改成 12、暂存、改回 10。这里模拟一个已跟踪文件，不会改动电脑上的仓库。

<GitVersions />

最容易漏掉的是两个方向相反的修改。以下三条命令只查看差异。要在本地重做，请在完成前三次提交、工作区干净的练习目录里，按上面顺序编辑第一条题数，中间只执行一次 `git add data/practice.json`。保持文件其余内容和换行不变，先别提交。

```shell
git diff HEAD -- data/practice.json
git diff --staged -- data/practice.json
git diff -- data/practice.json
```

第一条比较最近提交和磁盘文件，两端都是 10，所以没有输出。第二条看见 10 变成 12，第三条看见 12 变回 10。此时 [短格式状态](https://git-scm.com/docs/git-status) 显示 `MM`。想直接看中间那一版，运行 `git show :data/practice.json`。按 [Git 的路径写法](https://git-scm.com/docs/gitrevisions)，开头只写冒号，读的是暂存区里的内容。

现在运行报告，读到磁盘上的 24/40。即使检查程序也通过，下一次普通提交仍会把总题数 42 保存下来。别人只拿到这个提交，报告就会算出 24/42。把要提交的版本和实际运行的版本对齐，才能用这次运行解释这次提交。

如果在本地做了这个小练习，先确认工作区的第一条已改回 10，并且仅暂存了本次题数变化。运行 `git restore --staged -- data/practice.json` 撤回暂存，用 `git status --short` 确认没有待提交或未暂存的变动，再做下面的分支练习。只点过网页按钮就可以直接往下读。

## 用一个分支比较百分比显示

现在项目能运行，工作区干净。我们想试试将 0.6 显示成 60.0%，同时保留原来那一版。

```shell
git switch -c percent-display
```

**分支**可以理解为一条可以继续向前记录的版本线索。这个命令从当前提交创建名为 `percent-display` 的分支并切换过去。它不会额外复制一个项目文件夹。

在 `report.py` 中，把这一行：

```python
        print("总体答对比例：", result["accuracy"])
```

替换成：

```python
        print("总体答对百分比：", str(result["accuracy"] * 100) + "%")
```

这是替换原文件中一行的片段，保持原来的缩进。运行 `report.py`，应显示 `总体答对百分比： 60.0%`。再运行 `check_report.py`，统计检查仍应通过；我们只改变显示，统计函数仍返回 0 到 1 的比例。

检查改动并提交：

```shell
git diff -- report.py
git add report.py
git commit -m "将答对比例显示为百分比"
git switch main
```

此时重新打开 `report.py`，应看到原先的比例显示。再执行：

```shell
git switch percent-display
git log --oneline --all --graph --decorate
```

会回到百分比分支。`--all` 显示各个引用可达的历史，`--graph` 画出提交间的连线，`--decorate` 在提交旁标出分支名。找到标有 `HEAD -> percent-display` 的提交，再往前看一行，标有 `main` 的提交仍保留原来的比例显示。

切换分支会更新工作区中的已跟踪文件。若本地未提交改动会被覆盖，Git 通常会拒绝切换并提示文件名；有些不冲突的修改也可能随切换保留，不能把分支理解成自动隔离所有未提交编辑。初学时先用 `git status` 核对并提交当前要保留的工作，再切换最清楚。[git switch 文档](https://git-scm.com/docs/git-switch)说明了这些条件。

## 为什么 `import report` 没有直接打印报告

回到 `report.py` 最后两行：

```python
if __name__ == "__main__":
    main()
```

Python 会给每个模块设置 `__name__`。直接运行 `python report.py` 时，这个文件的 `__name__` 是 `"__main__"`，条件成立，就调用 `main()`。在另一个文件中写 `import report` 时，它通常是 `"report"`，条件不成立，于是只定义函数，不自动读文件、打印报告。

名字 `main` 是这里自己取的函数名；Python 不会因为它叫 `main` 就自动调用。让它执行的是最后那条 `main()`。

在终端可以这样观察，Windows 使用环境中的 Python：

```powershell
.\.venv\Scripts\python.exe -c "import report; print(report.__name__)"
```

macOS/Linux：

```bash
./.venv/bin/python -c "import report; print(report.__name__)"
```

`-c` 表示把后面的字符串当作 Python 代码运行。这里只应打印 `report`，没有成绩报告。这个结构让“可导入的功能”和“直接运行时要做的事”清楚分开；[Python __main__ 文档](https://docs.python.org/3/library/__main__.html)有进一步说明。

## 拿到一个项目，不必从第一行读到最后一行

先看自己停在哪条分支。刚按上面的命令切回 `percent-display` 时，屏幕上看到的是 `60.0%`。现在用一个具体问题引导阅读，**显示百分比之前，程序里的 0.6 是从哪里算出来的？**

先读 README，它说明输入路径和运行命令。再打开 `report.py`，从最后的入口条件进入 `main()`。你会看到下面这条路径：

```text
data/practice.json
    → load_records_json：读取文字，解析 JSON，校验记录
    → summarize：校验记录，累加题数，计算总体比例
    → main：按空记录或有效比例分别显示
```

这次 `load_records_json` 与 `summarize` 都会校验一次，因为两个函数都允许独立调用。小样例里重复检查的成本很低，换来较清楚的调用条件；大数据流程需要评估这类重复工作，不能只凭函数名猜测成本。

然后带着四个问题去读具体函数：

1. **进来的是什么？** `load_records_json` 接收路径，返回字典组成的列表；`summarize` 接收列表。
2. **允许哪些输入？** `validate_record` 要求题数是整数且范围合法；`validate_records` 还检查编号重复。
3. **输出是什么？** 统计返回字典，包含计数与可能为 `None` 的比例。
4. **失败会怎样？** 文件、JSON 或字段错误会抛出异常；本章入口保留回溯，方便练习定位，不会装作空数据继续统计。

最后看 `check_report.py`：它有不同题量的 8/10 和 1/5，能区分总体比例与每次比例的平均值。这些小输入常常比一长段说明更快暴露程序的真实约定，但几个检查通过，也不能证明所有情况都正确。

如果你想追踪一个名字，可以在编辑器中使用“在文件中查找”，搜索 `def summarize` 找到定义，再搜索 `summarize(` 找到调用。项目变大后再使用“转到定义”等工具。先搞清这一次调用，而不是强迫自己一开始就理解所有文件。

## 阅读别人仓库时再多核对几件事

真实项目可能有 `pyproject.toml`、`requirements.txt`、`src`、`tests`、`configs`、`notebooks` 等文件或目录。名字能给线索，但不能证明内容：`tests` 往往存自动检查，`configs` 往往存运行配置，具体用途仍以项目为准。

从 README 的一条最小运行命令出发，核对支持的 Python 与依赖版本、需要的输入或下载、运行资源、预期输出。再找到入口文件，跟踪自己关心的一条数据路径。安装依赖时沿用[隔离环境](./python-install-environments)的方法；目录中有安装脚本，不表示读代码必须先执行它。

`git clone` 会把已有仓库复制到本地，通常带来历史并配置一个指向来源的远程名 `origin`；复制来源可能是远程地址，也可以是本地仓库。网页的 ZIP 下载通常只给一份文件快照，不包含完整 Git 历史。克隆到本地不等于创建了你自己的公开 GitHub 项目，也不会自动把后续改动发给上游。[git clone 文档](https://git-scm.com/docs/git-clone)说明了它创建的本地结构。

要让自己的阅读记录可复查，可以在项目目录运行：

```shell
git rev-parse HEAD
git status --short
```

前者显示当前提交的完整标识，后者说明本地是否还有未提交差异。只写“我用的是最新版”无法让别人复现同一份代码；只记录提交号而忽略自己修改过的文件，同样不够。

许可证也要读。能下载源码不自动等于可以随意再发布；模型权重、数据集、代码可能各有不同条款。这个小项目中的虚构记录方便练习，但不能代表真实学习者数据的授权情况。

## 只取两个实验，为什么还会有别的文件？ {#selected-labs}

你只想改一下第 4 个实验的判分规则。要是只想运行它，直接下载[前四个实验的小包](/labs/first-four-labs/first-four-labs.zip)就够了。若想保留提交号、用 `git diff` 对照自己的改动，可以让 Git 先取一小部分。

下面是选做练习。另开一个终端，进入放项目的**父目录**。把前面练习用的仓库留在原处。确认这里还没有名叫 `llm-labs` 的目录。需要能访问本书仓库，建议用近期版本的 Git。下面的组合用 Git 2.47 验过。

```shell
git clone --depth 1 --filter=blob:none --sparse --branch main --no-tags https://github.com/DocJlm/llm-from-zero.git llm-labs
```

现在打开新建的 `llm-labs`。你会看到 README 等顶层文件，却看不到 `labs` 目录。这是三项选择一起起作用的结果。

| 想少取什么 | 选项 | 具体效果 |
| --- | --- | --- |
| 早期提交 | `--depth 1` | 先取选定分支最新的一次提交。只加这一项，当前版本里的大文件仍可能全部下载 |
| 暂时用不到的文件内容 | `--filter=blob:none` | Git 先取提交和目录信息，服务器支持过滤时，等需要文件内容再取 |
| 工作区里展开的目录 | `--sparse` | 从顶层文件开始，随后自己选目录。顶层文件一旦要显示，也要有相应内容 |

这两种按需操作分别叫**部分克隆**和**稀疏检出**。如果服务器提示忽略过滤条件，实际传输可能大得多。没有网络时，也不能指望第一次打开一个尚未取回的文件。

### 先跑检查器，再增加一个目录

在新建的 `llm-labs` 目录打开终端，先运行下面三行。下面两段里的 `python` 都指已经确认过的 Python 3.10 或更新版本。若上一章用的是 `python3`，这里也相应替换。新终端未必继承另一个窗口的激活状态。

```shell
git sparse-checkout set labs/04-practice-audit
git sparse-checkout list
python -B -X utf8 labs/04-practice-audit/audit.py --learner 小林
```

第二行会列出刚选的目录。第三行读取四条虚构记录，只统计小林的两条。你应该能在 `summary` 里找到 18 道正确、20 道题、正确比例 0.9。`-B` 让 Python 这次运行不写入字节码缓存。

接下来想看看[第一课](../01-understanding-models/model-parameters-training)的训练代码。保留刚才的选择，用 `add` 再加一个目录。

```shell
git sparse-checkout add labs/01-one-parameter
git sparse-checkout list
python -B -X utf8 labs/01-one-parameter/train.py --steps 4 --rate 0.1 --input 3
git status --short
```

这次列表里有两个实验目录。训练程序最后一行给出 `1.875000 * 3 = 5.625000`。如果没有改文件，最后一条命令没有输出。这里的 `git sparse-checkout add` 增加的是要展开的目录。前面用的 `git add` 才是把文件内容放进暂存区。

<details class="check-question">
<summary>目录里又看不到第一个实验了，断网还能把它找回来吗？</summary>

假设刚才两次都跑通了，代码没有改过。此时重新用 `set` 只选第 4 个实验，第 1 个实验会从工作区收起。它的文件内容通常仍在 `.git` 中。只要所需内容都还在，就能离线用同一条 `add` 命令把它重新展开。

对比两种情况。第一次选第 4 个实验之后，训练脚本还没取回来。后来取过它又收起，脚本在文件管理器中同样看不见，Git 却已经存了它。这也解释了为什么**收起目录不一定能收回下载占用的空间**。

这里仅讨论新建的练习副本。换到自己的项目时，先另存要保留的输出、笔记和本地配置。缩小范围时，被忽略的文件也可能随目录一起清除。`git status --short` 通常不列出它们。

</details>

本例用默认的目录选择方式。选中目录会连同子目录一起展开，顶层和通往该目录的各层直属文件也会保留。其他实验可能还会读取共享代码、数据或权重。先看相应 README，再决定要增加哪些目录。这份小副本也缺少完整网站的构建输入。

## 选做：两边都能数参数，合并后为什么报错

模型实验里，一个人改宽度，另一个人改注意力头数。两处修改分别测过，Git 也能把它们合到一起。这样就能开始训练了吗？

这里借用 [Lab02 参数计数](../../labs/count-model-parameters)的一个条件。想象要把一排数字平均分成若干组，这一排的长度叫宽度，每组对应一个头。这个模型要求每组分到整数个位置。先不用懂注意力的计算，做除法就能预判结果。

### 给两种改动同一个起点

在个人目录下另建一个空文件夹 `llm-merge-practice`，与上面的练习仓库并列。先按本章开头的方法进入并确认是空目录。从 Lab02 的入门实验包取出 `labs/02-model-budget/count_model.py`，只把这个文件复制到新目录。旁边新建 `shape.py`，保存为 UTF-8。

```python
from count_model import Architecture, describe

config = Architecture(
    width=512,
    layers=6,
    heads=8,
)
print("每头维度", config.width // config.heads)
print("参数个数", describe(config)["total_parameters"])
```

后面的 `python` 都指向你已核对的 Python 3.10 或更新版本。先运行 `python shape.py`，应显示每头维度 64，参数个数 70426624。核对无误后，在这个新目录执行下面的命令。

```shell
git init -b main
git config --local user.name "学习者"
git config --local user.email "learner@example.com"
git add count_model.py shape.py
git commit -m "记录宽度 512 和 8 个头的起点"
git switch -c wider
```

### 分别试两种改法

在 `wider` 分支只把 `width=512` 改为 `width=528`。保存，运行 `python shape.py`。看到每头维度 66 后，提交并回到起点。

```shell
git add shape.py
git commit -m "把宽度改到 528"
git switch main
```

重新打开文件，确认宽度恢复到 512。在 `main` 分支只把 `heads=8` 改为 `heads=32`。保存后再运行 `python shape.py`。这次每头维度是 16，参数个数仍是 70426624。在这个计数器里，固定总宽度、只改变分组，投影矩阵的总大小没有变。后面可以在[多头注意力](../06-transformer/multi-head)里看拆分过程。

```shell
git add shape.py
git commit -m "把头数改到 32"
git status --short
```

`count_model.py` 被导入时可能产生未跟踪的 `__pycache__/`，留在目录里即可。此处只提交指定文件。确认没有尚未保存的编辑，也没有其他暂存内容。

### 合到一起，先别提交

```shell
git merge --no-ff --no-commit wider
git diff --name-only --diff-filter=U
git diff --staged -- shape.py
```

[合并命令](https://git-scm.com/docs/git-merge)把另一条分支的改动带到当前分支。`--no-ff` 要求合并时保留合并提交，`--no-commit` 让 Git 在创建它之前停下来。在本例中，第二条命令不会列出待解决冲突的文件。第三条只显示宽度从 512 改为 528，因为 32 个头已经在当前分支里。

打开 `shape.py`，先找出这两个数。运行 `python shape.py`，这一次**预期失败**。528 除以 32，商是 16，余下 16。两个分支分别满足的整除条件，在合并后失效了。Git 可以合并两处文字，它不会替我们调用模型配置的检查程序。

为保留 32 个头，这次另选宽度 576。把 `width=528` 改为 `width=576`，保存并确认 `python shape.py` 显示每头维度 18。核对后再完成合并。

```shell
git add shape.py
git diff --staged -- shape.py
git commit -m "合并宽度与头数改动，选用可均分为 32 组的宽度 576"
git log --oneline --graph -4
```

最后一张提交图有两个分支汇合的位置。576 是为了演示满足约束而选的数。是否值得采用，还要比较参数量、计算开销和模型表现。这里全程只运行了参数计数器。

## 常见卡点

| 现象 | 处理方向 |
|---|---|
| `git` 无法识别 | 确认已安装并重开终端，核对当前命令搜索路径 |
| `not a git repository` | 用当前位置命令确认目录；不要为了消除报错就对任意目录运行 `git init` |
| 提交要求设置身份 | 在练习仓库设置 `user.name` 与 `user.email`，再重试提交 |
| `nothing to commit` | 查看 `status`：可能没改动、没暂存，或新文件被忽略 |
| `diff` 为空，但 `status` 显示 `??` | 文件仍未跟踪；先确认内容，再显式暂存 |
| 换行格式提示 `LF` 与 `CRLF` | 这是文本换行表示的提示，先看实际差异；不要因此整体重写文件或改算法 |
| 切换分支被拒绝 | 看清提示里的文件，先保存要保留的工作，不用强制覆盖来绕过 |

Git 的报错和 Python 的报错一样，先找它说的是哪个目录、文件、状态，不要把不同问题都归结为“环境坏了”。

## 练习与核对

**1. 保存文件后执行 `git commit`，Git 会自动包括所有修改吗？**

::: details 参考解答
按照本章使用的普通 `git commit -m ...`，保存的是已暂存内容。需要先用 `git add` 选择版本，再用 `git diff --staged` 检查。`commit` 有其他选项能改变行为，不能把不同命令形式混为一谈。
:::

**2. 想把 README 从“这次准备提交的内容”中撤回，又要保留编辑，应使用什么？**

::: details 参考解答
已有提交的本例中，使用 `git restore --staged README.md`。随后查看 `git diff -- README.md` 和编辑器，内容应仍在。不要漏掉 `--staged`，不带它的默认目标是工作区文件。
:::

**3. 为什么 `.gitignore` 里有 `.venv/`，但 `data/practice.json` 要提交？**

::: details 参考解答
虚拟环境是可根据环境要求重新创建的安装产物，不适合逐文件记录；小型虚构 JSON 是解释程序行为的输入样例，提交后别人能直接核对 24/40。真实数据、权重与大型输出应按授权、大小和复现需要单独安排，不能照抄这个结论。
:::

**4. 在百分比分支把样例文件改成 `[]`，报告应怎样表现？做完后怎样保留原样例？**

::: details 参考解答
先用编辑器把原 JSON 另存为项目外的备份，再将 `data/practice.json` 改成 `[]` 并运行报告。应显示记录数 0，以及“没有题目可计算比例”；不应尝试让 `None` 乘 100。核对后把备份内容恢复到原文件，运行 `git diff -- data/practice.json`，应无内容差异。这里检查程序边界，不需要额外提交这次临时输入修改。
:::

**5. 在 `report.py` 中直接删除最后两行，只保留函数定义，直接运行还会输出报告吗？**

::: details 参考解答
不会。导入和定义函数不会自动执行函数体，名字叫 `main` 也不会自动调用。应保留入口条件与 `main()`。这个问题可以用小文件复现，不必猜整个项目是否安装失败。
:::

**6. 提交号一样，两个人得到不同结果，下一步核对什么？**

::: details 参考解答
先核对未提交改动、输入数据、运行命令与配置、Python 和依赖版本。涉及模型时，还应记录权重版本、随机种子、精度与设备等条件。Git 提交只描述纳入版本管理的内容，不会自动锁住所有外部条件。
:::

保留这份小仓库。每次修改前写清想改变的行为，修改后运行小检查、查看差异，再给提交写一句准确说明。等项目扩大到模型和训练代码时，这些记录会帮助你判断：结果变化究竟来自哪一处修改。

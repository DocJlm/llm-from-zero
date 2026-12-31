---
id: course-python-notebooks-scripts
title: Notebook 与脚本：页面上有结果，不等于重新跑得出来
description: 亲手改变单元格执行顺序，区分文件、旧输出和内核状态，再把同一份练习记录计算交给脚本核对。
kind: course
part: 第二编 · 电脑与 Python
order: 210
prerequisites:
  - id: course-python-command-config
    title: 命令行与配置：换一次实验，不改一遍源码
    link: ./command-line-and-config
  - id: lab-practice-audit
    title: 做一个练习记录检查器
    link: /zh-cn/labs/practice-audit
related:
  - course-python-install-environments
  - course-python-exceptions-debugging
  - course-tables-vectors-matrices-tensors
goals:
  - 打开并运行一个 Notebook，分清 Markdown 单元和代码单元
  - 用具体例子解释乱序执行、重复执行和旧输出的问题
  - 区分保存、清空输出、中断、重启与运行全部
  - 核对内核环境，将探索过程和可重复执行的脚本连接起来
sources:
  - title: JupyterLab — Installation / Notebooks
    url: https://jupyterlab.readthedocs.io/en/stable/user/notebook.html
    version: 4.6.3 文档，2026-09-19 核查；安装依赖固定在实验目录
  - title: Jupyter — Kernels
    url: https://docs.jupyter.org/en/latest/projects/kernels.html
    version: 2026-09-19 核查内核与界面的区别
  - title: nbformat — Notebook file format
    url: https://nbformat.readthedocs.io/en/latest/format_description.html
    version: 2026-09-19 核查 cells、source、outputs 与 execution_count
---

<script setup>
import NotebookOrder from '../../../.vitepress/theme/components/NotebookOrder.vue'
</script>

# Notebook 与脚本：页面上有结果，不等于重新跑得出来

你打开别人的教程，上面是一段解释，中间几行代码，下面已经显示了 `0.8`。看起来很方便：代码与结果在一起，不用来回切换文件和终端。

但如果作者后来把输入改成了另一个数，却没有重新运行呢？下面的 `0.8` 可能仍然留着。甚至代码里用到的变量已经删掉，页面看起来也没有任何异常。

本章用一个很小的实验把这件事做出来。以后读训练 Notebook，看到损失曲线或评测分数时，就会知道该检查哪些条件。

## Notebook 文件、编辑界面与内核

**Notebook** 是一种把文字、代码和输出放在一起的文档，常见扩展名是 `.ipynb`。它由一格格内容组成，每格叫一个**单元格**，英文是 cell。

- **Markdown 单元**写解释、标题、链接和公式。
- **代码单元**保存将要交给解释器的代码，也可以保存此前运行产生的输出。

**JupyterLab** 是打开和编辑这类文件的一个界面。你在浏览器里看到它，不表示计算一定在云端；本章启动的是本地程序。[JupyterLab 文档](https://jupyterlab.readthedocs.io/en/stable/user/notebook.html)介绍了这些单元和编辑操作。

真正执行 Python 的是另一个进程，叫**内核**，英文是 kernel。你运行某一格，界面把代码交给内核；内核计算后把结果送回来。前一格创建的变量通常会留在这个内核中，供后面的格使用。[Jupyter 的内核说明](https://docs.jupyter.org/en/latest/projects/kernels.html)

因此先记住这三个位置：

| 位置 | 保存什么 | 容易误会什么 |
|---|---|---|
| `.ipynb` 文件 | 单元格文字、代码，以及被保存的输出等信息 | 保存文件不等于执行代码 |
| 浏览器里的页面 | 当前编辑内容和可见输出 | 显示出的结果可能来自上一次运行 |
| Python 内核 | 当前进程中的变量、导入模块和其他运行状态 | 页面上删了一格，不代表内核里的变量消失 |

Notebook 文件里的 `source` 和 `outputs` 是分开的字段，代码单元还记录执行编号。这个格式能保存实验过程，却没有自动保证二者始终相符。[Notebook 文件格式](https://nbformat.readthedocs.io/en/latest/format_description.html)

## 打开本书的配套文件

如果上一课用的是[共用包](./command-line-and-config#audit-directory)，接着用那份 `notebook-state` 就好。只有前四个入门实验的同学还缺第六个实验，请[下载本节的 Notebook 实验包](/labs/notebook-state/notebook-state.zip)，解压后打开 `notebook-state` 文件夹。能同时看到 `README.md` 和 `labs` 时，就在这一层打开终端。包里有[练习记录检查器](../../labs/practice-audit)、四条虚构记录、Notebook 和配套脚本。已取得全书仓库时，也可以在仓库根目录运行同样的命令。

先检查这一层有没有 `.venv`。如果没有，按[创建虚拟环境](./python-install-environments#把项目需要的包放在自己的环境里)那一节，在这里新建一份。请使用 Python 3.11 或更新的 Python 3。上一课用 Python 3.10 也能跑检查器，这次要先换到满足依赖要求的版本。

在这一层打开终端后，下面所有命令中的 `python` 都用这里的环境解释器替换。Windows 用 `.\.venv\Scripts\python.exe`，macOS 或 Linux 用 `./.venv/bin/python`。先运行 `python -X utf8 labs/04-practice-audit/audit.py`，看到四条记录、答对 28 题、共 40 题，再安装本章依赖。

```shell
python -X utf8 -m pip install -r labs/06-notebook-state/requirements.txt
python -X utf8 -m jupyterlab
```

启动 JupyterLab 的终端要留着。稍后要运行另一个脚本时，另开一个终端，回到这同一层目录。

安装清单固定了本章核查的 JupyterLab 4.6.3 及相关包。版本固定是为了保留一组明确条件，不意味着以后所有版本的菜单都完全相同。安装过程需要联网；下面的计算不需要外部服务。

启动后通常会打开浏览器；如果没有，使用终端显示的本地访问地址。地址里的访问 token 用于进入这个本地服务，不要把完整地址贴进公开仓库。

在左侧文件列表依次进入 `labs`、`06-notebook-state`，双击 `practice-notebook.ipynb`。文件中有本章说明和十个代码单元，已经保存一次从头运行的输出，供阅读时对照。开始动手前，先用文件列表的复制功能留一份练习副本。

点击一个代码单元，再按 **Shift+Enter**，会运行它并移动到下一格。点击文字格并进入编辑，可以看到 Markdown 原文；再运行它，会恢复排版后的文字。编辑模式用来改格内内容，命令模式用来操作整格；`Esc` 和 `Enter` 可以在这两个模式间切换。

## 先按顺序算出 0.8

第一个代码单元定义输入：

```python
total_questions = 10
correct = 8
print("题数：", total_questions, "答对：", correct)
```

第二个单元计算比例：

```python
accuracy = correct / total_questions
print("答对比例：", accuracy)
```

按这个顺序执行，应得到 `0.8`。第二格使用的是内核里当前的 `correct` 与 `total_questions`，不是用鼠标向上寻找一段看起来相邻的代码。

如果新启动的内核从未运行第一格，直接运行第二格，会因为名字不存在而报 `NameError`。这是缺少执行依赖，不是除法语法写错了。

## 输入改了，先前算出的数不会自己变化

接着运行第三格：

```python
correct = 9
print("新的答对数：", correct)
print("先前算出的比例：", accuracy)
```

这里应看到 `9` 和 `0.8`。`accuracy` 保存的是此前那次除法的结果。它没有保存一条“只要 correct 变化就自动重算”的电子表格公式。

第四格重新计算：

```python
accuracy = correct / total_questions
print("重新计算的比例：", accuracy)
```

这次才得到 `0.9`。

现在回到第二格，只运行第二格，不运行第一格。它也会显示 `0.9`。虽然页面上方仍写着 `correct = 8`，内核此时保留的是第三格赋的 `9`。

再依次运行第一格、第二格，才会回到 `0.8`。第二格的除法并没有改变，改变的是你执行代码的顺序。

### 左边的编号有用，但不是完整证明

代码格左边常显示 `[1]`、`[2]` 等执行编号。重新执行上面的格，它的编号可能比下面的格更大；这能提醒你，页面位置与执行顺序已经不同。

`[*]` 通常表示代码仍在执行，空编号表示这格没有当前保存的执行编号。具体图标可能随界面版本而变，判断时同时看内核状态与错误信息。

即使编号看起来从小到大，也不能由此证明数据版本、文件内容和软件环境一致。编号是排查线索，不是可复现性的认证。

## 重复执行，还可能重复改变数据

Notebook 里还有这两格：

```python
visits = []
```

```python
visits.append("打开笔记")
print("访问次数：", len(visits))
```

从头各执行一次，次数为 1。只再执行第二格，次数变为 2。它向同一份列表又添加了一项，并不会因为“我只是重新点了一下运行”就自动回到原样。

处理训练数据时，同类问题可能表现为重复追加样本、重复归一化、重复乘一个系数。即使最后没有报错，结果也已改变。

一个习惯是明确区分：哪一格初始化状态，哪一格修改状态，哪一格只读状态。要比较两组设置，就从同一份原始数据重新构造输入，别让第二组悄悄继承第一组处理过的数据。

### 最后一次编号相同，平均分会相同吗？ {#last-run}

每次练习满分 10 分。前两次得了 8 分和 6 分，第三次得了满分。先猜猜，如果把录入第三次成绩的那一步点了两遍，平均分会偏高还是偏低？

把下面三段分别放在一个新 Notebook 的 A、B、C 三格里。字母只给格子取名，不用输入。

**A　从两次成绩开始**

~~~python
marks = [8, 6]
~~~

**B　追加一次满分**

~~~python
marks.append(10)
~~~

**C　显示平均分**

~~~python
print(sum(marks) / len(marks))
~~~

`sum` 把列表里的分数相加，`len` 数列表里有几项。按 A、B、C 运行，C 显示 `8.0`。下面的演示只模拟这三格。点 **ABBC**，记下每格右边的编号和 C 的输出，再点 **ACBC**。也可以按字母单独运行一格。

<NotebookOrder />

<details>
<summary>两个页面都留下了 [1]、[3]、[4]，差别藏在哪里？</summary>

看第 2 次操作。

| 次序 | 第 2 次做了什么 | 第 3 次运行 B 后的列表 | 第 4 次运行 C |
| --- | --- | --- | --- |
| ABBC | B 追加 10 | `[8, 6, 10, 10]` | 34 除以 4，得到 8.5 |
| ACBC | C 先显示 7.0，列表没变 | `[8, 6, 10]` | 24 除以 3，得到 8.0 |

B 最后一次在第 3 步运行，C 最后一次在第 4 步运行。两条路径中，第 2 步的编号都已经被新编号覆盖。只看最后一次的编号，无法判断那一步改没改数据。

这次练习只发生过三次。ABBC 中的 8.5 算术正确，却把第三次成绩记了两遍。把 10 换成一次低分，多记一遍又会把平均分拉低。

</details>

再试一次。点 **ABC**，接着只运行 B。内核里现在有四项，C 仍显示三项的平均分。再运行 C 才能看到改变。以后往训练集加样本，先检查**记录编号有没有重复**，再判断分数为什么变了。前面的[练习记录检查器](../../labs/practice-audit)保留了每条记录的编号，可以拒绝同一编号出现两遍。

[第 204 课](./functions-and-dictionaries#field-order)还介绍过另一种变化。两份记录字段一样、数值一样，按顺序取出的数字仍可能不同。

## 重启、清空输出、保存，各自改变哪里

| 操作 | 改变什么 | 没有因此自动完成什么 |
|---|---|---|
| 保存文件 | 把当前文档内容与输出写入文件 | 不执行尚未运行的代码 |
| 清空输出 | 删除显示或保存的输出 | 不清空内核里的变量 |
| 运行全部 | 按文档顺序执行代码 | 未必先启动一个干净内核 |
| 中断内核 | 尝试停止当前计算 | 不撤销之前已经改变的变量或写出的文件 |
| 重启内核 | 结束旧内核，启动新的运行状态 | 不自动解释或修复缺失的步骤 |

要检查“别人从头打开能否跑通”，使用菜单中的 **Kernel → Restart Kernel and Run All Cells…**，也就是重启内核并运行所有单元。看到确认窗口后，确认这次重启。这会丢掉旧内核变量，适合暴露隐藏依赖。

重跑时检查第一个错误，不要因为页面下方仍能看见旧的漂亮图，就跳过失败继续认为结果有效。运行结束后再核对输出并保存。若你手动改乱了本书示例，先恢复代码，再做这项检查。

关闭浏览器标签页也不一定结束内核。JupyterLab 左侧的运行中任务面板可以查看并关闭内核；结束本次本地服务时，再回到启动它的终端，用 `Ctrl+C` 并按提示停止。这样才知道哪些计算还在继续。

### 删掉那行设置，日志怎么还记得它？ {#log-in-kernel}

[第 206 课](./exceptions-and-debugging#first-log-setting)让你交换两行日志设置的顺序。换成 Notebook，连**已经删掉的一行**都可能影响这次输出。

在一份临时笔记本里试。旁边放好第 204 课的 `practice_tools.py`。在一个代码格里粘贴第 206 课的 `two_settings.py` 全部代码，把带“先设置”的那行放在前面，用原来的“小齐”筛选，执行这一格。保持内核运行，删掉带“先设置”的那行，清空这格的输出，再执行这一格。

<details><summary>为什么新输出里还有已经删掉的三个字？</summary>

第一次执行已把带这三个字的格式交给了日志处理器。删代码只改变下一次提交给内核的文字。清空输出只清掉页面上的旧结果。刚才装好的处理器仍在，这次新产生的警告又用上了旧格式。

在同一目录另开一份临时笔记本，用一个新的内核，只运行删掉那行后的代码。这次应该看到 `INFO` 和 `WARNING` 各一条。对照两次 JSON 报告，准确率都还是 `null`。如果第一步就没有看到“先设置”，先检查这个内核是否已经装了别的日志处理器。在新格中运行 `import logging`，再用 `print(len(logging.getLogger().handlers))` 看根记录器当前有几个处理器。要判断启动时是否已有处理器，就在运行报告之前查。

</details>

## Notebook 里用的是哪一个 Python

在一个临时代码格中运行：

```python
import sys
from pathlib import Path

print(sys.executable)
print(Path.cwd())
```

第一行帮助确认内核使用的解释器，第二行说明当前工作目录。把解释器路径与之前终端里确认的路径比较。浏览器页面所在电脑、启动 JupyterLab 的环境、内核选择的环境，不能只凭界面外观认定相同。

如果终端安装成功，但 Notebook 仍说找不到包，先检查是不是两个 Python。不要连续往几个环境里重复安装，希望其中一次碰巧解决。

IPython 内核提供 `%pip` 这样的特殊命令，常用于给当前内核环境安装包。它不是普通 Python 语法，复制到 `.py` 文件里会出错。本章统一在终端安装清单，再选择对应环境的内核，避免同时教多套入口。

导入模块还有缓存。你在文件编辑器里改了 `practice_tools.py`，已经执行过 `from practice_tools import summarize` 的内核，不会自动换成新函数。初学时最清楚的处理是保存修改，重启内核，再从头运行。

## 把练习报告接回来

配套 Notebook 的后半段没有重新写一套统计公式，而是导入 `labs/04-practice-audit` 里的 `load_records_jsonl` 和 `summarize`，读取同一份四条记录。

先用门槛 `0.8`：答对 28 题，总题数 40，比例 `0.7`，达标 2 次。再用门槛 `0`：达标次数变为 4，比例仍为 `0.7`。你可以回到输入文件逐行核算。

路径也有明确约定：Notebook 支持内核从仓库根目录，或从 `labs/06-notebook-state` 启动；其他目录会给出错误。它没有假设 Notebook 一定具有普通脚本的 `__file__`，也没有偷偷生成一份新数据顶替丢失的文件。

在终端运行配套脚本：

```shell
python -X utf8 labs/06-notebook-state/report_from_script.py
```

逐字段比较它与 Notebook 的默认门槛报告。脚本每次启动一个新 Python 进程，按写好的入口运行；不会继承浏览器内核里的 `correct=9` 或 `visits` 列表。

脚本当然也可能出错。如果它读取的是被改过的文件，或者依赖未固定，新的进程不会让结果自动正确。这里比较的是执行状态是否隐蔽，不是给两种文件格式排高低。

## 怎样把探索留下来

Notebook 适合一边看小样本、一边解释和画图。确定要重复执行的处理逻辑后，把函数放到模块里，Notebook 与脚本都导入同一份函数，减少两套代码慢慢走散。

保留一份可从头运行的版本，做到：输入来源明确，参数在前面集中设置，每段输出紧跟产生它的代码，关键数字可核对。试过但没采用的方法可以写成简短记录，不要把十几格过期代码混在主路径里。

输出还会进入 `.ipynb` 文件。发布到 GitHub 前检查里面有没有本地路径、访问 token、私人样本或不应公开的完整数据。清除不适合发布的输出后，保留必要的可核对结果；不要把所有结果删光，再让读者猜成功时应该看到什么。

## 练习

**1.** `accuracy` 已经是 0.8，只把 `correct` 改成 9，它为什么没变？

<details><summary>展开解答</summary>

变量保存的是此前计算得到的数，不是自动跟踪 `correct` 的公式。再次执行除法才得到0.9。这个行为同样存在于普通脚本，Notebook只是更容易让你分开执行这几步。

</details>

**2.** 清空所有输出，再运行最后一格成功了，是否证明文档没有缺步骤？

<details><summary>展开解答</summary>

不能。旧内核可能仍保存着已经删掉的格曾经定义的变量。重启内核再从头运行，才能检查是否依赖这些残留状态；还要另外核对数据和环境。

</details>

**3.** 一格里执行 `records.append(...)`，运行三次后为什么统计变大？

<details><summary>展开解答</summary>

每次都向现有列表新增一项。应先决定是要新增三条，还是仅仅重试同一步。需要重新试算时，从原始输入重新读取或构造记录。若复用了同一个 `id`，练习记录检查器会拒绝这组重复数据。

</details>

**4.** 终端和 Notebook 都显示“Python 3”，为何仍可能装不到同一个包？

<details><summary>展开解答</summary>

版本名称相同不代表解释器路径或环境相同。分别打印 `sys.executable`，核对安装命令使用的环境与内核选择，再决定切换内核还是在正确环境安装。

</details>

**5.** 保存着训练曲线的 Notebook，从头运行在读取数据时就报错，曲线还可信吗？

<details><summary>展开解答</summary>

这张图可以是作者过去一次运行留下的记录，但当前文件不足以重新得到它。先核对数据来源、版本、路径和原执行条件，区分历史记录与当前可复现结果。不能把图仍可见当作这次运行成功。

</details>

做到这里，你已经能运行、修改、检查并保留一个小项目。下一编从[练习记录的向量、矩阵和张量表示](../03-math-ml/tables-vectors-matrices-tensors)开始，把我们一直在处理的数字整理成后续模型需要的形状。

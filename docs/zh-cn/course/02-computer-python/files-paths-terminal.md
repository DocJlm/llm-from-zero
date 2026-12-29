---
id: course-files-paths-terminal
title: 文件、路径与终端：让电脑找到你的东西
description: 从建立一个学习文件夹开始，区分文件名、路径与当前目录，学会在 Windows、macOS 或 Linux 终端中查看和进入文件夹。
kind: course
part: 第二编 · 电脑与 Python
order: 201
prerequisites:
  - id: course-model-parameters-training
    title: 模型、参数、训练：先从两行数据说起
    link: ../01-understanding-models/model-parameters-training
related:
  - course-python-install-environments
goals:
  - 找到一个文件的真实文件名和所在文件夹
  - 分清绝对路径、相对路径和当前目录
  - 在对应系统的终端中创建、查看和进入学习目录
  - 根据错误信息检查位置、拼写、引号和文件扩展名
sources:
  - title: PowerShell Set-Location
    url: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/set-location
    version: 2026-09-19 核查
  - title: PowerShell Get-ChildItem
    url: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-childitem
    version: 2026-09-19 核查
  - title: Python pathlib 文档
    url: https://docs.python.org/3/library/pathlib.html
    version: Python 3.14 文档，2026-09-19 核查
---

# 文件、路径与终端：让电脑找到你的东西

你下载了一份训练数据，双击能打开，程序却说“找不到文件”。先别重装 Python。更常见的情况是：文件在下载目录里，程序正在另一个目录里找它。

这一章先把这件事弄清楚。最后你会有一个 `llm-study` 文件夹，里面放着自己创建的 `notes.txt`，还能用命令显示它的内容。暂时不需要安装 Python，也不用认识任何代码。

## 文件有名字，也有位置

在电脑上保存一段文字、一个图片或一个模型，通常会得到一个**文件**。文件夹用来组织这些文件；在终端和技术文档里，文件夹也叫**目录**。

比如以后一个项目可能长这样。下面是结构示意，不是一段要运行的命令：

```text
llm-study/
├── notes.txt
├── hello.py
└── data/
    └── lessons.txt
```

最上面的 `llm-study` 是文件夹。`notes.txt` 和 `hello.py` 在它里面；`data` 是里面的另一个文件夹，`lessons.txt` 又在 `data` 里面。树状图中的竖线和横线只是表示层次，不属于文件名。

`notes.txt` 中的 `.txt` 是**扩展名**，通常提示它是纯文本文件。`.py` 通常表示 Python 源代码，`.png` 通常表示一种图片，`.pdf` 通常表示 PDF 文档。

扩展名只是名字的一部分。把 `photo.png` 改成 `photo.txt`，不会把图片内容变成文字。同样，把 Word 文档改名为 `hello.py`，也不会得到能运行的 Python 程序。后面写代码时，要用能保存**纯文本**的编辑器。

Windows 有时会隐藏已知类型的扩展名。资源管理器里看到的 `hello.py`，真实名字可能是 `hello.py.txt`。开始写程序前，在资源管理器的“查看”菜单中找到并开启“文件扩展名”；不同版本的菜单位置可能略有区别。我们稍后也会在终端中查看真实名字。

## 先认识终端里的三个角色

你平时用鼠标双击文件夹，也可以输入一句指令，让电脑进入那个文件夹。输入指令、查看结果的窗口叫**终端**。

终端里还有一个负责理解命令的程序，叫 **shell**，可以先理解成“命令解释器”。Windows 里常见的是 PowerShell；macOS 的终端通常运行 zsh；Linux 常见 bash，也可能是别的 shell。

下一章安装的 Python 又是另一个程序：它解释 Python 代码。先分清这三层，能少碰到很多莫名其妙的错误：

| 你在做什么 | 谁负责 |
|---|---|
| 显示输入位置、文字和输出 | 终端窗口 |
| 理解 `cd`，启动其他程序 | shell，例如 PowerShell、zsh、bash |
| 运行 `print(2 + 3)` 这样的 Python 代码 | Python 解释器 |

在终端里输入命令，按一次 Enter，就交给 shell 执行。运行完后通常会重新出现一行等待输入的提示。

## 打开你这一台电脑对应的终端

只走与你系统对应的一条路线。

**Windows：**在开始菜单搜索并打开“PowerShell”。如果打开的是 Windows Terminal，在标签页的下拉菜单中选择 PowerShell。下面的 Windows 命令按 PowerShell 写，不按名叫“命令提示符”的 `cmd.exe` 写。

**macOS：**按 Command + 空格，搜索“终端”或“Terminal”，打开“终端”应用。下面的 macOS 命令适用于常见的 zsh 或 bash。

**Linux：**在应用菜单中打开“终端”。桌面版 Ubuntu 通常也可以按 Ctrl + Alt + T。不同发行版和桌面环境的快捷键可能不同；下面按 bash 或 zsh 写。

你可能看到这种提示：

```text
PS C:\Users\Lin>
```

或者：

```text
lin@computer ~ %
```

这些字是 shell 显示的**提示符**。它在说“可以输入了”，其中可能包含用户名、计算机名和当前位置。**不用把提示符复制进命令。**本书可执行的命令块会省掉它。显示预期结果的文字块不需要执行。

如果一行停在 `>>>`，你进入的是 Python 的交互窗口。在那里输入 `exit()` 再按 Enter，回到 shell，然后继续本章。

## 建立第一个学习目录

先进入你自己的用户主目录。它通常用于存放个人文件，不要求你知道用户名该怎么拼。下面的命令按每行从上到下执行；Windows 只做 PowerShell 一节，macOS/Linux 只做另一节，完成后接着看“写两行文字”。

### Windows：PowerShell

逐行输入，每行结束后按 Enter：

```powershell
Set-Location ~
Get-Location
```

`Set-Location` 改变当前所在的目录；`~` 在这里代表用户主目录。`Get-Location` 显示当前位置。你会看到类似 `C:\Users\Lin` 的路径，实际用户名以你的输出为准。

现在创建文件夹，再进入它：

```powershell
New-Item -ItemType Directory -Path llm-study
Set-Location llm-study
Get-Location
```

最后一条输出的路径应以 `llm-study` 结尾。`New-Item` 表示新建一个东西，`-ItemType Directory` 指定新建目录，`-Path llm-study` 给出名字。这种跟在命令后面、帮助指定行为的内容叫**参数**；这里是命令的参数，不是上一章模型中的可训练参数。`Set-Location` 成功时可能没有额外输出，接着执行 `Get-Location` 就能确认结果。

如果提示目录已经存在，先查看它，再执行后两行进入，不需要再次创建。如果里面已有其他项目的文件，请另选一个新名字，并把本章后续的 `llm-study` 同步换成那个名字。

### macOS 或 Linux：zsh / bash

```bash
cd ~
pwd
```

`cd` 改变目录，`pwd` 显示当前位置。你可能看到 `/Users/lin` 或 `/home/lin`。接着执行：

```bash
mkdir llm-study
cd llm-study
pwd
```

`mkdir` 创建目录。`cd` 成功时通常没有额外输出，最后的 `pwd` 应显示以 `/llm-study` 结尾的路径。若它已经存在，先用 `ls llm-study` 查看其中内容，再决定进入，或者换一个没有占用的名字。

**两条路线的结果相同：你创建了一个目录，并让当前终端进入这个目录。**后面的命令若使用简短文件名，默认就从这里找。

## 写两行文字，再用命令读出来

下面会创建 `notes.txt`。如果这个目录中已经有同名文件，命令会替换它的内容；请先确认这是刚建的学习目录，且没有需要保留的同名笔记。

Windows PowerShell：

```powershell
Set-Content -Path notes.txt -Value '第一天：认识文件。', '第二天：运行 Python。' -Encoding utf8
Get-ChildItem
Get-Content -Path notes.txt -Encoding utf8
```

macOS / Linux：

```bash
printf '%s\n' '第一天：认识文件。' '第二天：运行 Python。' > notes.txt
ls
cat notes.txt
```

先理解每行负责什么。第一行写入文字，第二行列出当前目录的内容，第三行显示文件内容。Linux/macOS 第一行里的 `>` 把原本会显示在终端里的文字写进文件；它是覆盖写入，`%s\n` 让每段文字后面跟一个换行。

最后应该看到：

```text
第一天：认识文件。
第二天：运行 Python。
```

单引号 `'` 用来把文字括成一个整体，本身不会写入这个文件。输入引号时使用代码里的英文直引号，不要替换成中文弯引号 `‘ ’`。

这里的 UTF-8 是保存文字的一种编码方式。中文也需要编码成数字才能存储；本书自己的文本文件统一优先用 UTF-8。Windows PowerShell 5.1 的 `utf8` 还会添加一个文件开头标记，下一章读文件时会兼容它。

做完这一步，文件已经保存在磁盘上。关闭终端不会删除它；终端窗口并不是文件的容器。

## “当前目录”决定短路径从哪里出发

你刚才只写了 `notes.txt`，电脑怎么知道是哪一份？因为终端有一个**当前工作目录**。不从磁盘根部写起的路径，会相对于这个目录解释。

假设当前目录是 `llm-study`：

| 写法 | 含义 |
|---|---|
| `notes.txt` | 当前目录里的 `notes.txt` |
| `./notes.txt` | 同样是当前目录里的 `notes.txt`，`.` 代表当前目录 |
| `data/lessons.txt` | 当前目录的 `data` 子目录中的文件 |
| `../notes.txt` | 先去上一层，再找那里的 `notes.txt`，`..` 代表上一层 |

这类路径叫**相对路径**。表中使用 `/` 展示层级；本章 PowerShell 命令通常使用 Windows 常见的反斜杠 `\`，macOS/Linux 使用正斜杠 `/`。不要把 `/home/lin` 原样当成 Windows 上的个人目录。

现在回到上一层，试着只查文件名。先猜一下，离开学习目录后，短路径还能找到刚写的笔记吗？

Windows PowerShell

```powershell
Set-Location ..
Get-Location
Get-ChildItem -LiteralPath .\notes.txt -Name
```

macOS / Linux：

```bash
cd ..
pwd
ls -d ./notes.txt
```

最后一行让命令只列出这个名字。上一层没有同名文件时，你会看到找不到路径的提示。要是这里也有一份 `notes.txt`，这次列出的是上一层的那一份。这两种结果都说明：**同一个相对路径，换个起点，可能指向不同位置。**

我们的文件还在 `llm-study` 里面。留在上一层时，正确读取方式是：

```powershell
Get-Content -Path .\llm-study\notes.txt -Encoding utf8
```

或者在 macOS/Linux：

```bash
cat ./llm-study/notes.txt
```

然后重新进入学习目录：Windows 执行 `Set-Location llm-study`，macOS/Linux 执行 `cd llm-study`。

相对路径短，项目整体搬家后通常也容易复用；但它依赖起点。以后遇到数据读取错误，第一件事就是查看当前工作目录。

## 绝对路径给出完整位置

下面是三种系统上的示例；用户名是举例，不要原样当成自己电脑的路径。

| 系统 | 绝对路径示例 |
|---|---|
| Windows | `C:\Users\Lin\llm-study\notes.txt` |
| macOS | `/Users/lin/llm-study/notes.txt` |
| Linux | `/home/lin/llm-study/notes.txt` |

这种从明确根位置写起的路径叫**绝对路径**。Windows 示例的 `C:` 是驱动器标识；macOS/Linux 示例以根目录 `/` 开始。

绝对路径不需要借助当前目录来定位，但换台电脑，用户名和目录布局可能就不同。以后分享项目时，通常会分享相对于项目的路径和数据说明，而不是把自己机器上的绝对路径写死。

可以把当前位置与文件名连起来理解路径，不要用肉眼猜某个文件在哪。Windows 的资源管理器或 macOS/Linux 的文件管理器也可以帮助复制文件位置；复制后检查是否带有完整文件名。

## 文件名有空格，为什么突然不行了

shell 经常用空格分开命令参数。假如文件夹叫 `my notes`，没有引号时，这两个词可能被当作两个参数。

Windows PowerShell：

```powershell
New-Item -ItemType Directory -Path 'my notes'
Set-Location 'my notes'
Get-Location
Set-Location ..
```

macOS / Linux：

```bash
mkdir 'my notes'
cd 'my notes'
pwd
cd ..
```

引号告诉 shell：“里面这一整段是一个路径。”中文路径一般也可以用；学习阶段使用简单的英文目录名，是为了少引入输入法、空格和旧软件兼容性等额外问题，不是说电脑不能处理中文。

文件名的大小写也尽量保持一致。Linux 的常见文件系统区分大小写，`Data.txt` 和 `data.txt` 可以是两个文件。Windows 和 macOS 的默认行为经常不同，但也有可配置情况。跨平台项目应始终按真实拼写引用文件。

## 少记几条命令，先学会检查

| 想做的事 | Windows PowerShell | macOS / Linux 的 bash、zsh |
|---|---|---|
| 我现在在哪 | `Get-Location` | `pwd` |
| 这里有什么 | `Get-ChildItem` | `ls` |
| 包括隐藏项一起查看 | `Get-ChildItem -Force` | `ls -a` |
| 进入子目录 data | `Set-Location data` | `cd data` |
| 回上一层 | `Set-Location ..` | `cd ..` |
| 查看文本 | `Get-Content notes.txt -Encoding utf8` | `cat notes.txt` |

PowerShell 也支持一些短别名，比如 `cd`。前面写全名，是为了让你分清用的是什么命令。不同 shell 恰好有同名命令，不代表所有选项都一样。[PowerShell 的目录切换文档](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/set-location)和[列目录文档](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-childitem)说明了具体行为。

输入文件名时可以试试 Tab 键补全，按上方向键可以找回前面输入的命令。终端里 Ctrl + C 通常用于中断正在运行的程序；复制文字则取决于终端设置，可能使用 Ctrl + Shift + C 或 Command + C。

如果报错，按下面的顺序查：

1. **所在位置。** 用 `Get-Location` 或 `pwd` 看当前目录，别只看文件管理器打开了哪里。它们可以位于不同位置。
2. **真实名字。** 列目录，检查扩展名、空格和大小写。`notes.txt.txt` 与 `notes.txt` 不同。
3. **命令属于哪个环境。** 当前是不是 PowerShell？是不是不小心进了 `>>>`？
4. **完整错误。** “找不到路径”是位置问题；“权限不足”是访问权限问题；“无法识别命令”通常是命令名或程序查找问题。不要对所有错误都重装软件。

## 练一遍：不用猜位置

**1. 你正在 `llm-study/data` 中，想读 `llm-study/notes.txt`，相对路径是什么？**

::: details 参考解答
先上一级，再找文件：`../notes.txt`。Windows 命令可写 `Get-Content ..\notes.txt -Encoding utf8`；macOS/Linux 写 `cat ../notes.txt`。写 `notes.txt` 会在 `data` 里面找。
:::

**2. 终端报错说找不到 `hello.py`，资源管理器里却能看见它。至少查哪两件事？**

::: details 参考解答
查看终端当前目录是否就是文件所在目录，再查看完整文件名是否为 `hello.py`，尤其排除 `hello.py.txt`。同时检查大小写、空格，以及看到的是否只是文件快捷方式。能在图形界面看见，不代表终端正位于那里。
:::

**3. 新建 `data` 目录，进入，再回到 `llm-study`，显示 `notes.txt`。**

::: details 参考解答
开始时先确认当前在 `llm-study`。如果 `data` 已经存在，跳过新建那一行。

Windows PowerShell：

```powershell
New-Item -ItemType Directory -Path data
Set-Location data
Set-Location ..
Get-Content notes.txt -Encoding utf8
```

macOS / Linux：

```bash
mkdir data
cd data
cd ..
cat notes.txt
```

应该显示前面写入的两行笔记。这个练习检验的是你是否知道相对路径从哪里出发，不是记忆目录长什么样。
:::

### 两份笔记，哪份被读到了？ {#two-notes}

刚才建的 `my notes` 目录还有一个用处。用纯文本编辑器在它里面新建一份 `notes.txt`，只写“这是子目录的笔记。”，按 UTF-8 保存。要是那里早已有同名文件，保留它，换一个新子目录做这个练习。先确认自己仍在 `llm-study`。

Windows PowerShell

```powershell
Set-Location 'my notes'
Get-ChildItem -Name
Get-Content -LiteralPath .\notes.txt -Encoding utf8
Get-Content -LiteralPath ..\notes.txt -Encoding utf8
Set-Location ..
```

macOS 或 Linux

```bash
cd 'my notes'
ls
cat ./notes.txt
cat ../notes.txt
cd ..
```

::: details 两次都读成功了，怎样知道读对了
第一次应该只显示“这是子目录的笔记。”第二次应该有第一天、第二天两行。两次都从 `my notes` 出发，第二次多走了 `..` 这一步。最后才离开子目录。

如果目录里列出的是 `notes.txt.txt`，检查保存时是否自动补了扩展名。假如进目录那条命令已经报错，先停下来核对位置和引号，别继续照抄后面的命令。
:::

保留 `llm-study` 和 `notes.txt`。下一章会在这个目录中[安装环境、保存并运行第一个 Python 文件](./python-install-environments)，还会从 Python 程序里读出这份笔记。

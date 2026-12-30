---
id: course-python-install-environments
title: 安装 Python、运行文件与隔离依赖
description: 在自己的电脑上运行两行 Python，再亲手检查解释器、创建虚拟环境、安装一个小包，并排查装了却无法使用的问题。
kind: course
part: 第二编 · 电脑与 Python
order: 202
prerequisites:
  - id: course-files-paths-terminal
    title: 文件、路径与终端：让电脑找到你的东西
    link: ./files-paths-terminal
related:
  - course-model-parameters-training
  - lab-one-parameter
  - course-python-variables-branches-loops
goals:
  - 安装或确认可用的 Python 3，知道实际运行的是哪一份解释器
  - 保存纯文本 Python 文件，并从终端运行
  - 为项目创建独立环境，使用对应解释器管理包
  - 区分环境、依赖、文件路径和代码错误
sources:
  - title: Using Python on Windows
    url: https://docs.python.org/3/using/windows.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Using Python on macOS
    url: https://docs.python.org/3/using/mac.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Ubuntu Python setup
    url: https://ubuntu.com/developers/docs/howto/python-setup/
    version: 2026-09-19 核查
  - title: venv — Creation of virtual environments
    url: https://docs.python.org/3/library/venv.html
    version: Python 3.14 文档，2026-09-19 核查
  - title: Python Packaging User Guide — Installing Packages
    url: https://packaging.python.org/en/latest/tutorials/installing-packages/
    version: 2026-09-19 核查
  - title: pip user guide and freeze
    url: https://pip.pypa.io/en/stable/cli/pip_freeze/
    version: 2026-09-19 核查
  - title: cowsay project documentation
    url: https://pypi.org/project/cowsay/6.1/
    version: cowsay 6.1
  - title: Python 模块搜索路径的起点
    url: https://docs.python.org/3.13/library/sys_path_init.html
    version: Python 3.13，默认脚本和命令行启动方式
  - title: importlib.util.find_spec
    url: https://docs.python.org/3.13/library/importlib.html#checking-if-a-module-can-be-imported
    version: Python 3.13，顶层模块定位
  - title: pip show 的安装信息
    url: https://pip.pypa.io/en/stable/cli/pip_show/
    version: 2026-12-10 核对 Location 字段
  - title: pip check 的检查范围
    url: https://pip.pypa.io/en/stable/cli/pip_check/
    version: 2026-12-10 核对依赖兼容性检查
---

# 安装 Python、运行文件与隔离依赖

我们先给电脑一个很小的任务：显示“你好，学习助手。”，再算出 `2 + 3`。程序只有两行：

```python
print("你好，学习助手。")
print(2 + 3)
```

但把它粘贴到上一章的 PowerShell 或 zsh 里，通常不能直接运行，因为这些窗口当前在理解 shell 命令。要运行 Python 代码，需要先装好 **Python 解释器**，再把代码交给它。

这一章会把“程序放在哪、谁来运行、需要哪些额外工具”连起来。完成后，你不仅能运行两行代码，还能说明为什么一个包明明安装过，另一个项目却找不到它。

## 先装哪一种 Python

Python 有不同版本。`3.14.7` 这类号码中，前两段 `3.14` 表示一个版本系列，最后一段是该系列中的维护版本。维护版本会修复问题；不同版本系列也可能增加语法或改变行为。

截至 2026-09-19，本章按 Python **3.14 的常规版本**说明 Windows 和 macOS 新安装流程，不要求记住某个补丁号。下载时选择该系列提供的当前维护版本，不选标为 alpha、beta 或 release candidate 的预发布版本。

本章的小程序也能使用常见的 Python 3.10—3.13。若你已经在用受支持的 Python 3，先检查能否运行，不必为了这两行代码重新安装。Ubuntu 路线使用发行版维护的 Python 3。

后面的机器学习实验可能对 Python、PyTorch 和显卡相关软件有特定要求，到时以**具体实验的依赖说明**为准。“Python 越新越好”不能代替兼容性检查。现在先学会创建独立环境，这样以后换实验不会牵动所有项目。

下面三个安装小节只完成自己系统对应的一节，再进入“把项目需要的包放在自己的环境里”。如果上一章为学习目录另选了名字，请把本章命令中的 `llm-study` 同步替换。

::: details 已经能运行 Python，怎样沿用已有版本？
在 Windows 用 `py --list` 查看已安装版本。例如已有 3.12，可以执行 `py -3.12 --version`；确认可用后，下面创建环境的命令改成 `py -3.12 -m venv .venv`，不必再走管理器安装流程。

在 macOS/Linux 用 `python3 --version` 检查；若这就是准备使用的 Python 3，创建环境时执行 `python3 -m venv .venv`。环境创建后，后面的运行命令都使用 `.venv` 中的解释器路径，不再依赖全局默认版本。
:::

## Windows：先安装管理器，再安装解释器

打开 [Python 官方下载页](https://www.python.org/downloads/)，选择 **Python Install Manager**，按页面提供的方式安装。它负责安装和管理 Python，本身与执行代码的 Python 解释器是两件不同的东西。当前官方也提供 Microsoft Store 安装入口。[Windows 官方安装说明](https://docs.python.org/3/using/windows.html)列出了两种入口及命令。

安装结束后，关闭旧终端，重新打开 PowerShell。执行：

```powershell
pymanager install 3.14
py -V:3.14 --version
```

第一行请求管理器安装 Python 3.14 系列；第二行明确选择 3.14，并显示版本。预期第二行输出以 `Python 3.14.` 开头，最后的补丁号可以不同。

`py` 是用来选择并启动 Python 的命令。`-V:3.14` 指定版本，`--version` 表示只显示版本后退出。管理器也提供 `python` 命令，但在多个版本并存时，我们先明确选择一次，用它创建项目环境。

如果你以前装过 Python，`py` 可能来自旧版启动器。先运行 `pymanager list` 查看新管理器识别的安装，不要因为出现第二个命令就把旧环境全部卸掉。若 `py -V:3.14` 无法启动管理器列出的版本，可查看 `pymanager help`，按它提供的 `exec` 启动方式使用该版本，或依官方的故障排查修复命令关联。

如果连 `pymanager` 都无法识别，先确认管理器安装完成、已重开终端；在系统设置中检查应用执行别名。这里的错误发生在启动 Python 之前，改写两行程序不会解决它。

接着回到上一章的 `llm-study` 目录。若沿用了上一章的位置：

```powershell
Set-Location ~
Set-Location llm-study
Get-Location
```

## macOS：安装官方包，确认版本命令

从 [Python 的 macOS 下载页](https://www.python.org/downloads/macos/)找到 Python 3.14 常规版本的 `.pkg` 安装包，打开并按安装向导完成。官方提供的 universal2 包可用于它支持的 Apple Silicon 和 Intel Mac；具体系统要求以下载页为准。

安装后，在“应用程序”中的对应 Python 文件夹运行 `Install Certificates.command`，完成证书安装。证书用于安全的 HTTPS 网络连接，后面下载 Python 包会用到它。[macOS 官方说明](https://docs.python.org/3/using/mac.html)给出了这一步和安装位置。

重新打开“终端”，执行：

```bash
python3.14 --version
```

预期输出以 `Python 3.14.` 开头。若已经使用另一受支持版本，可以先用 `python3 --version` 确认，但要记住后面创建环境时使用的是哪条命令。

不要为了换版本去删除系统位置下的 Python。你安装的 Python 可以与系统或开发工具提供的版本并存，关键是明确选中哪一个。

进入学习目录：

```bash
cd ~/llm-study
pwd
```

## Linux：使用发行版提供的 Python

先执行：

```bash
python3 --version
```

Linux 不只有一种发行版，安装命令也不是一套通用写法。下面仅以 **Ubuntu** 为例；其他发行版按自己的软件包文档安装 Python 3 和 `venv` 支持。

在 Ubuntu 中执行：

```bash
sudo apt update
sudo apt install python3-full
python3 --version
```

`apt` 是 Ubuntu 的系统软件包管理工具；`update` 更新可用软件列表，`install` 安装指定软件。`sudo` 让这一条命令取得安装系统软件所需的权限，可能要求输入你的登录密码；输入时不显示字符是正常现象。

`python3-full` 包含发行版默认的 Python 3、完整标准库和虚拟环境支持。不要卸载系统的 `python3` 来“清理环境”，因为系统工具可能使用它。[Ubuntu 官方说明](https://ubuntu.com/developers/docs/howto/python-setup/)解释了这一区别。

进入学习目录：

```bash
cd ~/llm-study
pwd
```

## 把项目需要的包放在自己的环境里

想象有两个项目：旧项目需要某个工具的第一版，新项目需要第二版。如果把所有东西都装进同一个地方，更新一个项目就可能影响另一个。

Python 的**虚拟环境**为项目提供一份独立的包安装位置，并关联到某个 Python 解释器。它不是一台虚拟电脑，也不会自动提供显卡驱动或 GPU；它解决的是 Python 项目之间的依赖隔离。

我们用 Python 自带的 `venv` 创建环境。先确认你位于 `llm-study`。如果这里已有 `.venv`，先按下一节检查它，避免在已有环境上反复换解释器创建。没有 `.venv` 时，按系统和刚确认的版本选择一条命令。

Windows PowerShell：

```powershell
py -V:3.14 -m venv .venv
```

macOS，沿用刚装的 3.14：

```bash
python3.14 -m venv .venv
```

Linux：

```bash
python3 -m venv .venv
```

`-m` 表示“让这个 Python 运行一个模块”；模块是可以按名字使用的一组功能，有些模块也提供直接执行的入口。这里运行的是创建环境的 `venv`，最后的 `.venv` 是要创建的目录名。以后重开终端时，已有的环境可以接着用。

没有输出并不代表失败。查看目录：Windows 用 `Get-ChildItem -Force`，macOS/Linux 用 `ls -a`。你应该看到 `.venv`。前面的点使它在部分文件管理器中默认隐藏，所以我们要求一起查看隐藏项。

不要把自己的程序写进 `.venv`，它的内容由环境工具管理。只看本章要用的文件，项目目录如下。上一章的 `my notes` 和 `data` 如果还在，可以留在原处。

```text
llm-study/
├── .venv/
└── notes.txt
```

环境关联的 Python 版本由创建时的解释器决定。用 3.14 创建，不会因为另装了 3.13 就自动变成 3.13。[venv 官方文档](https://docs.python.org/3/library/venv.html)说明了环境与基础解释器的关系。

## 检查：现在到底在用谁

先不做任何“激活”，直接指定环境中的 Python 文件。Windows 和 macOS/Linux 的目录结构不同：

| 系统 | 这个项目的解释器路径 |
|---|---|
| Windows | `.\.venv\Scripts\python.exe` |
| macOS / Linux | `./.venv/bin/python` |

Windows：

```powershell
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable); print(sys.prefix != sys.base_prefix)"
```

macOS / Linux：

```bash
./.venv/bin/python -c "import sys; print(sys.executable); print(sys.prefix != sys.base_prefix)"
```

`-c` 让 Python 执行引号里的短代码。`sys` 是 Python 自带的系统信息模块；`sys.executable` 告诉我们运行的是哪个解释器；后一项比较当前环境位置与基础环境位置。

预期输出两行：第一行是这个项目 `.venv` 中的 Python 路径，第二行是 `True`，表示当前正使用虚拟环境。用户名、盘符和项目位置因人而异，不需要与你看到的示例完全一样。

这一检查比“提示符前面有没有 `.venv`”更直接。以后编辑器、Notebook 和终端给出不同结果时，分别显示 `sys.executable`，就能发现它们是否选了不同的 Python。

## 保存两行程序

打开一个纯文本编辑器。Windows 的记事本可以完成本例；macOS 的文本编辑应用需要先切换为“纯文本”；Linux 可使用桌面自带的文本编辑器。已有代码编辑器也可以直接使用。

在新文件里输入：

```python
print("你好，学习助手。")
print(2 + 3)
```

把文件以 UTF-8 保存到 `llm-study`，名字为 **`hello.py`**。在 Windows 记事本中，保存类型选择“所有文件”，检查没有自动追加 `.txt`。用终端列目录确认完整文件名。

第一行调用 `print`，把括号里的文字显示出来。引号告诉 Python“这是文字”，引号本身不输出。第二行先计算 `2 + 3`，再显示结果。括号、引号和加号都使用代码里的英文符号。

保持终端位于 `llm-study`。Windows 运行：

```powershell
.\.venv\Scripts\python.exe hello.py
```

macOS / Linux 运行：

```bash
./.venv/bin/python hello.py
```

预期输出：

```text
你好，学习助手。
5
```

命令的前一部分指定“谁来运行”，后一部分指定“运行哪个文件”。它没有训练模型；它只是按顺序执行你写下的两条指令。

把 `2 + 3` 改成 `2 * 3`，保存，再运行同一条命令。第二行应该变成 `6`。如果仍然是 `5`，优先检查是否保存、运行的是不是刚编辑的文件，不要先怀疑乘法。

## 为什么有人只写 `python hello.py`

每次写解释器路径比较长，可以在当前 shell 中**激活环境**，让 `python` 优先找到项目的解释器。shell 用一份叫 `PATH` 的目录列表查找命令；激活主要是把环境的程序目录放到这份列表前面。它不会改变 `hello.py` 的内容。

Windows PowerShell：

```powershell
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
python hello.py
```

macOS / Linux 的 bash、zsh：

```bash
source .venv/bin/activate
python -c "import sys; print(sys.executable)"
python hello.py
```

检查打印的路径仍指向项目 `.venv`。确认后，短命令与刚才显式指定路径的效果一致。

如果 PowerShell 提示禁止运行脚本，直接继续用 `.\.venv\Scripts\python.exe` 即可完成本章，不需要为了激活而调整系统策略。激活是使用环境的一种便利方式，不是使用它的必要条件。

关闭终端后，下一次打开通常要重新激活；环境目录和安装的包仍然保留。要结束当前终端的激活状态，执行 `deactivate`。后面的例子继续写完整环境路径，因此无论有没有激活，都能对准同一个解释器。

## 安装一个小工具，弄清“依赖”是什么

Python 随带一些功能，叫**标准库**，例如刚才的 `sys`。别的开发者还会发布额外的功能包。你的程序用到了这些包，它们就成了程序的**依赖**。

我们用小包 `cowsay` 做一次练习：它能用字符画一头牛，并显示一句话。它与大模型无关，正好能把“安装并调用一个包”这件事单独看清楚。这里固定使用 6.1 版，写作 `cowsay==6.1`，其中 `==` 表示要求这个版本。[项目文档](https://pypi.org/project/cowsay/6.1/)给出了下面使用的接口。

`pip` 是安装 Python 包的工具，默认会从 Python Package Index（简称 PyPI，Python 包索引服务）查找包。下面的安装需要网络；前面的两行程序不需要。

Windows：

```powershell
.\.venv\Scripts\python.exe -m pip --version
.\.venv\Scripts\python.exe -m pip install cowsay==6.1
```

macOS / Linux：

```bash
./.venv/bin/python -m pip --version
./.venv/bin/python -m pip install cowsay==6.1
```

第一行显示 pip 的版本和位置，位置应属于当前 `.venv`。第二行安装工具。我们写“这个 Python `-m pip`”，就是为了让**安装与运行使用同一个环境**。单独输入 `pip` 时，系统找到的可能是另一份安装工具。这个用法也见于 [pip 官方使用说明](https://pip.pypa.io/en/stable/user_guide/)。

在 `llm-study` 新建 `cow_demo.py`，保存：

```python
import cowsay

cowsay.cow("Hello, Python!")
```

`import cowsay` 让程序使用这个模块；`cowsay.cow(...)` 调用其中画牛的功能。Windows 执行 `.\.venv\Scripts\python.exe cow_demo.py`，macOS/Linux 执行 `./.venv/bin/python cow_demo.py`，预期看到字符画和 `Hello, Python!`。

文件不要叫 `cowsay.py`。Python 查找模块时可能先找到你这个同名文件，反而无法使用刚装好的包。同样，后面也不要把练习文件命名为 `torch.py`、`json.py` 或 `random.py`。如果已经碰到这个问题，可以先跳到[同名文件排查](#装好了包却找不到画牛的功能)。

## 留一份依赖清单，换目录后能重新建环境

你不必把整份 `.venv` 复制给朋友。通常保存代码、Python 版本说明和依赖清单，让对方重新创建环境更稳妥。

在项目目录新建纯文本文件 `requirements.txt`，内容只有一行：

```text
cowsay==6.1
```

这行描述本练习直接需要哪个包、哪个版本。另一个新环境读取它时，Windows 命令是：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

macOS / Linux：

```bash
./.venv/bin/python -m pip install -r requirements.txt
```

`-r` 表示从这个文件读取安装要求。若当前环境已经装好相同版本，通常会提示要求已满足，而不是重复装一份。

还可以查看当前环境实际安装的包和版本：

```powershell
.\.venv\Scripts\python.exe -m pip freeze
```

macOS/Linux 把开头替换成 `./.venv/bin/python`。这份输出可能还包含依赖的依赖；直接需求清单与当前环境快照是两种不同记录。`pip freeze` 不会把操作系统、Python 解释器、驱动和所有平台差异一起锁住，不能只凭它保证跨机器完全复现。[pip 文档](https://pip.pypa.io/en/stable/cli/pip_freeze/)也明确区分了安装快照与锁文件。

分享本练习至少带上 `hello.py`、`cow_demo.py`、`requirements.txt` 和 Python 版本说明。`.venv` 里可能包含旧位置的绝对路径，因此移动项目后应按说明重建环境，不把“直接复制环境目录”当作通用迁移办法。

### 项目多用了两个包，清单却一行没变 {#three-environment-records}

你拉取了同学的新代码。上次的清单里有 82 个固定版本，这次打开它，还是 82 个。可新代码明明加了一个处理图片的工具。先别急着重装，找出下面三份记录。

| 想回答的问题 | 该翻哪一份 |
| --- | --- |
| 作者说这个项目需要什么？ | 项目声明，例如 `pyproject.toml` 里的 `dependencies` |
| 上一次导出时，工具列出了什么？ | 导出的 `requirements.txt`，要和当时选定版本的锁文件一起看 |
| 这个 Python 的环境里登记了哪些包？ | 用这个解释器运行 `-m pip list`，要查某一个再用 `-m pip show 包名` |

拿一份真实的训练作业来对照。第一次，作者直接列了 6 个包。工具把它们依赖的其他包也算进去，导出 82 个固定版本。后来作者加了处理图片的 `torchvision`，再加了跑测试的 `pytest`。项目声明变成 8 个包，锁文件也更新了，旧清单却一直没换。[首次导出](https://github.com/datawhalechina/diy-llm/tree/8eeca0482994b29854ec330083ef89e652722bb2/coursework/Assignment2_System) · [更新后的同一份作业](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems)

<details class="check-question"><summary>加了两个包，为什么重新导出的固定版本多了五个？</summary>

图片工具又带来 Pillow。测试工具又带来 iniconfig 和 pluggy。两步分别多出 2 个和 3 个，合起来是 82 + 2 + 3 = 87。原来已经列出的包不用重复计数。

有些行只在特定操作系统或处理器上适用。清单有 87 行固定版本，不能据此说你的电脑装过 87 个包。

</details>

<details class="check-question"><summary>同一份 82 行的旧清单，为什么 Windows 上只有 61 行适用？</summary>

打开[清单的第 127 行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/requirements.txt#L127-L130)。分号前写着包名和版本，后面的 `sys_platform == 'win32'` 表示这条要求在 Windows 上才生效。这里的 `win32` 也包括 64 位 Windows。

旧清单有 60 条固定版本不带条件。假设使用常见的 CPython，在下面三种环境里分别算一次。

| 环境 | 再选哪些行 | 合计 |
| --- | --- | ---: |
| Windows，AMD64 | 加上 colorama | 61 |
| Linux，aarch64 | 加上 pexpect 和 ptyprocess | 62 |
| Linux，x86_64 | 在上一行的基础上，再加 15 个 NVIDIA 包和 triton | 78 |

最后两行都写着 Linux，为什么相差 16？看[第 359 行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/requirements.txt#L359)。那里用 `and` 连接两个条件，操作系统和处理器类型都要符合。再往下看，一条声明后面可能列了多行 `--hash`。这些值用来核对备选文件，不是要求安装这么多次。

这里只筛选有固定版本的行。还没检查哪些文件能装到对应的 Python 版本上，也没把第 3 行要求的本地项目算进去。下面来看这一行为什么重要。

</details>

还有一个容易混淆的地方。作业清单第 3 行写着 `-e .`，要求使用当前目录里的项目。后面还有用来核对下载文件的哈希值。只把项目声明和清单放进一个空目录，用 pip 25.3 离线试算安装步骤，旧清单和新清单都先停在第 3 行。pip 此时需要核对文件，而这个目录没有单个安装文件供它比对。排错时先核对项目指定的工具、命令和文件版本，保留原校验信息。前面只有一行包名和版本的练习可以照常做。[pip 的哈希校验说明](https://pip.pypa.io/en/stable/topics/secure-installs/)

## 接上上一章：从 Python 读出笔记

在 `llm-study` 新建 `read_notes.py`，放入：

```python
from pathlib import Path

folder = Path(__file__).resolve().parent
notes = folder / "notes.txt"
print(notes.read_text(encoding="utf-8-sig"), end="")
```

先按已有方法运行。Windows：

```powershell
.\.venv\Scripts\python.exe read_notes.py
```

macOS / Linux：

```bash
./.venv/bin/python read_notes.py
```

预期再次显示上一章的两行笔记。

这段代码比 `print` 多了几个名字，按任务拆开看：

| 片段 | 在这里做的事 |
|---|---|
| `from pathlib import Path` | 使用 Python 自带的路径工具，无需用 pip 安装 |
| `__file__` | 当前运行的源代码文件名；本例是 `read_notes.py` |
| `.resolve().parent` | 找到这个文件的完整位置，再取得它所在的文件夹 |
| `folder / "notes.txt"` | 用路径工具连接文件夹和文件名；这里的 `/` 是路径连接，不是数值除法 |
| `.read_text(...)` | 按指定编码把文件读成文字 |
| `end=""` | 不在打印后额外加换行；文件本身已有换行 |

`utf-8-sig` 能读普通 UTF-8，也能处理某些工具写入的 UTF-8 开头标记。上一章 Windows PowerShell 5.1 的写入命令可能生成这种标记，所以这里明确兼容。

注意我们从**脚本所在目录**找 `notes.txt`，没有假定终端一定在那里。若改写为 `Path("notes.txt")`，它会相对于当前工作目录找文件，终端换位置后就可能找错。路径工具的具体接口可查 [pathlib 官方文档](https://docs.python.org/3/library/pathlib.html)。

这段程序需要从保存的文件运行；直接贴到 `>>>` 里，通常没有 `__file__` 这个名字。遇到这个错误时，应保存文件再运行，而不是凭空给 `__file__` 填一个猜测路径。

### 两份同名笔记，脚本会选哪份？ {#script-or-cwd}

如果你做过[两份笔记的练习](./files-paths-terminal#two-notes)，现在 `llm-study` 和它的子目录 `my notes` 各有一份 `notes.txt`。上面的 `read_notes.py` 放在外层。站在 `llm-study`，按自己的系统逐行运行。第一行成功后再往下做。

Windows PowerShell

```powershell
Set-Location 'my notes'
..\.venv\Scripts\python.exe ..\read_notes.py
Set-Location ..
```

macOS 或 Linux

```bash
cd 'my notes'
../.venv/bin/python ../read_notes.py
cd ..
```

::: details 逐个找解释器、脚本和笔记
前两个 `..` 分别帮终端找到上一层的解释器和脚本。运行时，脚本自行找到了身边的笔记，所以你仍能读到第一天和第二天。第三行让终端回到学习目录。

再试一次。把脚本另存为同一层的 `read_here.py`，只把 `notes = folder / "notes.txt"` 换成 `notes = Path("notes.txt")`。重新做上面三步，把命令里的脚本名也改为 `read_here.py`。这次按运行时的当前目录查找，读到的就只有子目录里那句话。两个程序都正常结束，内容却不同。
:::

## 报错时，先判定是哪一层

| 看到的现象或错误 | 先检查什么 |
|---|---|
| 无法识别 `python`、`py` 或 `pymanager` | shell 没找到对应命令；检查安装、重开终端和命令别名 |
| `can't open file` 或找不到 `hello.py` | 当前目录、真实文件名和扩展名；先列目录 |
| `SyntaxError` | Python 看不懂代码结构；检查报错行附近的引号、括号、冒号与全角符号 |
| `ModuleNotFoundError: No module named 'cowsay'` | 运行与安装是否用了同一个 `.venv`；用同一个解释器执行 `-m pip show cowsay` |
| 模块已找到，却说没有 `cow` 属性 | 是否把自己的文件命名成 `cowsay.py`，遮住了安装的包 |
| `FileNotFoundError` 指向 `notes.txt` | 数据文件是否真的与 `read_notes.py` 放在一起 |
| Ubuntu 提示 `externally-managed-environment` | 正在向系统环境装包；回到 `.venv` 的解释器安装，不强行覆盖系统保护 |
| 安装时超时或证书验证失败 | 网络、系统时间、证书与代理配置；这与 Python 语法不同，先保留完整错误 |

如果创建环境时 Ubuntu 提示缺少 `ensurepip` 或 `venv`，确认 `python3-full` 已安装，并确认创建环境的 `python3` 就是发行版对应版本。多版本安装需要匹配的 `venv` 支持。

如果程序静静结束、什么都没显示，打开文件确认真的保存了 `print`。Python 源文件里只写 `2 + 3`，会做计算，但不会像交互窗口那样自动把结果显示出来。[Python 解释器教程](https://docs.python.org/3/tutorial/interpreter.html)区分了交互输入与脚本执行。

## 三个小检查

**1. 把环境激活后关掉终端，第二天 `python` 又指向别的版本。这能证明包丢了吗？**

::: details 参考解答
不能。激活改变的是当前 shell 中程序查找的优先顺序，环境目录通常还在。进入项目后重新激活，或者直接执行 `.venv` 中的 Python，再显示 `sys.executable` 检查。
:::

**2. 安装命令显示成功，但 `cow_demo.py` 报找不到 cowsay。写出一组能对齐安装与运行的检查命令。**

::: details 参考解答
Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
.\.venv\Scripts\python.exe -m pip show cowsay
.\.venv\Scripts\python.exe cow_demo.py
```

macOS/Linux 把三行开头都替换成 `./.venv/bin/python`。若 `show` 说没找到包，就用同一个解释器安装：`-m pip install -r requirements.txt`。若这里能运行、编辑器中却不能，检查编辑器选择的解释器。
:::

**3. 从 `llm-study` 回到上一层，再运行里面的 `read_notes.py`。它还应能读到笔记吗？**

::: details 参考解答
应该可以，因为它根据脚本位置构造笔记路径。

Windows PowerShell：

```powershell
Set-Location ..
.\llm-study\.venv\Scripts\python.exe .\llm-study\read_notes.py
```

macOS / Linux：

```bash
cd ..
./llm-study/.venv/bin/python ./llm-study/read_notes.py
```

仍应输出原来的两行笔记。如果程序使用的是 `Path("notes.txt")`，此时会在上一层找文件，结果就可能不同。练习后重新进入 `llm-study`。
:::

## 装好了包却找不到画牛的功能

小林运行 `cow_demo.py`，屏幕说 `cowsay` 没有 `cow` 这个属性。他用同一个解释器再装一次，pip 却说要求已经满足。两句话能同时是真的吗？

先回到 `llm-study`，把下面几行另存为 `locate_package.py`，与 `cow_demo.py` 放在**同一层**。这段程序问 Python，下一次按名字找 `cowsay`，会找到哪里？

```python
import sys
from importlib.util import find_spec

print("解释器", sys.executable)
spec = find_spec("cowsay")
if spec is None:
    print("没有找到 cowsay")
elif spec.origin is None:
    print("找到了模块，但没有单一来源文件")
else:
    print("候选文件", spec.origin)
```

用下面四行分别查安装位置、检查依赖、找候选文件、运行原程序。Windows PowerShell 中逐行执行。macOS 和 Linux 将每行开头的 `.\.venv\Scripts\python.exe` 换成 `./.venv/bin/python`。

```powershell
.\.venv\Scripts\python.exe -m pip show cowsay
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe locate_package.py
.\.venv\Scripts\python.exe cow_demo.py
```

先比第一步输出里的 `Location` 和第三步的候选文件。对于本节安装的 6.1 版，可以按下表接着查。

| pip 查到安装记录吗 | Python 准备读哪个文件 | 接下来做什么 |
|---|---|---|
| 有 | `Location` 下的 `cowsay/__init__.py` | 运行原程序。若仍出错，保留完整报错，核对版本和调用的名字 |
| 有 | 自己项目里的 `cowsay.py` | 确认是自己的练习文件后给它改名，重新运行第三、四行 |
| 没有 | 没找到 | 看第三步打印的解释器路径是否属于预期的环境。确认后用它安装依赖清单 |
| 没有 | 自己项目里的 `cowsay.py` | 改名后再查一次。此时还可能需要安装依赖 |

小林遇到的是第二种。即使 `pip check` 也报告依赖关系正常，Python 仍可能先读到本地同名文件。pip 检查的是已安装软件包声明的依赖。这里的 `find_spec` 只查顶层名字的候选位置，能找到文件也不能保证里面有 `cow`。最终还要看第四行能否画出牛。

为什么强调放在同一层？试想你站在上一级目录，用 `python llm-study/cow_demo.py` 启动脚本。按本节默认启动方式，Python 会优先从脚本所在的 `llm-study` 找。若改成在上一级执行 `python -c "..."` 做诊断，起点就换成了当前目录。即便两次用的是同一个解释器，你也可能恰好绕过了那个同名文件。

现在你已经能把一段 Python 保存成文件，指定解释器运行，并给项目安装自己的依赖。继续到[变量、条件与循环](./variables-branches-loops)，用几条练习记录写出一个能统计成绩的小程序。也可以回看[一个参数的 Python 实验](../../labs/one-parameter)，辨认其中的文件入口、输入和打印结果。

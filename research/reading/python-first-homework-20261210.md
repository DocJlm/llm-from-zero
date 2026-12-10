# 第一道 Python 作业到底需要安装什么

上游题面有九行，要求建立 `hw0.py`，运行其中唯一一条 Python 语句 `import this`，查看并翻译结果。与它放在同一目录的还有两份依赖文件。两份都是带字节顺序标记的 UTF-16LE 文本：Conda 导出列了 136 个依赖项，固定 Python 3.9.13，并含 Windows 相关的 pywin32、pywinpty、vc；requirements 逐行列出 101 个固定版本。它们描述上游环境的某个快照。[上游题面](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/homework/chapter_0-Install/hw0_info.md) · [依赖文件核对](python-first-homework-20261210.jsonl)

把题面中的代码块原样写入临时目录，先以语法树确认只含这一条导入，再用本机 Python 3.13.7 运行。解释器使用隔离模式、跳过 site 初始化，退出码为 0，输出共 21 行（含空行），标题和规范化换行后的摘要已核。没有安装两份导出所列的软件包。这次只做了程序运行部分；没有代做原题中的翻译或论坛提交，也没有声称整套课程可脱离其依赖运行。[复算程序](python-first-homework-20261210.py) · [实际结果](python-first-homework-20261210.json)

# 两篇电脑/Python 入门正文检查

日期：2026-09-19。范围只包含 `docs/zh-cn/course/02-computer-python/files-paths-terminal.md`、`python-install-environments.md` 和对应课程设计。未修改共享配置或生成导航，未构建/部署整站；root 统一验收。

## 写作与官方来源核查

- 两页均含稳定 id、title、description、order、kind、part、goals、先修与来源；各自只有一个 H1；普通内部链接与先修链接目标均存在。
- 保留 Windows PowerShell、macOS zsh/bash、Linux bash 的命令差异；Ubuntu 安装命令明确不代表所有发行版。
- Windows 新安装按现行 Python Install Manager 文档，使用 `pymanager install 3.14`、`py -V:3.14`；提供旧 launcher 冲突说明。macOS 使用官方 pkg 与证书步骤；Ubuntu 使用官方 python3-full/venv 路线。
- Python 官方 Windows/macOS/venv/interpreter/pathlib、Python Packaging User Guide、pip User Guide/freeze、Ubuntu Python setup、cowsay 6.1 PyPI 项目页于本日核查。未把旧教程的安装截屏当作当前界面。
- 第二页标准库示例、外部包示例、环境操作和 shell 命令分开解释；每个练习有答案。第一编与已存在一参数实验有实际链接，不依赖未制作页面。

## 实际运行检查

1. 全文 4 个 Python 代码块均通过语法编译。
2. 在新建隔离环境中运行 `hello.py`，输出中文句子与 5，匹配正文预期。
3. `sys.executable` 指向该环境，`sys.prefix != sys.base_prefix` 为 True。
4. 原创两行笔记分别以 UTF-8 和带 BOM 的 UTF-8 写入；`read_notes.py` 在项目目录和其上一级运行都读出相同文本。
5. 使用该解释器读取 `requirements.txt`，安装 cowsay 6.1；运行 `cow_demo.py`，检查输出含 `Hello, Python!` 与字符牛头；元数据版本为 6.1，`pip freeze` 包含对应版本。
6. 创建另一未安装 cowsay 的隔离环境，模块查找返回 None，确认隔离行为。
7. 实际执行 PowerShell 的创建目录、UTF-8 写入、列/读目录、上级相对路径、空格目录、嵌套目录读取，结果通过。没有执行删除命令，也没有更改执行策略。
8. Git Bash 中实际执行对应文件/路径流程，并用 `bash -n` 检查全部 21 个 bash 代码块。这里只证明 bash 语法和该环境中的路径/文本行为，不声称 macOS 或 Linux 安装流程已实机执行。
9. PowerShell parser 检查全部 19 个 PowerShell 代码块，通过。
10. 使用项目已有 gray-matter 解析 YAML 元数据，检查单 H1、代码围栏配对与页内相对链接，全部通过。

执行用 Python 为 3.12.10；未在机器上安装 Python 3.14 或操作 Windows Install Manager/macOS/Ubuntu 安装界面。正文安装步骤的证据是上述官方文档，代码运行证据是此处明确的版本，二者不混同。官方文档当前展示的补丁号不作为后续所有实验的统一版本锁。

复查快照：`.references/datawhalechina/learn-python-the-smart-way-v2/external/course-checks/validation.json`。测试环境与临时数据在同一忽略提交的目录中，未把它们算作上游教程。

## 课程设计交付

`research/curriculum-foundations.md` 给出前四编详细章节、先修关系、54 个建议单元与 11 个实验设计，以及数据合同、结业行为和公式审核要点。建议单元不冒充已完成页面；深入数学与扩展神经网络内容有明确主线/选修边界。

待 root：统一构建、导航登记、浏览器/移动端/搜索/代码复制/折叠答案验收，以及最终首版环境兼容矩阵。前四编其他章节仍需制作。

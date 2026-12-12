# Lab200 · 同一句话，程序为什么换了答法

下载后完整解压。从能看到 `labs` 的目录运行以下命令。使用 Python 3.10 或更高版本的标准库，离线运行，无需安装模型。

~~~text
python -B -X utf8 labs/200-script-state/script_state.py --scene exhibit
python -B -X utf8 labs/200-script-state/script_state.py --scene exhibit --sort
python -B -X utf8 labs/200-script-state/script_state.py --scene badge --my 5
python -B -X utf8 labs/200-script-state/script_state.py --scene drawing
python -B -X utf8 labs/200-script-state/script_state.py --check
python -B -X utf8 -m unittest discover -s labs/200-script-state
~~~

1. 每次开始都是一场新对话。看 `steps` 里每读到一个关键词时的顺序。`rejected` 留下退出的候选，`winner` 是接下来用的词，`tail` 取这个词之后的文字，并将其中的 MY 换为 YOUR。最后的 `slot` 标出同一句话连发四次用了哪一条回复。
2. 两次 exhibit 依次选 MY、IF。badge 去掉 `--my 5` 会从 MY 改选 IF。drawing 中 IS 出现在 LIKE 前面，LIKE 留下。三组都用本书的中文问句。程序仅面向三个指定句子，未实现通用的英文分词、脚本解析和历史记忆。
3. 不加选项时向终端输出整份 JSON。`--check` 重新计算并和同目录的 [observed.json](observed.json) 逐字节比对，不修改它。如果有差异，先确认运行的是同一份 [程序](script_state.py)，再比第一处不同的输入、候选或槽位。[测试](test_script_state.py)另按手列六种顺序核对。
4. `cases` 是结构测试。每种关键词至多出现一次，有 LIKE 时分别试可用和退出，合计 26 行。stack2 为约定参照，sort2、stack5、sort5 分别改变排序、MY 的数值或两者。比较的是最终关键词。parts 记录按行号取余分组后的差异数与组大小。程序在一个 CPU 进程模拟分组，未启动多进程或 GPU。

本书原创程序与样句，随《零基础入门大模型》按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供。原理来自 Joseph Weizenbaum 的 [1966 年论文](https://doi.org/10.1145/365153.365168)第 39–41 页和附录。另参照[历史版本说明](https://findingeliza.org/versions.html)。包内没有论文、历史程序或原脚本。

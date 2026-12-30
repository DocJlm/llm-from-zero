# 为什么一份清单里有 82 个包，换台机器只剩 61 行适用

2026-12-30。接续[三次导出与 pip 实验](diy-systems-20261226.md)。这次逐行看了固定作业 [requirements.txt](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/requirements.txt) 的 82 条固定版本声明、125 行注释及第 3 行可编辑项目。其余 551 行为 SHA-256 参数。按所属声明的行段逐个解析这些参数，与同目录的 [uv.lock](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/uv.lock) 中的源分发及 wheel 摘要逐项比对。没有人工逐字符抄读哈希，未把原始部分阅读记录改成通读。

## 分号对结果有什么影响

第 8 行的 appnope 需要 Darwin 系统条件，第 127 行的 colorama 需要 win32。第 359 至 412 行中 15 个 nvidia 名字和第 714 行的 triton 都同时要求 Linux 和 x86_64。第 22 行 cffi 和第 478 行 pycparser 要看 Python 实现。另有两个名字排除了 win32 和 emscripten。因此不带条件的 60 行，加上各自成立的条件，得到下面四组数。

| 指定的 CPython 环境标记 | 旧清单适用行 | 这些行包含的哈希数 | 固定版项目八个直接依赖沿锁文件可达的包名数 |
| --- | ---: | ---: | ---: |
| linux、x86_64 | 78 | 498 | 83 |
| linux、aarch64 | 62 | 478 | 67 |
| win32、AMD64 | 61 | 476 | 66 |
| darwin、arm64 | 63 | 480 | 68 |

例如 Windows 这一行只比 60 多出 colorama。两台 Linux 机器之间少掉的 16 个名字来自同一组处理器条件。哈希数只统计这些行后面列出的备选文件，**没有继续筛每个 wheel 的平台标签**。一条适用的版本声明仍可能找不到匹配的轮子，文件数也不等于实际下载数。

## 两种独立的核对

[检查程序](diy-platform-20261230.py)把所有条件按 [Python 打包规范](https://packaging.python.org/en/latest/specifications/dependency-specifiers/) 拆开，用 [Marker.evaluate](https://packaging.pypa.io/en/stable/markers.html) 显式传入上述三个字段。先只看 82 行自己的条件。再从锁文件沿着六个旧直接依赖逐条走，父包没有选中时，不能只凭子依赖边的一条条件就把它选进来。两边得到的四组名称集合各自完全一致。每个 via 注释列出的父项也能在锁文件找到相应的直接依赖边。

[同一固定提交的项目声明](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/pyproject.toml)多出两个直接依赖。以这八个名字重新走，四组都多出 pytest、torchvision、pluggy、iniconfig 和 pillow，另有 88 个备选文件的摘要。旧清单里已有的 551 个哈希分属 82 个包，按包和版本在这份锁文件中逐个相等。没有拿哈希当作已经取得发行件的证据。

以上只重放声明和依赖边的条件，不代表在四台机器上安装过软件。实际 pip 试算和首次导出的版本要查前次记录。[结果](diy-platform-20261230.json)保留原件标识、分组行号、各组哈希数、对应父项及排除列表。复算需原始快照、Python 3.11 或更新版本与 packaging。运行 `python -B -X utf8 research/reading/diy-platform-20261230.py`，不调用安装器。

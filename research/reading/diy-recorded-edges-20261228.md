# 551 条摘要都对，环境说明也完全一样吗

从[安装环境这一课](../../docs/zh-cn/course/02-computer-python/python-install-environments.md#three-environment-records)的排查题继续。固定使用 [Datawhale 第二份作业](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems)。[前次追溯](diy-systems-20261226.md)已从提交历史解释三份文件为什么不同。这次只看同一目录里每一条引用和文件摘要能支持什么判断。

## 先找一条两个文件都有的记录

在 requirements.txt 的 303 至 358 行找到 numpy。第一行固定到 2.4.1，最后一行说从 einx 引入。把文件名和版本对回 uv.lock，分发文件摘要也逐项相同。再换个问题，当前锁文件里谁需要它？

查到 einx 和 torchvision。导出清单里面没有 torchvision 的单独固定版本行，连带少了一条指向 numpy 的关系。沿着 torch 看也是一样，导出清单只列本地作业需要它，锁文件里还有 torchvision。

| 针对这个目录的检查 | 固定导出 | 同提交锁文件 |
| --- | ---: | ---: |
| 除本地作业外的包名 | 82 | 87 |
| 显式分发文件摘要 | 551 | 639 |
| 仅按起点、终点的包名去重后的依赖关系 | 107 | 117 |

逐包核对，原有 82 个固定版本和各自的 551 条摘要都保留。多出的 88 条分别来自 pillow 62、torchvision 20、pytest 2、pluggy 2、iniconfig 2。一个包可以在不同系统或 Python 版本上使用不同文件。不能由 639 条摘要推断需要安装 639 个包。这里比对的是声明，没有下载这些文件验证内容。

锁文件还多了 10 条关系。本地作业到 pytest 和 torchvision 两条。pytest 到 colorama、iniconfig、packaging、pluggy、pygments 五条。torchvision 到 numpy、pillow、torch 三条。这里只比包名，仍需另外看平台条件。例如 pytest 指向 colorama 的关系只在指定的 Windows 条件下生效。

## 再问这台环境会读进哪些固定行

逐行核读两行文件头、可编辑项目行、82 个包名与版本声明和 123 行来源注释。60 个固定行没有条件。16 个固定行要求 Linux 且机器类型为 x86_64，包括 15 个 nvidia 前缀的包和 triton。两行只给 PyPy。一行限 macOS，一行限 Windows，另两行排除 Windows 和 emscripten。

只把这六类条件套进四个假设的 CPython 环境，Linux x86_64 得到 78 行，Linux aarch64 得到 62 行，Windows AMD64 得到 61 行，macOS arm64 得到 63 行。文件还指定了可编辑安装当前项目，本地项目本身又有依赖。以上只是筛出的固定行数，不是一次安装结束后的清单。

## 凭什么复查

[核对程序](diy-recorded-edges-20261228.py)逐行解析，另做全部 551 行摘要格式、归属和集合核对。用包名连接锁文件中列出的依赖，按项目声明比直接依赖名和版本条件。[结果](diy-recorded-edges-20261228.json)与[分文件范围](diy-recorded-edges-20261228.jsonl)列出原件身份。主项目声明复读不重复计数。摘要行的比对和锁文件结构检查由程序完成，未记作人工读完所有散列值与文件地址。

用 Python 3.11 或以上，从根目录运行 `python -B -X utf8 research/reading/diy-recorded-edges-20261228.py`。可在末尾指定已有的固定 diy-llm 本地根目录。程序也核对[同次分词实验](diy-byte-coverage-20261228.md)所用文件的身份。不安装软件，也不执行上游脚本。

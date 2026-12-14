# 同样输入 requirements.txt，为什么两个人拿到的版本不同？

第一章的编辑器截图里，外层工作区和内层教程目录同时出现。第 1391 行截图先切入 llm-universe，接着第 1396 行能见依赖清单文件名和下载信息。要还原这次操作，第一步是写清运行命令时的当前目录。

## 从三条元数据线索查起

图 1396 的可见部分列出 FastAPI 0.110.0、Gradio 4.20.0、IPython 8.22.2 的元数据。这三个版本都在固定树的第七章清单中。根目录清单没有直接写入这三项。元数据下载也可能来自间接依赖，图与固定树可能对应不同时点，单凭它无法断定当时实际读取哪一份文件、最终装了什么。

| 按所在位置查找 | 根目录 | notebook 下第七章 |
| --- | ---: | ---: |
| 有效条目数 | 16 | 26 |
| 按包名归一化去重 | 16 | 25 |
| langchain | 0.3.0 | 0.1.11 |
| langchain-core | 0.3.0 | 0.1.36 |
| langchain-openai | 0.2.0 | 0.1.1 |

第七章的 chromadb 0.4.14 写了两遍。两个文件共有 12 个同名包，只有 python-dotenv 的版本相同。同时要求另 11 个包满足两份不同的精确等式，单个环境无法做到。

## 只交换核心包能解决吗？

从 PyPI 取了 7 个固定版本的发行元数据。以 Python 3.11 为条件，看每个版本声明的 langchain-core 范围。把同一目录下的核心版本和另一目录的核心版本分别代入。7 项均接受自己清单中的版本，均拒绝另一份清单中的版本。

例如 [langchain 0.3.0](https://pypi.org/project/langchain/0.3.0/) 要求至少 0.3.0 且低于 0.4.0，[langchain-community 0.0.29](https://pypi.org/project/langchain-community/0.0.29/) 要求至少 0.1.33 且低于 0.2.0。再看 [langchain-chroma 0.1.4](https://pypi.org/project/langchain-chroma/0.1.4/)，声明还区分 Python 版本。按 3.8.18 求值，两个候选核心版本都不满足。按 3.11 求值，根目录的 0.3.0 满足。

这里只求了依赖条件的真假。没有在这两个 Python 版本上安装环境，未检查全部传递依赖、二进制轮子和运行行为。新手看到“已安装”时，可以分别在终端和 Notebook 单元中执行下面的小检查。它不安装软件，也不输出凭据。

```python
import sys
from pathlib import Path
from importlib.metadata import PackageNotFoundError, version

print(Path(sys.executable).name, sys.version.split()[0])
print(Path("requirements.txt").resolve())
try:
    print(version("langchain-core"))
except PackageNotFoundError:
    print("当前解释器没有找到 langchain-core 的安装记录")
```

要核对两个解释器是否相同，在自己电脑上对照 sys.executable 完整路径。发截图时可以遮掉用户目录。要核对从哪个环境启动内核，单看扩展详情和工作区目录还不够。

## 记录和限度

[110 个位置](llm-universe-environments-20261214.jsonl)共 40 个不同对象。76 处有原表正文引用，其余按同图映射或独立素材登记。云服务、账户、远程配置图采用局部遮挡，1310–1312、1337、1344–1348、1367 另做模糊预览。仅核可见步骤、控件、关联文字与风险提示，不恢复标识、地址、凭据或方码。试用活动和价格只作为历史页面，未据此推荐购买、开通资源或核验当前资格。

[固定版本](https://github.com/datawhalechina/llm-universe/tree/77beb748047e8a0d8ff708716606a8e0b132dc45)未确认原图再分发许可。沿用[独立缓存](llm-deploy-tiles-20261214.md)中的 llm-universe 目录，包含两份 requirements.txt 与第一章两个版本。另将[清单](../manifests/llm-universe-environments-20261214.json)中七个 PyPI JSON 按包名-版本.json 保存到该缓存 .references/llm-universe-environments-20261214/，摘要不同时须重核元数据。准备已有台账、Pillow 与 packaging 后，执行 `python -B -X utf8 research/reading/llm-universe-environments-20261214.py`。

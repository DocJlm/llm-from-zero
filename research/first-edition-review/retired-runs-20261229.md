# 旧实验副本的恢复与空间记录

2026-12-29。作者主线 `35327e49981d40de5e85a0ab66e3927635381001` 已同步到私有 GitHub。先列出该提交的可达对象，再检查旧测试目录的普通文件。有些测试把下载包改了名，有些分两次运行却留下相同的检查点。对每份选中的文件都用 Git 读出对应的原始内容，逐字节比较。没有靠文件名或文件长度单独下结论。

## 如何取回一份

[清单](retired-runs-20261229.tsv)每行依次为 Git 文件对象号、字节数、SHA-256 和副本相对路径，制表符分列，无表头。以 `tmp/` 开头的相对于项目根目录，另两种相对于本地应用数据中的 `llm-from-zero`。同一份内容可能出现在多个位置。原提交保留在作者私有主线历史中。清单记录的对象号用于该历史。

在仓库中执行 `python -B -X utf8 research/first-edition-review/retired-runs-20261229.py`。这个[程序](retired-runs-20261229.py)校验清单、祖先关系和可达性，并读出 362 份不同的内容，逐一核对长度和 SHA-256。取回单个文件时，用以下 Python 代码替换所选行的对象号、长度和摘要，保留二进制字节。写入前确认目标目录存在，写入时拒绝覆盖已有文件。

```python
from hashlib import sha256
from pathlib import Path
import subprocess

def recover(oid, length, checksum, target):
    data = subprocess.check_output(["git", "cat-file", "blob", oid])
    if len(data) != int(length) or sha256(data).hexdigest() != checksum:
        raise ValueError("文件与清单不符")
    with Path(target).open("xb") as stream:
        stream.write(data)
```

## 实际处理

[恢复清单提交](https://github.com/DocJlm/llm-from-zero/commit/ba87cb7d07f1b91312637f19fcdc387ae3b40164)推送并核对主线后才动副本。没有从 GitHub 再克隆完整历史。核过两份先前的保留清单，排除其指向的 149 个路径。仅取早于 12 月 26 日、不小于 64 KiB 的部分实验数据、下载包与截图，跳过依赖、上游资料、Git 数据和建站目录。检查了在用进程、绝对路径、祖先目录、重解析点、硬链接、大小、修改时间和内容。按精确路径逐个移除，未删除目录。旧测试目录有缺件时应按清单取回所需输入或重新构建。

| 位置 | 移除文件数 | 移除的文件长度合计（字节） |
|---|---:|---:|
| 本地应用数据下的 content-review-20261214 | 115 | 190,822,794 |
| 本地应用数据下的 previews | 193 | 208,667,452 |
| 工作目录下的 tmp | 402 | 221,733,557 |
| 合计 | 710 | 621,223,803 |

移除后按清单重新查路径，剩余 0 份。再次从作者库读回全部 362 个文件对象，验证通过。上述合计只统计副本的逻辑长度。Git 新增对象的增量打包另使 `git count-objects -v` 中的散存与包合计减少 29,587 KiB，连通性检查通过。已有的 58,608 个按需检出路径、临时测试目录释放以及旧恢复库均未计入本表。旧恢复库的[上次处理记录](preview-files-20261227.md)保持不变。

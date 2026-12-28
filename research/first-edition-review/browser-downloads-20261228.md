# 从作者提交恢复旧浏览器的实验下载件

本次仅核私有作者工作区 `tmp` 中的旧下载。以 `a75b2d301a4928aec88c80af9d5425462cbeae24` 为准。当前实验 ZIP 在工作区按需取用，历史下载的版本有时早于当前包。[清单](browser-downloads-20261228.json)逐项给出临时位置、原提交、仓库路径、Git 对象、文件长度和 SHA-256。203 份对应 81 个不同文件对象，长度合计 282,233,885 字节。160 份在基线提交中找到，另外 43 份来自同一分支更早的提交。不对外分发清单中的实验归档。

[核验程序](browser-downloads-20261228.py)默认从 Git 对象重读，不写出实验包。在作者库根目录运行 `python -B -X utf8 research/first-edition-review/browser-downloads-20261228.py`。删除临时副本前用 `--originals` 再核每一处原路径、硬链接数、所在分支、忽略规则与文件内容。处理后用 `--removed` 核对这批路径的缺席。后两项只描述当时的工作区状态。旧路径被重新利用后只运行默认检查。

## 单件取用

[Lab154 旧移交记录](../hunyuan-3d-formal-v1/artifact-relocation.json)中有一份同名 ZIP。[当时的暂存区检查](../hunyuan-3d-formal-v1/check-staged.py)按临时路径检查散列。复核原文件时按清单使用 `57dfa23a6` 的版本。下例在仓库根目录运行，只读取这一份，核对后由调用者使用内存中的 `data`。

```python
import hashlib, json, subprocess
from pathlib import Path

file = Path("research/first-edition-review/browser-downloads-20261228.json")
name = "tmp/hunyuan-3d-formal-v1/downloaded-lab154.zip"
row, = (x for x in json.loads(file.read_bytes())["files"] if x["copy"] == name)
data = subprocess.check_output(["git", "--no-replace-objects", "show",
                                row["revision"] + ":" + row["source"]])
assert len(data) == row["bytes"]
assert hashlib.sha256(data).hexdigest() == row["sha256"]
print(len(data))
```

若要在隔离的历史工作区重放依赖原路径的旧程序，可在上例后接以下四行。它只在临时目录下新建一个文件，已存在就报错。

```python
target = (Path.cwd() / name).resolve()
assert target.is_relative_to(Path.cwd() / "tmp")
target.parent.mkdir(parents=True, exist_ok=True)
with target.open("xb") as stream: stream.write(data)
```

[Lab144 旧归档脚本](../maxproof-formal-v1/archive-evidence.py)会主动写入下载路径，启动前要求该临时文件不存在。各项按旧记录的输入输出方向处理。只保留原始检查的范围，不以今日重新读取一个文件替代历史运行。

## 本机处理结果

恢复清单已同步到私有作者 `d849008f088aefaf01b0fcf0f1364c9c1bfd56a7`，核过 GitHub main 与工作区版本一致后才处理本机副本。上面的单件读取和隔离恢复例子均已运行，65,157,113 字节与旧记录匹配。重复执行恢复步骤会拒绝覆盖已有文件，测试临时目录已释放。

检查 `tmp` 下至多四层子目录中的 211 个候选 ZIP，跳过 Lib、site-packages、deps 等目录。候选中仍有一份 python312.zip，保留原件。清单内 203 份均为已忽略的单链接普通文件，位于工作区本身。逐项确认实际路径、无重解析点、长度与校验值后，按文件名删除这批副本。未清理目录、代码环境、历史库、原站素材或外部缓存。用 `--removed` 复查 203 处均已撤去，81 个不同 Git 对象仍可取回，按原提交取回的文件散列全部一致。8 份未匹配当前范围的临时 ZIP 保留，长度合计 33,018,417 字节，前后逐件核对散列相同。

本次清理前后 D 盘可用字节从 134,758,338,560 到 135,040,966,656。差值 282,628,096 字节含同期活动和文件系统取整。该差值和清单文件长度是同一批的两个口径。没有把工作区原有的 58,636 项按需检出、独立恢复库或其他已清理的批次再算进去。

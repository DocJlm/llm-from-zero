# 旧浏览器测试下载件的恢复位置

2026-12-27。清理前，私有仓库 `DocJlm/llm-from-zero` 的远端 main 指向 `e7c14f22a`，与检出相同。只处理本书各编浏览器测试目录第一层的下载件。对照[逐文件记录](download-copies-20261227.json)，每件都在这条分支的历史里找到相同文件对象，再核对原提交、目录、文件属性、字节数、SHA-256 和 Git 文件对象号。未处理任何上游资料，也未删目录、波形、日志或代码环境。

共清掉 31 个普通 ZIP 文件，文件长度合计 536,510,360 字节（约 512 MiB），对应 26 个来源提交、30 个不同文件对象。逐个确认原路径已经不存在，按同一范围重新查找为零。范围不含教材构建时临时还原的 220 份压缩包，这批按需文件另由[本机工作区工具](workbook-space-20261227.py)管理。

`copy` 相对本机的 `.references`，只表示旧测试写入的位置。恢复某次测试时应使用同一行的 `revision` 和 `source`。例如 Lab106 测试下载件来自 `862e77412`，当前读者包修订了路径。两者长度、摘要不同，不能用新包顶替旧包验证旧收据。

从仓库根目录用 Python 读取所需的单个旧下载件即可。下例只在内存里核对。

```python
from hashlib import sha256
from pathlib import Path
import json
import subprocess

p = Path("research/first-edition-review/download-copies-20261227.json")
rows = json.loads(p.read_bytes())["removed"]
r = next(x for x in rows if x["copy"] == "part16-voice-review/speech-generation.zip")
data = subprocess.check_output(["git", "show", r["revision"] + ":" + r["source"]])
assert len(data) == r["bytes"] and sha256(data).hexdigest() == r["sha256"]
```

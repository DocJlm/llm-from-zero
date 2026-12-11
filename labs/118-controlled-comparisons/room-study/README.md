## 先重算一题，再看十二题

[本次记录](../../../research/reading/room-study-20261211/README.md)使用一份单独的虚构活动表集合。`cards.json` 是原题，`rules.json` 记录评分和失败处理。请从解压后能看到 `labs` 和 `research` 的位置运行。

~~~powershell
python -B labs/118-controlled-comparisons/room-study/replay.py
~~~

找到 Q01。先对照 `cards.json` 中 P1 第一行，题目要周三摄影的教室号 314。打开 `research/reading/room-study-20261211/confirmation.json`，搜索 `"id": "Q01-11"`，在 `body` 里找 `content`。若转义换行不容易看，可直接从原件取出输入、回答与评分。

~~~python
import json
from pathlib import Path

folder = Path("research/reading/room-study-20261211")
def load(name):
    return json.loads((folder / name).read_bytes())

name = "Q01-11"
case = next(r for r in load("freeze.json")["cases"] if r["id"] == name)
run = next(r for r in load("confirmation.json")["runs"] if r["id"] == name)
body = json.loads(run["body"])
print(case["user"])
print(repr(body["content"]), body["stop_type"], run["grade"])
~~~

存成 `one.py` 后运行 `python -X utf8 one.py`。改成 Q05-11 看看抄到一半的回答，或改成 Q11-11 对比提及和首行正确。`first_line` 保存取出的首行，`success` 是首行得分，`full` 另要求整份格式和所需依据。`--json` 可加到 `replay.py` 命令末尾查看所有行。若想从头核对生成来源，按 `freeze.json` 中的固定版本、文件摘要和参数查看，响应和环境相关的计时不要求跨机相等。

### 另做同类实验的边界

这里只承诺原件复算。若准备自行运行模型，先查[运行记录与许可](../../../research/reading/room-study-20261211/README.md)。原采集脚本要求固定 Windows CPU 发行包和同目录的解压成员。`collect.py freeze` 先生成新目录，在生成前保存摘要，`development` 阶段核对它。原脚本的确认入口要求开发轮全部交付。本次遇到触顶，采用[单独修订](../../../research/reading/room-study-20261211/amendment.md)。`confirm.py` 会拒绝其他开发记录，不能拿另一次运行覆盖这里的证据。要做新的确认研究，请更换材料、预先固定自己的条件、留存所有失败与新摘要。

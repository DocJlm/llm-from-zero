## 把四份研究作业放在一起复算

先找出一个你准备写进报告的数字，再找它的分母。解压进入能看到 `labs` 的目录，使用 Python 3.12 或更新版本，只用标准库。下列命令读取文件并把结果打印到终端，不联网、不写出训练文件。页面使用同一份复算结果。

~~~powershell
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part steps
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part groups
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part coverage
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part review
~~~

### 保存的两条路径

`steps` 先列三段训练，再列第 2 步与第 4 步的比较。最后一段已经带着前两步，算实际执行量要累计 `new`。`checks.json` 保存的是原审计记录的字段。第 4 步连续与恢复文件的摘要不同，成员差异见 `different`。读者程序核记录中列出的差异和九项状态比较结果。这个包不含训练权重，不会从这些摘要倒推出张量。

### 同一事实的两种问法

`groups` 中每个编号代表一件事实，`a` 和 `b` 是两种问法。每对数字先写原模型，再写适配后的模型。1 表示严格判对。用手遮住 `b`，再改成只看 `b`，分别数一数哪些题失去了。将两行合在一起，比较“至少一种对”和“两种都对”。这里限定旧训练复制题和 `lora-17081`。

### 缺段落的位置

`coverage` 的 `required` 给出必需段落的次序，`atomic` 与 `adjacent` 的每个布尔值对应一个段号。先看 P04-comparison 再看 P05-comparison。将同一题的缺段数从 1 改到 2，完整题数会怎样变？从 1 改到 0 呢？程序从 `coverage.json` 的入包段号重新求交，并分开统计开发、确认与全部。六道不可回答题不计入这项分母。这里没有模型回答正确性。

### 没结束、写错格式和无依据作答

`review` 选的是新验证集的 `g003-sum-missing-a`。原表有 dune 和 fern，需要相加的却是 dune 和 elm。先找 `hypothetical` 为 false 的那一项。其余四项每次只在同一个位置放入手写回答，保留另外十五题原样。看 `counts` 中的 `not_ended`、`format_error`、`unsupported_answer` 和 `correct`。把缺值写作整数 0 不符合这套输出格式。明确缺值也须有正常结束记录。

`--part saved_counts` 展示 1120 条存档记录的分类计数，混合了训练题、开发题、确认题及七个模型状态，只用于核对记录数。`--part insufficient` 则按分区和模型分别看资料不足题。读者程序重新执行原作业的 `task_v1.py`，使用取出的输出编号与停止原因，不会重新生成模型回答。每条先核对原判分，才进行手写替换。

### 文件怎么来的

全部题材、代码和小规模记录来自本书原创实验，项目授权和第三方说明在解压根目录。`sources.json` 含四个原 ZIP 的路径与摘要、所用成员的摘要、两份仓库核查记录的摘要与三个输入文件的摘要。`attempts.json` 按分区存题目和答案，每份答案依次存生成编号、停止原因和原评分。取数脚本在仓库的 `research/first-edition-review/project-walk-extract.py`，历史检查点的读回范围见同目录 `project-sources.md`。包内不附上游快照、权重、依赖和旧尝试的全部日志。

若只想查一个编号，可将下列内容保存到 `one.py`，从同一位置运行 `python -X utf8 one.py`。

~~~python
from pathlib import Path
import json

folder = Path("labs/124-research-reporting/project-walk")
batch = json.loads((folder / "attempts.json").read_bytes())["cpu-new-validation"]
key = "g003-sum-missing-a"
print(batch["questions"][key]["input"])
ids, stop, grade = batch["answers"]["full-17081"][key]
if stop == "eos":
    assert ids[-1] == 257
    ids = ids[:-1]
print(bytes(ids), stop, grade)
~~~

这里存的是固定字节词表的记录，257 对应结束。其他模型应按自己的分词和协议读。

# 练习记录检查器

Python 3.10+，仅标准库，CPU，不访问网络。数据是本书原创虚构记录，不包含真实学习者资料。本项目沿用课程中的字段约定，使用一份新的双人样例。

在本书仓库根目录运行：

```shell
python -X utf8 labs/04-practice-audit/audit.py --help
python -X utf8 labs/04-practice-audit/audit.py
python -X utf8 labs/04-practice-audit/audit.py --learner 小林
python -X utf8 labs/04-practice-audit/audit.py --target-rate 0
```

若系统使用 `python3` 或 `py -3`，替换开头的解释器命令。也可使用虚拟环境解释器的完整路径。`-X utf8` 启用 Python 的 UTF-8 模式，放在脚本路径前，便于跨终端读取中文输出；输入和报告文件也明确使用 UTF-8。无需 pip 安装。

默认输入4条，答对28题/总40题，比例0.7，按0.8标准达标2次。小林2条、18/20=0.9、达标2次；小周2条、10/20=0.5、达标0次。把目标改为0时4条全达标，但正确比例仍0.7。

文件职责：`audit.py` 解析命令、合并配置、选择记录；`practice_io.py` 解析JSONL与保存；`practice_tools.py` 校验字段与计算报告；`configs/default.json` 记录默认输入和目标。

配置内的相对 `input` 从**配置文件所在目录**起算。`--config`、`--input`、`--output` 在命令行给出的相对路径从**当前工作目录**起算。未传 `--config` 时默认配置从**脚本所在目录**查找，所以换 cwd 后用脚本绝对路径运行仍可找到默认数据。

`--target-rate` 优先于配置 `target_rate`，配置缺该字段才使用0.8；0是合法值。未知配置键报错，防止拼写错误被忽略。`--learner` 按姓名字符串精确匹配，不去空格或改写；没有匹配项时选中0条、accuracy为null。读取时校验全部记录，筛选不会隐藏其他人的坏记录。

JSONL每行是一个对象，必须有非空字符串id/learner、整数question_count/correct；总题数>0，0≤correct≤总题数。拒绝bool、数字字符串、重复id、重复JSON键、空白行、NaN/Infinity及超出有限浮点数范围的小数。额外字段可保留但不参与统计。遇到第一处错误停止，并尽可能给物理行号；不是收集所有问题的扫描器。真正的空文件可以表示0条记录。输入需UTF-8无BOM。

故意运行失败样例（预期退出码1）：

```shell
python -X utf8 labs/04-practice-audit/audit.py --input labs/04-practice-audit/data/duplicate-id.jsonl
python -X utf8 labs/04-practice-audit/audit.py --input labs/04-practice-audit/data/invalid-type.jsonl
```

第一个定位第2行及首次出现的第1行；第二个定位第2行correct类型。数据错误不输出成功报告，也不创建输出文件。命令参数解析错误通常退出2，成功退出0。

可选保存：先自行创建一个输出目录，再传 `--output 路径/报告.json`。只创建新文件，已有同名文件会失败，不提供覆盖开关。编码在创建前完成，但磁盘写入中断仍可能留下不完整文件；不要把这个简单写入器当事务存储。保存成功后也在标准输出显示同一份JSON。

检查：

```shell
python -X utf8 -m unittest discover -s labs/04-practice-audit -p "test_*.py" -v
```

测试只在系统临时目录构造输入与输出，涵盖加权汇总、参数覆盖、换目录运行、筛选前校验、错误码、不覆盖输出和坏输入不生成报告。

达标按报告中 `target_rate` 的十进制写法判断。例如 `0.8` 代表五分之四。程序用整数题数构成分数逐条比较，`accuracy` 仍以浮点数显示总体比例。命令行和 JSON 配置中的小数会先转成浮点数，解析时丢失的末位无法恢复。需要保留任意位小数的任务应改用明确的分子和分母。

这是数据检查与统计工具，不是训练模型。它一次保存全部记录及id集合，内存随记录数增长；只适合本章的小型练习文件。报告里只保留输入文件名与实际目标，复查时还应一起保留输入文件、命令、配置、代码版本。

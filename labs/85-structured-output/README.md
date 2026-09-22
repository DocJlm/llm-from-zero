# Lab85：把结构化回答逐层检查

这个实验接收29份作者写好的回答，用程序找出失败发生在哪一层。所有协议事件也是人工给定的条件。没有调用模型、生成后端或收费API。

例如，`{"status":"known","value":8,"needed_record":null}` 符合本书batch字段的结构，却不受C01卡片支持。另一个回答的两个数字都正确，说明文字却写错算式：程序会把它留下等待人工核对，不会把字段齐全记成完整正确。

## 运行

需要Python 3.11或以上。下面的参考记录采用Python3.13.7；安装依赖后，处理样例本身不需要网络、模型权重或GPU。

在仓库根目录运行；已有虚拟环境可直接用它：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r labs/85-structured-output/requirements.txt
.\.venv\Scripts\python.exe -B -m unittest discover -s labs/85-structured-output -p test_validate.py -v
.\.venv\Scripts\python.exe -B labs/85-structured-output/validate.py --out labs/85-structured-output/results/my-first-run
```

macOS/Linux的同一组命令：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r labs/85-structured-output/requirements.txt
.venv/bin/python -B -m unittest discover -s labs/85-structured-output -p test_validate.py -v
.venv/bin/python -B labs/85-structured-output/validate.py --out labs/85-structured-output/results/my-first-run
```

这里给出跨平台命令写法；已保存的参考运行来自Python3.13.7/Windows，未以这份记录声称完成Linux/macOS执行。固定版本用于复查相同条件，不是要求其他项目升级为这些版本。

`--out` 必须完整拼写且只出现一次，目录必须尚不存在。再次运行时换一个目录名，例如 `my-second-run`，保留第一次结果。CLI退出0表示检查器完成了全部样例的处理，**不表示29个回答都正确**。

## 输入是什么

- `task.json`：STRUCT-C01、C01/card-v1原文与这道题的明确计算约定。
- `schema.json`：与课程第3节逐字一致的七字段JSON Schema 2020-12。
- `fixtures.jsonl`：每行一个独立样例，含ID、人工事件和完整原始文本。
- `expectations.json`：作者预期的失败层和人工说明，只供测试/读者对照；`validate.py` 不读取它。

文件哈希固定了task/schema的版本。直接改这两个文件会触发配置错误；要探索另一道题，应复制实验并重新设计版本、规则、测试与来源记录，不能只改卡片原文而沿用旧判题条件。

29条是公开教学材料，不是模型的隐藏测试集。`stop/length/refusal/service_error` 是本书给定的事件，不是某家API通用的四种原始字段值；接入真实服务时需要单独核服务协议。

## 怎么读结果

输出保存 `sources/`、`raw/`、`cases/` 和最终 `report.json`。

1. 先开 `raw/F14.txt`，能看到转义后的同名键；这是原始UTF-8字节，没有经过字段合并。
2. 再开 `cases/F14.json`，`duplicate_keys` 指出重复的名称与成员序号，后续层为 `not_checked`。
3. 对比 `F15` 与 `F16`：NaN在标准JSON语法层拒绝，1e400在有限浮点政策层拒绝，原因不同。
4. 对比 `F10` 与 `F12`：前者结构通过、材料核对失败；后者自动检查通过，错误算式需要人看。
5. 对比 `F01` 与 `F19`：内容相同，事件不同。length不会被完整对象覆盖。

每例的八层依次为input、json_syntax、duplicate_keys、finite_numbers、unicode_strings、schema、business、human_review。passed只说明该层要求满足；failed表示该层已判不符；not_checked表示未执行；error表示检查受资源等条件影响而未完成判断。

业务检查只针对这张卡：程序根据明确给定的目标点3、初值5、学习率0.25计算梯度和一步更新，再核材料身份与未知批大小。它不是能自行理解任意数学题的判题模型。calculation与needed_record仍有两个独立的人工核对问题；因此本实验每条记录的 `deliverable` 都是false。

保存的 `results/reference-v1/report.json` 是实际离线运行结果：

| 应用状态 | 条数 | 含义 |
|---|---:|---|
| needs_human_review | 4 | F01、F12、F25、F27；自动层通过，尚未人工核对 |
| content_rejected | 21 | stop回答在某一自动层明确不符 |
| incomplete | 2 | length事件保留，含一个完整对象与一个半对象 |
| refused | 1 | 给定拒答事件，跳过内容解析 |
| service_error | 1 | 给定服务错误事件，跳过内容解析 |

这些是检查器处理人工数据后的计数，不是模型答对率。human_review在全部29条中都为not_checked，程序没有执行人工评审。

## 错误与边界

重复键检查发生在完整语法读取之后，保留的成员对节点与数组不同。F28同时包含重复键和尾逗号，先报语法失败；不冒称已经完成重复政策检查。

原文最多4096字节，使用严格UTF-8且按本地政策拒绝BOM。解析后树深度最多64；解析器资源异常记error。这些条件服务固定教学材料，不是任意不可信输入的生产安全保证。

小数与指数按普通float读取。非有限值会被拒绝，但有限浮点舍入仍然存在；程序比较的是解析后的值，不能由此声称对任意长数字字面量完成精确数学核对。

没有自动补花括号、提取JSON片段、执行字符串算式或重问模型。输入或输出合同错误返回2；I/O错误返回1并保留已经写下的文件，不能继续复用该目录。最终报告最后写入；没有完整报告的目录不视为一次完成运行。

六组测试覆盖路由、名称与位置、类型/范围/人工边界、事件、文件/故障和有限输入。测试中的临时输出和注入失败属于测试条件，不冒充真实服务故障或模型行为。

# Lab34：能逐条追查的数据处理流水线

22条原创记录从原始字节经过来源状态检查、严格解码、NFC与行清理、精确/近重复、已知参照题检查，再按来源和重复关系划分。全部处理结果都能回到原始ID和hash。

这是故意保留启发式缺陷的教学例子。最终13条候选仍有误删、漏检和污染，test为空；不能作为完整训练/泛化评测数据。程序不训练模型、不访问网络、不下载外部语料。

## 环境与命令

正式执行：Python3.12.10、标准库 `unicodedata` 的Unicode数据库15.0.0。无需NumPy、PyTorch或安装任何额外包。`requirements.txt`只有这项说明。代码跨平台使用Path，例子命令中的`python`替换为你选定的解释器。

在仓库根：

```bash
python -X utf8 labs/34-data-pipeline/check_examples.py
python -X utf8 labs/34-data-pipeline/pipeline.py
python -X utf8 labs/34-data-pipeline/oracle_review.py
python -X utf8 labs/34-data-pipeline/verify_saved.py
```

第一条实际做19组行为检查；第二条只打印报告；第三条在处理后对照手工标签；第四条独立复算正式记录，并从不同cwd临时重跑，默认不保存新文件。

核验器先逐文件检查归档时的 SHA，再从新的工作目录运行流水线。清洗明细和三个划分文件须逐字节相同，报告里的 Unicode 数据库版本、输入指纹、处理规则和统计也须一致。报告单列原运行和本次 Python 的版本。

保存自己的新运行：

```bash
python -X utf8 labs/34-data-pipeline/pipeline.py --output labs/34-data-pipeline/outputs/my-run
python -X utf8 labs/34-data-pipeline/oracle_review.py --output labs/34-data-pipeline/outputs/my-review.json
```

输出目录/文件已存在会拒绝写入。不要选正式目录重新运行。默认data/config路径按脚本位置解析；显式相对`--data`、`--config`、`--output`相对当前目录。可以进入其他目录后用脚本绝对路径运行，结果一致。

## 输入与版本

| 文件 | 含义 |
|---|---|
| `data/raw/r01.bin`…`r22.bin` | 原始字节，大多数是UTF-8；r13故意不可解码 |
| `data/records.jsonl` | 稳定ID、来源组/定位符/版本/作者/原始hash及模拟审核状态 |
| `data/evaluation-reference.jsonl` | 一道原创合成参照题，不是真实外部benchmark |
| `data/oracle.json` | 独立写出的人工内容意图、重复关系、污染标记与理由 |
| `config.json` | 全部清理/比较/划分规则 |
| `predeclared-inputs.json` | 正式执行前固定的输入文件SHA |

全部内容由本项目原创，原始文件是人工构造的小样本，不代表网页总体。`scenario_review`是教学情境状态；r14的unknown仅模拟缺少使用依据，不代表实际抓取了未经核查的外部材料。实际原创身份与情境状态分开记录。原创内容沿项目LICENSE.md，未复制FineWeb原始数据或代码。

构造脚本保留在维护区 `research/reading/data-pipeline-create-fixtures.py`，只用于解释输入形成过程，不是日常运行步骤；现有输入目录存在时拒绝重新创建。手写oracle先于正式执行，生产程序不读取它，也不以它选择阈值。

## 精确处理约定

1. 检查元数据、ID、原始文件路径与SHA。路径必须留在data目录内；文件被改动或重复ID是输入错误，不自动重写清单。仅`allowed_for_exercise`进入候选处理。
2. 严格UTF-8；解码失败记录字节区间。NFC、统一CRLF/CR换行；只删配置中的完整导航行；去行末水平空白、合并多余空行。保留正文行首缩进，不做NFKC、不抽取HTML。
3. 非空白字符数至少20；这是固定粗规则，不宣称代表质量。raw/clean hash分别保存。
4. 精确重复比较清理正文hash及正文相等。每组先取字典序最小ID，不依输入顺序。
5. 对精确代表逐对比较去空白后的字符3-gram集合；Jaccard达到85/100即连边。空并集规定不命中。用整数比较`intersection*100 >= union*85`。连通分量内保留最小ID，不保证成员两两达标。
6. 对每条清理合格记录查与参照题共享的连续8字符片段，保存具体片段；命中所在的已检测重复组件全部暂存。仅检测已知片段，不识别所有同义改写。
7. 所有合格原记录（包括后面丢弃的副本）按来源组和已检测重复关系连起来，再组级划分。对排序后的来源组名和固定salt做SHA256，前16个十六进制字符转整数模10；桶0–6 train、7–8 validation、9 test。不打散段落，不按结果重新选salt。

这里的非空白字符、n-gram都是Python字符串码点，不是字节数、字素簇或模型token。所有比较的空白忽略只作用于比较副本，不改写最终正文。

本实验直接全比较，复杂度随记录对数`m*(m-1)/2`增长，未实现MinHash、分布式索引或网页规模去重。FineWeb仅作为课程一手工程参照，不称复现它的数据或训练效果。

## 实际保存结果

`outputs/formal-20260920/`来自一次真实标准库执行：

| 决定 | 数量 |
|---|---:|
| keep | 13 |
| drop_exact | 2 |
| drop_near | 1 |
| drop_short | 3 |
| quarantine_encoding | 1 |
| quarantine_provenance | 1 |
| quarantine_overlap | 1 |

合计22。清理合格17条，精确代表15条；最终train7、validation6、test0。这是小集合固定hash映射的真实结果，不是精确7:2:1样本比例，未修改salt。

- `report.json`：配置/身份hash、阶段数量、来源/Unicode版本及局限。
- `details.json`：原元数据、清理正文与hash、每条步骤与决定、全部代表比较分数、实际重复边/组件、命中参照片段和split依据。
- `train.jsonl`、`validation.jsonl`、`test.jsonl`：最终候选；test为空文件。
- `sha256.json`：上述输出文件指纹，不包含自己。
- `outputs/formal-20260920-oracle-review.json`：之后独立执行的人工标签对照，没有反向修改正式候选。

人工对照结果：重复关系TP2/FP1/FN3，精确率2/3、召回率2/5。r07/r08的0.1/0.01不同设置被错误合并；r10短代码被长度删掉；r16改写题和r21促销重复保留。参照污染命中r15、漏r16。这些并非软件回归失败，而是这套固定启发式的已记录错误；程序行为应如实产生并报告它们。

## 复核与常见问题

`check_examples.py`涵盖输入hash、NFC/缩进/完整行过滤、空集合与Jaccard手算、连通链、真实重复/污染边、组不跨split、确定性重跑、生产不读oracle、明确误删/漏检、坏配置、路径越界、字节篡改/重复ID、输入重排不改变代表、新目录拒覆盖和总数守恒。

`verify_saved.py`没有导入pipeline或oracle_review：重新从原始文件构造清理文本和集合，用独立图遍历核组件/决定，核原始来源组、split hash、全部输出和手工标签算术；再以不同cwd运行CLI，比较完整输出字节与拒覆盖行为。维护记录在 `research/reading/data-pipeline-independent-validation.json`。

遇到 `raw SHA256 mismatch`，先确认文件是否改过；要尝试新语料就创建新data版本及清单。遇到路径越界，不用关闭检查，应把期望输入组织在对应data目录内。空test并非崩溃，但它不能提供测试指标；这里不训练模型，因此不会制造一个“测试成绩”。

若修复短代码误删或增加人工复核，应明确新版本和新对照材料；不要把oracle答案按ID硬编码进规则。本批边界是来源、清理、去重与划分，尚未覆盖混合权重、token打包、预训练稳定性、真实法律审查、网页提取或大规模质量抽样。

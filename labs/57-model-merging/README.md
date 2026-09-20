# Lab57：把几份权重合成一份，再检查选择依据

这个实验只有9个参数。三个来源权重是事前人为构造的机制输入，**没有微调训练过程，也不是能聊天的小模型**。输入是两个数，模型给出`[0,z]`两个类别分数。你可以把每一项权重、掩码和预测都展开检查。

它回答三个问题：完整权重平均与任务增量相加什么时候相同；TIES/DARE怎样处理增量；如何把选配方和最后评价分开。没有模型下载、GPU或第三方Python依赖。

## 文件和固定输入

- `fixture.json`是批准设计的原字节副本，SHA256 `69c1a10f927ed068d09b71b19804308a66cefdf32ed4ee8e98fcdaafa530fe54`。
- `mechanisms.py`计算精确有理数的前向、平均、任务增量、TIES和DARE。
- `protocol.py`固定25个验证记录、17个可选命名候选、12个最后比较项。
- `run_lab.py`分开选择与最后评价，输出目录必须新建。
- `verify_saved.py`重算全部保存内容；`oracle.py`另外用具名矩阵和70位Decimal核输出及指标。
- `checks.py`检查独立小例子和输入身份，不提前给主fixture打分。

参数顺序为`W00,W01,W10,W11,h_bias0,h_bias1,v0,v1,out_bias`；W是2×2，隐藏层两个ReLU。合并和前向用`fractions.Fraction`，使零和、并列、lambda和模型身份不依赖浮点舍入。最终sigmoid/交叉熵转float并使用稳定公式；保存的有理数是字符串。

四组数据各16条，没有重复坐标对。标签是设计中公开的数值规则，作者知道规则；最后留出只限制程序评分顺序，**不是作者盲测、自然语言知识测试或实际用户行为数据**。保留组检验初始规则，不能将其叫未见的真实世界任务。来源字段明确`training_performed=false`。

## 运行

在项目根目录已有Python环境中执行。其他Python3环境也可使用，但跨版本的超越函数末位只按1e-12容差比较。

```powershell
.venv/Scripts/python.exe -B -X utf8 labs/57-model-merging/checks.py
.venv/Scripts/python.exe -B -X utf8 labs/57-model-merging/run_lab.py select --out labs/57-model-merging/results/my-run/validation
.venv/Scripts/python.exe -B -X utf8 labs/57-model-merging/run_lab.py finalize --selection labs/57-model-merging/results/my-run/validation/selection.json --out labs/57-model-merging/results/my-run/holdout
.venv/Scripts/python.exe -B -X utf8 labs/57-model-merging/verify_saved.py labs/57-model-merging/results/my-run/holdout
.venv/Scripts/python.exe -B -X utf8 labs/57-model-merging/oracle.py labs/57-model-merging/results/my-run/holdout
```

命令示例中的my-run要用新目录。程序拒绝覆盖已有目录；失败时保留failed.json，不清理历史后装作首次成功。要检查项目保存的正式结果，可不传目录运行verify_saved.py，默认读取`results/reference-v1/holdout`；正式结果是否已生成以目录实际文件为准。

select不进行holdout前向。finalize先从固定输入重算验证报告核身份，再写`started.json`，最后计算已声明的12个比较项；因此其开头有一次验证审计计算，并非新的超参搜索。verify_saved又重算已经披露的验证和留出结果，这是保存审计，不产生新选模或新的独立测试证据。报告中的864/448前向计数分别指一次正式验证/最后比较，不包含这些明确的审计重算。

## 几个不能省略的约定

uniform是a/b/c三份完整权重均值；TA用`base+lambda*sum(delta)`，lambda=1/3时两者应相同。logit ensemble先跑三个模型再平均分数，然后softmax；它要保留三个分支，不参加只部署一份权重的17候选选择。

greedy按来源目标验证准确率排序，精确并列按ID；严格提高才接受，当前k份加新的一份用k/(k+1)与1/(k+1)的比例。最后选择另外加保留门槛：原规则验证准确率至少为base减1/8。精确同分按设计顺序，CE只展示，不用于暗中破平局。

TIES对**完整9维增量**精确保留floor(9*keep)项，绝对值相等按坐标索引。keep=0全零、keep=1全保留；符号看幅度和，精确零和保留零，分母只数非零同号项。它是明确的教学约定，不逐位仿制TIES历史代码的阈值与全局平票回填。

DARE的p是丢弃概率，保留项除1−p；p=1拒绝，p=0必须全保留。只稀疏delta，再加回dense base。主候选p=1/2，mask由预声明SHA256键生成并逐位保存；每个来源的键不同。两个DARE聚合方法复用同seed的同一组掩码。5701事前可选，5702—5704只说明验证波动，不能看完再挑seed。DARE→disjoint mean不再做一次top-k。

这与本书固定现代mergekit快照的L1恢复、normalize默认和按张量trim口径有所不同。论文公式、教学边界和现代库必须分别记录，不能只写相同方法名。

## 保存与复算范围

selection.json保存全部候选权重、源增量、掩码、列级TIES分母、逐样本验证输出、greedy取舍和最终选择。holdout目录复制原selection字节，并保存测前started身份和全部最后输出；重复名字可以对应相同权重，不能按名字数声称多份独立实验。

数值生成身份绑定mechanisms.py、protocol.py、run_lab.py和fixture.json四文件SHA。README、独立检查器及正式章节不参与数值生成身份，但在项目交接freeze另行保存。修改生成代码后不能把原结果冒称新源码运行；需要保留旧版本并另起结果版本。

verify_saved重建各算法/评分/选择并检查身份和全部字段；oracle使用另一种具名矩阵前向与Decimal概率/损失核1184条保存记录及分组汇总。oracle不声称独立重实现所有合并算法。时间戳与测前文件是可复核的运行记录，不是阻止拥有代码的人篡改所有记录的安全系统。

## 来源

实现由本项目原创，没有复制mergekit/MergeLM/TIES上游代码。公式及实证边界来自：

- [Model Soups v3](https://arxiv.org/abs/2203.05482v3)：共同起点、参数均值、logit ensemble和验证greedy。
- [Task Arithmetic v3](https://arxiv.org/abs/2212.04089v3)：任务增量与lambda。
- [TIES-Merging](https://proceedings.neurips.cc/paper_files/paper/2023/hash/1644c9af28ab7916874f6fd6228a9bcf-Abstract-Conference.html)：trim、幅度选符号、非零同号项平均。
- [DARE正式论文](https://proceedings.mlr.press/v235/yu24p.html)：随机丢弃与1/(1−p)恢复的条件。
- [mergekit固定快照](https://github.com/arcee-ai/mergekit/tree/9eeb539892c6753b032ea164e818b44a8c7a401b)：现代工程对照，实验不安装/调用该库。

原页、源码阅读范围和SHA在research中的各原始研究包以及`merging-lab-source-use.json`。微小数值结果不能替代论文质量复现、真实LLM合并或部署兼容性测试。

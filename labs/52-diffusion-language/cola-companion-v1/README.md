# Lab52连续latent伴随包：概率、块边界与分母

运行后，你会看到同一文字事件的真实概率与估计下界、完整块的计算账本，以及一份包含坏输入的评分报告。所有内容都是可穷举的原创例子或固定符号流程；没有模型权重、训练曲线或硬件速度成绩。

需要Python 3.10或更新版本，只使用标准库。在解压后的目录执行：

```bash
python -B run.py --output my-run
python -B verify_saved.py my-run
python -B checks.py
```

`my-run`必须不存在。程序拒绝覆盖；验证器从自己的位置找到源码，因此也可用绝对路径从其他目录运行。将结果放进独立子目录。成功后有五个产物加一个manifest，不需要安装依赖。源码和输入按字节核验，解析浮点结果按1e−11容差核验；Python兼容要求不等于已经在所有操作系统实测。

## 先看report.json中的四部分

1. `probability`：两张卡各半，写甲概率为3/4、1/4，所以甲的真实概率1/2。默认q各半，下界约−0.83699，真实log概率约−0.69315，差为后验KL约0.14384。把`--q-first 3/4`改成真实后验后，差距为0。
2. `trajectory`：默认块4、patch1、前缀3、预算5、每块3步。第一块提供1个新token，第二块4个；编码1次、预填0次、去噪12次、提交2次、解码2次，共17事件。每个事件保留种子元组摘要和缓存位置数，这些不是实际K/V张量。
3. `visibility`：两份长度3和5的序列，共16个clean/noisy位置，256格二值矩阵。1表示可见。不同样本始终隔离，noisy块只看之前clean块和本块noisy位置。
4. `scoring`：8道原创选择题，有4道得到合法、唯一的答案，其中3道正确。覆盖率1/2；按完整题册分母计为3/8，按有效答案计为3/4。缺失、非法和重复不能被默默删掉后只报3/4。

`analytic.json`复用本书已校验的11组原创解析例子：CNF符号、坏q、两个最小值、率失真、异质shift、条件plug-in、有限抽样、时间换元、Gaussian几何、trace估计与来源表格算术。里面有明确标记的论文数字算术，不是本包产生的模型成绩；其中按已舍入八分数算出的26.64625与按原计数算出的26.646153846，差异来自输入精度。

## 改一项参数再比较

```bash
python -B run.py --q-first 3/4 --output exact-q
python -B run.py --eos-index 1 --output eos-second
python -B run.py --prefix 4 --budget 1 --output one-new-token
python -B run.py --prefix 4 --patch 2 --budget 5 --output packed
python -B run.py --budget 0 --output empty-budget
```

`--eos-index 1`表示第二个新位置是EOS，索引从0开始；EOS计入输出预算，后面的解码尾部只留在原始块记录，不返回。预算0不做编码、预填或生成。前缀3配patch2会报错，因为它切在一个patch中间；本包没有假装实现部分patch条件修复。

`--prior-first`、`--decoder-first`、`--decoder-second`、`--q-first`接受分数或小数，严格在0与1之间，约分后分母最多十亿。退化的0/1分布由固定解析例子单独演示，通用接口不依赖无穷log的隐式处理。其他范围见[参数合同](CONTRACT.md)。

## 放入自己的评分输入

```bash
python -B run.py --truth questions.jsonl --predictions answers.jsonl --output scored
```

两个文件都逐行保存`{"task":"tiny","id":"0","answer":"A"}`形式的对象。真值与预测分开；答案仅接受完全相同的A/B/C/D，不自动提取否定句中的字母。程序只读这两个路径，并在输出目录保存原文字节内容；不会让预处理覆盖输入。不同任务可有同名id，同任务id必须唯一。缺某任务时仍保留该任务题册分母，条件宏平均另列，`complete`为false。

验证器不导入生成器的数学或流程函数。它用重建项减先验KL复核下界，用闭式块数和位置区间重建调用，用允许位置集合重建mask，再从原始题册与预测重新评分；仅更新文件摘要不能使错误结果通过。

完整CPU、单GPU、多GPU设计见[实验设计](TRAINING_DESIGN.md)，资料和许可见[来源说明](SOURCES.md)及[许可](LICENSE.md)。大型训练属于可选执行，不是使用这份教学实验的前提。

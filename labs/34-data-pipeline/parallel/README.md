# Lab34 补充实验　六张卡片与两种测试顺序

把短句和译文对应起来时，文件第几行、句子是否相同、是不是同一条记录，是三个问题。先用书中构造的六张卡片，再按需要核对两套留存材料。程序仅使用 Python 3.10 及以上版本的标准库，复算环境为 Python 3.13.7。所有选项都不联网，不写入输入包，不执行包内代码。

## 从六张卡片开始

解压并进入能看见 labs 文件夹的目录。运行以下命令。

```sh
python -B -X utf8 labs/34-data-pipeline/parallel/pairs.py
python -B -X utf8 labs/34-data-pipeline/parallel/pairs.py --check
python -B -X utf8 -m unittest discover -s labs/34-data-pipeline/parallel
```

cards.json 里 train 是三条已见过的记录，checks 是六张要检查的卡，export 是乙表取甲表原行的顺序，从 1 数起。程序输出的 rows 方向相反，对每条甲表记录列出它配到乙表的哪一行。此例中甲 1 对应乙 6。

- position 按位置合并。same_words 枚举所有让英文一致的方案。每种方案的 word、label、id 是英文、参考译文和原记录编号分别相同的行数。by_id 在两表都检查编号能否一一对应。
- 先看 same_words 里的第三种，再看第五种。为什么两种方案都对上六条译文，只有一种对上六个编号？这些是两次导出同一组卡片，不能把完全相同的译文当成模型成绩。
- 英文 Light 出现三次。假定它们来自不同语境的卡片，参考译文由作者给定。脱离语境，仅凭英文无法确定是哪一次记录。
- word_overlap 和 pair_overlap 只比较 train 与 checks。rows 数符合条件的检查行，keys 数这些行里不同的英文或句对。--check 只重算卡片，完整数据需要下面的可选输入。

## 如果已有可使用的数据副本

数据不在包内。本书检查的两套公开留存材料分别取自 [甲的固定提交](https://github.com/Vento1997/ML2022-HW5Dataset/tree/07bbc3fea183228fff10c189dd83689717aff538)和[乙的发布版本](https://github.com/brantjao/ML2022-HW5Dataset/releases/tag/v1.0.2)。未确认它们与台大最初发布的文件完全一致。使用前自行核对适用的使用条件。这两个归档即使同名也应分目录保存。按下列示例把甲放进 A 目录，乙放进 B 目录。对应 SHA-256 在 pairs.py 的 FILES 中，程序只接受核过的文件。路径可以换成已有文件的实际路径。

```sh
python -B -X utf8 labs/34-data-pipeline/parallel/pairs.py --tests A/test.tgz B/test.tgz
python -B -X utf8 labs/34-data-pipeline/parallel/pairs.py --corpus A/ted2020.tgz
```

两条命令分别与 results.json 的 tests、corpus 段比较。文件名相同但摘要不符时，先查版本、顺序与下载是否完整。不要直接改掉校验值。corpus 模式会在内存中读取两种语言的全部文本，内存不足时先只做六张卡。程序中断后可从头重跑。

[课堂版](https://colab.research.google.com/drive/1Tlyk2vCBQ8ZCuDQcCSEWTLzr1_xYF9CL)第 15、16、19、20 格及 [Datawhale 固定版](https://github.com/datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW5_seq2seq/HW05_seq2seq.ipynb)第 13、15、18、19 格说明了本次对照的清洗与划分规则，格号从零起。固定仓许可为 CC BY-NC-SA 4.0。此处按相同规则另写处理和判定程序，没有复用下载或训练脚本。两套输入的开发包逐字节相同，任选一套即可。测试包中只有英文可用于核次序，中文为占位符。

先检查行数，再决定哪些记录保留。按保留下来的原始顺序给每行分配一个打乱的编号，用编号除以总行数，小于 0.99 的用于训练。种子用 73。把每个保留行写成一个字节，训练为 0，验证为 1，按原次序取 SHA-256 得到 membership_sha256。它核对成员分配，未测模型质量。若做多进程扩展，先在全局确定成员归属，再分片统计。比较验证行之前，给每个进程同一份训练键集合，或按键把训练与验证记录发到同一分片。命中行数能按互斥行分片求和，命中键数要取集合并集。同一键在多个分片时相加会多算。

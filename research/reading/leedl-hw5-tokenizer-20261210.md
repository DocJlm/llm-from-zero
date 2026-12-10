# 验证集只多一个生字，谁先见过它

台大 2022 年春季机器学习第五次作业要求从英语翻成繁体中文。课程页的代码入口目前能取得一个 111 单元的 Notebook。Datawhale 固定提交中的版本是 96 单元。本次从 GitHub 核回固定版 blob `cc7a159313197f1d0054eac80423139e242cadfb`，与本地文件一致。课程页链接的 PDF 与 Datawhale 保存版逐字节相同，SHA-256 为 `bdd97180ac0d20ecf09fe9c1ee802d6ec8ed68c29e84e9db91c3a70b41173131`。旧索引另指向第三方仓库，该目标此次仍返回 404，目标版本的身份继续记为未知。[课程页 Homework 5](https://speech.ee.ntu.edu.tw/~hylee/ml/2022-spring.php) · [课程 Colab](https://colab.research.google.com/drive/1Tlyk2vCBQ8ZCuDQcCSEWTLzr1_xYF9CL) · [Datawhale 固定原件](https://github.com/datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW5_seq2seq/HW05_seq2seq.ipynb)

## 看拟合函数的四个输入

Datawhale 版从 0 开始数的第 19 单元用同一组打乱的行号拆分中英文句对。第 21 单元拟合分词器时，把训练英文、验证英文、训练中文、验证中文四份文件共同传入。课程 Colab 第 22 单元中该调用的四个输入模板相同。验证文本由此参与了一项会影响模型输入的学习过程。第 22 单元和第 21 单元只是两个版本各自的编号。[Datawhale 版整本阅读笔记第 7 行](foundations-006.jsonl) · [本次逐项身份与输入记录](leedl-hw5-tokenizer-20261210.json)

本次另复读 Datawhale 版的拆分、编码、生成排序和反向翻译 TODO。Datawhale 版的说明写明测试目标文件只有占位符，排序后的预测可以写出，拿占位符作参考则无法衡量翻译质量。对台大 Colab，本批阅读限于作业目标、验证比例、分词器拟合和写预测的代码段。讲义只作文件同一性核对。

## 四次 CPU 拟合

用本书自编的四句英文和四句中文作训练材料。验证英文独有字母 z，验证中文独有“砚”，所有拟合材料都没有“鹭”，训练中文已含“读”。每次从头拟合一个 Unigram 分词器，字符覆盖设为 1，关闭字节回退，词表大小允许低于上限。下表是分别输入单个字符时出现的未知编号个数。

| 加入拟合的验证文本 | 词表条目 | z | 砚 | 鹭 | 读 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 无 | 24 | 1 | 1 | 1 | 0 |
| 仅英文 | 26 | 0 | 1 | 1 | 0 |
| 仅中文 | 26 | 1 | 0 | 1 | 0 |
| 英文与中文 | 28 | 0 | 0 | 1 | 0 |

只加英文后，z 有了自己的编号，“砚”依旧编成未知。只加中文时结果倒转。要评价未见句子的处理效果，可以在训练文本上拟合并冻结分词器，再分别编码训练、验证、测试三份材料。上述实验测的是字符是否已经进入拟合范围，对原作业翻译质量的影响仍需另测。[脚本和参数](leedl-hw5-tokenizer-20261210.py) · [四次模型摘要和逐字符编码](leedl-hw5-tokenizer-20261210.json)

## 复算

在含 SentencePiece 0.2.1 的环境执行 `python -B -X utf8 research/reading/leedl-hw5-tokenizer-20261210.py --probe`，即可用内置小语料重复四次拟合。此次使用 CPython 3.13 的 Windows x64 wheel，SHA-256 为 `10ed3dab2044c47f7a2e7b4969b0c430420cdd45735d78c8f853191fa0e3148b`。首次运行时原生库在含中文的绝对路径下找不到 wheel 内的归一化表，改用同一份表的相对路径后，两次完整复跑的模型字节摘要一致。依赖和原件保存在忽略目录内。[SentencePiece 0.2.1 文件清单](https://pypi.org/project/sentencepiece/0.2.1/#files)

无参数模式同时核对两份 Notebook、课程页链接、PDF 和保存的运行结果，所需缓存位置见脚本顶部的 `REFERENCE` 与 `MATERIAL`。它另需取得与回执摘要对应的原件。

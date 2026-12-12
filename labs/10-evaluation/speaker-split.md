# Lab10 补充练习　换了一句话，还是换了一个人

假设你在给朗读练习分配训练题和验证题。编号 `2-21-0001` 表示第 2 位说话人、第 21 章、第 1 句。想考“听过这位同学读别的内容，还能认出新的发音吗”，可以保留说话人，换句子。想考“换一位从没听过的同学会怎样”，划分前就要把同一个人的句子放在一起。

解压后在能看到 `speaker_split.py` 的目录打开终端。使用 Python 3.10 或更新版本的标准库，以下命令都能离线运行。

~~~sh
python speaker_split.py
python speaker_split.py --seed 0
python test_speaker_split.py
~~~

先看默认结果中的两组 `validation`。第一组按语句分，把十句中的八句拿走训练。剩下两句是 `2-21-0001` 和 `5-50-0003`。回头找训练编号，前者碰到了同一个人的另一章，后者连章节都相同。第二组把五个人中的四个人拿走训练，验证的第 5 人有三句话。

| 结果字段 | 怎么核对 |
| --- | --- |
| by_utterance / by_speaker | 先打乱语句 / 先打乱排好序的说话人编号 |
| utterances / speakers / frames | 句数、不同人数、帧数，需要分别计数 |
| shared_speakers | 两边共有几位说话人 |
| known_speaker_utterances | 验证语句中，有几句的说话人也在训练中 |
| known_chapter_utterances | 验证语句中，有几句的说话人与章节组合也在训练中 |
| known_speaker_frames | 按帧加总，这些熟悉的说话人贡献了多少验证帧 |

把种子换成 0，两种方法都得到两句验证语句。请比较两组的说话人数和帧数。一个有 2 人、11 帧，另一个有 1 人、4 帧。即使行数一样，所覆盖的人和音频长度也可以不同。

## 可选　用公开划分表复算

只有加 `--fetch` 才会联网。程序按需向 [libriphone v1.0](https://github.com/xraychen/shiny-robot/releases/tag/v1.0) 请求两段数据，合计 1,224,721 字节，不计网络协议开销。它先核对响应范围和固定摘要，再从 ZIP 中读划分与标签表、比对特征文件名。不读取原录音和模型，不执行外部脚本，不向外发送本地样本。

~~~sh
python speaker_split.py --fetch
~~~

若已有同版原包，也可以离线指定文件位置。把引号中的路径改成自己的文件路径。

~~~sh
python speaker_split.py --archive "libriphone.zip"
~~~

原包必须与固定版本相符。脚本只校验用到的两个范围。服务器不支持分段请求、返回文件改变或网络不可用时，保留离线例子即可。未运行成功时不要把下表当作自己的输出。

| 种子 1337 | 训练句 | 验证句 | 验证人 | 两边都出现的人 | 验证帧 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 先打乱语句 | 3,428 | 858 | 227 | 227 | 527,790 |
| 先打乱人 | 3,489 | 797 | 50 | 0 | 504,607 |

第一行沿用[中文作业](https://github.com/datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW2_Classification/HW2_Classification.ipynb)的语句顺序与划分种子。第二行是本书的对照方案。两行都只划分带标签的训练部分，不动原测试集。未训练模型，不能由帧数变化推断准确率高低。换 Python 版本时，也请记录解释器版本并复核打乱顺序。

## 来源与许可

十句小例、脚本和测试均为《零基础入门大模型》原创内容，随附 LICENSE.md。编号的解释参考 [torchaudio 的 LibriSpeech 读取器](https://github.com/pytorch/audio/blob/v2.8.0/src/torchaudio/datasets/librispeech.py#L45-L51)。[LibriSpeech 原始语料](https://www.openslr.org/12)由 Vassil Panayotov 等提供，页面列出 CC BY 4.0。练习没有附带第三方音频、特征、标签、作业代码或预测文件。上游处理包的附加材料请按各自来源使用。

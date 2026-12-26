# 哪个选项生效，哪几条记录进了分母

2026-12-27。[核查程序](loaded-counts-20261227.py) · [原始结果](loaded-counts-20261227.json) · [检查缘起和固定版本](../reading/datawhale-sites-20261227-review.md)

## 同一行命令中出现两次门槛

上游 argparse 示例中，命令、显示开关、打印位置和参数定义需要分别对照。原始读记已指出这个问题。这里用本书的[第 209 课](../../docs/zh-cn/course/02-computer-python/command-line-and-config.md#twice-rate)与 [Lab4](../../docs/zh-cn/labs/practice-audit.md#two-thresholds)做两种不同的解析器对照。

1. 从正文直接取出 options_demo.py。再验证原始 ZIP 与现用校验总表，从包中取出 Lab4 的三段程序、一份配置和一份数据，逐一和源码对照。在干净的临时目录用同一解释器分别启动，命令没有经过 shell 的二次拆分。
2. 五个单独的示例调用中，省略显示开关和加上它时，正常输出从两行变成三行。再多写一个 true 退出码为 2。命令 `--target 0.5` 在小程序中可用，在检查器中被拒绝。小程序用[默认长选项缩写](https://docs.python.org/3.13/library/argparse.html#allow-abbrev)，检查器明确设为 False。
3. 检查器共八次。0.9 在前、0.5 在后时，3 条达标。顺序相反则 1 条达标。成功时答对题数均为 28，分母均为 40。另核先写 1.2 再写 0.5 的成功与反过来的失败，以及先写 xyz 时的解析失败。[保存选项的动作](https://docs.python.org/3.13/library/argparse.html#action)决定怎么存值，选项转换与程序自己的范围检查发生在不同位置。不要把这一结果推广到其他解析器或配置格式。
4. 在 Python 3.13.7 与 32 位 Python 3.12.4 下各跑以上 13 个调用，比对程序摘要、归档摘要、退出状态及指定结果，两份汇总相同。只比较报告中需要核查的字段，不要求不同临时目录和错误文本字节一致。

## 同一个模型，少看了一条，结果却一样

从 [Lab15](../../labs/15-batches-loss-optimization/batches_loss_optimization.py)的 ROWS 取四条记录。用 Python 3.13.7、PyTorch 2.9.1+cpu，主进程取数，不下载数据集，不更新参数。原 Lab15 仍保留原环境。[DataLoader 与批次采样](https://docs.pytorch.org/docs/2.9/data.html)限定为有限、按编号取样的输入。

- 执行[第 407 课](../../docs/zh-cn/course/04-neural-networks/data-and-batches.md#which-three)展示的两个顺序，再只改为保留尾批。第二种顺序丢掉的是误差为零的第三条记录。除以四仍显示 0.75，无法凭这个数看出只用了三条。保留尾批时，两种顺序都实际读完四条。
- 穷举四条记录的 24 种顺序，逐个设置保留与丢弃，共 48 轮。以每个实际出现的编号为准，逐一断言顺序和求和结果。丢尾组 18 轮的误差和是 2，6 轮是 3。先按实际条数求均值再跨顺序平均为 3/4，错除以四后为 9/16。它依赖模型固定、各个排列等权。不能当训练效果。
- 另用连续编号做四次计数，不读取上游样本。每批 256，60,000 个编号分别保留 60,000 或 59,904。10,000 个编号分别保留 10,000 或 9,984。上游带作业版第 128 行给训练加载器设了丢尾，第 237–238 行以实际批大小累加却除以全部数据集长度。若每条损失为 1，前者计算得到的报告值便是 0.9984。示例中的验证加载器不丢尾，不能作同样扣减。假设采用普通类别索引、无类别权重且没有被忽略的标签，详见[交叉熵均值的口径](https://docs.pytorch.org/docs/2.9/generated/torch.nn.CrossEntropyLoss.html)。
- [第 1210 课](../../docs/zh-cn/course/12-training-systems/data-parallel-training.md#count-presentations)的五个编号，逐一切换采样器和加载器的两个丢尾设置。单进程分别构造 rank 0、1 的 DistributedSampler。保留两端的尾部时，编号 0 重复一次，误差和 8，读取 6 次。其余三个组合都只剩 4 次，误差和 3。两组都没有直接得到原来五条记录的均值 7/5。本次没有建立通信组或运行多卡训练。

## 复核

在上述 CPU 环境运行 `python -B -X utf8 research/first-edition-review/loaded-counts-20261227.py`。已有回执时比较相同结果。第二个解释器只调用同文件的 cli() 并与回执的 cli 项对照，不需要 PyTorch。临时脚本和数据在检查结束时随目录退出，未改读者下载。

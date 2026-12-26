# 每秒处理了多少，先看计时器包住几轮

2026-12-27。补读 Datawhale [Code Your Own LLM 第二章的六份脚本](https://github.com/datawhalechina/code-your-own-llm/tree/9184e70e7419ebb4cdb4a16a22947d54e7a5290b/docs/Chapter02/scripts)。[逐份记录](code-your-own-llm-tiers-20261227.jsonl)给出实际行号、版本和疑点。这里对照 [nanochat 的一处修订](https://github.com/karpathy/nanochat/commit/dfc88334b61a3acaf3ec3e61d415d160214f07e9)，仅重放两版的速率赋值语句。[脚本](nanochat-rates-20261227.py)和[复算记录](../manifests/nanochat-rates-20261227.json)可分开检查文件与算术。

## 六份脚本会走到哪里

下表按启用的命令读，数据栏列出按顺序传入的分片数量参数。是否已有缓存、网络会下载多少字节、实际使用什么设备，不能只凭这些数字确定。两份短流程把训练上限写在命令里，基础训练 50 次，其后的中间训练与监督微调各 100 次。

| 文件简称 | 深度 | 预训练命令请求的进程数 | 数据参数 | 显式等待后台下载 | 会调用强化学习 | 会调用网页服务 |
| --- | ---: | ---: | --- | --- | --- | --- |
| Linux 1 | 10 | 1 | 4，40 | 有 | 是 | 是 |
| Linux 2 | 16 | 8 | 8，240 | 有 | 是 | 否 |
| Linux 3 | 20 | 8 | 8，240 | 有 | 是 | 否 |
| Linux 4 | 32 | 8 | 16，800 | 未见 | 否 | 是 |
| Linux Free | 4 | 1 | 4 | 无同样的后台命令 | 否 | 否 |
| macOS Free | 4 | 1 | 4 | 无同样的后台命令 | 否 | 否 |

读[环境说明表](https://github.com/datawhalechina/code-your-own-llm/blob/9184e70e7419ebb4cdb4a16a22947d54e7a5290b/docs/Chapter02/Environment.md#L39-L45)时，应区分币种、每设备每小时、每节点每小时和整次作业。按脚本 2 和 3 开头注释的单卡小时单价、8 卡和约 6 小时机械相乘，分别为 960 和 144 美元。没有假定注释中的单位或运行时间一定正确，不将其视为当前报价、实际账单或推荐预算。没有订购资源。

## 核过哪一行

[第四份脚本](https://github.com/datawhalechina/code-your-own-llm/blob/9184e70e7419ebb4cdb4a16a22947d54e7a5290b/docs/Chapter02/scripts/Linux-Tier-4.sh#L51-L66)和 [nanochat 的 run1000.sh](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/run1000.sh#L52-L67)按行比较，开头设备说明有差异，从后者第 6 行起与前者第 5 行起相同。[作者讨论中的两条样例](https://github.com/karpathy/nanochat/discussions/8)也有这两组时间与速率。它们是上游保留的例子，不能从脚本所属的提交推断当时实际运行的精确代码版本。

- 以合并提交的第一父版本 [eb11bb0](https://github.com/karpathy/nanochat/commit/eb11bb0e2e3538d373ef92e43706c244a063bd66) 为对照。完整文件逐行机器比对。两版预训练只改第 297 行，中间训练只改第 271 行。人工对照了变更前后语句、批量计算、计时、循环与日志段，没有把两份 Python 文件计为全文阅读。
- [预训练第 98–105 行](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/scripts/base_train.py#L98-L105)先乘单进程批量和序列长度，再乘进程数，最后用完整更新量整除所得的单轮数量。[第 265–303 行](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/scripts/base_train.py#L265-L303)可见起点在微批循环外，区间内还包含获取下一批、条件裁剪、调整优化器、参数更新和清梯度。设备同步函数另见第 74 行。
- [中间训练第 77–83 行](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/scripts/mid_train.py#L77-L83)批量关系一致，[第 238–277 行](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/scripts/mid_train.py#L238-L277)还在循环里更新进度。两份脚本在本次修订以前算 FLOP/s 时已经用整次更新的数量，不能把所有相邻指标都乘上累积步数。

## 显示精度能支持什么

8 个进程，每进程 8 条，每条 2,048 个位置，一轮 131,072 个位置。累积 4 轮，每次更新共 524,288 个位置。71,680 次更新对应 37,580,963,840 个位置。只用打印出来的毫秒数作分母，代入两版表达式。

| 显示毫秒 | 原显示速率 | 相乘反推位置 | 旧表达式 | 修订后表达式 | 只根据时间显示精度，修订结果的保守整数范围 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1571.88 | 83,385 | 131,071.21380 | 83,385 | 333,542 | 333,540–333,543 |
| 1572.76 | 83,338 | 131,070.67288 | 83,338 | 333,355 | 333,354–333,356 |

范围取显示时间上下各 0.005 毫秒，分别在端点做整除。上游取整之前的时间不在记录中。不能用这里的复算反过来补写训练日志。我们还用一轮与四轮对照，再设一轮 5 个位置、累积 3 次、总耗时 0.75 秒。先取整再乘 3 得 18，直接用 15 除以 0.75 得 20。这里是计数规则的差别，不能说明运行加速。

## 复查和来源

运行 `python -B -X utf8 research/reading/nanochat-rates-20261227.py`。Datawhale 的文件保存在 .references 下按仓库名分的目录。nanochat 原件在 .references/nanochat-throughput-20261227 下，文件名为回执 inputs 的短名后加 .source。各文件均先核 Git 标识；重放只编译经语法树核对的一行整数赋值。首次写回执，再次运行比较已有内容。未运行任何上游安装或训练程序。

Datawhale 项目[根许可](https://github.com/datawhalechina/code-your-own-llm/blob/9184e70e7419ebb4cdb4a16a22947d54e7a5290b/LICENSE)标注 CC BY-NC-SA 4.0。nanochat 所取版本的[许可文件](https://github.com/karpathy/nanochat/blob/dfc88334b61a3acaf3ec3e61d415d160214f07e9/LICENSE)为 MIT，署名 2025 Andrej Karpathy。此处记录标识、差异和原创演算，不打包上游代码、原始训练记录或权重。

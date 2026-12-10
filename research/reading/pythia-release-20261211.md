# Pythia 保存步、实验身份与终点报告复核

2026-12-11 在原 Pythia / PolyPythias 阅读基础上，复核 69 个发布仓库、30 个 160M 检查点的选定字节，以及 410M 终点的十个种子目录。原论文和 ICLR 论文的既有逐页范围分别沿用。本轮对回作者 GitHub 当前 HEAD、16 份原系列训练配置、绘图 Notebook 的资料拼接与分组单元、状态 TSV 和 HF 的实际分支、配置及结果 JSON。[冻结清单](../manifests/pythia-release-20261211.json) · [逐模型与逐种子结果](pythia-release-20261211.json)

## 四组仓库怎样合为 69 个

八个原规模各有标准与去重版，共 16 个；14M 和 31M 的标准版再加两个。五个小规模各有九条新增联合种子轨迹，共 45 个；160M 单独改数据或单独改初始化各三条，共六个。每个仓库均实际取 refs，并在终点固定提交读取 config.json。相同规模的层数、宽度、头数、中间层宽度、词表矩阵行数和最大位置数六项在所取变体间一致。6.9B、12B 的矩阵行数分别为 50,432、50,688，70M 为 50,304；矩阵行数单独不能证明 tokenizer 中自然语言词项的个数。16 份原训练配置均给出 2,048 长度、143,000 步。按原项目所述批量 1,024 段，预算为 299,892,736,000 个预测位置。此数来自发布配方。[官方发布说明与版本勘误](https://github.com/EleutherAI/pythia/blob/a19eecb807ec2c79a39ebf18108816e6ffffc1d5/README.md)

69 个仓库均有约定的 154 个训练步分支，各自的 main 与 step143000 指向不同 Git 提交。160M 联合种子 6 还有一个 step115400。清单逐仓记录标准日程每一步的提交与额外分支。分支是发布记录；本轮没有根据分支数量推测额外训练预算。[额外步数](https://huggingface.co/EleutherAI/pythia-160m-seed6/tree/75a0f73ab56598afc9c13246702f1ab462efcfab)

## 160M 对照的三处实存数据

基准一条、联合种子 1–3、只改数据 1–3、只改初始化 1–3，共十个仓库。每仓取第 0、1、1,000 步。每个 PyTorch ZIP 读取开头 65,536 字节、末尾 32,768 字节和两个各 4,096 字节的区间。来自权重的 120 个响应合计 3,194,880 字节。核实 HTTP Content-Range、每段 SHA256、中央目录和局部文件头。源文件整件的 LFS 散列是服务器声明的身份，没有计算完整权重文件的 SHA256。

用 pickletools 读取符号与张量布局，核实三个 half 存储的实际矩阵名、形状、偏移和步长；没有执行 pickle 对象。存储 0 是 50,304×768 的输入词嵌入，取前十六行；8 是第一层 2,304×768 的 Q/K/V 投影，取首行；183 是 50,304×768 的输出矩阵，取首行。另按张量名比对全部 184 个存储区的长度和 CRC32 清单。CRC32 相同仅是较弱的交叉检查，逐片段字节的结论来自实际读取的数据。

只改数据的三条在初始化时，三处样本及 184 个目录记录都与基准相同。只改初始化的三条在第 0 步三处均不同，均有 50 个存储区目录记录不同；到第 1 步三处样本均与基准相同，却仍有 31、28、28 个存储区记录不同。第 1,000 步九条变体的三处样本各自都与基准不同，每条都有 148 个目录记录不同。这个观测能检验所取发布件的字节；为何第 1 步会有这样的组合仍缺少保存、转换记录。[附录表 5 的实验分组](https://proceedings.iclr.cc/paper_files/paper/2025/file/d611d06e3207330555fbc10810e70163-Paper-Conference.pdf#page=25) · [种子 1 的初始化文件](https://huggingface.co/EleutherAI/pythia-160m-weight-seed1/tree/c974e61353ea6b5a94877c8864aa30c4b891ec5f) · [种子 1 的第一步](https://huggingface.co/EleutherAI/pythia-160m-weight-seed1/tree/beb58a5bb73adce5ae184948383057de3b7f1946)

## 报告归属与状态时间

固定评测仓库列出 19,924 个路径，筛出 410M 主系列 10 个目录在 step143000 下的全部 44 个结果文件，按 Git blob SHA1 与 SHA256 核身。21 份包含 LAMBADA。外层种子 1–9 各有一份报告的模型参数实际指向未带种子后缀的基准模型。12 份的模型名与步数匹配；种子 1、2 各重复一次，同一种子的两份正确率与困惑度都相等。每个种子取文件名时间最新的匹配报告。十份使用相同任务配置、零样例提示、5,153 个有效样本，harness 提交短号为 51a7ca9。Transformers 在种子 0–5 为 4.40.2、6–9 为 4.44.0。报告中任务散列为空，本轮未取得逐题预测。[固定数据树](https://huggingface.co/datasets/EleutherAI/polypythias-evals/tree/0ed1e408923479f8bb89333a21f8638a3077a7ea)

还原的答对数在 1,344 至 2,663 之间。排序后中间两项为 2,590 和 2,610。作者训练状态表有 270 行，十条轨迹各 27 个观测点。读取的是作者已经拟合好的状态。绘图 Notebook 第 17 格按种子 3、4 指定异常组，背景色的起终点只为种子 0 保留。没有重新训练隐藏马尔可夫模型或复绘全套论文图。GitHub 的该数据目录提供 training_maps.tsv；绘图还引用的两个一致性 TSV 没有出现在此固定目录。19,924 个路径的枚举也没有计作这些评测文件的逐篇阅读。[原状态表](https://github.com/EleutherAI/pythia/blob/a19eecb807ec2c79a39ebf18108816e6ffffc1d5/polypythias/data/training_maps.tsv) · [绘图程序](https://github.com/EleutherAI/pythia/blob/a19eecb807ec2c79a39ebf18108816e6ffffc1d5/polypythias/plots.ipynb)

## 重算与来源范围

在项目根目录运行 `python research/reading/pythia-release-20261211.py --fetch --cache tmp/pythia-release-replay --output tmp/pythia-release-result.json`。该入口通过固定清单检验 254 份输入，共 4,208,507 字节；权重只取上面列出的范围。另加 `--live-refs` 可核对现在的分支与冻结记录。此次在一个全新缓存实际运行两项检查，重算的 JSON 与首次结果逐字节相同。原 GitHub 仓库声明 Apache-2.0，HF 评测集这份元数据未给出许可字段。本项目只提交自己的核查代码、算得的摘要和来源清单。上游报告、权重字节与图表文件留在忽略目录。[核查程序](pythia-release-20261211.py)

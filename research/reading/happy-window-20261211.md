# Happy-LLM 第五章里，掩码在哪一步变成零

2026-12-11。回到 [Datawhale 固定版本](https://github.com/datawhalechina/happy-llm/tree/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5)，对照[本地清单](../manifests/datawhalechina--happy-llm.json)的 Git blob 后执行。上游根目录的 [LICENSE.txt](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/LICENSE.txt)首行标为 Attribution-NonCommercial-ShareAlike 4.0 International。此次复查章节片段和四份相关代码，未增加全文通读计数。原文与代码留在忽略目录。[检查程序](happy-window-20261211.py) · [片段行号、散列和输出](happy-window-20261211.json)

## 先让两批的有效数不一样

分别取出[第五章预训练](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5/第五章%20动手搭建大模型.md#L1571-L1582)、[同章微调](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5/第五章%20动手搭建大模型.md#L1866-L1874)、[配套预训练步](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5/code/ddp_pretrain.py#L101-L125)、[配套微调步](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5/code/ddp_sft_full.py#L65-L82)里的三行计算和触发更新的条件。让损失向量的值是 1、3、5 和 7、9、11，掩码分别为 111、100。取两步累积，四个入口算出的两项贡献之和都是 5。对这些人为指定的损失数求导，前三个位置各占 1/6，第二批只有 7 参与，独占 1/2。若按四个有效位置平均则各占 1/4，得到 4。两种问题的答案在此处分开。[第十二编的手算题](../../docs/zh-cn/course/12-training-systems/data-parallel-training.md#three-plus-one)

让单个微批全为零，四个计算片段都得到非有限值。另把步数索引依次设为 0 到 4，累积步数设为二，原条件仅在第 2 和第 4 个微批触发。最后一个微批是否丢弃、补算或与后续合并需要查完整训练边界。本次核了两个脚本的 `drop_last=False` 和每轮调用位置，只测试了条件表达式，没有运行完整训练循环、优化器或混合精度路径。

## 有文字却没有目标

单独运行 [dataset.py 的两份数据集](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5/code/dataset.py#L10-L119)。在临时文件逐条写入练习记录，用小型替身给定模板与分词编号。文件定位、截断、补齐、找回答区间和错开输入目标走原方法。没有加载作者训练语料或实际聊天分词器。

- 预训练输入最长五个编号。只含开头、另有一个内容编号、另有三个内容编号时，移位后有效目标依次有 0、1、3 个。补齐的 0 没有成为预测目标。
- 微调输入 `1 8 9 5 6 4`，其中 8、9 合起来表示助手开始，4 为结束。完整时目标掩码 00111，截去最后的 4 后变为 0000。此时目标数组仍是 8、9、5、6。原方法先截，再在找到结束符后标上整段。若按本书前文先标再剪，把同一份完整掩码取前四项会保留 0011。
- 两轮 `1 8 9 5 4 8 9 6 4` 完整时有四个目标，去掉末尾的 4 后只留下第一轮的两个。全批分母大于零仍可能漏掉最后一轮。[第十编的两种标注顺序](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md#cut-before-labels)

## 再查进入乘法前的形状

单独运行章节第 597 行与 [k_model.py 第 437 至 445 行](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5/code/k_model.py#L437-L445)。两处都保留逐位置交叉熵。章节里的忽略编号固定为 0，配套文件取模型配置中的补齐编号，目标里含 −100 时另有分支。实际用四类等分数、配置补齐编号 3，给中间位置轮流填 0 和 3。章节结果的中间项依次为 0 和 ln 4，配套文件正好相反。这里特意改变补齐编号来检查语义，没有推断上游正式训练时出现了这种不一致。

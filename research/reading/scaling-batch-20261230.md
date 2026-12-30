# 只挪动一条验证样本，两套概率表的名次怎么反了

2026-12-30。复读 Datawhale [diy-llm 第三份作业的训练脚本](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py)。核查范围是参数解析、缺文件分支、窗口构造、训练步数与记录条件、验证循环、保存和绘图入口。沿用[原有配置计数](diy-llm-scaling-counts-20261210.md)与[已有训练记录的读法](scaling-trace-20261210.md)，没有把重读记成新的教程。

[复核程序](scaling-batch-20261230.py)先按 Git 文件对象及 SHA-256 核来源。用语法树分别编译指定原行，数据加载采用原类，运行验证时使用本书自造的三分类概率。没有导入上游主程序、设置其全局环境变量、启动训练、提交作业、调用 GPU 或读取检查点。原训练配置里的词表和下文的三分类练习分别核对。

## 先看哪些分支有机会执行

- [第 199 至 249 行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py#L199-L249)。按原始默认参数解析，在空目录指定一个不存在的数据文件。第 222 行算得 40,960。第 223 行读取没有声明的 `args.vocab_size`，实际报 AttributeError，文件未创建。第 249 行取得词表大小发生在后面，给的是另一个局部名字。此处只运行参数解析和缺文件分支，不能据此断言原作者使用的数据不存在。
- [词表原件](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/tokenizer.json)与第一份作业的消融配置同为 Git 对象 `26085830ed6afb1e5147fae73b6a986748855c3e`。另与[主目录配置](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/bpe_tokenizer/tokenizer.json)核换行。逐条检查 50,074 个合并结果均在词表内、结果唯一、编号晚于两个操作数。扣除这些结果和五个已在表内的特殊编号，剩 178 个单字符基础项。合计 50,257。没有给五个特殊编号再加五个位置。这里程序遍历了全部规则，不等于人工按词义阅读每个词项。另见[同一份词表的编码实测](bpe-artifacts-20261210.md)。
- [第 91 至 127 行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py#L91-L127)以 int32 映射数据。长度 128、每行标签右移一位，若只要求输入与目标都完整，最多可切出 ⌊(编号数 − 1) / 128⌋ 行。脚本还减去一个窗口。本次保留这个行为，另给数学上限。训练一侧打乱顺序并丢弃不满批次，验证一侧不打乱并保留末批。
- [第 313 至 368 行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py#L313-L368)定义步数和每 200 步记录一次的条件。训练损失记录取当步的数值，第 379 行起每轮另存当前列表。以下步数据数据加载器长度和七轮计算，未执行优化器。记录点数与写文件次数是两种计数。

| 实际另造的编号数 | 最多满行 | 脚本选用 | 训练行 | 每轮更新数 | 验证行 | 七轮更新数 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2,561 | 20 | 19 | 15 | 0 | 4 | 0 |
| 2,689 | 21 | 20 | 16 | 1 | 4 | 7 |
| 40,960 | 319 | 318 | 254 | 15 | 64 | 105 |
| 41,088 | 320 | 319 | 255 | 15 | 64 | 105 |
| 41,089 | 321 | 320 | 256 | 16 | 64 | 112 |
| 41,216 | 321 | 320 | 256 | 16 | 64 | 112 |
| 41,217 | 322 | 321 | 256 | 16 | 65 | 112 |

训练数据集有 15 行，仍可能得不到一次更新。40,960 个编号来自我们直接写入的测试文件，不能当成缺文件分支成功的证据。以上七种情况都不足 200 步，均不能单靠这七轮得到原数组的第一个点。原实验输入、启动参数和训练经过仍需各自的依据。

## 怎样让名次反过来

只用最后一行的验证集。从 0 计，原始数据的第 40,961 到 41,088 个位置设为 1，其他位置为 0。得到 64 行目标全为 0，一行目标全为 1，每行 128 个目标。每个样本的输入、标签及行内上下文都保留。只把那一整行依次放到 65 个位置。甲始终输出概率 (16/32, 1/32, 15/32)，乙始终输出 (1/3, 1/3, 1/3)。两者不读取真实标签，前向也不依赖顺序。

[第 393 至 416 行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py#L393-L416)把批平均损失等权相加再除以批数，最后取指数。这里是无类别权重、无忽略位置的 [CrossEntropyLoss](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/nn/modules/loss.py)，并且 [DataLoader](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/utils/data/dataloader.py) 保留不满的验证批。每批至多 16 行，在首批时，难行占全部损失的权重为 1/80。单独成批时占 1/5。按全部 8,320 个有效目标等权时应占 1/65。

批容量为 5、8、16、32、64、65，各测 65 种位置。每次对甲乙分别用原验证片段计算，再用独立的求和归约和目标计数复算。390 种安排中，按批等权有三种会判乙更好，均为难行在最后，批容量分别为 16、32、64。按目标等权时全为甲更好。乙的 PPL 始终为 3。这里只比较两张指定概率表，不是对原作业模型质量的测评。

## 复算

[固定结果](scaling-batch-20261230.json)含七组边界、六档首末结果及 390 行校验值。第一遍检查的局部命名空间缺 nn，随后发现 Windows 在旧映射仍存活时无法释放测试目录。已补入 torch.nn 并分别关闭三份映射。两次失败遗留的临时文件也在核对长度、构造内容和路径后撤去。在有对应上游快照、NumPy、PyTorch CPU 与 tokenizers 的环境执行 `python -I -B -X utf8 research/reading/scaling-batch-20261230.py`。复算时核对全部分数，软件版本只按当次环境记录。

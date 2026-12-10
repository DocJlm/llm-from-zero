# 两份不同大小的词表，能否读同一份编号流

Datawhale `diy-llm` 第一份基础作业里，主训练目录和消融目录各有一个 `tokenizer.json`。固定版本两份分别为 3,822,009、3,571,373 字节。逐字节检查发现，前者将换行保存成 CRLF，并在结尾多一次换行。统一两点后，全部字节一致。两份 JSON 解析后也完全相同，包括 50,257 个词项的 ID、50,074 条有次序的合并规则、五个特殊符号，以及规范化、预分词和解码设置。[主训练目录词表](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/bpe_tokenizer/tokenizer.json) · [消融目录词表](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/Assignment1_Ablations/tokenizer.json)

分别加载两份原件，核了九个短输入。预分词开启补前导空格，`Turn the page.` 两边都编码为 `[10799,189,4252,18]`，解码会多一个起首空格。NFKC 使全角的 ABC 和普通形式产生相同的规范化内容。é 和 e 加组合重音在两个词表中均编码为 `[49306]`。预分词类型是 ByteLevel，但完整词表中只找到 178 个单字符词项。单独输入 U+0001 得到前导空格的 ID 149 和未知符号的 ID 1，保留特殊符号解码后得到空格与 `<|unk|>`。给出一个实际反例就足以说明不能对这份具体模型承诺任意文本逐字节还原。[九组实际编码与解码](bpe-artifacts-20261210.json)

**二进制流的最后一个训练窗口。** 消融训练代码以 int32 打开 `data.in`，上下文默认 128。按小端有符号 32 位读取固定文件，共 3,441,740 个位置，实际用到 12,063 个不同 ID，范围 0–50,119。令全部编号数为 $n$，每个满块有 $T$ 个输入，还要能取到右移一位的最后一个标签，正确的非重叠满块数是 $\lfloor(n-1)/T\rfloor$。本例有 26,888 个。固定训练脚本的表达式是 $\lfloor(n-T-1)/T\rfloor$，得到 26,887 个。在从零算起的位置 3,441,536 仍能各切出 128 个输入和标签。全用 26,888 个满块之后还剩 75 个可预测位置。本次未训练网络。[固定数据集实现](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/Assignment1_Ablations/SiLU_train.py)

**两个边界编号。** 词表把 `<|endoftext|>` 放在 0，把 `<|eos|>` 放在 4。数据准备脚本会从文本中抽行，去掉首尾空白、跳过空行、编码非空行，再追加一个 EOS。固定二进制里可按 4 分成 93,155 段；其中 17,441 段只含 0。不能直接把 EOS 个数当成独立故事数。[固定文本准备代码](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/get_train_data.py)

**检验一个可回答的数据来源问题。** 附带的验证文本有 157,832 行，去除首尾空白后还有 147,257 个非空行。按原词表编码这些行，均没有自然产生 ID 4。以每行的完整 int32 编号序列作 SHA-256，用两份多重集合中相同键的频次较小值计重，匹配到 17,690 段。扣除 17,441 段单独的文档标记，剩 249 段。这能说明按上述规则匹配到了哪些类型、多少整行。无法由此确定二进制其余段的来源，也无法估计原始故事的泄漏率。原准备脚本的默认输入另外写的是训练文本，输出文件名也不同。验证文本本次仅做全文件逐行结构统计与编码核查，未逐篇通读故事。[固定作业目录](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics)

[核查程序](bpe-artifacts-20261210.py)可用 `--fetch` 补齐与清单同一 Git 对象的输入，核过词表后只加载分词器。原语料、原二进制和完整词表只保存在忽略目录，仓库记录 SHA 和上述统计。这四项增加的是配套资料核对记录。[范围台账](bpe-artifacts-20261210.jsonl)

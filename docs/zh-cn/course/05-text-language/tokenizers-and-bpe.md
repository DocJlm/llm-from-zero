---
id: course-tokenizers-bpe
title: 怎样把文字变成编号：自己做一个 BPE 分词器
description: 用原创中英混排短语料手算两轮合并，再实现确定的字节级 BPE，检查合并顺序、未知文字、特殊 token 与精确解码。
kind: course
part: 第五编 · 文字与语言建模
order: 502
prerequisites:
  - id: course-unicode-utf8
    title: 一段文字到底有多长：码点、UTF-8 与字素簇
    link: ./unicode-and-utf8
related:
  - lab-code-hole
  - model-bigcode
  - course-data-splits-generalization
  - course-python-functions-dictionaries
goals:
  - 手算相邻单元频次并执行两轮 BPE 合并
  - 区分学习合并规则和使用固定规则编码文本
  - 解释合并顺序、同频规则与左到右非重叠替换
  - 用完整字节表表示未见文字，并核对特殊 token 和解码边界
  - 区分 BPE 算法、Unigram 分词方法和 SentencePiece 工具
sources:
  - title: Datawhale DIY-LLM 基础作业的两份 BPE 配置
    url: https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics
    version: 固定提交 3afe8d3，对照完整配置及十二组原件编码、解码
  - title: Neural Machine Translation of Rare Words with Subword Units
    url: https://aclanthology.org/P16-1162/
    version: Sennrich 等，ACL 2016，§3.2、Algorithm 1、Figure 1
  - title: SentencePiece
    url: https://aclanthology.org/D18-2012/
    version: Kudo 与 Richardson，EMNLP 2018，§2–3.5
  - title: Subword Regularization
    url: https://aclanthology.org/P18-1007/
    version: Kudo，ACL 2018，§3.1–3.2
---

<script setup>
import ByteMergeLab from '../../../.vitepress/theme/components/ByteMergeLab.vue'
import AnimalPrefixes from '../../../.vitepress/theme/components/AnimalPrefixes.vue'
</script>

# 怎样把文字变成编号：自己做一个 BPE 分词器

学习助手已经能收到完整文字。接下来要把它转成整数序列，交给模型计算。

可以先给每个码点一个编号。这样简单，但没在词表里的新符号怎么办？也可以给每个整词一个编号，可是“学”“学习”“学习者”，连同新出现的人名和代码变量，可能让词表不断增长。中文又不是每个词之间都天然带空格。

另一种办法是：保留足够小的基础单元，把训练语料里经常相邻的单元合起来。常见片段少占几个位置，少见片段仍能拆开表示。**字节对编码（Byte Pair Encoding，BPE）**就是按相邻频次反复合并的一类方法。

本章会真的学习两条合并规则。它学到的是“怎样切文字”，还没有训练预测下一个 token 的神经网络。

## 先约定我们到底实现哪一种 BPE

BPE 这个名字不足以确定一整套分词行为。最初的压缩方法处理字节；Sennrich 等人在 2016 年的语言任务中改为合并字符和字符片段，并限制不跨词边界。今天看到“使用 BPE”的模型，还要继续查看基础单元、预切分、规范化、特殊符号和词表版本。[Sennrich 等，§3.2](https://aclanthology.org/P16-1162.pdf)

本章选择一个便于核算的**教学字节级 BPE**：

1. 文本严格编码成 UTF-8，不做规范化。
2. 0–255 这 256 个编号直接对应全部单字节值。
3. 编号 256 留给结束符 EOS；学习到的新片段从 257 开始编号。
4. 每条记录内部统计相邻对，可以跨空格；不同记录之间不拼接、不合并。
5. 每轮选出现次数最多的对。同频时先比较左编号，再比较右编号，选择较小的一对。
6. 从左到右替换，已被替换的部分不重复使用。

**词表（vocabulary）**在这里是一张“编号到字节片段”的表。它不要求每个条目都是自然语言里的一个词。整数也只是身份标记：257 并不意味着某种含义比 65 更大。

这份实现没有模仿 GPT、Claude 或任何已发布模型的真实分词器。后面出现的编号、token 数和合并结果，都只属于这里明确写出的规则。

## 三条训练记录，先用手算

假设学习助手保留了三条原创的跟读与识别练习片段：

| 记录 | 原文 | 初始字节编号 |
|---|---|---|
| train-01 | `AI AI` | `65,73,32,65,73` |
| train-02 | `AI A` | `65,73,32,65` |
| train-03 | `我学AI` | `230,136,145,229,173,166,65,73` |

`A` 的字节值是 65，`I` 是 73，空格是 32。第三行的前六个字节分别表示 `我` 和 `学`。这三条一共 17 个字节单元；这里不添加 EOS。

### 第一轮：合并 A 与 I

相邻对 `(65,73)` 出现四次：第一条两次，后两条各一次。`(73,32)` 和 `(32,65)` 各出现两次，其余对各一次。因此先给 `AI` 分配新编号 257。

三行变成：

```text
[257, 32, 257]
[257, 32, 65]
[230, 136, 145, 229, 173, 166, 257]
```

四次替换各减少一个位置，总长度从 17 变为 13。

### 第二轮：重新计数，而不是沿用旧统计

现在 `(257,32)` 出现两次，其他相邻对各一次。把它合成 258，对应字节片段 `AI `，其中**包含末尾空格**。

```text
[258, 257]
[258, 65]
[230, 136, 145, 229, 173, 166, 257]
```

总长度成为 11。词表里有 256 个基础字节、一个保留 EOS 和两个合并片段，共 259 个编号。原来的 65、73、32 和 257 仍然保留，因为其他输入可能用得到它们。

这里没有把 `我` 或 `学` 合成单独 token，也没有认出一个中文词。出现什么片段取决于训练文本和合并预算，**频次不是语义理解**。

选 `AI A`，把合并轮数从 0 调到 2。四个字节先变成三个编号，最后只剩两个。再选含换行的测试文本，看看同一条规则能合并哪一段。引号中的 `\n` 表示原文里的一个换行。

<ByteMergeLab />

## 把两轮计算写成能运行的程序

下段代码是一个完整的短实现，可以单独保存为 `bpe_demo.py` 并执行 `python -X utf8 bpe_demo.py`。正式 Lab 20 还补了输入校验、保存、来源信息和边界测试。

```python
from collections import Counter

def merge_pair(ids, pair, new_id):
    result = []
    i = 0
    while i < len(ids):
        if i + 1 < len(ids) and (ids[i], ids[i + 1]) == pair:
            result.append(new_id)
            i += 2
        else:
            result.append(ids[i])
            i += 1
    return result

texts = ["AI AI", "AI A", "我学AI"]
sequences = [list(text.encode("utf-8")) for text in texts]
vocab = {i: bytes([i]) for i in range(256)}
merges = []

for step in range(2):
    counts = Counter()
    for ids in sequences:
        counts.update(zip(ids, ids[1:]))
    pair = min(counts, key=lambda p: (-counts[p], p))
    new_id = 257 + step
    vocab[new_id] = vocab[pair[0]] + vocab[pair[1]]
    sequences = [merge_pair(ids, pair, new_id) for ids in sequences]
    merges.append((pair, new_id))
    print("本轮：", pair, counts[pair], "新编号：", new_id)
    print("结果：", sequences)

def encode(text):
    ids = list(text.encode("utf-8"))
    for pair, new_id in merges:
        ids = merge_pair(ids, pair, new_id)
    return ids

def decode(ids):
    raw = b"".join(vocab[i] for i in ids)
    return raw.decode("utf-8")

for text in ["AI AI", "学AI🙂", "AI\n新课"]:
    ids = encode(text)
    print(repr(text), ids, decode(ids) == text)
```

`zip(ids, ids[1:])` 把当前位置与右邻位置配成一对。`Counter` 累加频次；外面的循环逐条处理记录，所以第一条末尾不会和第二条开头形成一个假相邻对。

`min` 看起来与“选最高频”相反，但比较键是 `(-counts[p], p)`。先把频次取负数，频次越大，比较键越小；频次相同时才比较两个编号。不要依赖字典偶然的插入顺序来决定分词器。

最后三行的往返检查都是 `True`。文本没变，整数序列可能变短了。这里说的变短是**token 位置减少**，不保证实际保存文件更小：整数可能需要多个字节，词表和合并规则本身也需要存储。

## 同频和重叠不能含糊处理

对 `abac`，相邻对 `ab`、`ba`、`ac` 都只出现一次。按本章约定，比较 `(97,98)`、`(98,97)`、`(97,99)`，选择 `ab`。即使把训练记录调换顺序，只要频次相同，最终规则仍应相同。

再看 `aaa`。相邻 `aa` 被数到两次，分别从位置 0 和 1 开始，但它们共享中间那个 `a`。一次左到右非重叠替换只能得到：

```text
[aa, a]
```

不能变成 `[aa,aa]`，否则解码会多出一个 `a`。所以报告要区分“相邻对频次”和“本轮实际替换次数”。正式程序会同时保存这两个数；本章两轮例子没有重叠，四次和两次恰好相等。

## 编码时要记住合并顺序

训练分词器时，我们根据训练集更新规则。**编码新文本时，不重新学习规则。**

对 `AI AI`，必须先用第一条规则把 `A,I` 合成 257，再用第二条规则把 `257,空格` 合成 258，得到 `[258,257]`。

若反过来只执行一遍规则，先找 `257,空格` 时，257 还不存在；随后才合并 `A,I`，就会停在 `[257,32,257]`。原文字节仍可能被还原，但分割结果已改变，输入位置数也不同。

生产实现常把规则顺序称为合并**优先级（rank）**，用高效数据结构处理当前可合并的相邻对。教学实现按学习顺序依次应用规则，因为每个新编号都由此前存在的编号构成。它不是“从词表里尽量找最长字符串”。

例如规则顺序为 `a+b→ab`、`b+c→bc`，输入 `abc` 会先得到 `[ab,c]`。虽然 `bc` 也在词表里，不能跳过前面的规则先选 `[a,bc]`。后面使用现成模型时，需要同时保留词表、合并规则以及整套预处理配置，不能只导出 token 名称。

## 没见过的中文和 emoji 怎么办

如果基础表只收录训练集中出现过的码点，遇到新字可能只好输出**未知符号（unknown token，常写成 UNK）**。不同原文都变成同一个 UNK 后，无法仅凭编号还原原文。

本实验从全部 256 个字节开始，所以 `🙂` 即使没在训练记录中出现，也能表示为：

```text
[240, 159, 153, 130]
```

对未被合并规则覆盖的部分，继续使用基础字节，就是本实验的兜底方式。其他系统也可能先用字符或子词表示，在未知时再**回退到字节（byte fallback）**；是否开启、怎样分配编号，需要读具体配置。它与“全程以全部字节为基础的 BPE”不必是同一种实现。

以本章两条规则编码 `学AI🙂`，得到：

```text
[229,173,166,257,240,159,153,130]
```

`学` 用三个基础字节，`AI` 用一个合并 token，emoji 用四个基础字节，共八个 token。这个数不是任何通用的“中文换算比例”。

必须先把所有 token 的字节拼起来，再进行 UTF-8 解码。单独把 `229` 解码会失败，因为它只是 `学` 的第一个字节。整串由 `encode` 产生时可以还原；如果将来模型自行生成 `[255]`，那个单字节就不是合法 UTF-8。**任意文本可编码，不等于任意编号串都构成合法文本。**

## 为什么同一个编号还原不出原来的重音？ {#roundtrip-bytes}

一位同学输入 `é`，另一位先输入 `e` 再加一个组合重音。屏幕上看起来几乎相同，检查 UTF-8 字节，前者是 `c3 a9`，后者是 `65 cc 81`。本章分词器保留两种拼法。可是在 Datawhale 一份固定的训练作业中，两种输入都只产生编号 **49306**。到了这一步，还能判断原文用了哪一串码点吗？

先看分词前做过什么。作业配置先按 NFKC 规范化文本，使这里的两种重音拼法变成同一个码点；接下来的 ByteLevel 预分词还会给缺少前导空格的词加一个空格。两种输入解码后都是“一个空格 + U+00E9”。后面无论怎样查合并表，也无法从 49306 分出已经合并的两条来路。[作业主目录的固定分词器](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/bpe_tokenizer/tokenizer.json)

| 输入 | Lab20 输出编号 | 固定作业输出编号 | 保留特殊符号时的作业解码 |
| --- | --- | --- | --- |
| U+00E9 | 195、169 | 49306 | 空格 + é |
| U+0065、U+0301 | 101、204、129 | 49306 | 空格 + é |
| 单个控制字符 U+0001 | 1 | 149、1 | 空格 + `<\|unk\|>` |

第三行里，两侧竟然都有 1。Lab20 的基础表把 1 直接对应到字节 `01`；作业词表用 1 表示未知符号。保留特殊符号解码时能看见未知标记，跳过特殊符号时则只剩下前导空格。要判断一份词表能否精确还原输入，应检查规范化、基础单元、未知符号和解码选项。只看到配置里有 `ByteLevel`，还不能得出结论。

[下载第五编实验包](/labs/text-language/text-language.zip)。在有 `labs` 文件夹的目录运行下面两条命令。`lab_ids` 每次用原三条训练文本重新计算；`upstream` 是两份固定作业配置的实跑记录。用编辑器打开结果，检查 `codepoints` 和 `utf8_hex`，空格也要计入比较。已取得任一原配置的读者，还可以按包内 `roundtrip.md` 的方法重跑对照栏。

```text
python -X utf8 labs/20-text-tokenization/roundtrip.py --case combining
python -X utf8 labs/20-text-tokenization/roundtrip.py --case control
```

::: details 两个 tokenizer.json 的文件大小不同，怎样判断它们能否读同一份编号？
这份作业的主目录配置是 3,822,009 字节，消融目录的配置是 3,571,373 字节。统一 CRLF 与 LF，并对齐末尾换行后，两份文件逐字节相同。解析后，50,257 个词项的编号、50,074 条有序合并规则和前后处理配置也完全一致。这里可以确认两份原件等价。一般情形下，仅看词表长度或两份文件恰好能解码某一句话，都不足以证明同一编号始终有相同含义。[消融目录的固定原件](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/Assignment1_Ablations/tokenizer.json)
:::

## 模型还能分清狗和狼吗 {#dog-wolf-prefix}

先玩一次猜标签。第一题写“狗”，请在后面补一个空格和 A。第二题写“狼”，请补一个空格和 B。两题出现的机会相同。你当然分得清这两个字，可模型只收到分词器给的编号。我们每次只给它一道题，起始位置相同，不告诉它这是第几题。

用[这份固定的作业分词器](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/tokenizer.json)试一试。两个字的 UTF-8 字节分别是 `E7 8B 97` 和 `E7 8B BC`。规范化之后它们仍是两个不同的字。问题出在最后一个字节，`97` 和 `BC` 对应的基础符号都不在这份词表里，都换成未知编号 1。再算上补在开头的空格，两题都得到 `149、141、161、1`。

下面把可选答案限为 A 和 B。你决定给 A 多少概率，剩下的给 B。先把滑块拖到最右边，再试试给两个字前面都加“小”，最后改成“加不同的字”。留意要到哪一步才有第二个滑块。面板里的编号来自实际编码，概率由你指定。

<AnimalPrefixes />

**只有一个滑块时，往哪边拖，平均答对概率都是 50%。** 如果给 A 八成概率，第一题答对的概率是八成，第二题就是两成。换成“小狗”和“小狼”，两题的编号仍然相同。只有换成“小狗”和“灰狼”，开头的“小”和“灰”才给了两条不同的线索。此时可以分别选对，但最后那个字缺失的字节仍没有回来。

<details class="check-question"><summary>平均答对概率不变，为什么“各给一半”的损失更小？</summary>

给 A 的概率记为 $p$，两题正确答案的概率分别是 $p$ 和 $1-p$。按每题等权，平均对数损失是

$$
-\frac{\ln p+\ln(1-p)}{2}=-\frac12\ln\bigl(p(1-p)\bigr).
$$

给八成和两成时，两数相乘是 0.16。各给一半时乘积是 0.25，已经最大，因为 $p(1-p)=1/4-(p-1/2)^2$。所以此时损失最小，约为 0.693。若对其中一个正确答案给出零概率，损失趋于正无穷。这是只允许两个答案的练习，完整词表上的模型还可以把概率分给其他候选。

</details>

<details class="check-question"><summary>把正确答案一起放进训练文件，模型能偷看吗？</summary>

`狗 A` 后面再加结束符，实际保存的是 `149、141、161、1、371、4`。`狼 B` 只把 371 换成 306。要预测的是第五个编号，模型在第四个位置只能利用前四个编号。用一个随机初始化的小型因果模型检查，先把随机丢弃率设为零，互换第五个编号后，前四个位置的分数都没变。下一节会把[输入和标签逐格对齐](./next-token-objective)。

</details>

输入程序也会给分词划边界。[把“北京”装进两个文字块](../../models/kimi-k3#word-pieces)，你会看到同一份词表怎样给出一串编号或两串编号。再看“大模型”，试着解释为什么撤去边界后编号没有变化。

## 特殊 token 和普通文字要分开

EOS 是 **end of sequence，序列结束符**。它是协议中的一个编号，用来表示边界，不是 UTF-8 中的某个字节。本实验保留 256，按需要在编码后的末尾添加，不让它参与 BPE 学习。

用户如果真的输入字符串 `"<eos>"`，默认把它当普通文字编码，不能因为拼写相似就擅自变成控制符。我们用参数 `add_eos=True` 明确添加结束标志。还原原文时，也要显式声明可移除唯一的末尾 EOS；中间突然出现 EOS，程序会报错。

下载[第五编实验包](/labs/text-language/text-language.zip)并解压。在能看到 `labs` 文件夹的目录保存并运行下面代码。它会导入 Lab 20 源码，每次自行创建分词器。

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("labs/20-text-tokenization").resolve()))
from text_tokenization import train

model, _ = train(["AI AI", "AI A", "我学AI"], num_merges=2)
literal = model.encode("<eos>")
marked = model.encode("AI", add_eos=True)
print("文字中的编号256：", 256 in literal)
print("明确添加结束符：", marked)
print("去掉末尾结束符：", model.decode(marked, strip_final_eos=True))
print("空串：", model.encode(""), model.encode("", add_eos=True))
```

结果依次是 `False`、`[257,256]`、`AI`，以及 `[] [256]`。这些行为必须成为保存配置的一部分。它们不是所有分词器都采用的默认设置。

换成真实代码试一次。到 [Llama 的特殊编号对照](../../models/llama-history#same-id)选第 8 项。作为普通文字输入时，`<|eot_id|>` 对应七个编号。允许分词器把它识别成特殊项后，两份代码都只给一个 128009。用同一开关试第 9 项，两份代码的结果却不同。记录可还原的输入时，要把**采用哪张表**和**这次允许识别什么**一起留下。

### 编号不同，为什么文字还能一样？ {#qwen4-segments}

假设词表里既有“北京”，又有“北”和“京”。一张纸写一个编号，另一张纸写两个编号。照着词表拼回去，都能显示“北京”。这能说明文字还原成功，不能据此判断两次切分完全一样。

到[Qwen4 的两份分词示例](../../labs/qwen3#qwen4-pieces)看看。两份输入前 27 个编号相同。先用纸遮住最后一列，只数同一段用户文字在每一行切成了几块，再查为什么助手开头的标记单独占一个编号。

## 词表也只能从训练部分学习

正式实验的 `corpus.json` 在开始前就写好划分：前三条为训练，`学AI🙂` 为验证，`AI\n新课` 为测试。`train_records` 只取 `split="train"` 的原文学习合并规则。

把验证和测试文本一起用于计数，会让这一步预处理接触留出数据。即使还没有训练神经网络，也不能再把后面的结果称为完全未见数据上的检查。与[仅用训练集拟合标准化](../03-math-ml/data-splits-and-generalization)是同一个原则。

预先知道 UTF-8 有 256 种字节值不属于从测试文本学习词表；这是公开的表示规则。根据测试集出现的新片段追加合并、反复换参数直到测试 token 数满意，则是另一回事。

验证集可以用于选择合并预算，但反复选择会消耗它作为独立检查的作用。这里固定两次，只为了逐步核算，没有比较真实模型质量。减少 token 数也不能单独证明模型更好：更大的词表需要更大的输入/输出表示，罕见片段能看到的训练次数更少，序列长度和词表大小之间有取舍。

## BPE、Unigram 和 SentencePiece 各是什么

**BPE 是算法；SentencePiece 是实现分词训练、编码、解码和配置管理的工具。** SentencePiece 的 2018 年论文同时支持 BPE 和 Unigram 两类子词方法，因此“用了 SentencePiece”不足以判断用的是哪一种。

**Unigram** 是另一种分词建模方法。它给候选子词分配概率，对一个切分的分数采用各子词概率的乘积，再在允许的切分中选择分数较高的一种。训练从较大的候选词表开始，估计概率，并逐步去掉贡献小的候选；不是每轮加入一个最高频相邻对。这里的 unigram 子词模型用于决定切分，不等于已经训练了我们要做的聊天语言模型。[Kudo，§3.1–3.2](https://aclanthology.org/P18-1007.pdf)

SentencePiece 还把空白表示、规范化规则和编号映射一起管理。它讨论的“可逆”针对**规范化之后**的文本，而不是保证恢复任意规范化之前的字节。其 2018 年论文说明使用 NFKC 类规范化，并在脚注交代当时实现并不包含完整的组合类重排。不能只看工具名称就假设等同于 Python 的任意版本 `unicodedata.normalize`。[SentencePiece，§2–3.5](https://aclanthology.org/D18-2012.pdf)

本章没有安装 SentencePiece，也没有编造它对某句话的真实输出。先把手里的小规则核对清楚，再比较其他算法，才知道差异来自哪里。

## 运行完整实验与排错

在刚才包含 `labs` 的目录执行：

```text
python -X utf8 labs/20-text-tokenization/text_tokenization.py
python -X utf8 labs/20-text-tokenization/check_examples.py
python -X utf8 labs/20-text-tokenization/text_tokenization.py --output labs/runs/tokenization-first
```

第一条只打印结果。第三条才把 `tokenizer.json` 与 `report.json` 保存到一个新目录；目录已存在会拒绝覆盖。报告保留原始数据、划分、每轮全部相邻对计数、替换前后序列及来源摘要。

如果结果不同，先检查：

- 中文文件是否以 UTF-8 保存，输入里有没有多空格、不同换行或组合重音；
- 是否误把测试记录加入训练，或把三条记录拼成了一个长字符串；
- 合并对同频时的排序规则是否一致；
- 是否漏存规则顺序，或在新输入上重新计数；
- 打印特殊 token 数时是否把 EOS 算进去。

这是面向小语料、便于看清过程的实现：每轮重新扫描，保存完整历史。大规模分词器训练需要更高效的统计与数据结构，不能直接把几行教学循环套到万亿 token 语料上。CPU 完全足以完成本实验。

## 练习

在代码编辑器的填空任务中，可以把同一个边界写成带连字符或带下划线的文本。两款分词器都能还原可见字符，只有各自词表里的原生拼写才会占用一个特殊编号。实验保留每个词元的字符跨度，能看到空白和标点怎样被合并。[查看 BigCode 两代模板](/zh-cn/models/bigcode) · [动手切换拼写](/zh-cn/labs/code-hole)

### 1. 复算两轮变化

三条训练记录最初一共 17 个字节 token。完成两轮后为什么是 11？加上每条记录的一个 EOS 后又是多少？

<details>
<summary>展开解答</summary>

第一轮有四次非重叠合并，每次两个变一个，减少四个位置，得到 13；第二轮有两次，得到 11。给三条记录分别添加 EOS 后是 14。EOS 不参与这两轮统计，不能一边统计含 EOS 的长度，一边与不含 EOS 的初始值混比。

</details>

### 2. 同频怎样决定

只有 `"baba"` 一条训练文本，第一次会合并 `ba` 还是 `ab`？如果文本是 `"abac"` 呢？

<details>
<summary>展开解答</summary>

`baba` 中 `ba` 出现两次，`ab` 一次，因此选 `ba`，与编号大小无关。`abac` 的三对频次都是一；按左编号、再右编号比较，`(97,98)` 最小，选 `ab`。频次优先，同频规则只在频次相同时生效。

</details>

### 3. 相邻对频次是否就是减少的位置数

对 `"aaaa"`，第一轮统计 `aa` 几次？执行左到右非重叠替换后是什么？

<details>
<summary>展开解答</summary>

相邻对有位置 0–1、1–2、2–3，共三次。实际替换选择 0–1 与 2–3，得到两个 `aa` token，只减少两个位置。合并不能重复消费同一个输入位置。报告需要同时记频次与替换次数。

</details>

### 4. 没见过的字符为什么仍可还原

分词器从未在训练中见过 `🙂`，本实验仍能精确还原它，是否说明模型已经理解这个 emoji？

<details>
<summary>展开解答</summary>

不能。它只说明 UTF-8 能把该文本编码成四个字节，而且全部字节已在基础词表里，拼接后可严格解码。我们根本没有训练负责理解或预测的神经网络。可表示、见过训练样本和具备相关能力是不同条件。

</details>

### 5. 同样的片段，规则顺序可以乱吗

规则为 `a+b→ab`，随后 `ab+c→abc`。对 `abc`，反向执行两条规则各一次会得到什么？为什么这不算同一个分词器？

<details>
<summary>展开解答</summary>

反向先找 `ab,c` 时没有 `ab`，无法合并；再做 `a,b` 只得到 `[ab,c]`。正确顺序应得到 `[abc]`。两者可能都能解码为原文，但输入位置数和编号不同，神经网络看到的序列已改变。词表片段相同不等于编码规则相同。

</details>

### 6. 发现测试文本很长后加一条规则

测试集里出现很多 `"新课程"`，于是把这个片段加入合并表，再宣布测试文本压缩得更好。这个结论缺少什么？

<details>
<summary>展开解答</summary>

改变规则时使用了测试数据，测试已参与选择。应说明这是一项利用该数据的适配操作，不能继续把它当作原方案在独立留出集上的表现。要评价未见文本上的变化，需要事先明确训练/验证选择程序并保留另一个未用于选择的测试集；也不能把 token 数减少直接当成语言模型能力提高。

</details>

现在已经有了明确的“文字→编号→文字”合同。编号序列仍只是数据，接入神经网络时，还需要说明每个编号怎样查到可训练向量，以及每个位置究竟要预测什么。

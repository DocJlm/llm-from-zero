---
id: course-unicode-utf8
title: 一段文字到底有多长：码点、UTF-8 与字素簇
description: 从中文、英文和 emoji 的同一句话出发，区分显示、码点、字节与 token，检查编码、截断和规范化怎样改变数据。
kind: course
part: 第五编 · 文字与语言建模
order: 501
prerequisites:
  - id: course-cpu-to-gpu
    title: 从 CPU 搬到 GPU：先核对计算，再比较速度
    link: ../04-neural-networks/cpu-to-gpu
  - id: course-python-text-files-json
    title: 文本文件与 JSON：把练习记录保存下来
    link: ../02-computer-python/text-files-and-json
related:
  - course-tokenizers-bpe
goals:
  - 分别计算码点数和 UTF-8 字节数，不把它们当作 token 数
  - 用组合重音与 emoji 解释扩展字素簇和显示的关系
  - 严格检查编码和解码，正确处理跨块字节序列
  - 区分 NFC 与 NFKC，并保留规范化前的原文
sources:
  - title: Python Unicode HOWTO 与 unicodedata
    url: https://docs.python.org/3.12/howto/unicode.html
    version: Python 3.12；实验为 3.12.10 / UCD 15.0.0
  - title: Unicode Text Segmentation
    url: https://www.unicode.org/reports/tr29/tr29-41.html
    version: UAX 29 revision 41，Unicode 15.0.0，扩展字素簇
  - title: Unicode Normalization Forms
    url: https://www.unicode.org/reports/tr15/tr15-53.html
    version: UAX 15 revision 53，Unicode 15.0.0，§1.1–1.2
---

# 一段文字到底有多长：码点、UTF-8 与字素簇

学习助手收到一句话：`我学AI🙂`。把它放进 Python，`len` 得到 5；保存成 UTF-8 字节后，长度变成 12。两次都算对了，只是数的东西不同。

前面的小分类器用人工关键词把一句话变成三个数字。接下来要保留整段文字的顺序，让模型处理文本本身。第一步先弄清楚，屏幕上的文字、文件里的字节，以及模型接收的编号，分别是什么。

本章的短代码都可独立保存为 `unicode_demo.py`，用 `python -X utf8 unicode_demo.py` 运行。Windows 也可用已安装的 `py -3.12`，macOS/Linux 可用 `python3.12`。代码只使用标准库。

## 5 和 12 分别怎么数出来

```python
text = "我学AI🙂"
raw = text.encode("utf-8")

print("字符串长度：", len(text))
print("字节长度：", len(raw))
for char in text:
    print(repr(char), f"U+{ord(char):04X}", char.encode("utf-8").hex(" "))
print("恢复原文：", raw.decode("utf-8") == text)
```

这里的 `ord` 读取一个码点的整数编号；`04X` 把整数显示成至少四位的大写十六进制数。十六进制用 `0–9` 和 `A–F` 表示数字，`U+0041` 是 Unicode 中 A 的编号，对应十进制 65。它不是某个模型给 A 分配的 token ID。

代码逐行输出的核心数据如下：

| 文字 | 码点 | UTF-8 字节 |
|---|---|---|
| 我 | U+6211 | E6 88 91 |
| 学 | U+5B66 | E5 AD A6 |
| A | U+0041 | 41 |
| I | U+0049 | 49 |
| 🙂 | U+1F642 | F0 9F 99 82 |

**码点（code point）**是 Unicode 编号空间中的一个位置。`我`、`学`、`A`、`I`、`🙂` 在本例中各占一个码点，所以 Python 字符串长度为 5。

**字节（byte）**是 8 个二进制位组成的单位，数值范围为 0 到 255。UTF-8 是把 Unicode 文本转换成字节序列的一套规则。本例的字节数为：

$$
3+3+1+1+4=12.
$$

UTF-8 使用一到四个字节表示一个 Unicode 标量值。这里“标量值”排除了为 UTF-16 保留的代理码点区间 U+D800–U+DFFF；孤立的代理码点不是正常可编码的 UTF-8 文本。Python 可以人为构造这类 `str`，但默认严格 UTF-8 编码会拒绝它。本实验不启用绕过这一检查的特殊编码选项。

常见汉字往往占三个 UTF-8 字节，但不能记成“所有中文永远三个字节”。有些汉字在更高的码点区间，占四个字节；ASCII 范围内的英文字母、数字和空格通常各占一个。遇到具体数据，直接编码后检查。

还有一个容易混淆的地方：`len(raw)` 是这段 UTF-8 数据的长度，不是 Python 字符串对象的全部内存。对象本身还有管理信息，Python 内部也不必把 `str` 保存成 UTF-8。这里研究的是明确编码后的数据。

## 为什么标题写满一半就停了 {#utf16-units}

假设笔记标题允许写 160 个码点。你先输入 159 个“学”，再输入一个 🙂。服务端说刚好 160，网页却可能挡住最后一个符号。两边都写着 160，差别藏在哪里？

再看开头的 `我学AI🙂`。网页里还有一种计数单位，叫 **UTF-16 码元**。一个码元有 16 位，也就是两个字节。前四个码点各占一个码元，🙂 的编号 U+1F642 超过 U+FFFF，UTF-16 用相邻的两个码元 `D83D DE42` 表示它。这一对合起来才表示那一个码点。[Unicode 的 UTF 编码说明](https://www.unicode.org/faq/utf_bom.html)

在 Python 里，先把文本编成 UTF-16 再数。这里指定小端顺序 `utf-16-le`，每个码元的低字节在前，编码时不会在开头另外插入字节序标记。两个字节合成一个码元，所以用 `// 2` 取整数商。

```python
for text in ["我学AI🙂", "🙂" * 80, "学" * 159 + "🙂", "🙂" * 160]:
    units = len(text.encode("utf-16-le")) // 2
    print(len(text), units, len(text.encode("utf-8")))
```

每行的三个数和 `print` 里的顺序相同。先数码点，再数 UTF-16 码元，最后数 UTF-8 字节。

| 输入 | 码点、码元、字节 |
|---|---|
| 我学AI🙂 | 5、6、12 |
| 80 个 🙂 | 80、160、320 |
| 159 个学加一个 🙂 | 160、161、481 |
| 160 个 🙂 | 160、320、640 |

网页输入框的 [`maxlength`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Attributes/maxlength) 按 UTF-16 码元计数。把它设成 160，第二行就已经占满，第三行甚至放不下最后那个 🙂。服务端收到的可能只是截短后的文字，无法从中猜出你原来想写什么。

[课程学习助手的输入练习](../15-applications/delivering-a-debuggable-assistant#title-budget)让你在输入框里核对这件事。它先保留输入，再用 JavaScript 的 [字符串迭代器](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/String/Symbol.iterator)逐个数码点。超过上限时，读者能看到多了多少，自己决定删哪一段。下面再看，即便两边都数码点，屏幕上的一个字为什么还可能占两份。

## 看起来一个字，不一定只有一个码点

给学习助手录入外语笔记时，`é` 可以有两种表示：

- 单个 U+00E9；
- 字母 `e` 的 U+0065，后面跟组合重音 U+0301。

组合重音不是一枚普通的“后置撇号”：文本显示系统会尝试把它放在前一个字母上。

```python
precomposed = "\u00e9"
combining = "e\u0301"
coder = "\U0001f469\u200d\U0001f4bb"  # 👩 + 零宽连接符 + 💻

for text in [precomposed, combining, coder]:
    print(repr(text))
    print("码点：", [f"U+{ord(c):04X}" for c in text])
    print("码点数 / UTF-8字节数：", len(text), len(text.encode("utf-8")))
print("两种重音写法直接相等：", precomposed == combining)
```

前三组长度分别是 `1 / 2`、`2 / 3`、`3 / 11`，最后一行是 `False`。如果字体支持相应 emoji，最后一组通常显示为一个“女程序员”图形。若显示成拆开的符号，不代表码点或字节发生了变化；字体和渲染环境会影响显示。

为了描述这种由多个码点共同构成的文本单位，Unicode 提供了**字素簇（grapheme cluster）**的分界规则。本书这里采用**扩展字素簇（extended grapheme cluster）**。它比单数码点更接近用户眼中的“一个字符”，但仍是按规则划分的近似，不等于屏幕像素、字形数量或所有语言里的一个字。

在上面的固定例子中，`é`、`e\u0301` 和 `👩‍💻` 分别都是一个扩展字素簇。字母与重音不切开，符合 UAX 29 的 GB9；emoji 连接序列还涉及 GB11。区域指示符组成的旗帜也有专门规则，不能靠“遇到重音就接到前面”处理所有情况。[Unicode 扩展字素簇规则](https://www.unicode.org/reports/tr29/tr29-41.html#Grapheme_Cluster_Boundary_Rules)

Python 3.12 的 `len(str)` 不执行这一整套分割。本章实验只列出这些已按标准核对的例子，没有提供一个冒充完整标准实现的“万能字符计数器”。如果产品需要按用户可见字符截断，应选明确支持相应 Unicode 版本的分割库，并用该版本测试集验证。

<details>
<summary>为什么记录字素簇数量时，还要写 Unicode 版本？</summary>

把两个剪刀符号（U+2701）用零宽连接符（U+200D）连起来。无论用下面哪一版规则，这串文字都是三个码点、九个 UTF-8 字节。变化发生在第二把剪刀前面：

| 默认分界规则 | 切出的簇（括号内是码点） | 数量 |
|---|---|---:|
| Unicode 15.0 | [2701 200D 2701] | 1 |
| Unicode 17.0 | [2701 200D] [2701] | 2 |

15.0 的属性表把 U+2701 列入 `Extended_Pictographic`，这让这组三个码点符合 GB11 的连接条件。到了 17.0，U+2701 已移出这个集合，第二把剪刀前出现了边界。两版官方测试都收录了这串文字。在测试文件里找 `2701 × 200D`，`×` 表示此处相连，`÷` 表示此处可切开。[15.0 测试](https://www.unicode.org/Public/15.0.0/ucd/auxiliary/GraphemeBreakTest.txt) · [17.0 测试](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakTest.txt) · [17.0 分界规则](https://www.unicode.org/reports/tr29/tr29-47.html#Grapheme_Cluster_Boundary_Rules)

</details>

对语言模型，这个区分还会再多一层：

| 在数什么 | 由谁规定 | 本例的含义 |
|---|---|---|
| 码点 | Unicode 编号与字符串 | `e\u0301` 有两个码点 |
| 字节 | UTF-8 等编码 | `e\u0301` 有三个 UTF-8 字节 |
| 扩展字素簇 | Unicode 分界规则 | 上述组合重音是一个簇 |
| token | 指定的分词器及其配置 | 可能把它分为一个或多个 token |

**token** 是模型输入序列中的一个单位。一个 token 可以对应整段文字，也可能只对应一个多字节字符的一部分字节。没有指定分词器，就不能从这张表推算它的 token 数。

## 切断字节，可能切到一个字的中间

`"我".encode("utf-8")` 得到三个字节。取前两个再解码，并不是“显示半个我”，而是得到不完整的 UTF-8 序列：

```python
raw = "我学AI".encode("utf-8")
try:
    print(raw[:2].decode("utf-8"))
except UnicodeDecodeError as error:
    print("被拒绝的字节范围：", error.start, error.end)

print("替换后：", repr(raw[:2].decode("utf-8", errors="replace")))
print("忽略后：", repr(raw[:2].decode("utf-8", errors="ignore")))
```

严格解码会报错；替换模式得到 `'�'`，忽略模式得到空字符串。后两种做法能让程序继续运行，却已经丢失信息。若正在准备训练语料，不能为了“文件读成功”就默默采用忽略模式。应先定位文件、偏移与原始字节，再决定修复还是排除。

网络或文件可以分块传输，一块恰好结束在字符中间并不说明原文损坏。这种情况需要保留未完成的字节，等待下一块：

```python
import codecs

raw = "我学AI".encode("utf-8")
decoder = codecs.getincrementaldecoder("utf-8")(errors="strict")
first = decoder.decode(raw[:2], final=False)
second = decoder.decode(raw[2:5], final=False)
last = decoder.decode(raw[5:], final=True)
print(repr(first), repr(second), repr(last))
print(first + second + last)
```

输出分段是 `''`、`'我'`、`'学AI'`，拼起来仍是 `我学AI`。`final=True` 表示确实没有后续字节了。如果已经把每块都用 `final=False` 送入，最后还要调用一次 `decoder.decode(b"", final=True)`。若还剩不完整序列，严格模式就会报错。[Python 增量解码器的收尾约定](https://docs.python.org/3.12/library/codecs.html#codecs.IncrementalDecoder.decode)

这个增量解码器只负责字节到 Unicode 文本。它没有执行字素簇分割，也没有执行模型分词。不要因为三个过程都在“处理文本”，就把它们当作同一步。

### 一只独木舟分三次才出现 {#canoe-bytes}

用同一个思路读一份实际分词记录。字符 🛶 的 Unicode 编号是 U+1F6F6，UTF-8 编码写成十六进制为 `f0 9f 9b b6`。在[两份 Llama 分词实现的对照](../../models/llama-history#same-id)中，选第 4 项。这一个字符对应三个编号。

| 这次收到的编号 | 还原出的字节 | 增量解码器这次能显示什么 |
| ---: | --- | --- |
| 9468 | `f0 9f` | 等待 |
| 249 | `9b` | 等待 |
| 114 | `b6` | 🛶 |

如果把三个片段分别当作完整文件，严格的 UTF-8 解码会失败三次。第一个片段缺结尾，后两个片段又各自缺开头。按顺序把字节交给同一个解码器，第三次才凑齐一个字符。这是后面[字节级 BPE](./tokenizers-and-bpe)会遇到的实际边界。看到第一个编号时还没有文字可显示，并不表示收到了空白字符。

## 规范化会改变什么

两条笔记看起来相同，却因为重音写法不同而无法匹配。可以采用一致的**Unicode 规范化（normalization）**规则，让特定的等价表示落到相同结果。

先区分两种等价：

- **规范等价**：如预组合 `é` 与 `e` 加组合重音，表示同一个抽象字符。
- **兼容等价**：还可能合并全角、带圈、上标等表示差别；这些差别在某些任务中可以忽略，在另一些任务中有意义。

四种常见形式各有明确操作：

| 形式 | 做什么 |
|---|---|
| NFD | 规范分解并按规则整理组合标记 |
| NFC | 规范分解后，在允许的位置重新组合 |
| NFKD | 兼容分解并整理组合标记 |
| NFKC | 兼容分解后，在允许的位置重新组合 |

NFC 不是“所有重音都变成一个码点”：并非每种组合都有可用的预组合字符。NFKC 的 K 表示兼容处理，也不是自动纠错或理解文本含义。

```python
import unicodedata as ud

left, right = "\u00e9", "e\u0301"
print("NFC后相等：", ud.normalize("NFC", left) == ud.normalize("NFC", right))
for text in ["ＡＩ", "x²", "①", "A\nB"]:
    print(repr(text), "NFC:", repr(ud.normalize("NFC", text)),
          "NFKC:", repr(ud.normalize("NFKC", text)))
print("Unicode数据库：", ud.unidata_version)
```

NFKC 会把本例的 `ＡＩ` 变为 `AI`、`x²` 变为 `x2`、`①` 变为 `1`；换行仍然存在。NFC 则保留这三组兼容区别。Python 3.12.10 的数据库版本为 15.0.0。

学习助手若要保留数学排版中的上标意义，把 `x²` 直接改为 `x2` 就可能改变读者的理解；若要比较用户输入的全角英文缩写，统一宽度可能很有用。因此，规则要服务任务，而不是“清洗得越多越好”。[Unicode 规范化的等价类型与形式](https://www.unicode.org/reports/tr15/tr15-58.html#Introduction)

即使采用 NFC，通常也无法从结果精确恢复原始码点序列：两个原本不同的序列已经合到一起了。数据处理中可以同时保留 `raw_text` 和 `normalized_text`，并记录规则、Unicode 版本及处理顺序。保存原文和保存规范化规则解决的是不同问题。

大小写转换、简繁转换、删除标点、合并空格、去除换行，都不是 NFC 自动完成的事情。也不能指望 NFKC 把所有看起来相似、实际来自不同文字系统的符号统一成同一个字符。

### 两段都做了 NFC，拼起来就可以查找了吗？ {#normalization-boundary}

读一条笔记时，第一段刚好以 `e` 结束，第二段开头是组合重音。两边都能单独按 UTF-8 解码。现在要查找 `é`，在每段上分别运行 NFC，拼好后能直接找到吗？

```python
import unicodedata as ud

parts = ["cafe", "\u0301"]
separate = "".join(ud.normalize("NFC", part) for part in parts)
together = ud.normalize("NFC", "".join(parts))
for text in (separate, together):
    print(text.encode("utf-8").hex(" "), text.find("\u00e9"))
```

<details><summary>为什么一行得到 −1，另一行得到 3？</summary>

前一行末尾仍是 `65 cc 81`。单独处理第一段时还没有重音，处理第二段时又看不到前面的字母。拼接得到的码点序列里没有 U+00E9，查找返回 −1。

后一行末尾是 `c3 a9`。先拼接，重音和字母能一起处理，U+00E9 出现在从零开始的第 3 个位置。把 `separate` 整体再做一次 NFC，也能得到相同的结果。

</details>

这里两段属于**同一条笔记**。短文本可以收齐原文后统一处理。长文本若要边收边做规范化，就需要能处理片段交界的实现。别把下一位读者的笔记也接进来。[Unicode 规范化附录第 1.4 节](https://www.unicode.org/reports/tr15/tr15-58.html)专门讨论了拼接。下一课再看[分开编码时错过的空格](./tokenizers-and-bpe#split-merge)。

## 空格和换行也是数据

下面两条文本的视觉差别不大：

```text
AI AI
AI  AI
```

第二条中间有两个空格。`" ".join(text.split())` 会把它们都改成一个；这对于清理某类自然语言文档可能合适，对于代码缩进、对齐表格或需要原样引用的材料就未必合适。

换行也有不同表示。`\n` 是一个码点，`\r\n` 是两个码点；按本章采用的扩展字素簇规则，CR 与 LF 之间不切开，但这个簇不等于一个“看得见的字”。Python 文本文件读取的通用换行处理还可能把 `\r\n` 转成 `\n`。所以“解码可逆”必须说明是否另外做了换行处理、规范化或其他改写。

本编的小分词实验把原始字符串严格编码为 UTF-8，**不做规范化、不折叠空格、不改换行**。这样先建立一个能够精确往返的基线，再讨论其他处理规则各自带来的影响。

## 练习

### 1. 数一遍混合文本

`"中A🙂"` 有多少码点、多少 UTF-8 字节？能直接得到 token 数吗？

<details>
<summary>展开解答</summary>

码点为三个。UTF-8 字节数是 `3+1+4=8`。token 数不能直接给出，需要指定分词器及版本、是否添加特殊 token、是否先规范化等配置。若明确使用“每个 UTF-8 字节一个 token，且不加特殊符号”的规则，才可以说是八个 token。

</details>

### 2. 字符串切片保留了重音吗

`s = "e\u0301"`，执行 `s[:1]` 得到什么？它是不是原来完整的字素簇？

<details>
<summary>展开解答</summary>

得到普通字母 `"e"`。Python 切片按码点位置处理，去掉了后面的组合重音。原来的两个码点构成一个扩展字素簇，因此该切片没有保留原簇。字节完整、码点完整和字素簇完整是三个不同条件。

</details>

### 3. 为什么增量解码的第一块是空串

UTF-8 的 `我` 为 `E6 88 91`。前一块只有 `E6 88`，解码器收到 `final=False`。输出空串说明数据被丢掉了吗？

<details>
<summary>展开解答</summary>

没有。解码器暂存两个字节，等待第三个字节。当下一块以 `91` 到来，就能组成完整字符。如果第一块被宣布为 `final=True`，严格模式会因缺少字节报错。等待后续内容与忽略损坏内容不同。

</details>

### 4. NFC 可以完全恢复输入吗

把 `"\u00e9"` 与 `"e\u0301"` 都做 NFC 后保存，之后能仅从结果判断原输入是哪一种吗？

<details>
<summary>展开解答</summary>

不能。两种输入都得到同一个预组合 `é`，原始差别已消失。规范等价不等于字节相同；如果原始数据或审计需要这个差别，应另存原文。规范化后的字符串仍可以在其自身的 UTF-8 字节与 Unicode 表示之间往返，但这不能恢复规范化之前的输入。

</details>

### 5. 数学笔记适合无条件做 NFKC 吗

若语料包含 `x²`，NFKC 后变为 `x2`。怎样安排数据处理和验证？

<details>
<summary>展开解答</summary>

先明确任务是否必须保留上标。如果必须，不能用该结果替代唯一原文。可以保留原始字段，选择 NFC 或另做有明确语法的数学转换，再用包含上标、下标、空格和公式边界的样本检查。不能因为 NFKC 对全角英文有用，就推断它适合整份数学语料。

</details>

### 6. 怎样核对一次“无损处理”

一个程序承诺读入再写出文件不改变内容，只检查了显示出的文字。还应检查什么？

<details>
<summary>展开解答</summary>

先定义“不改变”指原始字节、码点序列，还是规范化后文本。如果承诺字节完全相同，就比较读写前的字节或其摘要，并检查编码、BOM、换行和是否规范化；显示一致不足以证明。如果承诺只保留规范化后文本，就明确规则并比较该规则下的结果，不能称为原始字节往返。

</details>

下一章会为文本实际分配 token ID，从两个相邻单元的频次开始，做出一个可以训练、保存和还原原文的小分词器。

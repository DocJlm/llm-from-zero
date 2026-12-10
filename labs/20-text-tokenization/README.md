# Lab 20：从 UTF-8 到可保存的字节 BPE

本实验用原创学习片段检查文本表示与分词规则。运行会实际统计相邻对、执行合并、编码和解码，不训练神经网络，不下载词表，也不输出任何已发布模型的真实 tokenization 结果。

环境为 Python 3.12.10，全部使用标准库。对应的 `unicodedata` 数据库版本为 15.0.0；没有 pip 依赖，不需要 GPU、API 密钥或网络。其他 Python 版本可运行时，报告仍记录其实际版本，不把它伪装成参考环境。

## 数据与规则

`corpus.json` 含五条项目原创记录，每条有稳定 id、划分和原文：

| 划分 | 原文 | 用途 |
|---|---|---|
| train | `AI AI` | 重复跟读片段 |
| train | `AI A` | 完整缩写与单字母 |
| train | `我学AI` | 中文与英文混排 |
| validation | `学AI🙂` | 未见 emoji 的编码检查 |
| test | `AI\n新课` | 新字和换行的往返检查 |

划分在实验前固定。`train_records` 只读取 train 原文学习规则。验证/测试结果仅用于这次教学行为检查，不作为模型质量或泛化成绩。词表预算固定为两次合并，没有在测试结果上选最佳预算。

基础字节 ID 为 0–255，EOS=256，新片段从257起。无规范化、无空白折叠、无预切词；不跨记录合并。选择最高频相邻对；同频选择数值最小的 (左ID,右ID)。统计允许相邻位置重叠，实际替换则从左到右且不重叠。合并规则按训练顺序保存并重放。

所有256个基础字节都保留，所以未见的合法 Unicode 文本仍可编码。一个 token 的字节不必单独构成合法 UTF-8；先拼接后严格解码。任意生成ID串不一定是合法 UTF-8，程序不会用替换字符掩盖错误。

## 运行

在项目根目录，用已选择的 Python 解释器执行：

```text
python -X utf8 labs/20-text-tokenization/text_tokenization.py
python -X utf8 labs/20-text-tokenization/check_examples.py
python -X utf8 labs/20-text-tokenization/text_tokenization.py --output labs/runs/tokenization-first
```

Windows 可用 `py -3.12` 替换 `python`；macOS/Linux 可用 `python3.12`。已有虚拟环境则使用该环境解释器。数据文件通过源码所在目录定位，换 cwd 运行脚本不应丢失语料。

不提供 `--output` 时不写结果文件。提供后要求目录不存在，并用独占创建模式写：

- `tokenizer.json`：格式版本、全部字节基础表约定、EOS编号、规范化约定、合并顺序。
- `report.json`：原始文本与划分、两轮完整计数和替换序列、最终ID、字节片段、解码结果、Unicode例子、运行环境与代码/数据摘要。

两轮预期规则为 `[65,73]→257` 和 `[257,32]→258`。相邻频次分别为4和2；训练总位置数为17→13→11，均不计EOS。含EOS的词表大小是259。验证文本编码为 `[229,173,166,257,240,159,153,130]`；测试文本编码为 `[257,10,230,150,176,232,175,190]`。这些是本实验规则的结果。

可用 `--merges 6` 另做对照，仍保存到新目录。预算增大可能让短训练记录整体成为片段，但不能由此推断学习助手质量更高。

## 加载保存的分词器

把下面内容保存为项目根目录的临时脚本。路径指向上一步已生成的结果：

```python
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("labs/20-text-tokenization").resolve()))
from text_tokenization import ByteBPE

config = json.loads(Path("labs/runs/tokenization-first/tokenizer.json").read_text(encoding="utf-8"))
model = ByteBPE.from_dict(config)
ids = model.encode("我学AI🙂", add_eos=True)
print(ids)
print(model.decode(ids, strip_final_eos=True))
```

`"<eos>"` 默认只是普通文本。只有显式 `add_eos=True` 才添加256；`strip_final_eos=True` 只允许移除唯一的末尾标记，不会静默删掉中间的控制符。

## 检查与失败边界

20项标准库测试覆盖真实两轮手算、同频稳定性、重叠频次与替换数区别、文档边界、训练/留出隔离、随机构造合法文本往返、两种独立编码策略一致、严格解码、特殊符号、保存加载、拒绝覆盖和不依赖当前目录。

Unicode 字素簇例子是按 UAX29 revision41 人工核对的固定案例，报告明确标为人工分段。它没有执行完整字素簇算法；测试检查拼接和已知样例数，不能被引用为任意 Unicode 字符串的分段正确性证明。

看到 `UnicodeDecodeError` 时检查是否逐 token 解码、字节被截断或生成了无效 UTF-8。看到非法ID或意外特殊符号错误时，检查词表/规则版本与EOS处理。孤立代理码点的UTF-8编码会报错；实验不接受通过特定错误处理选项强行编码的非标量字符串。

当前实现每轮重新扫描全部训练文本，保存完整历史；只适合透明的小实验。它没有实现生产级预切分、正则切分、大语料统计优化、Unigram 或 SentencePiece。对话模板、词向量、语言模型训练也不属于本实验。

原始依据为 Sennrich 等 ACL2016 §3.2、Kudo ACL2018 §3.1–3.2、SentencePiece EMNLP2018 §2–3.5，以及 Python3.12 与 Unicode15.0.0 对应固定文档。本代码是按本课程规则独立实现，未复制论文中的训练语料和示例代码。实际阅读范围、正式输出和独立复算保存在 `research/reading/tokenization-foundations-*`。

继续做[两种词表的逐码点还原对照](roundtrip.md)。十二个输入覆盖前导空格、组合重音、全角文字、未知符号、特殊编号和空串。

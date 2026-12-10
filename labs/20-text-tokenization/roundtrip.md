# 看似相同的文字能原样取回吗？

在本目录运行。第一条列出十二个输入，后两条各看一个输入。Lab20 的结果每次从三条训练文本重新学习两轮合并并编码。对照栏读取随包的固定实跑记录，默认只用 Python 标准库。

```text
python -X utf8 roundtrip.py
python -X utf8 roundtrip.py --case combining
python -X utf8 roundtrip.py --case control
```

先找 `accent` 与 `combining`。前者是一个码点 U+00E9，后者是 U+0065 加 U+0301。查看 `utf8_hex` 和 `lab_ids`，确认两行的字节不同，再从 `lab_decoded` 逐码点比较原文。对照分词器做 NFKC 规范化，还会在缺少前导空格时添加空格。两行都得到编号 49306；精确保留特殊编号解码，结果都以空格开头，后跟 U+00E9。只凭这个编号无法判断原文用了哪种拼法。

再看 `control`。本例的原文只有 U+0001。Lab20 保留全部 256 个基础字节，因此编号 1 在本实验中表示字节 01。对照词表把编号 1 分配给了未知符号，前导空格和原文编码成 [149, 1]。`keep` 保留特殊编号对应的文字，结果是一个空格加上 <|unk|>；`skip` 跳过特殊编号后只剩空格。数字相同也要问是由哪一份词表解释。

最后比较 `ascii` 与 `wide`、`sentence` 与 `spaced` 以及 `empty` 与 `eos`。若把原始字节、码点、编号、解码文本记成四列，就能指出信息在哪一步已合并，哪些差别只在解码选项改变之后才消失。

两份上游配置的固定提交、地址、SHA-256 和实际使用的 tokenizers 版本都在 `roundtrip-reference.json`。可选复核：用 `python -m pip install tokenizers==0.22.1` 准备相应包，另行从所列固定来源取得任一 `tokenizer.json`，运行 `python -X utf8 roundtrip.py --tokenizer "已下载的文件路径"`。程序先核文件摘要，再对照编号和两种解码结果。程序不会联网。整份词表与上游语料未随本包分发。[固定作业目录](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics)

---
id: model-bigcode
title: BigCode 家族，光标右边的代码怎样参与补全
description: 从 SantaCoder、StarCoderBase 到 StarCoder2，跟着同一处代码空缺比较三代输入格式、注意力和训练语料。
kind: model
part: 代码与评测
family: BigCode
versions: [SantaCoder, StarCoderBase, StarCoder2-3B, StarCoder2-7B, StarCoder2-15B]
order: 353
sourceChecked: 2026-11-15
code: labs/188-code-hole
prerequisites:
  - id: course-tokenizers-bpe
    title: 怎样把文字变成编号：自己做一个 BPE 分词器
    link: /zh-cn/course/05-text-language/tokenizers-and-bpe
related: [paper-starcoder2, lab-code-hole, course-scoring-text-and-code]
sources:
  - title: SantaCoder
    url: https://huggingface.co/bigcode/santacoder/blob/bb3be599767d93ce716293e9193c027e855a9524/README.md
    version: 1.1B 模型卡与填空标记
  - title: StarCoderBase
    url: https://huggingface.co/bigcode/starcoderbase/blob/88ec5781ad071a9d9e925cd28f327dea22eb5188/README.md
    version: 15.5B 模型卡
  - title: StarCoder2-3B
    url: https://huggingface.co/bigcode/starcoder2-3b/blob/733247c55e3f73af49ce8e9c7949bf14af205928/config.json
    version: 3B 配置与词表
---

# BigCode 家族，光标右边的代码怎样参与补全

在编辑器里写一个计算杯子余量的函数。光标单独占一行，下一行已经写好 `return max(count, 0)`。人会从右侧猜出，空白处很可能需要给 `count` 赋值。可是按从左到右的顺序预测下一个词元，模型产生这行时怎么能先看到后面的返回语句？

## 让空缺最后出现

训练时可以把一段已有代码切成三段。先放空缺左边的内容，再放右边已经写好的内容，最后放中间待补的内容。三段前各放一个专门的标记，让模型辨认边界。预测中间那段时，两边都已经在上下文里。这种填空方法叫 fill-in-the-middle，简称 FIM。编辑器接回预测结果时还要把中间段放回光标处。[看实际输入编号与还原后的文件](/zh-cn/labs/code-hole)

SantaCoder 的发布示例用 `<fim-prefix>`、`<fim-suffix>`、`<fim-middle>`。把三个连字符都改成下划线，一个人依然看得懂，SantaCoder 的分词器却会把它们当成普通文本切开。StarCoderBase 的发布示例恰好用下划线，StarCoder2 的词表也把下划线版本列为专用标记。把 FIM 接到编辑器时，模板应与正在服务的分词器配套。[SantaCoder 模型卡](https://huggingface.co/bigcode/santacoder/blob/bb3be599767d93ce716293e9193c027e855a9524/README.md) · [StarCoderBase 模型卡](https://huggingface.co/bigcode/starcoderbase/blob/88ec5781ad071a9d9e925cd28f327dea22eb5188/README.md) · [StarCoder2 特殊词元表](https://huggingface.co/bigcode/starcoder2-3b/blob/733247c55e3f73af49ce8e9c7949bf14af205928/special_tokens_map.json)

## 三代模型各自能读多少

| 发布模型 | 训练语料与范围 | 上下文与注意力 |
| --- | --- | --- |
| SantaCoder，1.1B | The Stack v1.1 的 Python、Java、JavaScript 子集 | 2048 词元，多查询注意力 |
| StarCoderBase，15.5B | The Stack v1.2，超过 80 种编程语言 | 8192 词元，多查询注意力 |
| StarCoder2-3B | The Stack v2 的训练子集及补充来源，模型卡列 17 种编程语言 | 最大位置数 16384，滑动窗口 4096，分组查询注意力 |

语料库收录了多少种语言，与某一型号用其中哪些语言训练是两个问题。例如第三行的 17 种来自 3B 的模型卡；论文分别列了 3B、7B、15B 的语料配方。引用某个模型的覆盖面时，要把型号和来源一起写下来。[3B 的模型摘要](https://huggingface.co/bigcode/starcoder2-3b/blob/733247c55e3f73af49ce8e9c7949bf14af205928/README.md) · [不同规模的语料配方](https://arxiv.org/pdf/2402.19173v1#page=16)

以 3B 配置为例，每层有 24 个查询头，键和值各有 2 个头。分组后，每组 $24/2=12$ 个查询头共用一份键和值。生成时，过去位置的键、值需要缓存，减少它们的头数能节约这部分存储。16384 描述配置支持的位置范围，4096 描述一层局部注意力的窗口宽度；看到前者，不能直接按“每个头对前面 16384 个位置全做比较”估算一层的计算量。[3B 发布配置](https://huggingface.co/bigcode/starcoder2-3b/blob/733247c55e3f73af49ce8e9c7949bf14af205928/config.json)

## 补出一行以后还要检查什么

实验中，固定的 StarCoder2-3B Q4_K_M 量化模型看到了 `return max(count, 0)`，填出 `count = 0`。它用对了右侧的变量名，Python 也能执行。输入原有 12 只、破损 1 只时，这行代码却让结果变成 0。换成原有 2 只、破损 3 只，要求下限为 0，它又碰巧答对。要判断补全质量，可以把“输入格式对不对”“能否运行”“哪些用例满足要求”分别记下来。[重放量化模型输出](/zh-cn/labs/code-hole) · [研究报告的单行文本匹配](/zh-cn/papers/starcoder2)

<details class="check-question"><summary>为什么要把后缀挪到空缺前面？</summary>

这样在按顺序生成缺失部分时，编码序列里已经出现了后缀。写回编辑器时仍按原文件顺序拼接。

</details>

<details class="check-question"><summary>三个标记在屏幕上都能显示，怎么核实模板是否匹配？</summary>

检查固定分词器对每个标记的编号和字符跨度，并对照发布的特殊词元表。只看能否解码回同一段文字不足以区分。

</details>

<details class="check-question"><summary>一层有 24 个查询头和 2 个键值头，意味着上下文只剩两个位置吗？</summary>

头数表示同一位置上有几套投影。可见的位置由输入长度、注意力掩码和滑动窗口等共同决定。

</details>

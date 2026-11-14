---
id: model-codestral
title: Codestral 怎样读懂光标右边的代码
description: 从库存函数的加减号出发，跟着实际分词编号辨认 22B 与 Mamba 两条路线，再核对后续版本的补全成绩和接受率。
kind: model
part: Mistral与小模型
family: Codestral
versions: ["Codestral-22B-v0.1", "Mamba-Codestral-7B-v0.1", "Codestral 25.01", "Codestral 25.08"]
order: 286
sourceChecked: 2026-11-08
code: labs/164-stock-infilling
prerequisites:
  - id: course-next-token-objective
    title: 下一个 token 的训练目标
    link: /zh-cn/course/05-text-language/next-token-objective
related: [model-mistral-early, course-tokenizers-bpe, paper-fill-in-middle, lab-stock-infilling]
sources:
  - title: Codestral 发布文
    url: https://mistral.ai/news/codestral/
    version: 2024-05-29
  - title: Codestral 22B 模型卡与配置
    url: https://huggingface.co/mistralai/Codestral-22B-v0.1/tree/28b1c1a51dabe9d86ca8c41420ada1984632498f
    version: 固定 22B v0.1
  - title: Mamba-Codestral 7B 发布物
    url: https://huggingface.co/mistralai/Mamba-Codestral-7B-v0.1/tree/4f086c08c1e0f07bdc50ca25125dbbf7475d21da
    version: 固定 Mamba v0.1
  - title: Codestral 25.01
    url: https://mistral.ai/news/codestral-2501/
    version: 2025-01-13
  - title: Codestral 25.08
    url: https://mistral.ai/news/codestral-25-08/
    version: 2025-07-30
---

# Codestral 怎样读懂光标右边的代码

仓库原有十件货，这次新到九件。光标停在下面的方框里，你会输入什么？

~~~text
def stock_62(count):
    return count □ 9
# 入库
~~~

填加号，函数调用后会得到 19。现在只把最后一行改成“出库”，同一个位置就该填减号，结果变成 1。若编辑器只把光标左侧发给模型，这两个问题的输入完全相同。要让模型有机会区分它们，编辑器需要把右侧的数字和注释也发过去，拿到补全后把它插回原来的位置。这种任务叫**中间填空**（fill in the middle，FIM）。

如果同事只描述想改的行为，连文件都还没找到，可以先用[Codestral Embed 检索相关文件](/zh-cn/models/codestral-embed)，打开文件后再补全代码。

## 一次补全请求交给模型的是什么

2024 年 5 月发布的 Codestral 22B 支持对话和填空。模型卡给这两种任务写了不同的入口。对话由用户消息组成；填空请求分别给出 <code>prompt</code> 和 <code>suffix</code>。它们存放光标前后的原文，所以换行、缩进和空格都有意义。假如在插回代码前对生成文字直接调用 <code>strip()</code>，位于缺口开头的缩进也可能被删掉。[22B 模型卡](https://huggingface.co/mistralai/Codestral-22B-v0.1/blob/28b1c1a51dabe9d86ca8c41420ada1984632498f/README.md)

沿着一个短例子看实际编号。左侧给出 <code>def f(</code>，右侧给出 <code>return a + b</code>。在 v1.2.0 的编码逻辑和 22B 发布的 v3 分词文件下，送入的是下面十个整数。竖线只是帮助阅读，分组后仍属于同一条序列。

~~~text
1 | 13 | 1575 1032 1416 1055 | 11 | 1569 1053 29500
始   后缀      return a + b       前缀      def f(
~~~

先把后缀交给模型，再放前缀，下一步生成的位置就接在左侧原文之后。向缺口写入更多字符时，只要已编码的起始部分相同，那一段已有的键值缓存便有机会复用。还要留意重新分词时，光标附近原有 token 的边界可能改变。若把两边都设为空，编码只有 1、13、11；若在用户代码里真的打出 <code>[PREFIX]</code>，它会被拆成普通文本 token。屏幕上看起来像控制标记的字符串，需要用编号确认身份。[固定编码源码](https://github.com/mistralai/mistral-common/blob/b9c430458c4bbbe9b72a60000bb5a3b95c8801e7/src/mistral_common/tokens/tokenizers/sentencepiece.py)

## 22B 和 Mamba 各自保存什么

22B 版本延续因果 Transformer。56 层，每层有 48 个查询头、8 个键值头，每头宽 128。隐藏宽度 6144，门控前馈层的中间宽度为 16384。仅存最近一次请求的 KV，假定单条序列填满 32768 个位置，每个元素占 2 字节，每个位置要为各层存键和值。计算过程可以直接运行。

~~~python
layers, kv_heads, head_width = 56, 8, 128
bytes_per_position = layers * 2 * kv_heads * head_width * 2
print(bytes_per_position)                         # 229376
print(bytes_per_position * 32768 // (1024**3))   # 7 GiB
~~~

另外算权重。每层的查询和输出各有一个 $6144\times6144$ 矩阵，键和值各有一个 $6144\times1024$ 矩阵，前馈部分有三组 $6144\times16384$ 权重。累加各层归一化、末端归一化及两张独立的词表矩阵，得到 22,247,282,688 个参数。按每参数 2 字节计，单权重项就有 44,494,565,376 字节。部署时还要为激活和临时空间留位置。[22B 配置](https://huggingface.co/mistralai/Codestral-22B-v0.1/blob/28b1c1a51dabe9d86ca8c41420ada1984632498f/config.json)

同年 7 月的 Codestral Mamba 采用 Mamba2。它沿序列递推状态，资源账需要跟踪每层状态及局部卷积缓冲。把上面 22B 的“每个旧位置留一组 K、V”直接代进去会算错。发布文报告 7,285,403,648 个参数，并说明在上下文取回任务上测到 256k token。这个结果只覆盖所测取回条件，不能推算任意 256k 代码库的改错成功率。22B 卡头标注 MNPL，Mamba 权重卡则标注 Apache 2.0，使用时应查具体文件与版本。[Mamba 发布文](https://mistral.ai/news/codestral-mamba/) · [Mamba 模型卡](https://huggingface.co/mistralai/Mamba-Codestral-7B-v0.1/blob/4f086c08c1e0f07bdc50ca25125dbbf7475d21da/README.md)

如果自行接生成入口，还会遇到一个具体问题。Mamba 的固定模型配置中结束编号为 0，生成配置中却为 2。前者还用 Infinity 表示时间步上限，严格 JSON 解析器会拒绝该词。记录推理引擎最终采用的配置、有效停止编号和一条短序列的结束原因，才有依据判断“模型停不下来”出在哪个环节。[模型配置](https://huggingface.co/mistralai/Mamba-Codestral-7B-v0.1/blob/4f086c08c1e0f07bdc50ca25125dbbf7475d21da/config.json) · [生成配置](https://huggingface.co/mistralai/Mamba-Codestral-7B-v0.1/blob/4f086c08c1e0f07bdc50ca25125dbbf7475d21da/generation_config.json)

## 85.89% 和 95.3% 分别算了什么

25.01 的发布文提到更新分词器与架构，总表列出 256k 上下文。读单行 FIM 的两张表，第一张给 Python、Java、JavaScript 的**精确匹配**平均 85.89%，第二张的 **pass@1** 平均为 95.3%。前者关心交付的文字是否与参考相同，后者关心一次候选通过功能测试的比例。比如把库存函数的加号填成 <code>+ +</code>，完整表达式是 <code>count + +9</code>。拼写变了，整数运算的结果依然是增加九件。不能直接用两张汇总表之差计算一批配对样本的错误类型，除非还掌握同题、同候选及同一聚合方式的证据。[25.01 评测表](https://mistral.ai/news/codestral-2501/)

25.08 发布材料又换了一种观察方式。在线图用**相对变化**为纵轴，分别列建议接受率、接受次数、接受字符和行数。图上的接受率约增 30%，接受次数约增 5%；正文的项目符号却把约 30% 写作接受的补全增加。引用时应说明取的是哪一个标签。例如基线接受率若为 20%，相对增加 30% 得到 26%，即增加六个百分点。这个手算例没有给任何一个版本补上未公布的绝对接受率。采样人群、编辑器触发时机和观察时段都会影响线上比较。[25.08 发布文与在线图](https://mistral.ai/news/codestral-25-08/)

## 自己核查

<details class="check-question"><summary>移动光标后，右侧文字未变，能直接承诺整条请求命中缓存吗？</summary>

需要比较实际序列的公共起始部分。后缀在前有助于保存那一段缓存，改变后的前缀及其分词边界仍需检查。
</details>

<details class="check-question"><summary>若 22B 单条序列只留 8192 个位置，按上面的假设 KV 是多少？</summary>

位置数降到四分之一，KV 为 1.75 GiB。参数矩阵的形状不随这次请求的长度改变。
</details>

<details class="check-question"><summary>补上代码后所有测试都通过，是否一定与参考文本相同？</summary>

不同写法可以产生相同行为，测试本身也只覆盖给定的输入。需要分别保存补回的字符串和每条测试结果。
</details>

进一步可以沿[原始 FIM 论文](/zh-cn/papers/fill-in-middle)查看作者怎样改变训练顺序，再用[库存函数实验](/zh-cn/labs/stock-infilling)让同一个后缀在模型的短历史中出现或消失。


如果用户只描述一个程序错误，编辑器还没有给出待补的位置。接下来要由谁找到文件、运行命令并交付修改？可以沿着[Devstral 的代码库修复过程](/zh-cn/models/devstral)看一次完整任务。

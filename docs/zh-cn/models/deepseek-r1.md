---
id: model-deepseek-r1
title: DeepSeek-R1 家族，小模型从谁那里学到了什么
description: 沿着 R1-Zero、R1、六个蒸馏学生和 0528 更新追踪权重与训练数据，用两份 1.5B 权重的文件头解释独立输出矩阵和键值缓存。
kind: model
part: 推理模型与知识蒸馏
order: 371
family: DeepSeek
versions:
  - 2025 年 1 月 R1-Zero、R1 与六个 Distill 学生
  - 2025 年 5 月 R1-0528 与 R1-0528-Qwen3-8B
sourceChecked: 2026-12-10
prerequisites:
  - id: course-learning-from-a-teacher
    title: 学生怎样利用教师给的示范
    link: /zh-cn/course/10-finetuning/learning-from-a-teacher
related:
  - model-deepseek-v3
  - paper-deepseek-r1
  - course-reasoning-model-pipeline
  - resource-memory-ledger
sources:
  - title: DeepSeek-R1 发布仓库
    url: https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md
    version: 0cf78561，模型基座、评测规则与许可来源
  - title: DeepSeek-R1 研究报告
    url: https://arxiv.org/abs/2501.12948v2
    version: v2，第十一编采用的训练阶段、图 2 与附录 B
  - title: DeepSeek-R1-Distill-Qwen-1.5B
    url: https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B/tree/ad9f0ae0864d7fbcd1cd905e3c6c5b069cc8b562
    version: ad9f0ae0，配置与 safetensors 张量目录
  - title: Qwen2.5-Math-1.5B
    url: https://huggingface.co/Qwen/Qwen2.5-Math-1.5B/tree/4a83ca6e4526a4f2da3aa259ec36c259f66b2ab2
    version: 4a83ca6e，基座的词嵌入共享设置与张量目录
  - title: DeepSeek-R1-0528-Qwen3-8B
    url: https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B/tree/6e8885a6ff5c1dc5201574c8fd700323f23c25fa
    version: 6e8885a6，训练起点、分词器说明与分模型评测表
---

<script setup>
import TransferIDs from '../../.vitepress/theme/components/TransferIDs.vue'
</script>

# DeepSeek-R1 家族，小模型从谁那里学到了什么

你拿到两份叫“1.5B”的模型，一份叫 Qwen2.5-Math，另一份的名字前面多了 DeepSeek-R1-Distill。后者多存了 2.33 亿个数。怎样看出它还保留着 Qwen 的骨架？又有什么证据，能说它从 R1 学到了东西？

先把两个问题分开。要知道模型从哪里起步，可以找权重的训练起点、层数和矩阵形状。要知道它用什么学习，再去找训练时喂给它的题目、示范和反馈。

## 从 V3 基座出发的三条路

想象给一台已经会写中文的模型出数学题。可以只给题目，等它作答后，用检查器判断答案是否正确。也可以先给它一批整理好的例题，让它学会题目与解答怎样对应。两种做法给模型的学习信号不同。

2025 年 1 月的 **R1-Zero** 从已经预训练的 DeepSeek-V3-Base 出发，直接进入强化学习。可核验的答案与输出格式给训练提供奖励。**R1** 加入少量冷启动示范，经历监督微调、强化学习、筛选新示范和后续对齐。这里有一处容易画错的箭头。整理出新监督集后，第二次监督微调重新从 V3-Base 出发；前一阶段通过它帮助收集的样本影响下一阶段。[第十一编的逐阶段图解](../course/11-reinforcement/reasoning-model-pipeline) · [报告 v2 图 2](https://arxiv.org/pdf/2501.12948v2#page=6)

同批发布的六个 **Distill 学生**各自加载 Qwen 或 Llama 的已有权重，在约八十万条整理好的样本上做监督微调。看到一道带解答的题，学生在指定位置预测解答的下一个 token。这种做法只需要能读到示范文本；若要模仿教师对词表中每个候选的概率，还需要取得相应的分布。两种做法的差异可以在[第十编教师与学生实验](../course/10-finetuning/learning-from-a-teacher)中亲手计算。[初版论文第 2.4 节](https://arxiv.org/html/2501.12948v1#S2.SS4)

| 一月学生 | 起始模型 | 层数 | 每层查询头 / 键值头 |
| --- | --- | ---: | ---: |
| Qwen 1.5B | Qwen2.5-Math-1.5B | 28 | 12 / 2 |
| Qwen 7B | Qwen2.5-Math-7B | 28 | 28 / 4 |
| Qwen 14B | Qwen2.5-14B | 48 | 40 / 8 |
| Qwen 32B | Qwen2.5-32B | 64 | 40 / 8 |
| Llama 8B | Llama-3.1-8B | 32 | 32 / 8 |
| Llama 70B | Llama-3.3-70B-Instruct | 80 | 64 / 8 |

原始 R1 和 Zero 都有 671B 总参数，单个 token 约激活 37B。表里的六个学生用各自的稠密骨架。最后一行的起点本身就做过指令训练。“都用了同一批示范”仍留有规模、模型结构、词表和起点训练经历等多项差别。回查发布件时，许可也要回到各自的派生来源。[官方模型与基座对应表](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#3-model-downloads) · [各基座许可来源](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#7-license)

## 两份 1.5B 的差额藏在哪张表？ {#one-extra-matrix}

以最小的学生为例。读入一个编号时，模型需要到一张有 151,936 行的词嵌入表中取出对应行，每行是 1,536 个数。生成下一个编号时，模型还要把最后的隐藏向量同各候选的输出向量逐一打分。基座让这两个用途共享一份参数；学生保存了一份独立的输出矩阵 `lm_head.weight`。

怎样验证？safetensors 权重文件开头有一份目录，列出每个张量的名称、形状、数据类型和字节区间。比较两个固定文件头，基座有 338 个 BF16 张量。学生中能找到这 338 个名称，形状与类型全部相同，另有一张形状为 151,936 × 1,536 的输出表。形状相同只能把两份文件中的位置对上，里面的数值仍可能在微调中改变。[基座配置](https://huggingface.co/Qwen/Qwen2.5-Math-1.5B/blob/4a83ca6e4526a4f2da3aa259ec36c259f66b2ab2/config.json) · [学生配置](https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B/blob/ad9f0ae0864d7fbcd1cd905e3c6c5b069cc8b562/config.json)

~~~python
base = 1_543_714_304
student = 1_777_088_000
extra = 151_936 * 1_536
assert student - base == extra
print(extra, 2 * extra)
~~~

结果是 233,373,696 个参数，占 466,747,392 字节，因为 BF16 每个数用两个字节。这个差额已经能逐项解释两份权重的参数总数。它解释不了模型为什么答对某一道题，那要另看输入、输出和判分。

## 每多存一个位置，要留多少缓存？ {#one-kv-position}

最小学生每层有 12 个查询头，却只保留 2 个键值头。不同查询头可以共用已保存的键和值。按单条序列、各层保留全部历史、键和值均用 BF16 计算，每增加一个位置，28 层共占 $28\times 2\times 2\times128\times 2=28{,}672$ 字节。依次对应层数、键和值两份、键值头数、每头宽度与每元素字节数。4,096 个位置需要 112 MiB。

依同样条件，表中 7B 学生每个位置需要 56 KiB。两者层数相同、每头同为 128 维，这里翻倍的是键值头数。估设备容量时还需另计权重、临时张量与程序开销。做单卡与双卡对照时，先固定模型、真实输入长度、批次和缓存精度，再分别记录每张卡保存了哪些层或头、实际分配量和等待时间。[资源指南](../resources/memory-ledger)

## 五月的 8B 学生又从哪里来？ {#which-eight-billion}

一月表里已有一个 8B 学生，使用 Llama 3.1。五月又出现一个带日期的 `DeepSeek-R1-0528-Qwen3-8B`。发布卡说明，新学生的训练起点是 Qwen3 8B Base，示范来自更新后的 R1-0528。它有 36 层，一月的 Llama 学生有 32 层。在相同的 BF16 缓存假设下，两者每个位置分别需 144 KiB 和 128 KiB。一个“8B”标签不足以选出该用的配置或估出该留多少缓存。[0528 发布记录](https://api-docs.deepseek.com/news/news250528) · [五月学生的固定模型卡](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B/blob/6e8885a6ff5c1dc5201574c8fd700323f23c25fa/README.md)

## 教师和学生能直接交换 token 编号吗？ {#tokenizer-identity}

“把书放回架上。”这句话，可以先交给教师生成，再把文本拿给学生学。用五月两份发布件各自的分词器编码，关闭自动添加特殊 token，结果如下。

| 发布件 | 得到的 token 编号 |
| --- | --- |
| R1-0528 教师 | 1555、1793、1729、1454、74086、320 |
| 0528-Qwen3-8B 学生 | 99360、90286、53222、18397、99630、17447、1773 |

两行都能解码回原句，但一行六项、一行七项。核对固定文件，学生与 Qwen3-8B-Base 的基础 BPE 词表及合并规则相同。学生与 R1-0528 教师的对话模板文字和句首、句尾标记名称相同；两份分词器配置中的自动添加句首标记开关不同。即使是同样的句首标记文字，单独编码时，教师得到编号 0，学生得到 151643。若训练材料保存为文字，可以让学生重新编码；若要直接逐位置对齐教师的概率，就需要额外解决位置与词表的对应问题。[教师分词器](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528/tree/4236a6af538feda4548eca9ab308586007567f52) · [学生分词器](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B/tree/6e8885a6ff5c1dc5201574c8fd700323f23c25fa) · [Qwen 基座](https://huggingface.co/Qwen/Qwen3-8B-Base/tree/49e3418fbbbca6ecbdf9608b4d22e5a407081db4)

给同一段回答准备两种交接方式。一份只交原文，另一份还交每一步的候选概率。在[四词学生的更新实验](/zh-cn/labs/gemma-history#_5-让四词学生真的更新一步)里把两个词的顺序互换，保留概率数组不动。数值之和仍然为一，概率指向的词却变了。这个小练习解释为什么直接对齐概率需要共同的词义和编号约定，不能据此推断 R1 实际用了这项损失。

## 抄下同一串编号，另一边读到了什么？ {#copy-the-ids}

先选“把书放回架上。”，让教师发送，让五月的学生接收。第一种交接把六个编号原样抄过去。第二种先用教师自己的分词器把编号还原成文字，再让学生自己分词。看看学生分别读到了什么。

<TransferIDs />

上面是固定分词器实际编码与解码的结果。引号标出文字两端，开头的空格也算内容。换行显示为 `\n`，其他不可见控制字符可能显示为 `\u` 加四位十六进制数。所有例子都关掉了自动添加特殊项，解码时保留输入里明写的特殊项。这里没有向语言模型提问。

<details class="check-question"><summary>第一项就能看出哪里错了吗？</summary>

教师用编号 1555 表示“把”，相同编号在学生那里解出来是前面带空格的 `" line"`。学生要表示“把”，自己会选 99360。到了“架上”，教师只用一项 74086，学生却用 99630 和 17447 两项。即便逐字把编号查对，序列也可能从这里起错开一格。

再试“句首标记”。同样的标记在教师处是 0，学生却会把 0 读成感叹号。按“对调”，学生发出的 151643 在教师分词器里找不到。若把缺失项悄悄跳过，就会把“无法完整解码”显示成一句看似完整的话。

</details>

<details class="check-question"><summary>两个词表中都有同一个词，就一定能照抄它的编号吗？</summary>

只比三份固定 `tokenizer.json` 中的 `model.vocab`。把每个词表当成一张“内部字符串 → 编号”的表，不把另列的 `added_tokens` 再加进来。教师有 128,000 项，学生有 151,643 项。两表有 84,030 个内部字符串相同，其中连编号也相同的只有 8 个。例如 `an` 都是 276。相同键的比例描述文件里的词表，不能直接解释成一本书里有多大比例的文字会被切成相同的编号。

学生和 Qwen 基座的基础词表与合并规则相同，却还要查追加的标记。让学生把句首标记编号 151643 交给 Qwen 基座，读到的是 `<|endoftext|>`。因此复用已有编号前，连对话中的控制标记也要逐个核对。

</details>

<details class="check-question"><summary>两边看到的 Á 一样，原来的两个码点还在吗？</summary>

选“分开的 A 与重音”。原输入为 U+0041 再接 U+0301。学生分词前采用 NFC 规范化，读回来是单个 U+00C1。现在让学生发文字给教师，教师拿到的已经是合成后的一个码点。若任务依赖原始字符区间，先保存原文，再记录规范化后的文字与位置对应。[第五编的字符与字节](../course/05-text-language/unicode-and-utf8)

</details>

解压[计分与编号复算包](/labs/answer-units/answer-units.zip)，进入 `answer-units` 目录。以下命令只用 Python 标准库读取包内的第一个样例。将 `1` 换成 `5` 可以检查句首标记。

~~~bash
python -B -S -X utf8 labs/180-card-ballots/answer_units.py tokens --example 1
~~~

要从固定版本重算，按包内 `START.txt` 准备 `tokenizers` 环境，去掉 `-S` 并加上 `--fetch`。程序下载三份分词器文件，先核摘要，再逐项核词表和样例。之后用 `--replay` 代替 `--fetch` 即可断网复算。

把“复现蒸馏”缩小成“给两份分词器相同的文字，重现各自的编号”。照[复现协议](/zh-cn/labs/replication-target#_1-先打开协议和输入)先定版本、输入字节和判定标准。编号能对上，只能确认这一道输入手续，尚不能说明学生学到了教师的解题方法。

## 同一张五月模型卡，87.5 是谁的成绩？ {#which-may-row}

打开[五月模型卡第 2 节](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B/blob/6e8885a6ff5c1dc5201574c8fd700323f23c25fa/README.md#2-evaluation-results)。大模型更新和 8B 学生分成两张表。先不看下面的解答，分别找出学生在 AIME 2024 与 2025 上的数字，再跟同表的 Qwen3-8B 比较。

<details class="check-question"><summary>保留行名、年份和交卷方式</summary>

87.5 是大模型 R1-0528 的 AIME 2025 单次成绩。学生表里，0528-Qwen3-8B 在两个年份分别是 86.0 和 76.3。同表 Qwen3-8B 分别是 76.0 和 67.3。按年相减，差距是 10.0 和 9.0 个百分点。第二张表的比较行名是 Qwen3-8B，前面交代训练起点时写的是 Qwen3 8B Base，不能悄悄用一个名字替换另一个。

卡中对需要采样的评测说明，每题生成 16 份回答来估计 pass@1。保留 16 份观测，与投票后只提交一个答案，要分开理解。回到[一月的两列成绩](../papers/deepseek-r1#two-score-columns)，还会看到另一种采样数。

</details>

再到[原始论文两张表的带读](../papers/deepseek-r1#two-32b-rows)，比较同为 32B 的两条训练路线。这次先固定年份与交卷规则，再读两行的差值。

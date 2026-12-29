---
id: course-chat-templates-labels
title: 一段对话怎样变成训练样本：角色、模板与回答标签
description: 把两轮对话展开成token表，逐格对齐因果预测、回答标签和padding，再检查真实Qwen模板、截断与对话打包。
kind: course
part: 第十编 · 微调与后训练
order: 1002
prerequisites:
  - id: course-choosing-adaptation
    title: 想让现成模型做好一件事，先决定改哪里
    link: ./choosing-adaptation
  - id: course-next-token-objective
    title: 下一个token的训练目标
    link: /zh-cn/course/05-text-language/next-token-objective
  - id: course-decoder-block
    title: 一个完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
related:
  - model-qwen3
  - model-smollm
  - lab-llama-supervision
  - course-sequence-packing
goals:
  - 从角色消息构造输入序列，说明轮次结束标记与padding的区别
  - 手算一次shift后的回答目标，区分可见性和loss计分规则
  - 检查模板版本、生成前缀、截断和打包是否改变了训练问题
sources:
  - title: SmolLM3-3B · 两版聊天模板的前版
    url: https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/a07cc9a04f16550a088caea529712d1d335b0ac1/chat_template.jinja
    version: a07cc9a0，助手头与正文标记范围
  - title: SmolLM3-3B · 两版聊天模板的后版
    url: https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/chat_template.jinja
    version: fcdab600，2026-12-27 核对一轮和两轮对话的编号与标签
  - title: Transformers · 从字符区间生成助手标签
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/tokenization_utils_base.py#L1692
    version: 4.57.6，核对 apply_chat_template 中标注词元的循环
  - title: Transformers Chat templates
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/chat_templating.md
    version: 4.57.6固定提交；文档全文及apply_chat_template相关函数
  - title: Qwen3-0.6B tokenizer configuration
    url: https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/tokenizer_config.json
    version: c1899de；完整模板和CPU分词检查，没有加载模型权重
  - title: Pythia 70M 分词器
    url: https://huggingface.co/EleutherAI/pythia-70m/tree/de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852
    version: 固定提交中的 tokenizer.json，使用 tokenizers 0.22.1 编码七组前缀与回答。
  - title: LIMA
    url: https://arxiv.org/abs/2305.11206v1
    version: 第3节；新EOT的设计，未公开完整逐token监督协议
---

<script setup>
import ChatLabelsLab from '../../../.vitepress/theme/components/ChatLabelsLab.vue'
import AnswerBoundaries from '../../../.vitepress/theme/components/AnswerBoundaries.vue'
import AssistantTargets from '../../../.vitepress/theme/components/AssistantTargets.vue'
</script>

# 一段对话怎样变成训练样本：角色、模板与回答标签

我们想让学习助手回答：“列表和字典有什么区别？”于是准备一条训练数据：

```json
[
  {"role": "user", "content": "列表和字典有什么区别？"},
  {"role": "assistant", "content": "列表按位置取元素，字典按键取值。"}
]
```

这还不是模型直接接收的输入。模型算的是一串编号，不是屏幕上两个聊天气泡。我们得把“谁在说话”“说了什么”“这一轮在哪里结束”也放进序列，然后决定哪些预测要计入损失。

这里的两个决定要分开：**输入里有什么，训练时给哪些位置打分。** 用户的问题可以完整留在输入里，同时不要求模型练习“猜出用户会问什么”。

换一个模板版本，完全相同的消息可以得到不同的助手前缀。对照[Granite 4.1 与 4.2](/zh-cn/models/granite-41-42)，再到[阅览室实验](/zh-cn/labs/reading-room-turns)逐个比末尾编号。

下一节会把这张标签表换成真实对话，在[第十编 CPU 实验包](/labs/finetuning-experiments/finetuning-experiments.zip)的 Lab54 里分别训练两个分支。

## 先把两轮聊天摊在桌上

先不用真实分词器。为了能逐格检查，约定一个只有十个符号的小词表：

|编号|符号|在这个例子中的用途|
|---:|---|---|
|0|`<PAD>`|把同批样本补到一样长|
|1|`<UNK>`|表示词表里没有的内容|
|2|`<BOS>`|这一段序列的开始|
|3|`<USER>`|后面是用户的话|
|4|`<ASSISTANT>`|后面是助手的话|
|5|`<EOT>`|这一轮话说完了|
|6、7、8、9|甲、乙、丙、丁|四个普通内容符号|

这套格式由我们为实验设计，不是哪一家现成模型的格式。假设用户先说“甲”，助手回答“乙”；用户再说“丙”，助手回答“丁”。完整输入是：

```text
<BOS><USER>甲<EOT><ASSISTANT>乙<EOT><USER>丙<EOT><ASSISTANT>丁<EOT>
```

这一串有13个token。角色标记让模型区分说话人，EOT告诉模型某一轮结束了。它们能起作用，是因为训练让这些编号和相应上下文反复联系起来；编号5本身并没有“请停止”的数学属性。生成程序还需要把它列入停止条件。

真实格式有不少变化。有的模型用一枚特殊token表示角色边界，再用普通文字写 `assistant`；有的用两枚边界token夹住角色名字。也有模型把结束一轮、结束整个序列、调用工具的暂停点分开。不要看到相似的尖括号就认为它们的编号和作用相同。

## 模板负责排好，分词器负责编号

**对话模板（chat template）** 是把角色消息变成指定序列的规则。它通常用Jinja写：循环遍历消息，根据role加上相应标记，把content接进去。

在我们的例子中，模板负责得到上面那串文本。分词器知道 `<USER>` 对应编号3、“甲”对应编号6，最终得到：

```python
ids = [2, 3, 6, 5, 4, 7, 5, 3, 8, 5, 4, 9, 5]
```

真实BPE词表中的一个汉字可能拆成多个token，一段英文也可能整体成为一个token。回答在字符串里占多少字符，不等于它占多少个训练位置。先数出问题有十个汉字，就把前十个token的标签屏蔽，会把边界放错。模板里的空格、换行、控制符也要算进去。

模板也不只管角色。工具模型可能把函数名、参数和工具返回值排进上下文；推理模型可能有思考区域；多模态模型还需要图像或音频位置标记。多模态的processor在模板之外处理像素、采样帧或音频，单独拼出一个 `<image>` 字符串并没有把图像内容送进模型。

使用现成权重时，先保存它的模型版本、分词器和模板版本。换成自己看着顺眼的格式，模型未必还熟悉。给自己从头训练的小模型设计新格式，则需要连同词表、训练数据和推理程序一起定义。

### 引用消息结束标记时会发生什么 {#message-or-text}

假设用户问“`<|eom_id|>` 表示什么”。里面这段拼写属于用户的提问。模板还可能在一段消息的边界写入同名的控制标记。肉眼看到的字符一样，处理这两个位置的目标却不同。用 [Llama 的第 9 个样例](../../models/llama-history#same-id)可以看见，单独取出这段文字时，七个普通编号和一个控制编号都能还原成同样的字符串。

如果预处理程序在整段渲染好的文本里搜索这串字符，把第一次命中的位置认作消息结束，就可能把用户的问题提前切断。构造样本时应从角色和内容字段保留边界，按目标模板的规定处理普通文本和控制项，最后在实际编号上核对哪些位置参与监督。可以先跑[十二个输入的复查程序](../../models/llama-history#token-replay)，再用 [Lab45 的小词表](../../labs/llama-supervision)检查目标位置。

## 标签往哪边挪？看这一格就知道

我们采用回答区域监督：只对“乙、EOT、丁、EOT”计分。暂时在完整序列的位置上做标记，1表示这个token应成为训练目标，0表示不直接计分。

|完整序列位置|token|编号|该token是否作目标|负责预测它的输出位置|
|---:|---|---:|---:|---:|
|0|BOS|2|0|没有此前位置|
|1|USER|3|0|0|
|2|甲|6|0|1|
|3|EOT|5|0|2|
|4|ASSISTANT|4|0|3|
|5|乙|7|1|4|
|6|EOT|5|1|5|
|7|USER|3|0|6|
|8|丙|8|0|7|
|9|EOT|5|0|8|
|10|ASSISTANT|4|0|9|
|11|丁|9|1|10|
|12|EOT|5|1|11|

看“乙”这一格。模型读到位置4的ASSISTANT标记，就应该开始回答；位置4的输出预测位置5的乙。训练第一项回答时，模型没有先读到乙再猜乙。

把完整序列上不用计分的标签写成 `-100`：

```python
labels = [-100, -100, -100, -100, -100, 7, 5,
          -100, -100, -100, -100, 9, 5]
```

`-100` 不是词表里的第负一百个token。它是这段程序交给交叉熵的忽略标记，不能送进Embedding查表。

第六编的手写decoder由调用者移位，完整写法如下。代码只整理数组，不需要安装深度学习库：

```python
ids = [2, 3, 6, 5, 4, 7, 5, 3, 8, 5, 4, 9, 5]
mask = [0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1]
labels = [token if scored else -100
          for token, scored in zip(ids, mask)]

inputs = ids[:-1]       # 模型读这些位置
targets = labels[1:]   # 每个位置预测右边那一个token
for position, (token, target) in enumerate(zip(inputs, targets)):
    if target != -100:
        print(position, token, "->", target)
```

输出是：

```text
4 4 -> 7
5 7 -> 5
10 4 -> 9
11 9 -> 5
```

不少现成因果语言模型在 `forward` 内部移位：调用时传完整 `input_ids` 和完整、尚未移位的 `labels`，模型用 `logits[:, :-1]` 对齐 `labels[:, 1:]`。如果你提前移过一次，它又移一次，预测问题就变了。**先确认哪一层程序负责移位，再检查首个回答token由哪一个位置预测。** 不要只看参数也叫labels，就假定接口相同。

## 四次预测怎样合成一个loss

设四个正确目标的预测概率依次为0.8、0.5、0.25、0.9。它们是我们为手算指定的概率，不是真实模型输出。回答区域的平均负对数似然为：

$$
\begin{aligned}
L={}&-\frac14\bigl(\log 0.8+\log 0.5\\
&\qquad+\log 0.25+\log 0.9\bigr)\\
\approx{}&0.601986.
\end{aligned}
$$

分母是4个被计分的目标，既不是13个原始token，也不是2段回答，更不是补齐后的batch宽度。

一般地，设完整序列为 $x_0,\ldots,x_{T-1}$，$m_j$ 表示第 $j$ 个token是否计分。有效目标数和loss是：

$$
\begin{aligned}
M&=\sum_{j=1}^{T-1}m_j,\\
L&=-\frac{1}{M}\sum_{j=1}^{T-1}m_j\log p_\theta(x_j\mid x_{<j}).
\end{aligned}
$$

这里 $\theta$ 是模型参数，$x_{<j}$ 是目标左边的上下文。回答标签是监督规则，不是一个新架构。普通全序列语言建模把更多位置的 $m_j$ 设成1；回答区域监督只选择一部分位置。

对预测目标 $x_j$ 的某个logit $z_{j-1,v}$，交叉熵梯度为：

$$
\frac{\partial L}{\partial z_{j-1,v}}
=\frac{m_j}{M}\left(p_{j-1,v}-\mathbf1[v=x_j]\right).
$$

$v$ 是词表中的一个候选编号，指示函数 $\mathbf1$ 在它恰好是真实目标时为1。$m_j=0$ 时，这一位置的logit没有来自这项loss的梯度。

但问题“甲”的输入Embedding仍可能有梯度。位置4预测乙时，注意力会使用甲的表示；回答loss可以沿这条依赖回到甲，再回到共享参数。把提示标签设为 `-100`，不会自动切断这条路径。[Llama监督实验](/zh-cn/labs/llama-supervision)里可以直接比较这两个量。

如果一个batch里所有标签都被忽略，$M=0$，这个平均值没有定义。应在训练前统计并处理空目标样本，报错或按已写明的规则跳过；不能静默得到NaN后继续更新。按样本先求均值、再对样本求均值，则是另一种权重：长回答不会因为token多就获得更多总权重。两种选择各有用途，但日志里必须说明采用哪一个。

## 两种mask，各自关哪扇门

“mask”经常被翻译成“掩码”。看到这个词时，先问它管的是什么。

|规则|本例中的问题|改变它会怎样|
|---|---|---|
|注意力可见性|预测乙时能不能看见后面的丁？|改变模型可用的上下文|
|loss计分位置|是否把“猜中用户的甲”也算进训练成绩？|改变哪些预测直接贡献loss|
|padding有效性|这一格是真数据，还是为了合批补出来的？|决定补齐位置怎样参与注意力和loss|

前两类尤其不能互相代替。训练时把整段正确回答一次送进去，是为了并行计算各位置；因果注意力仍保证位置4看不见位置5的乙和位置11的丁。这种“用正确前缀预测后一个token”的训练方式叫teacher forcing。生成时则用自己刚生成的token继续，错误可能沿后续步骤累积。

若只对最后一轮丁计分，前一轮乙仍然可以留在上下文里。这是一个合理的目标设计，但与同时监督两轮不相同。前者有2个目标，后者有4个目标；整理多轮数据时要写清选择，不要靠裁切脚本偶然决定。

## 结束符和补齐符，长得一样也要分开

把一条7token的单轮样本和一条13token的双轮样本合批，第一条后面要补6格。某些分词器把PAD和结束符设为同一编号。这种设置不必然有错，错误常出在后续这句：

```python
# 复现这个错误。前 7 格是真实对话，后 6 格用同一个编号 5 补齐。
import torch

pad_token_id = 5
input_ids = torch.tensor([2, 3, 6, 5, 4, 7, 5] + [5] * 6)
labels = torch.tensor([-100] * 5 + [7, 5] + [-100] * 6)
labels[input_ids == pad_token_id] = -100
print(labels[5:7].tolist())  # [7, -100]，连真实结束符也丢了
```

当 `pad_token_id == eos_token_id` 时，它会把真实的回答结束符也删掉。模型还能练习回答内容，却没有在这些位置练习停下来。

应依据**实际补齐位置**和回答区域确定标签：

```python
# 用同一个例子重新构造完整、尚未移位的标签。
input_ids = [2, 3, 6, 5, 4, 7, 5] + [5] * 6
attention_mask = [1] * 7 + [0] * 6
assistant_mask = [0] * 5 + [1, 1] + [0] * 6
# attended=0指这格是padding；scored=1指这格属于回答目标。
labels = [token if attended and scored else -100
          for token, attended, scored in
          zip(input_ids, attention_mask, assistant_mask)]
print(labels[5:7])  # [7, 5]，保留第 6 格的真实结束符
```

这里的 `attention_mask` 是常见的二维“真实token还是padding”标记，不是完整的四维因果可见性矩阵。底层模型还要把它与因果规则正确组合。

右侧padding下，前面的真实位置不会通过因果注意力读到右侧补齐格；补齐格自己的输出则不计分。左侧padding、多文档打包、不同位置编码或现成模型内部规则要另行核对。不能把一个自写decoder对右侧padding的结论推广到所有批处理方式。

## 截断一刀下去，可能把答案切没了

仍看13token的例子。只保留前5个token时，剩下BOS、用户消息和助手标记，没有任何回答目标。保留前6个时，有乙，却没有它的EOT。几个长度的结果是：

|保留长度|被监督token数|缺了什么|
|---:|---:|---|
|5|0|所有回答内容和回答结束符|
|6|1|乙后面的结束符；第二轮整段|
|7|2|第二轮整段|
|12|3|丁后面的结束符|
|13|4|本例完整|

<ChatLabelsLab />

“batch能算loss”只说明目标数不为零，不能证明对话仍完整。构建真实数据时，可以预先统计问题长度、回答长度、被截断比例和空目标比例。对超长样本选择丢弃、按完整轮次裁剪、保留最后几轮，或在专门协议下切片。不同策略留下的信息不同，要保存采用的规则。

也不要机械地在截断处补一个结束符，再把它当成原回答自然结束。例如一份代码答案只剩前半个函数，强行补结束符会把残缺代码当成完整示范。这类样本应先检查是否仍满足任务，而不是只修数组长度。

### 标签还在，为什么少了一次预测 {#lost-target}

给一张只能放三个编号的纸条。先拿走所有提示和起始符，回答只有一个编号 3，也不补结束符。把补齐位置的标签记成 `-100`，整行标签是 `[3, -100, -100]`。数一遍，明明有一个回答目标。

可是这份训练约定要用第 $t$ 格的分数预测第 $t+1$ 格的内容。谁来预测第 0 格的 3？纸条里没有前一格。切掉标签的第一项以后，只剩两个忽略标记。现在只在开头添一个提示编号 1，标签变成 `[-100, 3, -100]`。提示自己的标签仍被忽略，它所在位置的输出却要负责预测回答。检查空目标时，应该数一遍**真正送进损失函数的标签**。

[下载标签与权重恢复练习](/labs/shift-reload/shift-reload.zip)，解压后从含 `labs` 的目录打开终端。用 Python 3.10 或更新版本运行下面一行，只需标准库。

~~~sh
python labs/53-low-rank-adaptation/verify_boundaries.py --width 3
~~~

先对照 `no_prompt` 和 `with_prompt` 的 `before`、`after`。再看 `sequence`，这条样本多一个提示，完整顺序为提示 1、2，回答 3，结束标记 4。把宽度依次设为 2、3、4，目标数依次是 0、1、2。`scored` 里每对数字的前一个是分数行的下标，后一个是它负责预测的目标编号。接着可以去看[双轮对话怎样保留两次回答](./small-sft-training#two-replies)。

### 回答文字还在，为什么连一个目标都没有？ {#cut-before-labels}

前面那张表先知道每个位置的身份，再截短序列。也有程序先把序列截短，再找完整的回答。做一次小实验，给它六个编号 `1 8 9 5 6 4`。约定 `8 9` 合起来才是助手开始的标记，`5 6` 是回答，`4` 是结束符。这些编号是为练习选的。

按 [Happy-LLM 第五章的配套实现](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5/code/dataset.py#L65-L119)，找到助手开始标记以后，还要向后找到结束符，才把这段回答到结束符之间的目标全部标上。完整的六个编号能得到三个目标，正好是 5、6、4。

<details class="check-question"><summary>把最后的 4 切掉，先标后切和先切后标各剩几个目标？</summary>

先标后切，5、6 仍保留原来的标签，共两个。先切后标，向后找不到结束符，这个实现便不标这段回答，得到零个。两种处理留下的输入编号相同。只查文本内容、长度和形状，找不到这处差异。

若这条记录是整个微批里唯一的样本，就不能拿有效损失之和直接除以有效目标数。可以先在整理样本时决定保留哪几轮，计算时再按[整个累积窗口的有效目标数](../12-training-systems/data-parallel-training#three-plus-one)归一化。若整个窗口也没有目标，要约定一致的跳过或报错规则。

</details>

<details class="check-question"><summary>两轮都出现过回答，截短后怎么只剩第一轮？</summary>

把输入换成 `1 8 9 5 4 8 9 6 4`。第一轮标 5 和 4，第二轮标 6 和 4。只剪掉最后一位再运行这份标注函数，第一轮仍能找到结束符，第二轮找不到。四个目标变成两个。全批目标数大于零，不保证每一轮都留下了训练信号。

</details>

### 多一个空格，为什么回答没分了 {#answer-boundary}

刚才我们切掉了结束标记。现在保留全部文字，只改一个空格属于谁。

问题是 `Color?`，回答是 `red`。为了让它们之间留一个空格，你有两种写法。下面用 `␣` 标出真实的空格。前缀指的是模型开始回答前，你已经给它的全部文字。

| 空格给谁 | 前缀 | 回答 | 连起来 |
| --- | --- | --- | --- |
| 给前缀 | `Color?␣` | `red` | `Color?␣red` |
| 给回答 | `Color?` | `␣red` | `Color?␣red` |

两行连起来完全一样。用本节固定的 Pythia 分词器编码，都是三个编号 `6573 32 2502`。把最后一个编号单独还原，会得到 **空格和 red 一起**。

有人这样制作回答标签。先算前缀单独编码占几格，再把完整序列的前几格遮住，剩下的交给模型练习。第一行的前缀单独占三格，空格的编号是 209。整句也只有三格，这时连 2502 都被遮住，模型一次也练不到回答。第二行的前缀只有两格，2502 恰好完整留下。

先点“空格归前缀”，再点“空格归回答”。对照最上面的竖线和下面三枚编号，看看哪一项真的变了。这里直接展示七组预先编码的结果，不添加起始或结束标记。

<AnswerBoundaries />

再试“拼单词”。请模型在 `read` 后补上 `ing`。连着写时，前面的空格和整个 `reading` 共用编号 4361。要是给它计分，连题目里已经给出的词根也一起算了。要是遮住它，词尾也跟着消失。一个编号只有一格标签，没法只给其中三个字母打分。

<details class="check-question"><summary>还有一格在计分，能说明整段回答都留下来了吗？</summary>

选“只剩尾字母”。题目以 `re` 结尾，想让模型补 `do`。合并后，一格装了空格和 `red`，最后一格只装了 `o`。按原来的前缀长度遮住，`d` 就漏了。只统计有效目标数是否大于零，抓不到这个错误。

</details>

处理自己的数据时，可以先做两项检查。用真实生成格式把前缀单独编码，再和完整样本开头的编号逐项比较。接着把第一枚和最后一枚要计分的编号圈出来，检查它们覆盖了哪些文字，结束标记是否符合约定。仅比较编号个数还不够。

如果发现一枚编号跨过边界，先检查模板规定的空格、换行和角色标记。对自定格式，可以把分隔符归属写清楚，再用同一套格式训练和生成。“换行再答”在这组短例中恰好分开了两段。换成已有模型，要遵守它的模板，另用实际样本重查。

## 一份真实模板：Qwen3的几个细节

下面固定使用 `Qwen/Qwen3-0.6B` 的revision `c1899de289a04d12100db370d81485cdf75e47ca` 和 Transformers4.57.6。只加载分词器，不加载0.6B模型权重：

```python
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained(
    "Qwen/Qwen3-0.6B",
    revision="c1899de289a04d12100db370d81485cdf75e47ca",
    trust_remote_code=False,
)
qwen_messages = [
    {"role": "user", "content": "解释梯度。"},
    {"role": "assistant", "content": "梯度指向函数增长最快的方向。"},
]
print(tokenizer.apply_chat_template(
    qwen_messages, tokenize=False, add_generation_prompt=False
))
```

这个版本的输出包含：

```text
<|im_start|>user
解释梯度。<|im_end|>
<|im_start|>assistant
<think>

</think>

梯度指向函数增长最快的方向。<|im_end|>
```

原始消息没有提供思考文本，模板仍在这个最后一轮assistant分支放入空思考区域。它的EOS是编号151645的 `<|im_end|>`，PAD是编号151643的 `<|endoftext|>`，两者在这个版本里不同。角色名字 `user`、`assistant` 位于标记之后；不能照搬我们小例子的一角色一token约定。

还需要检查回答区域标记。这个固定模板没有 `{% generation %}` 区块；在4.57.6里请求 `return_assistant_tokens_mask=True` 会给出警告，并返回全0的assistant mask。它仍能正常分词，但不能靠这个返回值直接构造回答监督。不能据此说Qwen没有经过SFT，也不能把空标签当正常数据。

这次需要同时分词并返回字典，完整调用是：

```python
encoded = tokenizer.apply_chat_template(
    qwen_messages, tokenize=True, return_dict=True,
    add_generation_prompt=False, return_assistant_tokens_mask=True,
)
print(len(encoded["input_ids"]), sum(encoded["assistant_masks"]))
```

在这里固定的消息和版本中输出 `26 0`。如果只在前面 `tokenize=False` 的打印示例上加一个mask参数，缺少 `return_dict=True` 会先报错，得不到这个结果。

可行做法是采用与所选训练工具配套、经过验证的模板标注方案，或在保持渲染序列不变的前提下补充生成区域标注，再逐token核对。至少检查：回答正文是否全覆盖、EOT是否按约定计分、工具调用和思考区域是否符合任务，以及改动前后的输入ID是否完全一致。不要只在字符串中搜索“assistant”，它也可能出现在用户问题里。

直接用 `apply_chat_template(tokenize=True)` 通常更容易保持模板和特殊token处理一致。如果先渲染成字符串再分词，要按模板协议设置 `add_special_tokens=False`；否则某些分词器会再加一次BOS。本章的小字表例子能实际产生两个BOS，Qwen这个版本则没有同样的自动BOS设置，不能假称每个分词器都会重复。

若换一版模板后多出几个编号，先别急着改截断长度。借[两版模板的对照](/zh-cn/papers/hunyuan-hy3#_4-从两版模板读出可核验的行为)找第一个不同的位置，核清哪些字来自用户、哪些由程序补上、哪些属于要预测的答案。

## 编号一个没变，计分位置为什么少了七个？ {#assistant-span}

设想你接手两份训练数据。第一份把助手的十个位置交给损失函数，第二份只交三个。你把两段文字从头比到尾，连换行都一样。再把分词器输出的 27 个编号逐个相减，差也全是零。还漏查了什么？

看 SmolLM3 指令版的[前版模板](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/a07cc9a04f16550a088caea529712d1d335b0ac1/chat_template.jinja#L75)和[后版模板](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/chat_template.jinja#L75)。同样是给 `2+2?` 回答 `4`，模板还要替助手写好角色、换行和结束标记。关闭思考时，它还写入一对内容为空的思考标记。

先用下面的练习。**只切换前版和后版**，留意“全段”和“计分”哪一个变了。再点一格，看用哪一格的输出预测它。前 17 格是系统消息和问题，下面从位置 17 开始列。起标记与止标记围住空的思考区。

<AssistantTargets />

这里把模板标为助手回答的每一格都作为目标。前版从角色开头就开始标。后版先写好角色开头的三格，再写好空思考区的四格，最后才开始标。**差的七格还在输入里**，预测数字 4 时依然能用它们。变化在模板源码中一对 `{% generation %}` 和 `{% endgeneration %}` 的位置。这两个标签标出范围，本身不占输入编号。

打开思考开关再比一次。例子中的回答仍然只写了 4，模板不再替它补那四格。两版全段都变为 23 格，计分位置从前版的 6 个变到后版的 3 个。这里观察的是对已有回答的排版，没有让模型生成回答。

<details class="check-question"><summary>后版的三个目标里，哪一个最容易被误删？</summary>

关闭思考时，位置 24、25、26 分别是数字 4、消息结束符和换行。用位置 23 的输出预测 4。这个分词器把结束符和补齐符都设成了编号 128012。按编号一律去掉补齐位置，会连第 25 格的结束符一起去掉。这里没有做任何补齐，用真实的有效位置和模板给出的范围就够了。

</details>

想自己对一次，可以在安装了 Transformers 4.57.6 的环境运行下面的代码。首次运行需联网取分词器文件，不取模型权重。第一条消息用这个模板约定的 `/system_override` 固定开头，避免当天日期改变长度。两次共用同一个分词器，只替换模板。

```python
from urllib.request import urlopen
from transformers import PreTrainedTokenizerFast

repo = "HuggingFaceTB/SmolLM3-3B"
before = "a07cc9a04f16550a088caea529712d1d335b0ac1"
after = "fcdab600285a1a9288ed2b08a38e2499bb9cca79"
tok = PreTrainedTokenizerFast.from_pretrained(repo, revision=after)
smol_messages = [
    {"role": "system", "content": "/system_override Short answer."},
    {"role": "user", "content": "2+2?"},
    {"role": "assistant", "content": "4"},
]

def inspect_labels(revision):
    url = f"https://huggingface.co/{repo}/resolve/{revision}/chat_template.jinja"
    with urlopen(url, timeout=30) as response:
        template = response.read().decode("utf-8")
    batch = tok.apply_chat_template(
        smol_messages, chat_template=template, enable_thinking=False,
        add_generation_prompt=False, tokenize=True, return_dict=True,
        return_assistant_tokens_mask=True,
    )
    selected = [i for i, flag in enumerate(batch["assistant_masks"]) if flag]
    return batch["input_ids"], selected

old_ids, old_targets = inspect_labels(before)
new_ids, new_targets = inspect_labels(after)
assert old_ids == new_ids
print(len(new_ids), len(old_targets), new_targets)  # 27 10 [24, 25, 26]
```

这里的计分方式由我们指定。模板能标出哪些位置，不能证明原作者训练时一定照此计算损失。还可以去[模型专题](../../models/smollm#switches)查另一种情况，看看同一份模型配置为什么会有两种缓存行为。

若模板只告诉你助手从第 55 号字符开始，还得把字符位置换成 token 位置。试试[两轮算术对话](../../models/mistral-general-models#template-calendar)，看看一位数字的回答为什么会标出五个字符。

## 正要回答，和已经回答完，是两种输入

训练样本已经有正确回答，因此一般不在它末尾再添加一个待生成的assistant头。推理只有用户问题时，我们往往需要把输入停在“助手现在开始说话”的位置：

回到前面“解释梯度”的例子。这里接着用 Qwen 的 `tokenizer`、`qwen_messages` 和 `encoded`。先检查用户的整句话，再把生成前缀的编号和完整示范的开头逐个对齐。

```python
prompt = tokenizer.apply_chat_template(
    qwen_messages[:1], tokenize=False,
    add_generation_prompt=True, enable_thinking=False,
)
assert prompt.startswith("<|im_start|>user\n解释梯度。<|im_end|>\n")
prefix_ids = tokenizer.encode(prompt, add_special_tokens=False)
assert prefix_ids == encoded["input_ids"][:len(prefix_ids)]
print(repr(prompt))
```

在上述Qwen版本里，它会加assistant头和空think区域，接下来等待模型生成答案。这是模板定义的行为，不是 `enable_thinking=False` 这个名字单独对模型施了某种控制。别的模板可能不读取这个变量。

如果已经准备好半段助手回答，例如 `{"答案": "`，希望模型接着补完，可以使用支持该功能的 `continue_final_message=True`。它与“添加一条新的assistant消息”不同，因此不能同时开 `add_generation_prompt=True`。本章固定的4.57.6接受布尔参数，其他版本的接口应查对应文档。

输出显示只保留答案部分，也不代表训练输入只含答案。日志应能分别查看完整输入ID、回答目标位置和生成后剥离前缀的展示文本。

## 两段独立对话，别在打包时变成一段

为了少浪费padding，可以把短对话拼进同一个长序列。但中间放一个EOT或EOS，并不会自动让后一段看不见前一段。普通因果注意力仍允许向左读。

若要求独立对话相互隔离，可见性可以写成：

$$
A_{ij}=\mathbf1[j\le i]\,\mathbf1[d_i=d_j]\,v_i v_j,
$$

其中 $d_i$ 是位置 $i$ 所属对话的编号；$v_i$ 在该位置是真实 token 时为 1，在 padding 时为 0。loss标签也要检查跨边界的移位，不能让前一段末尾被训练去猜后一段的起始标记，除非这正是设计好的目标。位置编号是否重置，则需和模型的位置编码、训练协议一起确定。[文档打包一章](/zh-cn/course/08-data-pretraining/sequence-packing)有完整的矩阵和依赖检查。

检查隔离是否成功，可以只改第一段对话，观察第二段的logits。如果独立样本设计正确，第二段不应随它改变；再检查第二段loss对第一段输入表示的梯度是否为0。仅仅查看loss变小，看不出这些错误。

## 练习

<details>
<summary>1. 第二轮完全不计分，第一轮只监督乙、不监督EOT，会得到哪些targets？这与原目标相差什么？</summary>

完整序列中只有位置5的标签为7，其他标签全为-100。左移标签后，只有预测位置4的target为7，目标数为1。它训练读到ASSISTANT之后输出乙，没有直接训练“乙之后结束”。如果还保留第二轮的丁和EOT，总目标数变成3；要明确题目选择了哪些轮次，不能仍按原来4个目标归一化。

</details>

<details>
<summary>2. 四个正确概率为0.8、0.5、0.25、0.9。如果漏掉最后一个EOT，新的平均loss是多少？为什么不能据此认定模型变好了？</summary>

原loss为 $-\log(0.8\times0.5\times0.25\times0.9)/4\approx0.601986$。漏掉最后一项后为 $-\log(0.8\times0.5\times0.25)/3\approx0.767528$。这次反而变大，因为删掉的是高概率、低loss的目标。若删除低概率目标则可能变小。两种情况下模型权重都没改变，改变的是评测集合与分母，不能据loss方向判断能力变化。

</details>

<details>
<summary>3. 第一条回答有2个目标，平均loss为1；第二条有8个目标，平均loss为3。按token平均与按回答平均各是多少？</summary>

按token平均为 $(2\times1+8\times3)/(2+8)=2.6$。按回答等权平均为 $(1+3)/2=2$。两者分别让第二条获得80%和50%的总权重。若分成两个微批并累积梯度，要复现token平均，应给两份mean loss乘 $2/10$ 和 $8/10$；直接各乘1/2对应回答等权。这里每个微批只有一条回答，换成更多样本时还要重新统计目标数。

</details>

<details>
<summary>4. PAD和EOT都用编号5。短样本真实长度7，补齐到13；其中位置6是回答结束。应该保留哪些编号5的标签？</summary>

本例短样本是 `[2,3,6,5,4,7,5]`，位置3的5结束用户消息，位置6的5结束回答，补出的6个5在位置7–12。按本章回答监督协议只保留位置6的标签5；位置3虽是真实token，也不是回答目标；7–12是padding。判断需要“是否真实位置”和“是否回答目标”两个条件。按编号把所有5屏蔽，会丢掉位置6。

</details>

<details>
<summary>5. 训练输入含完整的丁，为什么预测乙不算偷看答案？如果把因果mask去掉，只保留回答loss mask呢？</summary>

乙由位置4预测。因果注意力只允许位置4读取0–4，因此输入中位于5的乙和位于11的丁均不可见。回答loss mask只规定哪些输出计分，不限制信息读取。去掉因果mask后，位置4可能直接读到乙；即使只对回答计分，也已经改变了预测任务。可用“改变未来token不影响较早logits”和未来输入梯度为0来检查，不能用loss mask代替这两项。

</details>

<details>
<summary>6. 一个样本打印正常，assistant mask却全0。接下来应检查什么？</summary>

先检查固定模板是否支持当前库的生成区域标记，以及返回的mask长度是否和input_ids一致；再检查截断是否已把回答切掉。对有标注支持的模板，用一条很短、已知答案边界的多轮样本，逐token打印内容、attention_mask、assistant mask和标签。若修改模板，只加入跟踪标签而不改变模型协议，应同时断言修改前后的input_ids一致。确认目标数非零、回答末尾标记符合约定后才能进入训练。不要把全部token的mask改成1来掩盖错误，那会悄悄换成全序列目标。

</details>

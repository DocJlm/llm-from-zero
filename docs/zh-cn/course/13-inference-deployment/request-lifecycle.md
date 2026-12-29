---
id: course-inference-request-lifecycle
title: 发出一个问题以后，模型程序依次做什么
description: 从学习助手的一条消息出发，追踪模板、输入编号、下一token分数、停止条件和流式显示，分清模型计算与外层程序各自负责什么。
kind: course
part: 第十三编 · 推理与端侧部署
order: 1301
prerequisites:
  - id: course-autoregressive-sampling
    title: 从 logits 到一句话：每一步怎样选下一个 token
    link: /zh-cn/course/05-text-language/sampling
  - id: course-chat-templates-labels
    title: 一段对话怎样变成训练样本：角色、模板与回答标签
    link: /zh-cn/course/10-finetuning/chat-templates-and-labels
related:
  - course-inference-prefill-decode
  - course-training-memory-lifecycle
  - course-shared-key-values
goals:
  - 沿同一条请求区分消息、模板文本、输入ID、生成ID与显示文本
  - 解释权重、分词器、模板和生成循环各自负责的工作
  - 写出普通单请求生成每一步的前缀与分数形状
  - 分清评估模式、禁用自动求导和下一token选择策略
  - 正确处理新增预算、EOS、停止字符串与流式解码边界
  - 读取已有逐步轨迹定位问题，不把手写规则表当成语言模型质量结果
sources:
  - title: Transformers Chat templates
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/chat_templating.md
    version: v4.57.6固定提交；全文及apply_chat_template、render_jinja_template完整采用函数
  - title: Transformers Text generation 与 GenerationMixin
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py
    version: v4.57.6；generate、单路_sample及配置/长度/停止准备函数
  - title: Transformers stopping criteria
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/stopping_criteria.py
    version: v4.57.6固定文件全文；EOS、长度和字符串停止
  - title: Transformers streamers
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/streamers.py
    version: v4.57.6；完整TextStreamer与TextIteratorStreamer，未采用异步类
  - title: GPT-2 tokenizer 的字节解码
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/models/gpt2/tokenization_gpt2.py
    version: v4.57.6；初始化和convert_tokens_to_string，不代表所有tokenizer后端
  - title: PyTorch Autograd mechanics
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst
    version: PyTorch2.8；grad modes与evaluation mode，结合固定Module与grad_mode源码
  - title: RFC 3629 — UTF-8, a transformation format of ISO 10646
    url: https://www.rfc-editor.org/rfc/rfc3629
    version: 第3–4节；UTF-8编码和合法字节序列
---

<script setup>
import RequestTrace from '../../../.vitepress/theme/components/RequestTrace.vue'
</script>

# 发出一个问题以后，模型程序依次做什么

我们给中文学习助手发了一条消息：

> 只用一句话解释梯度。

点击发送以后，屏幕可能先等一会儿，再陆续出现文字。这个过程看起来像“模型开始说话”，程序里却经过了几种不同的数据：一份消息列表、一串带格式的文本、一组整数编号、每一步的候选分数，以及最终显示出来的字符串。

如果回答停在半句话，可能是新增token预算用完了。如果每次开头都重复问题，可能只是显示时没有去掉输入前缀。如果出现乱码，也未必是模型“不会中文”，还要检查解码时有没有把一个字的字节拆开。

我们沿这一条请求往前走。主线限定为普通的decoder-only语言模型、一次处理一条请求、每步选一个新token；暂不展开多用户组批、beam search或推测解码。这样能看清每件事到底发生在哪里。

下载[第十三编推理实验包](/labs/inference-experiments/inference-experiments.zip)，从解压后包含 `labs` 的目录运行。Lab23 的逐步采样报告已放入包中，可以逐行检查输入前缀与新增 token。

## 1. 准备好权重，还需要准备什么

模型权重是一大组训练得到的数。给定输入，模型用它们计算下一步的分数。但同一个整数究竟对应哪个文字片段、用户与助手怎样分隔、生成多久结束，都不是“有一份权重”就自动确定的。

| 组成部分 | 在这条请求中负责什么 | 不能由它单独决定什么 |
|---|---|---|
| 模型结构与权重 | 把输入编号及位置等信息变成候选分数 | 不独自定义聊天消息格式，也不负责把结果画到屏幕上 |
| tokenizer，分词器 | 按配套词表把文本转成ID，并把ID序列解码为文本 | 不替我们决定用户与助手消息如何排列 |
| chat template，聊天模板 | 给消息加入模型所需的角色、轮次和回答起点格式 | 不生成回答内容，也不自动执行工具调用 |
| 生成配置与循环 | 准备输入、调用模型、选择下一ID、判断是否继续 | 不把“到长度上限”变成“答案已经完整” |
| 输出与显示程序 | 去掉不需要展示的前缀、解码、缓冲、发送文字 | 不应仅凭文本块数量推断生成了多少token |

它们需要配套。把一种词表换到另一套权重上，即使ID都是合法整数，也可能让同一个编号代表完全不同的东西。模型名字相近、结构一样，不足以证明模板和分词器能够互换。

所以保存一次运行条件时，除了权重版本，还要记录模型配置、tokenizer与模板、生成参数、使用的库版本。这里用Transformers4.57.6和PyTorch2.8的固定实现解释程序行为；具体模型仍要遵守自己的协议。

## 2. 问题先成为一份消息列表

应用可以这样组织刚才的请求：

```python
messages = [
    {"role": "system", "content": "请使用清楚的中文。"},
    {"role": "user", "content": "只用一句话解释梯度。"},
]
```

`role`说明谁在说话，`content`是消息内容。这个列表便于应用维护对话；神经网络实际接收的通常是token编号张量，不是两个Python字典。

接下来，模板把消息排成模型需要的序列。为了先看清结构，可以在纸上用下面的**示意标记**：

```text
〈BOS〉〈SYSTEM〉请使用清楚的中文。〈EOT〉
〈USER〉只用一句话解释梯度。〈EOT〉
〈ASSISTANT〉
```

这些尖括号词是本章的讲解符号，不是某个真实模型的词表，也不是一次程序的实测输出。不同模型可能使用不同控制标记、换行和分隔方式。有些角色名本身是普通文字，有些格式甚至没有单独的助手起始token。

末尾的助手头很关键：它表示“现在轮到助手继续”。如果输入错误地停在用户消息内部，接下来的续写任务就变了。我们不能只检查屏幕上有没有那句中文问题，还要检查问题前后有哪些协议标记。

[聊天模板一章](/zh-cn/course/10-finetuning/chat-templates-and-labels)已经展开了完整的两轮例子和固定Qwen模板。这里沿用它的结论：**模板需要匹配模型使用过的格式，不能只凭看起来整齐来选择。** 本章只追踪推理输入，不重做回答标签和SFT损失的构造。

### 开始新回答，还是继续半段回答

普通提问常用`add_generation_prompt=True`，让模板把输入停在新助手回答的起点。这个参数只是交给模板的变量；模板没有使用它时，它就不会凭空产生一个通用助手头。

另一种情况是我们已经给出半段助手内容，例如希望继续一个JSON字段：

```python
prefill_messages = [
    {"role": "user", "content": "请把答案放进answer字段。"},
    {"role": "assistant", "content": '{"answer": "'},
]
```

此时可以使用配套接口的`continue_final_message=True`，让生成延续最后一条消息。它与“开始一条新助手消息”是不同的选择，因此本版本不允许它与`add_generation_prompt=True`同时开启。模板给了一个开头，也不保证模型一定补成有效JSON；结构正确性仍需检查。

消息里还可能包含工具名称、参数说明或工具返回内容。把这些字段序列化进去，不等于模板或生成循环已经替应用执行了工具。真正调用外部程序，是另外一段控制流程。

## 3. 模板文本怎样变成ID和mask

在这个版本里，`apply_chat_template`先选模板、渲染文本，再根据选项调用tokenizer。假定已经有与权重配套的`tokenizer`，接口写法是：

```python
encoded = tokenizer.apply_chat_template(
    messages,
    tokenize=True,
    add_generation_prompt=True,
    return_dict=True,
    return_tensors="pt",
)
```

这段展示的是对**已加载对象**的调用，不包含下载权重或启动模型的步骤。它使用的是第2节普通提问的`messages`列表；若采用半段助手回答的`prefill_messages`，应改用继续消息的选项。

四个参数解决不同问题：

- `tokenize=True`要求把渲染文本转成编号；设为False则只返回字符串。
- `add_generation_prompt=True`要求模板准备新回答的开头。
- `return_dict=True`要求以字段名返回分词结果，而不是仅返回ID序列。
- `return_tensors="pt"`要求返回PyTorch张量。

因此，不能把默认返回的ID列表当成字典，再对它索引`["input_ids"]`。也不要以为打印过模板字符串，就已经完成了分词。

直接使用`tokenize=True`时，这个实现会在后续分词中设置`add_special_tokens=False`，避免再次添加模板已有的特殊符号。如果先渲染再单独分词，也应按模板协议设置这项；否则有些tokenizer会额外添一个BOS。它不是每个模型都会出现的错误，但一旦出现，真实输入就与打印时想象的输入不同。[固定入口实现](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/tokenization_utils_base.py#L1547-L1722)

### 先用五个编号把形状看清

为了手算，暂时缩成聊天模板一章的十符号词表：BOS为2、USER为3、ASSISTANT为4、EOT为5、甲为6、乙为7。假设用户消息只有“甲”，按那个纸面协议准备新助手回答，可写为：

```text
位置：       0  1  2  3  4
input_ids:  2  3  6  5  4
有效位置：   1  1  1  1  1
```

这与上面的完整中文请求是两个用途不同的例子：前者说明应用收到什么，后者用给定小词表说明数组长什么样。不能把这五个编号当成“只用一句话解释梯度”的真实分词结果。

令$B$为请求数，$P$为模板处理并分词后的输入宽度。此例$B=1,P=5$，所以`input_ids`的shape是$[1,5]$。常见的二维`attention_mask`也为$[1,5]$，这里全为1，表示没有padding。

这个mask中的1不表示“允许看见所有未来位置”。它描述真实输入和补齐格的区别；decoder还要保持模型自己的因果注意力规则。它也不是训练时的loss mask：这次是生成请求，并没有在这一列表中准备一份答案标签来算训练损失。

真实问题里的一个汉字可能对应一枚或多枚token，控制标记和空白也可能占位置。因此$P$必须从实际ID张量的宽度读取，不能用中文字符数代替。传入的是模型可接收的整数ID，不能先把它们改成半精度浮点数来“节省显存”；计算中的浮点精度是另一件事。

## 4. 下一步的分数怎样接成一串输出

输入已经准备好。模型下一步只需回答一个问题：在当前前缀后面，各个词表项分别有多少分？

设词表大小为$V$，第$t$次选择从$t=1$开始。输入ID记为$x_1,\ldots,x_P$，已经选出的新ID记为$y_1,\ldots,y_{t-1}$。当前完整逻辑前缀是：

$$
c_t=(x_1,\ldots,x_P,y_1,\ldots,y_{t-1}).
$$

“逻辑前缀”指这次预测依据哪些token，不承诺程序每次都重新计算全部历史。模型可能复用缓存；这里先把条件关系写清。[下一章](./prefill-and-decode)会按形状拆开首次输入和后续步骤的计算。

模型提供下一位置的原始分数$z_t\in\mathbb R^{B\times V}$。本章$B=1$，就是一行$V$个分数。生成器可能再按配置调整它们，得到：

$$
s_t=G(c_t,z_t).
$$

$G$代表生成分数处理规则。它可能使用温度或过滤候选，也可能读取已有前缀来处理重复项。$z_t$与$s_t$要分开保存和理解，不能把经过人为处理的分数说成模型原样输出。

普通单路生成有两种常见选择：

$$
\begin{aligned}
\text{贪心：}\quad& y_t=\arg\max_v s_{t,v},\\
\text{采样：}\quad& y_t\sim\operatorname{Categorical}(\pi_t),\\
&\pi_{t,v}=\frac{\exp(s_{t,v})}{\sum_u\exp(s_{t,u})}.
\end{aligned}
$$

上式省略了只有一行的batch下标；$u,v$遍历词表编号，$\pi_{t,v}$是处理后的选择概率。贪心选最高分，采样则按概率抽取一项。温度、top-k和top-p的具体次序与边界，回看[从logits到一句话](/zh-cn/course/05-text-language/sampling)即可；这里关心选出ID后程序怎么办。

它把$y_t$接到前缀末尾。于是ID张量宽度从$P+t-1$变成$P+t$，下一步以这个更新后的前缀为条件。新ID是一项选择的结果，并不是一整段答案一次性从模型里取出来。

<details>
<summary>深入一点：完整前缀的长度，不等于本次forward的输入宽度</summary>

普通因果语言模型的输出logits可以写成$[B,L,V]$：$L$是这次返回了分数的序列位置数。生成下一枚token时，固定`_sample`读取的是`outputs.logits[:, -1, :]`，得到$[B,V]$。

第一次前向常要处理整个提示；之后如果正确复用了历史状态，实际送入模型的可能只有尚未处理的新位置。入口还会对支持`logits_to_keep`的模型设置1，避免保留全部提示位置的词表分数。所以不能在每一轮都写死“模型一定返回$[B,P+t-1,V]$”。

固定实现随后将这一小块末位logits复制为FP32再处理，不意味着全部模型权重或全部前向都以FP32运行。shape、缓存复用、计算精度是不同的检查项。[单路循环](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2688-L2878)

</details>

## 5. 在模型外面，还有一圈控制程序

一次普通`generate`调用可以按下面的顺序理解：

1. 读取生成配置，合并本次显式传入的参数，准备输入和相关状态。
2. 调用模型前向，取得下一位置的分数。
3. 按生成规则处理分数，选出新ID。
4. 把新ID追加到序列；若有streamer，把它交给streamer。
5. 检查停止条件；若继续，再准备下一次模型输入。
6. 正常结束时，让streamer处理尚未显示的缓存尾部，再返回结果。

注意第4步在第5步之前。这个先后会影响停止字符串能否已经出现在屏幕上，后面会具体说明。它也提醒我们：**模型给分、程序选择、程序停机、界面显示，是相邻但不同的动作。**

配置也有来源。模型可能带有自己的`generation_config`，而本次调用显式传入的`max_new_tokens`、`do_sample`等参数会参与覆盖。不要只看某个库的默认值，就断言这套权重实际使用什么设置；要查看模型配置与本次覆盖项。[固定配置合并实现](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L1704-L1809)

生成循环没有在这些步骤里调用训练的反向传播和参数更新。它仍需要输入、中间结果以及可能存在的缓存，不能据此认为推理内存只等于权重文件大小。[训练内存生命周期一章](/zh-cn/course/12-training-systems/training-memory-lifecycle)中“对象仍被谁持有”的分析方法，在这里依然有用。

一次函数调用也不是永久的聊天记忆。下一次调用需要哪些历史消息、如何截断、是否显式复用状态，由应用准备；不能只凭上次调用过`generate`，就假设这次的输入自动包含上次对话。

## 6. eval、禁用自动求导和采样，是三只开关

假设同一问题的回答每次略有不同。有人说：“我已经执行`model.eval()`，为什么它还会随机？”要回答这个问题，先分清三个决定。

| 想控制什么 | 常见设置 | 这个设置本身不做什么 |
|---|---|---|
| 有训练/评估分支的层怎样工作 | `model.eval()` | 不关闭自动求导，也不关闭token采样 |
| 普通前向是否为反向自动求导记录计算 | `torch.no_grad()` | 不替我们调用eval，不改变下一token的选择策略 |
| 从下一token候选中选哪一个 | `do_sample`以及相关生成参数 | 不设置模块的训练标志，也不替代禁用自动求导 |

PyTorch2.8中，`eval()`实际调用`train(False)`，将模块及子模块切到评估状态。像Dropout这样区分训练与评估行为的层会据此工作；没有这种分支的层不因这个标志自动换一套算法。**评估模式不是“冻结一切并保证每次答案相同”的命令。**

`no_grad()`则在作用域内关闭普通反向自动求导记录，退出时恢复先前状态。它没有把已有参数永久改成`requires_grad=False`，也没有执行清梯度或更新参数。

本章固定的Transformers `generate`带有`@torch.no_grad()`装饰器，但完整入口没有替调用者执行`model.eval()`。因此推理模式仍要设置正确；如果自己写forward循环，也要明确是否处于禁用梯度记录的作用域。[generate入口](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2233-L2249)

即使前两项都正确，`do_sample=True`时仍会按处理后的分布抽取token。固定种子可以帮助在限定环境下复查随机流程，却不能把不同库版本、设备、并行安排或生成参数都变成同一条件。

<details>
<summary>深入一点：为什么还会看到inference_mode</summary>

PyTorch提供`torch.inference_mode()`，面向不需要自动求导的计算。它除了关闭反向记录，还避免部分view tracking与版本计数开销，并关闭forward-mode AD。代价是其中创建的张量后续参与需要自动求导记录的计算时有额外限制。

因此它不是`no_grad()`可以在任何位置替换的同义词，更不是保证某个模型快多少的测量结果。`no_grad()`也有自己的精确边界：带显式`requires_grad`参数的张量工厂函数是例外；它本身不关闭forward-mode AD。

主线只需记住先确定这段代码是纯推理还是之后还要参与训练，再选择作用域。层的评估行为、自动求导记录和采样策略仍需分别设置。[固定PyTorch说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst#L166-L336)

</details>

## 7. 程序什么时候决定不再继续

选出一个新ID以后，循环要决定是否还有下一步。最常见的三种停止依据是：最新ID属于结束集合、达到长度预算、生成文本完成了某个约定字符串。它们回答的问题不同。

### EOS：这一枚ID表示结束

EOS是end of sequence，序列结束标记。配置中可以有一个或多个EOS编号；本版本的`EosTokenCriteria`检查最新追加的那一个ID是否在这个集合里。

它没有阅读整段答案并判断“解释已经完整”。模型选择EOS，是模型分数与选择策略作用的结果；循环识别这个编号，才决定停止。因此，换了tokenizer或错误配置EOS编号，都可能使停止行为改变。

这里还有两个容易混淆的边界。

第一，输入里出现结束标记，不等于生成之前就停止。聊天模板可能用它结束用户消息或之前的助手消息。普通`_sample`循环不是先扫描整个提示寻找EOS，而是在选出并追加新ID之后检查最新位置。

第二，EOS仍然是一枚生成出来的ID。它计入新增token数，保留在返回序列里；显示时如果使用`skip_special_tokens=True`，并且tokenizer将这个ID认定为特殊token，解码文本会略去它。**看不见EOS，不代表没生成EOS；隐藏EOS也不是让程序停止的原因。**

### 新增预算：最多再选多少枚token

令$M$为`max_new_tokens`，$P$为输入ID宽度。在这里普通decoder-only的`input_ids`路径中，生成器将总长度上限设为：

$$
L_{\max}=P+M.
$$

例如纸面输入有5个ID，新增预算为2，返回序列最多有7个ID。若第一枚新增ID就触发结束，则会更短。预算里的“2”不是两个汉字，也不包含原来的5个输入ID。

达到上限可以留下半句话。循环不需要为了让日志好看，另补一枚从未选择过的EOS；若配置中另外有强制EOS的规则，则要连同那项规则解释。不能从末尾有没有可见句号，就判断答案是否自然结束。

同名参数还可能出现在不同位置：

| 参数用在哪里 | 主要管什么 |
|---|---|
| tokenizer的`max_length`，结合truncation/padding | 输入怎样被截断或补齐 |
| generate的`max_length` | 普通路径下输入加新增序列的总长度上限 |
| generate的`max_new_tokens` | 本次最多新增多少ID |

本版本同时显式设置后两项时，优先使用`max_new_tokens`并给出警告。更清楚的做法是按目的设置参数，而不是让两个不同预算互相打架。允许新增多少，也不等于模型一定能接受输入加输出的全部上下文；模型可用长度仍需核对。[长度准备函数](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L1648-L1702)

### 停止字符串：约定的一段文本出现了

假设应用约定遇到`END`就不再继续。它不是某个必然单独存在的token。为了看清问题，在纸上假定两个词表片段依次对应`E`与`NDmore`。第二个片段到来时，END已经补全，虽然这个片段里还有多出来的more。

这只是说明匹配关系的给定片段，没有声称某个真实tokenizer恰好这样切分。它解释了为什么“把END编码一次，以后只比较最后几个ID”不一定足够：同一段文本可能出现在不同的token边界中。

固定`StopStringCriteria`会结合tokenizer词表预处理，检查停止串如何与最新token及之前的token重叠。因此在generate中使用`stop_strings`时，还需要传入配套的`tokenizer`。实现要识别跨token和最后token超出停止串的情况，而不是只要求某枚ID等于一个结束ID。

**判定停止，不等于删除停止串。** 这项判定返回是否停止，普通循环不会据此从返回的ID序列中剪掉END，也不会自动去掉上例的more。若显示层要求不展示它们，应另有明确的裁剪规则。

<details>
<summary>深入一点：停止串为什么可能跨过提示与回答的边界</summary>

本版本判定器收到的是完整`input_ids`，没有单独的“只从新增部分开始匹配”参数。它要求匹配与最新token重叠，不会仅因很早的历史中存在停止串就无条件停止；但它也没有把输入与新输出截成两个互不相连的区域。

仍以纸面片段为例：若提示末尾留下`E`，第一枚新增片段是`ND`，完整末尾补成了END，匹配可能成立。应用若只想在新增回答内部识别停止串，就不能默认该类已经替它隔离了提示边界。

多个停止条件还可能在同一步成立。例如某枚EOS正好用完新增预算。`StoppingCriteriaList`将条件按请求取逻辑“或”；它本身不替应用定义一个唯一的、具有优先级的停止原因。后面Lab23报告里的`stop_reason`是该实验自己的字段，不是声称Transformers原样返回同名字段。[固定停止实现](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/stopping_criteria.py)

</details>

## 8. 返回了ID，怎样只显示新增回答

普通decoder-only生成返回的序列包含原输入。若直接解码整行，常会看到问题、角色标记和回答一起出现。这未必表示模型又把问题重新生成了一遍。

继续使用已经加载好的单设备`model`与配套`tokenizer`，并采用第3节普通提问得到的`encoded`，一次调用的关键位置可以这样写：

```python
model.eval()
encoded = encoded.to(model.device)
prompt_width = encoded["input_ids"].shape[1]

output_ids = model.generate(
    **encoded,
    max_new_tokens=32,
    do_sample=False,
    num_beams=1,
    num_return_sequences=1,
    return_dict_in_generate=False,
)
answer_ids = output_ids[0, prompt_width:]
answer_text = tokenizer.decode(answer_ids, skip_special_tokens=True)
```

这是解释接口衔接的代码，前提是对象已加载、输入与模型在兼容设备上、当前模型使用这里的普通生成路径。它没有给出虚构的回答，也没有隐含一套多GPU设备放置方案。想先观察完整过程，可以直接阅读下一节的旧报告，不必为本章下载模型。

`return_dict_in_generate=False`让本例明确取得ID张量；如果选择带分数等信息的返回对象，则要从其`sequences`字段取ID。不同返回形式不能混着索引。

这里的切片单位是**ID位置**。`prompt_width`来自输入张量，不是原始问题的字符数。比如一个问题显示10个汉字，加入系统消息、模板标记并分词后可能是另一个长度；用10去切返回ID，会留下部分提示或删掉部分回答。

解码时的`skip_special_tokens`只处理tokenizer认定的特殊ID。它不会把所有看起来像尖括号的普通文本都自动删除，更不会负责识别任意停止字符串。展示规则需要按返回数据的真实类型设置。

## 9. 读取一份已经保存的逐步轨迹

第五编的Lab23已经保存了一份可以逐行查看的生成报告。它使用**人写的条件概率表**和七个词符，没有训练神经语言模型。我们用它看清循环与停止，不用它证明学习助手真的理解梯度。

它的局部词表是：

| ID | 词符 | ID | 词符 |
|---:|---|---:|---|
| 0 | 我 | 4 | 。 |
| 1 | 学 | 5 | 你 |
| 2 | 用 | 6 | `<EOS>` |
| 3 | AI | | |

这个编号与前面聊天模板的十符号纸面词表不同，也与任何真实模型词表无关。这里的`<BOS>`只是手写表的上下文哨兵，没有另占这七项中的编号。

旧报告中，输入“我”并使用贪心选择时，实际保存的轨迹为：

| 选择步，从0编号 | 选出之前的前缀 | 新ID | 新词符 |
|---:|---|---:|---|
| 0 | BOS，我 | 1 | 学 |
| 1 | BOS，我，学 | 3 | AI |
| 2 | BOS，我，学，AI | 4 | 。 |
| 3 | BOS，我，学，AI，。 | 6 | EOS |

所以保存的新增IDs是`[1, 3, 4, 6]`，显示的新增文本是“学AI。”，连同提示显示为“我学AI。”。最后那枚EOS仍然保存在数组中，显示函数将它隐藏。

这份报告还包含两个能对照的旧结果：

| 已保存设置 | 新增IDs | 新增文本 | 实验记录的停止原因 |
|---|---|---|---|
| 贪心，新增上限12 | `[1,3,4,6]` | 学AI。 | eos |
| 贪心，新增上限2 | `[1,3]` | 学AI | max_new_tokens |
| seed7，原分布采样，新增上限12 | `[1,3,4,5,1,3,1,3,0,1,2,3]` | 学AI。你学AI学AI我学用AI | max_new_tokens |

前两行直接说明上限怎样截断生成；第三行说明从同一份手写规则中采样，选择路径也可能与贪心不同。它没有提供真实模型的泛化、质量或速度证据。

### 同一个抽签数，怎么选出了两个词符？ {#request-trace}

先停在第 4 次选择，也就是报告里的 `step=3`。前面已经接出了“我学AI。”。你猜下一枚会是结束符，还是另起一句的“你”？

<RequestTrace />

切到“原分布采样”。手写表给结束符的概率是 0.90，剩下的 0.10 分给前六项。按 ID 从小到大排，前五项一共占 0.07，“你”占接下来的 0.03。报告里的抽签数约为 0.072436，正落在 $[0.07,0.10)$ 里。于是这一步选出 5，下一步的前缀就多了一个“你”。

切到“过滤后采样”。这条记录的温度是 0.8，先保留分数最高的三项及边界并列项，再取累计概率首次达到 0.9 的最短降序前缀。第 4 步只剩结束符，刚才的抽签数落在它的区间里。换成“贪心”，这一步也选结束符，依据是它的原始分数最高，根本没用抽签数。

最后试“只选两枚”。记录到第 2 步就结束了，既没有第 4 步，也没有补过结束符。切换记录时会尽量保留当前步号，超出范围就停在该记录的最后一步。这里回放的是四条现成记录，点按钮不会重新抽样。

### 只读 JSON，不重新生成

在解压后含有 `labs` 的目录，或在文件齐全的仓库根目录，可以用下面的标准库代码查看已有文件。复制到Python中执行时，它只打开JSON并打印选定字段，不导入Lab模块，不抽样，也不写新结果：

```python
from pathlib import Path
import json

report_path = Path("labs/23-language-generation/validation/default/report.json")
report = json.loads(report_path.read_text(encoding="utf-8"))

for name in ("greedy", "truncated", "base"):
    run = report["sampling"][name]
    print(name, run["generated_ids"], run["new_text"], run["stop_reason"])

print("greedy的逐步记录：")
for row in report["sampling"]["greedy"]["trace"]:
    print(row["step"], row["prefix"], row["selected_id"], row["selected_token"])
```

运行目录不对时，可能报`FileNotFoundError`；先确认当前目录下有 `labs/23-language-generation`，或把`report_path`改成这份文件的完整路径。若出现字段错误，先核对是否选到了同一个Lab的报告，不要把别的实验JSON硬套进来。

可以沿一条记录问三个问题：新ID有没有接回下一步前缀？停止步是否仍保留选出的ID？屏幕字符串与ID数组哪里不同？这些关系比只盯着最终一句话更容易暴露位置或显示错误。

## 10. 一枚token，不一定对应屏幕上的一个字

Lab23的每个可见词符都是完整Unicode字符串，所以它能直接拼接“学”“AI”“。”。换成真实tokenizer，就不能把这个性质照搬过去。

以字节级分词的一种可能情况为例。“你”的Unicode码点是U+4F60，UTF-8表示为三个字节：

```text
E4 BD A0
```

假定某种词表把这三个字节分在两个token片段里：先来`E4 BD`，后来`A0`。第一段还不是完整的UTF-8字符，第二段单独也不是。分别解码可能报错或得到替换符；先把所需字节接齐，再解码，才得到“你”。这是根据UTF-8规则构造的纸面拆分，不是声称某个模型实际使用了这两个token。

因此一般不能假定：

$$
D([a,b])=D([a])+D([b]).
$$

这里$D$是tokenizer的解码函数，$a,b$是两个ID。这个等式是需要警惕的错误假设：对ID序列一起解码，不一定等于每枚ID独立解码后拼接。

固定GPT-2慢tokenizer的一个具体做法是：先将token符号恢复成字节，再对整体进行UTF-8解码，默认遇到无效序列采用替换策略。它为“为什么不能逐ID随便拼字符串”提供一个实际实现例子，但不代表所有tokenizer的内部完全相同。[固定解码函数](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/models/gpt2/tokenization_gpt2.py#L292-L296)、[UTF-8规则](https://www.rfc-editor.org/rfc/rfc3629#section-3)

### 把这个字分两次送进解码器

下面可以直接用 Python 标准库运行。第一块到来时把它交给同一个解码器，告诉它后面还有数据。第二块才是真正的末尾。

```python
import codecs

first = bytes.fromhex("E4 BD")
last = bytes.fromhex("A0")
decoder = codecs.getincrementaldecoder("utf-8")()
print(repr(decoder.decode(first, final=False)))
print(repr(decoder.decode(last, final=True)))
print(first.decode("utf-8", "replace") + last.decode("utf-8", "replace"))
```

第一行是空字符串 `''`，第二行是 `'你'`。第三行分别解码，得到两个 Unicode 替换符（U+FFFD）。如果传输在第一块后真的结束，应该让解码器知道已经到末尾。默认的严格模式这时会报告字节不完整。这个例子只处理字节到文字的一步。

### streamer 在做什么

TextStreamer接收生成器送来的ID，把它们暂存在token cache里，再用tokenizer解码这段缓存。固定4.57.6实现采用简单的显示规则：文本以换行结束时冲刷；末尾是其代码列出的CJK码点时发出新增文字；其它时候先发到最后一个空格，结束时再发出剩余部分。

这意味着一次`put`可能暂时没有可显示文字，也可能一下带出好几个字符。它是一个启发式显示策略，不是适用于所有语言的完整词边界判定。这个类还限制batch size为1。

两个名字相近的选项也要分开：

- `skip_prompt=True`让streamer忽略最初送入的整段提示；generate在循环前会先送入一次提示IDs。
- `skip_special_tokens=True`作为解码选项，让tokenizer在显示时略去其认定的特殊ID。

它们都没有替代生成循环的停止条件。streamer的token cache为了得到可显示文本，模型的K/V缓存为了复用计算；两者都叫缓存，保存的对象和目的却不同。

还记得循环先`put`、后检查stop吗？停止字符串可能已经交给streamer；正常结束时，`end()`又会冲刷剩余文字。默认TextStreamer不是隐藏停止串的过滤器。若应用要求完全不显示停止串，需要自己的显示缓冲和裁剪规则，不能假设已经发出去的字符会被自动撤回。

TextIteratorStreamer在这套逻辑上把文本块放到队列，供应用逐块读取。空字符串块不等于EOS；正常结束用独立的停止信号表示。如果生成放在另一个线程，线程异常和取消仍需应用处理，队列的timeout参数本身不会自动转交模型线程的异常。[固定streamer类](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/streamers.py#L27-L230)

### 字节传输又是一层

即使服务端已经拿到完整字符串，它编码后的网络字节也可能分几次到达。每次收到的字节块，不必刚好在一个完整UTF-8码点后结束。接收端需要与传输协议配套的增量文本解码，不能把任意小块都当一份完整文本独立解码。

到这里，至少有三种“进了一点新东西”：模型选了一枚ID、streamer产出一个文本块、连接收到一段字节。记录生成速度或定位乱码时，先说清自己观察的是哪一种。

## 11. 沿着数据排查，不只看最终回答

学习助手出了问题，可以按输入到显示的顺序留下中间证据。无需先保存所有层的巨大激活：模板字符串、输入IDs、有效mask、生成配置、新增IDs及停止/显示记录，已经能回答许多基本问题。

| 看到的现象 | 先检查什么 | 不宜直接下的结论 |
|---|---|---|
| 回答像在继续用户的话 | 模板版本、最后消息的角色、新回答头是否正确 | 模型完全没学会聊天 |
| 开头带着原问题 | 返回是否包含提示、ID切片是否使用真实输入宽度 | 模型一定又生成了一遍问题 |
| 每次回答不同 | 有效do_sample设置、分数处理、随机条件，再查模型模式 | 已eval所以不可能再随机 |
| 突然停在半句 | 新增预算、EOS ID、stop string及同时满足的条件 | 屏幕没显示EOS，所以一定不是EOS |
| 同样的上限却显示不同字数 | 实际新增ID数、词表切分、特殊ID显示规则 | 程序忽略了token预算 |
| 出现替换符或断字 | 是否逐ID独立decode、是否独立解码不完整字节块 | 模型参数已经损坏 |
| 流一段时间没新文字 | 模型是否仍在执行、streamer是否缓冲、是否有异常或等待 | 每个空文本块都代表没有生成token |

如果要进一步做一次真实模型演示，先固定同一份消息、权重/tokenizer/模板版本、生成参数和输出记录。用一条短请求，只观察一次完整生成的输入到输出，再按具体问题增加对照。不要一边换模板、一边换采样设置，最后只比较两段文字。

本章已有报告足以练习读ID、接回前缀和区分停止/显示。它不包含新的模型质量结论，也不把纸面数组与旧概率表包装成服务吞吐测试。

## 12. 练习

### 练习1：一行中文为什么不能直接用字符数切输出

纸面聊天输入IDs为`[2,3,6,5,4]`，新增预算为2。假定循环依次选出`[7,5]`，且5属于本次EOS集合。写出返回ID序列和新增部分。输入中已经有5，为什么没有在生成前结束？如果把预算改为1呢？

<details>
<summary>展开详解</summary>

输入宽度$P=5$。在给定选择下，返回IDs为`[2,3,6,5,4,7,5]`，用ID切片`[5:]`得到`[7,5]`。总长度为$5+2=7$；这里EOS和新增上限恰好在第二步共同满足。

普通循环在追加新ID后检查最新位置，没有因为提示历史里出现5就预先结束。将预算改为1，按同样给定的首步选择只会得到新增`[7]`，随后长度到顶，不应凭空再补5。

这些编号使用十符号纸面词表；不能与Lab23的EOS6混用。切片依据实际输入ID宽度，不依据用户消息显示了几个字；模板标记和分词都会影响输入宽度。

</details>

### 练习2：已经eval，为什么仍可能得到不同回答

有人先执行`model.eval()`，再用`do_sample=True`生成，并断言“eval已经关闭随机性，所以每次必相同”。指出错误。如果把do_sample改为False，能否进一步断言这个过程没有记录反向图？

<details>
<summary>展开详解</summary>

eval切换那些有训练/评估分支的模块，不关闭token选择中的抽样。生成循环仍可以对处理后的分数做softmax，再用随机采样选择ID，所以“已eval”不足以保证同样回答。

do_sample=False在本章普通单路路径中改成贪心选择，但它本身不切换自动求导。固定Transformers generate自带no_grad，是另一个实现条件；若是自写forward循环，要另外检查梯度模式。贪心、eval和no_grad三个事实不能互相推导。

即使固定了这些设置，也不应顺带承诺不同设备、精度、库版本和执行方式得到逐位相同结果。比较时要保留实际条件。

</details>

### 练习3：表面上多出来的BOS从哪里来

模板已经把BOS放进渲染文本。程序先调用`apply_chat_template(tokenize=False)`，再把结果交给一个默认会添加BOS的tokenizer。问题在哪里？另外，怎样让模板继续半段助手回答，而不是开启新助手消息？

<details>
<summary>展开详解</summary>

第二次分词可能额外添一个BOS。渲染字符串本身看起来没问题，真正送入模型的IDs却多了一项。按配套协议，可以直接用`apply_chat_template(tokenize=True)`，或在两段式处理中将分词调用的`add_special_tokens`设为False。前提是模板已经包含该协议需要的特殊符号；不能为了“少一个token”随意删除正常标记。

继续半段助手消息采用`continue_final_message=True`，并不同时开启`add_generation_prompt=True`。前者保留最后消息的续写起点，后者请求一个新助手头。本版本对同时开启明确报错。是否得到合法的最终JSON，仍不是这项输入格式设置单独保证的。

</details>

### 练习4：遇到END，为什么屏幕上仍可能有END

纸面词表片段依次为`E`、`NDmore`，停止串是END。为什么检查一串固定ID不一定够？停止后，能否断言返回结果只剩END以前的文本？若E来自提示末尾呢？

<details>
<summary>展开详解</summary>

第二个片段既补全END，又带有more。停止串可以跨token边界，最后token还可以超出停止串，所以不能只要求一个固定ID后缀等于单独编码END得到的结果。

固定判定器返回是否停止，普通循环没有据此删除IDs；而且新ID会先交给streamer，正常end还会冲刷缓冲尾部。因此不能断言停止串或more已从返回或显示中移除。显示要求需要另外定义。

本实现没有单独接收完成段起点；若提示末尾E与新增ND组成END，并与最新token重叠，也可能命中。若只想在新增文本内部停止，要采用明确隔离输入的协议，不能靠参数名字猜测。

</details>

### 练习5：两个乱码片段相加，为什么补不回一个字

纸面上把“你”的UTF-8字节`E4 BD A0`拆为`E4 BD`与`A0`。两段分别按“错误就替换”的方式解码，再拼接结果，能否恢复原字？这对“每步一枚token，所以每步显示一个字”的说法有什么影响？

<details>
<summary>展开详解</summary>

不能保证恢复。第一段缺少最后一个续接字节，第二段又没有起始字节；分别处理时，错误替换已经失去了原来的字节组合。正确的方法是按解码协议保留尚不完整的部分，凑齐有效字节序列后再得到字符。

token边界不必等于UTF-8码点边界，一枚token也可能覆盖多个字符。因此选了一枚ID，不意味着一定立即得到一个可显示的字。streamer可能暂时输出空串，也可能在一次输出中带出多个字符；流式文本块数不能作为token数量。

这只是编码规则的纸面例子。Lab23各词符都是完整字符串，旧报告没有验证这一字节边界问题；不能用它的直接拼接代码证明真实tokenizer逐ID解码总正确。

</details>

### 练习6：从旧轨迹能证明什么，不能证明什么

Lab23贪心轨迹新增IDs是`[1,3,4,6]`，显示“学AI。”；新增上限2时是`[1,3]`，显示“学AI”。有人据此说：“模型能理解中文，EOS不占生成预算，第二次回答质量更差。”逐项判断，并列出应该保留的调试数据。

<details>
<summary>展开详解</summary>

这份Lab使用手写条件表，没有训练出理解中文的神经模型，所以不能从这几项输出推出语言理解能力。它能展示的是在既定规则下怎样选择、接回前缀和停止。

EOS6确实出现在新增数组里，是第4枚新增ID；显示函数隐藏它，不能因此说它不占预算。上限2使流程在选出1、3后停止，没有再选择4、6。第二次更短是给定预算的直接结果，不能把预算改变当成权重质量退化的证据。

应保留消息与渲染协议、输入IDs/mask、有效生成设置、每步选择前的前缀和选出的ID、停止判定以及显示规则。对于这份旧报告，可以直接检查trace中的prefix、selected_id和selected_token；读取JSON不会生成新的随机轨迹，也不会验证真实模型性能。

</details>

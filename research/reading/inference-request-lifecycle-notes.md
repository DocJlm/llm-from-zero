# 1301：一个问题怎样经过模板、生成器和显示层

状态：本轮有限研究已封版，等待根任务接收。固定 Transformers 4.57.6（`753d61104116eefc8ffc977327b441ee0c8d599f`）和 PyTorch 2.8；这是源读笔记，不是新实验结果或正式章节。来源范围见 reading，具体字节见 sources。

## 1. 从“它为什么只回答半句话”开始

中文学习助手收到“只用一句话解释梯度”。界面等了一会儿，回答却停在半句。排查时不能只问模型好不好：输入是否按这套权重的聊天协议整理？程序允许生成多少个 token？有没有遇到结束 ID 或约定的停止字符串？界面是否把缓存的最后一点文本显示出来？这些是不同环节。

本章适合依次拿出五件实物：消息列表、渲染后的输入、输入 ID、每步新增的 ID、最终显示文本。权重提供参数；tokenizer 管文本与 IDs 的转换；模板给消息加协议结构；生成配置与循环决定怎样继续和何时停止；streamer/应用负责显示。一个模型目录或一个 `generate` 名字并没有把这些角色合并成同一个神经网络。

适用边界先收窄为 decoder-only、单请求、单路 greedy 或 sample，明确 `num_beams=1`、无自定义生成/辅助模型。后续 prefill/decode、KV cache、批处理和服务章再拆系统内部。

## 2. messages 不是直接喂给矩阵的输入

可以先给出原始业务数据：

```python
messages = [
    {"role": "system", "content": "请使用清楚的中文。"},
    {"role": "user", "content": "只用一句话解释梯度。"},
]
```

这是**说明输入结构的文字例子，未调用任何模型**。`role`/`content` 是应用字典里的字段；不是声称矩阵计算直接认识 Python 字典。模型对应模板可能放入特定控制标记、换行及助手消息开头。不能凭个人偏好随便把它改成 `问：...答：...`，也不能把某个家族的标记当通用协议。

用一个明确虚构的纸面模板展示串行化即可，例如 `〈BOS〉〈SYSTEM〉…〈EOT〉〈USER〉…〈EOT〉〈ASSISTANT〉`；其中尖括号词只是讲解标记，不是某真实模型词表或输出。若需实际模板例子，直接复用1002已验证的 Qwen3 revision 与示例，不另编 token 编号。

tokenizer 与权重也必须配套：相同整数在另一套词表里可能代表别的片段，ID 范围相同并不能证明语义匹配。应记录权重/模型配置、tokenizer/模板及生成配置各自版本，而不是只记一个友好的模型名字。本轮没有重新加载那些权重。

固定源码 `apply_chat_template` 1547–1722 的流程：选 `chat_template` → `render_jinja_template` → 如需 tokenize，调用 tokenizer，显式 `add_special_tokens=False`。因此：

- `tokenize=False` 得渲染字符串；默认 `tokenize=True` 得 IDs；要命名字段用 `return_dict=True`，要 PyTorch 张量还需 `return_tensors="pt"`。不能把一个默认返回的 ID 列表当含 `input_ids` 键的字典。
- 两段式“先 render 再 tokenizer”需要按模板协议关闭重复特殊符号。否则可能额外加一次 BOS；1002已验证是“有些 tokenizer 会”，不能写所有模型必发生。
- `add_generation_prompt=True` 只是传给模板的变量，只有模板使用它才有效；不是无条件给每个模型加同一串字。
- `continue_final_message=True` 是继续最后一条消息，与开一条新助手消息互斥。固定实现会标记末段位置再裁掉其后缀；不要教成“从字符串里删掉所有 EOS”。
- `tools` 的字典 schema 是渲染输入；消息中出现工具名/参数或模型生成工具调用格式，并不等于本条生成循环执行了外部工具。完整 agent 执行器不在本章。

[固定模板文档](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/chat_templating.md)；[模板入口](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/tokenization_utils_base.py#L1547-L1722)；[渲染函数](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/utils/chat_template_utils.py#L466-L565)。

## 3. 一个统一的符号约定，串起每步 shape

令 $B$ 为请求数，本章主例 $B=1$；$P$ 为**模板处理及分词之后**的输入宽度（主例无 padding）；$V$ 为词表大小；$M$ 为允许新增的 token 上限。它们都不是汉字个数。输入为 `input_ids`，shape $[B,P]$；若传二维有效位置 mask，shape 也是 $[B,P]$。

第 $t$ 次选择前，$t$ 从1开始，完整逻辑前缀记作

$$
c_t=(x_1,\ldots,x_P,y_1,\ldots,y_{t-1}).
$$

$x_i$ 是输入 ID，$y_i$ 是已选出的新 ID。模型给当前下一位置的原始分数 $z_t\in\mathbb R^{B\times V}$；生成器按配置处理得到 $s_t=G(c_t,z_t)$。这里 $G$ 表示生成分数处理规则，可能读取已有前缀，不能泛称模型“概率本身”。普通单路分支在 `do_sample=False` 时取每行 argmax；`do_sample=True` 时对处理后分数做 softmax，再采样一个 ID。温度/top-k/top-p 的含义链接0505，不重新铺整套推导。

选中 $y_t$ 后，逻辑 ID 数组变成 $[B,P+t]$。固定 `_sample` 用 `outputs.logits[:, -1, :]` 取下一 token 的分数，并复制转成 FP32 后交给 processors。**不要声称每次一定生成 $[B,P+t-1,V]$ 的全部 logits**：`generate` 对支持 `logits_to_keep` 的模型会设为1；cache 与模型输入准备也会改变实际 forward 输入长度。逻辑前缀长度和本次实际送进 forward 的宽度不是同一概念，细节留给1302。

返回 `sequences` 在这里包含输入前缀。若只显示新增部分，用 ID 维度的输入宽度 $P$ 切掉前缀，再解码；不要用原始中文字符串长度去切 IDs，也不要按屏幕上看到的字符数估 token 预算。左 padding 批处理中 $P$ 是共同输入张量宽度，mask 的有效数是另一个量；批处理细讲放后续。

[单路循环](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2688-L2878)；[限制返回 logits 的入口](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2510-L2514)。

## 4. 外层生成器有自己的工作，不能全归给模型 forward

`generate` 完整入口先处理配置、输入、attention mask、长度、cache、processors 与 stopping criteria，再调用对应生成循环。普通循环的关键次序是：

1. 从已有 IDs 和状态准备模型输入。
2. 调用模型 forward，得到输出，更新下步所需状态。
3. 取最后位置 logits，处理分数，选择新 ID。
4. 把 ID 加入序列；如有 streamer，调用 `streamer.put`。
5. 检查各停止条件，更新是否仍未结束；正常退出后调用 `streamer.end`。

这是固定源码次序，不是本次实际运行轨迹。不能把第4/5步调换后声称是该库的真实行为。循环没有训练 loss.backward 或 optimizer.step；也不能据此宣称所有内存都是静态权重，正常推理仍有输入、中间结果及可选缓存。

本版本 `generate` 自带 `@torch.no_grad()`，完整函数没有 `self.eval()`。应用在进入推理流程之前仍需要正确设置模型模式。生成器不因带“generate”名字就自动成为聊天历史数据库；常规一次调用收到什么 IDs，就以这些输入及显式状态为条件，跨请求历史由应用管理。

本章不展开模型加载、远程自定义 generate、beam、分布式同步、编译、KV cache 内部或 HTTP 队列；读取入口中的分支不是验证那些系统。

## 5. 三种停止依据，三个不同问题

### EOS：最新选中的 ID 在不在结束集合中

固定 `EosTokenCriteria` 只检查 `input_ids[:, -1]` 是否属于配置的一个或多个 EOS IDs。它不是查文本是否“像回答完了”，也不是全局搜索历史里的 EOS。输入模板中可能已有消息结束标记；这不意味着调用生成器前会自动停止。本循环从未完成状态开始，每次追加新 ID 后才判定。

EOS 这个新 ID 已计入新增 token 数，仍在返回序列里。`skip_special_tokens=True` 只影响显示；只有当它是 tokenizer 认定的特殊 ID 时，解码才按该选项略过。这个显示选项没有替代 EOS 停止条件。

### max_new_tokens：给循环一个上限

在普通 decoder-only `input_ids` 路径，显式 `max_new_tokens=M` 使 `max_length=P+M`；两者都显式设置时，本版本优先 max_new_tokens 并给警告。达到长度上限不证明自然完成了回答，也不必补出一个 EOS。若另配强制 EOS 等 processors，行为还要按有效配置说明，不能从“末 ID 是 EOS”单独推断唯一停止原因。

不要把 tokenizer 的 `max_length`（padding/truncation 输入用）和 generate 的同名参数混为一个；更不能把 max_new_tokens 写成“输入加回答总共这些 token”或“最多这些汉字”。该上限不是自动解决模型上下文上限；预算、实际可接受上下文、其他停止规则需要分别核对。

### stop_strings：看末 token 与约定文本是否完成匹配

固定接口需把对应 tokenizer 一并传给 generate。StopStringCriteria 先用词表构造匹配表，再从序列末端向前匹配，考虑停止词跨多个 token、最后一枚 token 超出停止词末尾的情形；不是把 stop string 编码成一条 ID 列表再要求尾部完全相等。

纸面示意：停止串设为 `END`，假定某个分词系统给出文本片段 `E` 与 `NDmore`。第二段已补全 END，虽然还有多出的 more，停止判定可以在这一步成立。这只是说明匹配语义的假定片段，**没有声称这些是某个实际 tokenizer 的 token**。停下也不等于自动截掉 END 或 more：完整类只返回布尔判定，循环不据此回写删减 IDs。

该实现收到完整 `input_ids`，不接收“生成部分从哪里开始”的长度参数。它要求匹配与最新 token 重叠，但不是严格隔离输入与完成段的规则；若停止串跨过提示末尾与第一枚新 token 的边界，也可能匹配。应用若要求只匹配新增文本，需另定协议，不能默认本类已做到。

`StoppingCriteriaList` 将条件逐行 OR，实际形状 $[B]$。EOS 与长度可能同一步同时满足；正常返回对象没有由此产生一个统一的唯一 `finish_reason` 字段。Lab23 的 `stop_reason` 是它自己的明示实现，不能假装是 Transformers 原样返回。MaxTime 是循环检查点判定，也不应解释成能中断正在运行 forward 的硬超时；主线无需拓展完整超时服务。

[长度准备](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L1648-L1702)；[停止条件完整源码](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/stopping_criteria.py)。

## 6. 可直接引用的既有 Lab23 记录

这里只读取旧报告，没有调用机制。词表编号是 Lab23 自己的：我0、学1、用2、AI3、句号4、你5、EOS6。BOS 仅为手写条件表上下文哨兵。

| 已保存项 | 提示 | 新 IDs | 显示整段 | 停止记录 |
|---|---|---|---|---|
| greedy | 我 | `[1,3,4,6]` | 我学AI。 | eos |
| greedy、上限2 | 我 | `[1,3]` | 我学AI | max_new_tokens |
| seed7、原分布、上限12 | 我 | `[1,3,4,5,1,3,1,3,0,1,2,3]` | 我学AI。你学AI学AI我学用AI | max_new_tokens |

这组旧结果恰好能讲：最后一句号后仍需要一次选择才能得到 EOS；EOS 占一枚新 ID 但不显示；长度截断可留下半句。它不能证明真实 LM 的语言能力、稳定性、GPU 性能或 UTF-8 流处理。手写词表中的每个可见 token 都是完整 Unicode 字符串，源码可以直接拼接；下面的 byte-level 反例超出其验证范围。

报告身份：`labs/23-language-generation/validation/default/report.json`，SHA `6203a0b2706b46f37becf980df5bfc8d2851591d5ab3e20f78a9d9c50148ee43`。旧记录中 23 checks 和20,000次频率检查不属于本轮执行次数。

## 7. 不要逐 ID 单独 decode 再拼字符串

词表项、Unicode 码点和 UTF-8 byte 是三层。一个词表项可以覆盖多个码点，也可能只给某个码点的一部分字节；它不一定是一个完整中文汉字。

固定 GPT-2 慢 tokenizer 的 `convert_tokens_to_string` 把 token 符号拼接、映回 bytearray，最后统一 UTF-8 decode；初始化的 `errors` 默认为 `replace`。因此一般不能依赖

$$
D([a,b])=D([a])+D([b]).
$$

$D$ 是实际 tokenizer 的解码函数，$a,b$ 是 token IDs；等号是一种**不能普遍成立的假设**，不是本文声称成立的公式。假定一个 byte-level 分词方案把“你”（U+4F60）的 UTF-8 字节 `E4 BD A0` 分成 `E4 BD` 与 `A0` 两段，每段单独解码都不完整；先恢复完整字节序列才能得到“你”。这是按 UTF-8 规则作的纸面例子，未拿任何模型词表声称实际 ID 或切分。

传输又是一层：即使服务器内部已有一个完整字符串，它编码后的网络字节块也不必恰好以完整码点结束。接收方应使用其文本协议适配的增量解码，不要把每次收到的任意 byte 块当独立 UTF-8 文本。这里没有审 HTTP/SSE 实现，不据此给出某个服务框架的 chunk 行为保证。

[固定 GPT-2 解码函数](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/models/gpt2/tokenization_gpt2.py#L292-L296)；[RFC3629 §3–4](https://www.rfc-editor.org/rfc/rfc3629#section-3)。

## 8. TextStreamer 输出的是文本块，不是每步一个字符

在已读版本中，generate 先把完整提示 IDs 送一次 `put`；设置 `skip_prompt=True` 的 TextStreamer 忽略这次传入，之后才处理新 ID。它只支持 batch size 1。

它将新 IDs 累积进 token cache，调用 tokenizer 对整个 cache 解码。若文本以换行结尾就冲刷并清 cache；若最后码点属于代码列出的 CJK 范围，发出新增文本；其他情况只发到最后一个空格，正常 end 时发出剩余缓存。这是启发式显示策略，不是对所有语言完整分词或 Unicode 分段的保证。

由此有四个教学结果：

- 一步可能没有可显示文本，也可能一次输出多个字符；空字符串块不等于 EOS、断网或模型没有前向。
- 解码所需 token cache 与模型 KV cache 作用不同；前者处理文本显示，后者供模型计算复用，不能统称同一缓存。
- `skip_prompt` 和 `skip_special_tokens` 是两项不同开关。前者忽略最初提示那次 put；后者交给 tokenizer 处理特殊 ID，不自动阻止生成。
- `_sample` 先 `put` 再停止检查，`end` 还会发出缓存尾部。默认 streamer 不是“隐藏 stop string”的过滤器。若产品要求不显示停止串，需有独立的显示缓冲/裁剪合同；已经发出的文本不能假定会被这个实现撤回。

TextIteratorStreamer 复用上述解码逻辑，把得到的文本块放到 Queue，正常结束时另放停止哨兵。消费队列等待、生成线程异常、取消请求是另外的应用责任；其 timeout 参数本身不会把生成线程中的异常自动送回消费者。1301无需展开完整线程服务实现，但例子不能把“遍历停住”都说成模型尚未生成。

[完整已采用 streamer 类](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/streamers.py#L27-L230)。

## 9. eval、自动求导、采样：三只独立开关

PyTorch 部分由子代理固定源读，完整接收记录见 `inference-request-lifecycle-pytorch-mode.md`；不假称本主研究者重读其整个源码。

| 要解决的问题 | 开关 | 不随它自动成立的事情 |
|---|---|---|
| 有训练/评估分支的层按哪套规则工作 | `model.eval()` | 不关闭反向图、不永久冻结参数、不保证采样输出相同 |
| 本次普通计算是否为反向自动求导记图 | `torch.no_grad()` | 不调用 eval、不清掉所有已存在梯度、不改变生成策略 |
| 下一枚 token 选最大分数还是随机抽样 | 有效生成配置中的 `do_sample` 等 | 不改变模块训练标志，也不代替禁用 autograd |

PyTorch2.8的 `eval()` 调用 `train(False)`；no_grad 进入时保存当前线程 grad 状态，关闭，退出时恢复。工厂函数显式 requires_grad 的例外和 forward AD 的边界可以放拓展，不能用“所有张量都会永久不求导”的口号代替。

`inference_mode` 是更强限制的纯推理模式，除禁用反向记录外还关闭部分 tracking/forward AD；其中创建的张量后续用于需要 autograd 记录的计算有限制。可提其用途，1301不需要声称它在本项目快多少，更不应把它当 no_grad 的无条件同义词。

固定 Transformers `generate` 的 no_grad 装饰器只解决其中一项；用户自写 forward 循环则需明确作用域。无梯度与 eval 都不会取消 `_sample` 中 `torch.multinomial` 的选择随机性。

## 10. 六个可用于编写练习的问题种子

1. 纸面输入宽度 $P=5$、新增上限 $M=2$。正确总长度预算是7；可因 EOS 更早结束。若输入是1002的小字表 `[2,3,6,5,4]`，其中旧的 EOT5 不会因历史里出现便让 `_sample` 在开始前停止。需注明只有当本次结束配置含5，新生成5时才触发 EOS 规则。
2. 一个新 ID 解码成三字符，另两个新 ID 合起来才成一个字。token预算和屏幕字符数不能相互代换；是假定切分，不是新模型实测。
3. `skip_special_tokens=True` 后看不见 EOS，返回 IDs 仍可包含它；把这项关掉不会自动让循环不停止。
4. paper stop片段 `E`、`NDmore` 对 END 完成匹配；返回 IDs/已发文本不自动截掉停止串和 overhang。
5. 已 eval + no_grad 但 do_sample=True，为什么仍可不同？按三开关分别回答，不追加未运行的确定性试验。
6. 用户只问一行，但返回文本带完整问题与角色标记，应先查 decoder-only 返回前缀、ID切片、模板与解码选项；不先把它诊断为模型“又复述了一次问题”。

以上是研究用途的纸面题材，不是正式六题成稿，也没有新数值/分词器执行。主要输入/输出 shape、长度加法与 UTF-8 说明均可手核，不需为1301另造模型实验。

## 11. 后续写作边界

需要真实模型运行示例时，应先另定已有权重/环境与调用预算；本研究不提供伪造回答或实测延迟。1301可以依靠已验证 Lab23 加源码流程讲透，不必提前运行服务。source中 GPU、量化与部署示例并不自动成为本章操作前提。

官方文档给定的示例输出只作为原文说明，未转载为本书实验。上游文档措辞和当前版本实现有差异时，以固定已读实现、条件与范围表述；尤其不照抄 stopping docstring 的二维布尔形状，不把当前浮动文档当4.57.6。

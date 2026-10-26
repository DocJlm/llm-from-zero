---
{
  "id": "model-seed-oss",
  "title": "Seed-OSS：隐藏宽度、思考预算与输出上限",
  "description": "用固定配置、模板和真实小模型证据，区分查询形状、思考声明与执行上限。",
  "kind": "model",
  "part": "Seed与推理训练",
  "order": 155,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "course-causal-attention",
      "title": "因果注意力",
      "link": "/zh-cn/course/06-transformer/causal-attention"
    }
  ],
  "related": [
    "paper-seed-oss",
    "lab-two-counter",
    "model-seed-thinking",
    "course-inference-kv-cache",
    "course-inference-prefill-decode",
    "model-seed-adaptive",
    "lab-belief-query"
  ],
  "sources": [
    {
      "title": "Seed-OSS官方README与模型卡",
      "url": "https://github.com/ByteDance-Seed/seed-oss/tree/98e12be7c784c46ea98a4f816babb09965899ae0",
      "version": "固定2025-09-15提交；README/模型卡/许可与采用推理示例已读"
    },
    {
      "title": "Seed-OSS-36B-Instruct配置与模板",
      "url": "https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/tree/497f1dca95ebdec98e41d517b9f060ee753c902f",
      "version": "固定HF版本；配置、模板、词表标记与索引核查，未下载上游权重"
    },
    {
      "title": "Transformers v4.57.3 SeedOss实现",
      "url": "https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/seed_oss/modeling_seed_oss.py",
      "version": "采用因果语言模型路径；分类尾部与modular实现不计通读"
    }
  ],
  "family": "Seed",
  "versions": [
    "Seed-OSS-36B-Base",
    "Seed-OSS-36B-Base-woSyn",
    "Seed-OSS-36B-Instruct"
  ]
}
---

# Seed-OSS：隐藏宽度、思考预算与输出上限

## 1. “先想512个词”是谁在执行

请一个人“想一会儿再回答”，与在计时器到点时关掉话筒，是两件事。前者是给回答者的要求，后者由外部程序执行。模型里也有这样的区别，但它数的是token，而不是日常所说的词或汉字。一个汉字可能对应一个或多个token，英文单词也可能被拆开，先见[分词主线](/zh-cn/course/05-text-language/tokenizers-and-bpe)。

Seed-OSS提供`thinking_budget`。它的聊天模板把预算写成提示，要求模型定期反思已用和剩余token；调用生成函数时，另有`max_new_tokens`。理解这两个入口，比只记“支持可控思考”更有用：它让我们知道要检查提示、模型行为，还是实际停止条件。

本页针对2025年8月公开的36B开放系列，采用固定仓库与模型版本。它不是[Seed1.5-Thinking](/zh-cn/models/seed-thinking)的200B混合专家配置，也不能替代后续Seed1.6/1.8/2.x的各自报告。

## 2. 三个版本共享结构，训练经历不同

官方列出Base、Base-woSyn和Instruct。Base用于继续训练和基础能力研究，Instruct是面向指令交互的版本；woSyn专指未加入合成指令数据的基础版本，不能扩写成“完全没用任何合成数据”。三份公开`config.json`字节相同，只说明结构配置相同，不意味着权重和行为相同。

这些版本属于稠密模型，64层，隐藏宽度5120，词表155136，MLP中间宽度27648。模型卡给出超过12万亿预训练token、2024年7月知识截止及以英语为主要优化和评估语言。这些都是来源报告；“知识截止”也不是每条旧事实必然记得、之后事实必然不知道的硬边界。

模型卡说明数据含公开网络材料、采购材料和内部生成材料，但没有公开足以重建全部训练集的逐条清单。不能用这几句话补出精确混合比例、所有去重阈值或完整后训练配方。开放权重、开放结构、完整公开训练过程，仍是不同的透明程度。

## 3. 80个头为什么没有把5120整齐分完

常见教学模型把隐藏向量平均分头，因此容易记住“单头宽度等于隐藏宽度除以头数”。这个等式是某种设计选择，不是注意力的普遍定律。

Seed-OSS显式指定80个查询头、8个键值头，每头128维。输入的一行5120维状态先经查询投影，变成$80\times128=10240$维，再分成80组。键和值各投影为$8\times128=1024$维。每10个查询头共享一组键和值，这就是这里的分组查询注意力。

注意力的80个输出拼回10240维后，输出投影再把它变成5120维，才能与原来的5120维残差相加。按PyTorch的“输出维×输入维”存储约定，查询权重是10240×5120，输出权重是5120×10240。把`head_dim`擅自改成5120/80=64，会改变结构和权重形状。

还有一个读取陷阱：Transformers 4.57.3的`SeedOssConfig()`默认隐藏宽度4096、RoPE基数10000，而该公开检查点的配置是5120和10000000。类的默认值不是检查点身份证，加载时应采用对应版本的配置。注意力计算可接回[因果注意力](/zh-cn/course/06-transformer/causal-attention)。

<SeedOssShapeLab />

## 4. 512K上下文要付哪一笔内存

公开配置的最大位置数为524288，即这里的512K。它与思考预算、单次输出上限都不同：上下文还要容纳输入、历史、工具定义和新输出。分词器配置中约$10^{30}$的`model_max_length`是未设置有限分词上限的哨兵值，不能当作模型能力。

只估一个batch、完整保留所有层键和值、每元素2字节的稠密KV缓存：

$$
M_{KV}=2\times64\times8\times128\times524288\times2
=137438953472\ \mathrm{bytes}=128\ \mathrm{GiB}.
$$

第一个2代表K和V，第二个2是每元素字节数。这是容量算术，不是实际分配测量；它还没算权重、激活、临时工作区、分配器和通信。按公开结构计算，参数为36151104512，若每参数2字节，权重为72302209024字节。此数与权重索引元数据一致，但核索引并不等于下载或运行全部权重。

官方README的RULER表格标的是128K。配置宣称支持512K，不能把128K分数移贴成512K的实测，更不能从长输入能放下推断长距离信息都能用好。缓存的具体作用见[KV cache主线](/zh-cn/course/13-inference-deployment/kv-cache)。

## 5. 一次调用里至少有三本账

第一本账是提示长度。预算指令、工具说明、历史回答与预填标记都在这里。第二本账是实际新生成token；`max_new_tokens`限制这一部分，并包含思考与最终回答。第三本账是思考段的实际长度，必须先定义哪些标记属于思考、预填内容是否排除，再从新生成ID独立计数。

固定模板在预算0时加入跳过思考的要求，并预填一段已关闭的思考标记。因此，完整解码里出现“预算为0”的句子，可能来自输入模板，不是模型这次生成的。反过来，提示中已经关闭思考，也不能证明模型永远不会继续输出思考标签。

预算为正时，模板按档位选择反思间隔。512对应128，513会进入1024档位对应256；大于16384仍使用1024间隔。它并没有把所有输入自动取整为512的倍数。README推荐的预算取值，与模板实际接受什么，应分开说明。缺省和−1表示不加该预算约束，不代表上下文或生成长度无限。

模型写出的“已用129，还剩383”仍是模型文本。只有外部按真实token ID计数，才能知道它是否准确、是否超预算；如果确实需要硬停止，还要明确停在哪里、如何保留回答预算，以及截断是否令格式或答案不完整。

## 6. 曲线、解码与工具示例怎样对齐

官方预算图给出三种任务的不同变化：数学和代码在展示档位中随预算增加而上升，IFEval在相近区间波动。不能把这张作者报告的图改称本书实测，也不能把它推广成“每个任务想得越久越好”。图上的Unlimited是预算条件名，不是实际生成了无限token。

还要对齐解码。README建议的温度和top-p用于采样；固定`inference/generate.py`却显式传入`do_sample=False`，采用贪心路径。仅在配置里保存温度1.1和top-p 0.95，不会自动把`do_sample`改成真。同样的问题、不同解码方式，不能直接当作相同评测条件。

工具示例也有边界：服务器支持一种调用格式，不代表演示客户端实现了完整的多轮工具代理。固定示例解析器只处理首个工具调用；默认工具说明模板把JSON的`number`和`integer`都写成`int`，若字段允许小数，应保留JSON Schema或另做类型核验。这些是所读版本的行为，不能外推为全部推理服务的限制。

## 7. 用小实验把“看起来像”变成可检查的关系

无需加载36B权重，也能做三层检查。先读配置和索引，用纯算术计算形状与容量；再渲染真实聊天模板，保存输入ID、提示长度和预算档位；最后用随机初始化的小型同类结构核对因果遮罩、缓存和生成接口。

例如把残差宽度设为32，查询8头、键值2头、每头8维，查询总宽度就是64。这个小模型仍能演示32→64→32的结构关系，却不拥有36B模型的知识。缓存路径与完整前缀路径的logits一致，是实现机制检查；随机模型答出某个数字，不是数学能力证据。

进一步的[原创双计数器实验](/zh-cn/labs/two-counter)让模型跟踪两个小计数器。外部核验最终数值，另计思考、反思声明、回答和总生成成本。软提示、强制转入答案、直接截断分别作为条件；有多少输出没答完，就在全分母里保留多少失败，不能只挑完整回答比较正确率。

## 8. 阅读检查

<details class="check-question"><summary>1. 5120除以80得64，能用它覆盖配置的128吗？</summary>不能。查询投影可以扩宽，实际是5120→10240→80×128；输出投影再回到5120。修改单头维度会改变结构。</details>

<details class="check-question"><summary>2. 预算0的完整解码里出现思考标记，说明模型违规了吗？</summary>先排除输入预填部分。这个模板主动插入已关闭的思考段，要从新生成ID开始检查模型行为。</details>

<details class="check-question"><summary>3. −1是不是可以无限输出？</summary>不是。它只让模板不加指定思考预算，输出仍受生成上限、EOS、上下文与服务配置影响。</details>

<details class="check-question"><summary>4. 128 GiB能当作运行所需总显存吗？</summary>不能。它只是给定假设下的KV缓存估算，还要另算权重、临时张量、工作区与并发等。</details>

<details class="check-question"><summary>5. woSyn能证明预训练没使用任何合成文本吗？</summary>不能。官方区分的是合成指令数据，不应把限定语删除后扩大结论。</details>

<details class="check-question"><summary>6. 温度写1.1，为什么生成仍可能每次相同？</summary>先检查do_sample；固定演示脚本为False。没有启用采样时，温度数值不构成采样已经生效的证据。</details>

来源：[固定仓库README](https://github.com/ByteDance-Seed/seed-oss/blob/98e12be7c784c46ea98a4f816babb09965899ae0/README.md)、[固定Instruct配置](https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/blob/497f1dca95ebdec98e41d517b9f060ee753c902f/config.json)、[固定聊天模板](https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/blob/497f1dca95ebdec98e41d517b9f060ee753c902f/chat_template.jinja)。进一步逐段核对见[原始资料带读](/zh-cn/papers/seed-oss)。

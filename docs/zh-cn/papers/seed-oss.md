---
{
  "id": "paper-seed-oss",
  "title": "Seed-OSS原始资料带读：从模型卡走到生成入口",
  "description": "逐层核对README、配置、权重索引、聊天模板和生成代码；本篇不是技术论文带读。",
  "kind": "paper",
  "part": "Seed与推理训练",
  "originalTitle": "Seed-OSS Open-Source Models",
  "originalUrl": "https://github.com/ByteDance-Seed/seed-oss/tree/98e12be7c784c46ea98a4f816babb09965899ae0",
  "order": 171,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "model-seed-oss",
      "title": "Seed-OSS模型专题",
      "link": "/zh-cn/models/seed-oss"
    }
  ],
  "related": [
    "model-seed-oss",
    "lab-two-counter",
    "model-seed-thinking",
    "course-inference-kv-cache",
    "course-inference-prefill-decode"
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
  ]
}
---

# Seed-OSS原始资料带读：从模型卡走到生成入口

## 1. 从一条可以被推翻的解释开始

假设有人说：“设置思考预算512，程序就会在第512个思考token处强制停止。”先别急着照抄这句话。把它拆成两个可检查问题：512传给了谁？停止条件由哪一段代码实现？如果它只被填入提示文本，这个解释就还缺少运行时证据。

本篇带读对象是官方模型卡、README和实际采用的源码，不把它们称为一篇技术论文。仓库固定在2025年9月15日的`98e12be7…`；其中的技术报告标记仍是“coming soon”。这只是该快照中的状态，不能据此断言后来或其他入口没有报告。

采用[Instruct固定版本](https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/tree/497f1dca95ebdec98e41d517b9f060ee753c902f)对照，而不是把不断变化的`main`当作永恒配置。模型名、文件摘要、读取范围与执行证据各有作用：下载文件只解决“手里有什么”，还没解决“读了什么”和“证实了什么”。

## 2. 先读模型卡，再判断表格能回答什么

`MODEL_CARD.md`给出三种模型、文本输入输出、512K上下文和训练材料概述。其能力和安全措施属于开发方陈述，不等于公开了所有训练数据和评估记录。语言条目说明主要优化、评测英语，不能因为模型能回答中文就删掉这项范围限制。

README表格还混有不同性质的数值：作者复测、括号中的他方报告、不同工具框架和不同输出预算。SWE-bench中的OpenHands与Agentless条件不同，不能只按同一行的最大数字比较权重本身。缺失格不能填0；某次复测未成功也不是模型必然得0分。

预算图分列IFEval、AIME24和LiveCodeBench V6。数学和代码曲线的上升，与IFEval小幅波动一起看，才能看到任务差异。没有逐题结果、重复实验和方差时，不应自行补出显著性、吞吐量或成本曲线。

## 3. 让配置、权重索引和代码互相约束

三份配置相同，指向同一类结构；权重索引分别列出771个张量名、15个分片。索引文件只是名称到分片的映射，不能检查分片里的全部数值。这里把索引元数据与代码实例化出的形状对照，始终不将它记为权重验证。

按公开配置，令残差宽度$h=5120$，查询总宽度$q=10240$，键值宽度$k=1024$，MLP宽度$m=27648$。每层主要参数量为：

$$
P_{layer}=2hq+2hk+(q+2k)+3hm+2h.
$$

前两项是Q/O与K/V矩阵，括号是Q/K/V偏置，MLP有三个矩阵，末项是两个RMSNorm的可学习缩放。该配置的O投影和MLP没有偏置。再加输入嵌入、独立输出头和最后的归一化：

$$
P=64P_{layer}+2\times155136\times5120+5120
=36151104512.
$$

这里用`meta`设备只构造形状，结果与公式、索引的参数元数据一致，771个名称也一致；36B模型没有进行数值前向。若换成共享输入输出嵌入，或者误用配置类默认值，这个公式和结果就应改变，不能为了凑36B而忽略差异。

## 4. 顺着预算走到Jinja模板

`generate.py`先把`thinking_budget`交给`apply_chat_template`。打开对应`chat_template.jinja`，可以看到档位表、系统提示以及历史消息的拼装。预算值不再是一个抽象名词，而是最终输入字符串中的一部分。

模板缺省取−1；0走单独分支，加入直接回答要求，并在生成起点预填已闭合思考段；正数走带反思间隔的分支。预算513没有被四舍五入成512，而是采用下一档的间隔256。预算大于16384时，间隔仍为1024。这些是版本锁定的程序行为，不是建议读者一定采用的预算。

输入验证也不能想当然。实际渲染检查发现，−2会被写成负预算，布尔值False会走0分支，None和字符串“512”会在比较时抛TypeError。教学包装层应在渲染前限定合法整数，排除布尔值；不要把模板对异常输入的偶然行为当成稳定产品接口。

模板说明了模型被要求怎样做，并没有单独实现逐步生成时的真实计数器。模型自行输出的反思声明要与外部ID计数对比，不能让它自己报数、自己认证通过。

### 预算从 512 改成 513，提示多了几个位置 {#prompt-positions}

试着只问一句“两个计数器从 2 和 4 开始，交换后第一个是多少？”。不加对话历史，也不传工具。把这句话交给同一个[固定模板与分词器](https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/tree/497f1dca95ebdec98e41d517b9f060ee753c902f)，保留生成提示，数一数模型还没开始写答案时，输入里已经有多少个 ID。

| 传给模板的预算 | 提示指定的反思间隔 | 整条输入的 ID 数 |
|---|---:|---:|
| 省略或 −1 | 未指定 | 25 |
| 0 | 跳过思考 | 99 |
| 512 | 128 | 113 |
| 513 | 256 | 113 |
| 1024 | 256 | 115 |

答案是 **0 个**。换成 513 后，提示里的预算和反思间隔都变了，分词后的序列长度却碰巧相同。反过来看，明确指定零预算，比省略预算还多了 74 个输入位置。模板把直接回答的要求和已闭合的思考段都写在了输入里。

如果手里有这版分词器文件，把它们放在 `Seed-OSS-36B-Instruct` 目录里，保留独立的 `chat_template.jinja`，可以只跑下面这段。它不需要 36B 权重。

~~~python
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained(
    "./Seed-OSS-36B-Instruct", local_files_only=True, trust_remote_code=False
)
question = "两个计数器从 2 和 4 开始，交换后第一个是多少？"
messages = [{"role": "user", "content": question}]
inputs = {}
for budget in (-1, 0, 512, 513, 1024):
    ids = tok.apply_chat_template(messages, tokenize=True,
                                  add_generation_prompt=True, thinking_budget=budget)
    inputs[budget] = ids
    print(budget, len(ids))
print(inputs[512] == inputs[513])  # False
~~~

要判断模型实际写了多少，还差一步。把[生成脚本](https://github.com/ByteDance-Seed/seed-oss/blob/98e12be7c784c46ea98a4f816babb09965899ae0/inference/generate.py)里的输入长度记下来，再去生成结果中找这个位置之后的内容。[双计数器的条件核对](/zh-cn/labs/two-counter#policy-on-score)展示了评分时漏掉调用条件的后果。

## 5. 再顺着输出走到生成与解码

同一固定脚本调用`model.generate`时传入`max_new_tokens`、`do_sample=False`和缓存开关，没有将`thinking_budget`作为运行时停止参数交进去。结合模板路径，能证实这个示例中的预算控制来自提示与模型行为；它没有展示另一个独立的“思考长度硬截断器”。

输出解码还容易混入提示。因果语言模型的生成结果包含输入前缀，先按输入ID长度切出新增ID，再统计或展示完成部分。不要用“完整字符串字符数减提示字符数”代替token计数，分词与空白处理会让这类方法失真。

真实分词器里，BOS、PAD、EOS被标为特殊token；思考、预算反思和工具调用标签则没有这个特殊标记。实际`skip_special_tokens=True`会删前三者，却保留后面标签。某个标签看起来特殊，不代表它的分词器元数据也标为special。

小型随机模型验证了这些接口的另一层含义：输入6个ID，限制最多新增4个，在未提前EOS的这次检查中输出共10个；缓存和无缓存得到同一段新增ID。它检查的是长度口径和实现关系，不是Seed-OSS完成题目的质量。

## 6. 小结构能检验什么，不能检验什么

把同一类结构缩到2层、残差32、查询8头、键值2头、每头8维、词表64，得到26976个随机参数。这样仍保留“查询宽度大于残差宽度”和分组键值，足以检验投影形状。

实际CPU检查中，全前缀与先缓存5个ID再补第6个的末位logits最大绝对差为约$3.7\times10^{-8}$。改变最后一个输入ID，不影响前五个位置的logits；缓存与无缓存的贪心生成也一致。再做一次有标签的反向，确认参与参数的梯度有限，没有进行优化器更新。

这些结果不能说明36B模型在512K输入下的正确率、显存峰值或吞吐。它们分别支持小结构的缓存一致性、因果遮罩和可微路径；要验证长上下文能力，仍需对应权重、固定任务和真正长输入。把机制测试称为能力复现，会跨过证据范围。

## 7. 处理示例中的工程边界

固定客户端演示中的`--use_cache`使用`argparse`的`type=bool`。字符串`False`本身非空，转换后仍为真，不能用这条命令行写法证明缓存已经关闭。应使用明确的布尔开关，或在包装层解析和验证允许值。

工具路径也要读到执行点。模型卡上的工具能力、vLLM服务器解析、模板表达、客户端多轮调度是不同层。固定演示解析器仅处理首个调用；本书用两个无副作用的本地假调用核对了这一点，没有联系外部天气服务。默认工具说明还把小数类型写成int，使用JSON Schema模板可保留number，但后续应用仍需验证参数。

因此，教学实验要锁住实际输入、解码参数、输出ID与独立评分。改了提示或解析器，就记录新版本；解析失败、截断和缺失回答仍在分母中。一个更长、更像推理的文本，不能替代最终答案的可核验性。接着可做[双计数器实验](/zh-cn/labs/two-counter)，把声明预算与执行预算分开比较。

可继续在[实验页的逐token交互](/zh-cn/labs/two-counter#_2-同一份输出-要记三本账)区分预填、生成、强制，以及只存在于模型文本中的自报。实验页同时保留真实短模型各条件0/16的结果。

## 8. 阅读检查

<details class="check-question"><summary>1. 下载全部JSON就算读完技术报告了吗？</summary>不算。JSON配置、索引、模型卡和论文是不同材料；索引结构核验也不能冒充权重或正文通读。</details>

<details class="check-question"><summary>2. 为什么公式中词表乘隐藏宽度要算两次？</summary>该检查点输入嵌入与输出头不共享权重。若配置开启共享，必须重新核参数表，不能照搬两次。</details>

<details class="check-question"><summary>3. 513对应间隔256，说明预算被改成1024了吗？</summary>没有。模板保留预算513，只从档位表选了256的反思间隔，预算与间隔不是同一个量。</details>

<details class="check-question"><summary>4. 为什么思考标签没被skip_special_tokens删除？</summary>这些ID在该分词器中special为False。删除行为取决于配置，不取决于标签是否带尖括号。</details>

<details class="check-question"><summary>5. 缓存数值一致能证明长上下文能力吗？</summary>不能。它只支持该小型结构、短输入和已检查精度条件下的路径一致；能力要另用对应权重与任务测试。</details>

<details class="check-question"><summary>6. 工具列表允许多个调用，客户端就一定执行全部吗？</summary>不一定。要继续读解析和执行代码；这里的演示只处理首个调用，不能据此宣布多轮代理已完成。</details>

来源：[固定MODEL_CARD](https://github.com/ByteDance-Seed/seed-oss/blob/98e12be7c784c46ea98a4f816babb09965899ae0/MODEL_CARD.md)、[固定生成脚本](https://github.com/ByteDance-Seed/seed-oss/blob/98e12be7c784c46ea98a4f816babb09965899ae0/inference/generate.py)、[Transformers 4.57.3结构实现](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/seed_oss/modeling_seed_oss.py)。与[模型专题](/zh-cn/models/seed-oss)、[预填与解码主线](/zh-cn/course/13-inference-deployment/prefill-and-decode)交叉阅读。

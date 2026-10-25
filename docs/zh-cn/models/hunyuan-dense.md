---
{
  "id": "model-hunyuan-dense",
  "title": "混元 Dense：同样叫7B，怎样确认拿到的是哪一个模型",
  "description": "从0124到七月Dense，检查版本身份、显式头维、缓存和模板模式。",
  "kind": "model",
  "part": "稀疏专家与长上下文",
  "order": 141,
  "sourceChecked": "2026-10-24",
  "prerequisites": [
    {
      "id": "course-mixture-of-experts",
      "title": "MoE路由、容量与参数账",
      "link": "/zh-cn/course/09-modern-architectures/mixture-of-experts"
    },
    {
      "id": "course-causal-attention",
      "title": "因果注意力与历史缓存",
      "link": "/zh-cn/course/06-transformer/causal-attention"
    }
  ],
  "related": [
    "model-hunyuan-a13b",
    "paper-hunyuan-a13b",
    "lab-mode-boundaries",
    "model-hunyuan-large",
    "model-hunyuan-mt",
    "paper-hy-mt15"
  ],
  "sources": [
    {
      "title": "0124固定发布仓库",
      "url": "https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-7B-0124/tree/e79ba85e925e2d6ee7c8ffe4ca3228979af37645",
      "version": "一月发布与后续修改分开；未下载原模型权重"
    },
    {
      "title": "七月Dense固定发布仓库",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan-7B/tree/49c25a00ec7e9cd57b9914408eecad9754c77462",
      "version": "采用README、模板、分词与语言代码；14个当前/历史配置独立固定"
    },
    {
      "title": "A13B固定技术报告与源码",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan-A13B/tree/2798f3c8b6a69e0ce93950b0d2417203cf950fa0",
      "version": "GitHub报告14页全文/6原页；采用源码通读与已读基底差异映射"
    },
    {
      "title": "A13B arXiv v1",
      "url": "https://arxiv.org/abs/2609.27284v1",
      "version": "14页与GitHub版对齐，实际读全部10差异块及2原页；不重复计全文"
    },
    {
      "title": "Transformers 4.57.3原生混元实现",
      "url": "https://github.com/huggingface/transformers/tree/v4.57.3/src/transformers/models",
      "version": "采用hunyuan_v1_dense/hunyuan_v1_moe代码与相关位置/分词接口；非完整框架通读"
    }
  ],
  "family": "Hunyuan",
  "versions": [
    "Dense 0124",
    "Dense 2025-07"
  ],
  "navTitle": "混元Dense版本与模式"
}
---

# 混元 Dense：同样叫7B，怎样确认拿到的是哪一个模型

先读[MoE主线](/zh-cn/course/09-modern-architectures/mixture-of-experts)与[因果注意力](/zh-cn/course/06-transformer/causal-attention)。本组互链：[Dense版本](/zh-cn/models/hunyuan-dense)、[A13B专题](/zh-cn/models/hunyuan-a13b)、[原文带读](/zh-cn/papers/hunyuan-a13b)、[Lab146](/zh-cn/labs/mode-boundaries)。



## 1. 先把“7B”换成一张完整的身份卡

假设两份文件都写着“7B聊天模型”。一份来自一月，一份来自七月；目录里的配置后来又被更新。仅凭这个短名字，无法知道训练数据、回答格式、词表或者默认生成方式是否相同。

混元提供了一个实际例子。2025年1月24日发布的`Hunyuan-7B-Pretrain-0124`与`Hunyuan-7B-Instruct-0124`是一条早期Dense路线。2025年7月30日的另一条路线同时发布0.5B、1.8B、4B、7B的预训练与指令版本，说明其训练策略与A13B相近。它们不能合并成“同一个7B换了名字”。

身份卡至少写清仓库、检查点名称、commit、预训练/指令用途、配置及分词文件校验值。`0124`这个名字仍不保证目录永远保持一月状态：其指令仓库七月更新过配置、生成设置和权重文件。本次另取发布当天最后一个commit，对照当前版本；没有下载权重，因此不声称两次上传的张量等价。

早期两份历史配置都使用`HunYuanForCausalLM`、129024个嵌入槽、4096的`max_position_embeddings`；当前0124指令配置已写成`HunYuanDenseV1ForCausalLM`、128167槽和32768的位置字段。架构名称变化可能涉及兼容实现，槽数变化还要核权重及分词器。不能把更新后的字段倒填为首发当天的事实。

## 2. 小模型的注意力头，不一定能由除法推出来

常见入门例子把隐藏宽度H均分成q个查询头，于是每头d=H/q。但一个线性投影也可以把H维输入先映射成q×d维，随后再分头，最后投影回H维。q×d不必等于H。

| 2025年七月Dense形状 | 层数 | 隐藏宽度H | Q头数 | KV头数 | 明示头维d | Q投影输出宽度 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5B | 24 | 1024 | 16 | 8 | 128 | 2048 |
| 1.8B | 32 | 2048 | 16 | 4 | 128 | 2048 |
| 4B | 36 | 3072 | 32 | 8 | 128 | 4096 |
| 7B | 32 | 4096 | 32 | 8 | 128 | 4096 |

0.5B若误用1024÷16，会得到64，把头维和一部分存储估算减半。4B也不能直接用3072÷32=96。所检查的Transformers4.57.3注意力构造使用`head_dim`，Q投影输出q×d，K/V输出KV头数×d，输出投影再回到H。随机小配置H=24、q=4、d=8实际得到32维Q投影，两条注意力路径都通过形状与缓存检查。配置构造的默认head_dim却是None，不能把“属性存在但为空”当成自动回退；省略它会在该版本构造时出错。公开检查点明确填写128，这个默认值问题不等于这些检查点无法加载。

这些是Dense模型，每层使用自己的前馈网络；不能因配置里还残留某些MoE或CLA字段，就把它们说成稀疏专家。当前这组配置的`use_cla`都为false，`cla_share_factor=2`单独存在并不表示已启用跨层共享。

<HeadGeometryLab />

## 3. 参数小了，历史缓存为什么仍然大 {#position-boundary}

处理同样的历史长度时，KV由层数、KV头数、头维、批量和精度决定。逐层存储的公式是：

$$
M_{\mathrm{KV}}=2BTLh_{\mathrm{KV}}ds.
$$

B为同时处理的序列数，T为历史词元数，L为层数，s为每个数的字节数；2来自键和值。把B=1、T=262144、BF16的s=2代入上表，四个尺寸分别得到24、16、36、32GiB。

因此这个条件下0.5B的KV反而多于1.8B，4B也多于7B。它不说明小模型“不省内存”，而是提醒我们把权重和缓存分开算：0.5B的名义BF16权重约1GB十进制，历史缓存却可能是另一项主要开销。

这些数没有实际分配张量，也不证明相应加载器能在此长度运行。7B指令配置的位置字段为32768，tokenizer的长度字段为262144；早期tokenizer甚至写1048576。还要追踪RoPE的alpha、实现如何处理超过初始缓存的位置、推理引擎长度限制和实际长文测试。三个字段或宣传长度不相同，不能挑最大的那个直接承诺能力。

这里还有一个实际实现边界。原生实现先用alpha改变底数；当位置超过配置字段M后，通用更新器改用factor与当前长度t：

$$
b_{\mathrm{init}}=\theta\alpha^{d/(d-2)},\qquad
b_{\mathrm{grow}}=\theta\left(ft/M-(f-1)\right)^{d/(d-2)}.
$$

公开配置同时有alpha=1000与factor=1。这两个式子并非同一规则：用M=4、处理到第5个位置的随机小模型，整段计算与逐步缓存计算的最大logit差约0.00582，超过此前普通路径约十亿分之一至千万分之一的舍入尺度。这里实测的是短配置的实现行为，不是原模型256K效果。旧缓存中的键已经按旧频率旋转，更新频率不会自动重写它们。Lab146先用固定位置规则；扩展长度时另写明确迁移或重建合同。

## 4. 快慢模式先改变了什么

七月Dense路线提供快慢模式。读者可以把它先理解为两种可观察的输出安排：一种直接给简短答案，另一种在答案前生成更多中间文字。它没有因此变成两套权重，也不保证更长的文字就是正确的推理。

文档给出两种控制方式：消息中写`/no_think`或`/think`，以及向模板传`enable_thinking=False`。二者必须分开检查：前者是输入文字，需要模型学会遵循；后者是否改变实际输入，首先由模板代码决定。

本次固定的0.5B、1.8B、4B模板在关闭思考参数时，会追加一个已经闭合的空`think`块；当前7B预训练模板也这样处理。但当前7B指令模板不引用这个参数，纯模板渲染结果在true/false下相同。不能据此断言模型一定如何回答；它至少说明不能只凭参数名字，就认定传入模型的文本改变了。

模板还可能改变对话历史。部分模板只保留先前assistant的`answer`部分，却用字符串的`strip('</answer>')`去除结束标记。`strip`把参数当字符集合，不是完整后缀：原创检查中，先前答案`sea`被整个削掉。数值答案碰巧没变，不能证明任意自然语言答案都安全。

## 5. 解析答案时，别把题目中的示例当成模型回答

假设用户问题里引用了`<answer>999</answer>`，模型真正新生成的是`<answer>5</answer>`。若对“输入加输出的全部解码文本”搜索第一个答案标签，程序会取到999，即使模型的新回答其实是5。

可靠流程先按输入token长度切出新生成部分，再按明确协议解析。若生成前缀已由模板预填了空think块，解析器可以接收这段可信前缀作为独立状态，不能把整个用户输入重新拼进去。缺少结束标签、同级答案出现两次、嵌套标记和尾随垃圾分别记失败。

文档中的代码也需要这种检查。七月7B中文版首个Transformers例子缺少一个逗号，后续还引用了未定义的`text`，而上文保存的是`tokenized_chat`。本书对这段示例只做原样及两处局部修订后的编译检查，没有执行其权重加载。复制成功、语法通过、模型能生成、答案解析正确，是四个不同的验收层次。

训练也有类似边界。官方finetune脚本按assistant标记和EOS出现位置配对设置标签。用真实小Dense和7B分词器，把角色标记作为用户引用文字放进输入，两种情况下都把一部分用户段计入了答案损失；截到一个词元还会留下零监督目标。应从结构化消息的角色与边界建立监督范围，先确认至少一个有效目标，不能仅扫描标记ID。

0.5B、1.8B、4B三个独立仓库的中文README目前同字节，部分部署段仍指向A13B目录和镜像。因此源码仓库名称也不能替代核对实际命令里的模型路径；不能把其中“大模型两卡部署”的说明当作0.5B的最低硬件需求。

下面把题面的引用、程序预填和新输出分开。拖动输出词元数，观察“有一个9”和“可接受的答案”何时不同。

<ModeBoundaryLab />

## 6. 看尺寸成绩时，保留不单调的行

发布表给出从0.5B到7B的成绩，但并不是每一行都随参数量增加。指令版GPQA-Diamond的4B为61.1，7B为60.1；LongBench-v2的4B为44.1，7B为43.0。预训练版EvalPlus的4B为67.76，7B为66.96。这里应保留原表和评测口径，不用“更大必然更好”替作者改表。

量化也不是一个无损开关。中文版表中，0.5B在DROP的BF16值为52.8，Int4 AWQ为48.9；部分其他尺寸和任务相近或略升。没有逐题结果、重复采样和误差区间时，不能把小幅升降都解释为量化本身产生了某种能力。

早期0124与七月表的模式、提示、裁判和训练数据可能不同。可以记录同一指标名字下的发布值，不能据此制造一个只改变“模型版本”的控制实验。尤其不要把慢模式的更高分与快模式的低输出预算直接拼成速度和准确率同时提升的结论。

## 7. 把版本、格式与预算放进同一个实验

Lab146使用原创整数世界，为同一个问题生成直接答案和可逐步核对的演算记录。先固定问题划分，再比较两种输出模式；把答案正确、演算正确、格式闭合、输出长度和预算耗尽分别评分。

小模型显式允许q×d与H不同，保存词表、模式、模板、数据和检查点身份。模式控制改变输入以后，还要实际检查模型是否遵循；模板检查本身不会获得模型能力分数。数据生成程序给出的演算记录是教学答案，不会冒充模型实测输出。

另一个身份差异在词表。六份小Dense JSON同字节，有120818个ID；7B指令与A13B指令JSON同字节，有128166个ID；旧HYTokenizer对相同127957个普通词条增加210个特殊符号，得到128167个ID。普通词表相同不表示所有特殊ID相同。当前7B预训练元数据引用的tokenization_hy.py未在固定文件清单中，离线加载会报缺文件；不能随便拿另一版适配器替它填空。

这一设计接续[MoE主线](/zh-cn/course/09-modern-architectures/mixture-of-experts)、[混元Large](/zh-cn/models/hunyuan-large)和[Lab145](/zh-cn/labs/expert-cache)。Large的缓存共享与A13B的多专家激活有各自规则，不能把整个家族简化成一个参数大小滑块。

## 8. 六个自查问题

<details><summary>1. 文件夹带0124，就能代表一月首发状态吗？</summary>
不能。目录可能后来更新。应固定发布日commit，并将当前版本另外记录；没有比较权重张量时，不宣称二者等价。
</details>

<details><summary>2. 隐藏宽度1024、16个头，每头一定64维吗？</summary>
不一定。这个0.5B配置明示128维，Q投影先得到2048维，再分16头，最终投影回1024维。
</details>

<details><summary>3. 0.5B一定比1.8B少存KV吗？</summary>
不是只看参数总数。当前形状在相同长度/批量/精度下分别为24与16GiB的256K外推值，层数和KV头数起作用。
</details>

<details><summary>4. 传enable_thinking=False，是否证明快模式已生效？</summary>
先看模板是否读取它，再检查模型输出。本次部分模板完全忽略该参数，另一些只是追加空块；两种情况都不能代替生成验证。
</details>

<details><summary>5. 字符串strip为何不能当作删除一个结束标签？</summary>
它会从两端反复删除属于给定字符集合的字符。`sea`中的字符都在集合中，可以被删空；应使用精确后缀处理或有结构的解析器。
</details>

<details><summary>6. 在完整解码文本中取第一个答案标签有什么风险？</summary>
标签可能来自用户输入或历史对话。先分离新生成token，再处理可信预填前缀与完整协议，拒绝歧义和截断。
</details>

来源：[0124固定发布仓库](https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-7B-0124/tree/e79ba85e925e2d6ee7c8ffe4ca3228979af37645)、[七月Dense固定仓库](https://github.com/Tencent-Hunyuan/Hunyuan-7B/tree/49c25a00ec7e9cd57b9914408eecad9754c77462)。[14份固定身份与形状](/labs/146-mode-boundaries/source-contracts.json)记录各HF revision与配置校验值。模板渲染检查只比较字符串；后续真实分词与随机小模型诊断另有独立范围。


配套实验：[Lab146](/zh-cn/labs/mode-boundaries)与[完整训练设计](/zh-cn/labs/mode-boundaries#full-design)。当前原创模型732544参数，最长连续6更新；6题两模式共12请求，143生成词元，正确与可解析均0。训练6与2+4恢复、生成中途恢复、独立评分及读文件隔离各有实际证据，不能将短检查当完整训练或原模型成绩。

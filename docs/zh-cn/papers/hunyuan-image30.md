---
{
  "id": "paper-hunyuan-image30",
  "title": "读HunyuanImage 3.0：文字与图像共用主干后，哪些规则仍不同",
  "description": "逐项分开连续图像目标、文字预测、多图掩码、二维位置和缓存。",
  "kind": "paper",
  "part": "图像生成与条件编辑",
  "order": 154,
  "sourceChecked": "2026-10-24",
  "prerequisites": [
    {
      "id": "course-unified-multimodal",
      "title": "理解和生成，究竟共享了什么",
      "link": "/zh-cn/course/16-multimodal/unified-multimodal"
    }
  ],
  "related": [
    "model-hunyuan-image",
    "paper-hunyuan-dit",
    "lab-preserve-edits",
    "course-image-diffusion",
    "course-latent-image-generation",
    "course-diffusion-transformer",
    "course-flow-matching"
  ],
  "sources": [
    {
      "title": "HunyuanDiT报告v1",
      "url": "https://arxiv.org/abs/2405.08748v1",
      "version": "2024年25页报告；与仓库v1.2分开"
    },
    {
      "title": "HunyuanDiT固定源码",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanDiT/tree/bf37693476a86e281006173ddd364debbb3c3624",
      "version": "按采用范围核文本、注意力、位置与预测目标"
    },
    {
      "title": "HunyuanImage 2.1固定源码",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanImage-2.1/tree/307df8801d176740dafb67b2872c831cb9362cf9",
      "version": "基础与细化VAE、输入重排、文字及采样"
    },
    {
      "title": "HunyuanImage 3.0报告v3",
      "url": "https://arxiv.org/abs/2509.23951v3",
      "version": "2026-06-26修订，17页"
    },
    {
      "title": "HunyuanImage 3.0固定源码",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanImage-3.0/tree/6e9113a692a27a0751d82aba3b2015a876646c03",
      "version": "主干、位置、打包、采样；可选Taylor缓存未采用"
    }
  ],
  "originalTitle": "HunyuanImage 3.0 Technical Report",
  "originalUrl": "https://arxiv.org/abs/2509.23951v3"
}
---

# 读HunyuanImage 3.0：文字与图像共用主干后，哪些规则仍不同


## 1. 先读图，再按要求画另一张

设输入是一张原创示意图：两行格子，上排两个蓝圆，下排一个红方块。用户要求“把红方块换成绿三角形，其他对象和位置不变，再在底部写上‘改好啦’。”

系统需要读懂条件图、理解替换要求、保留其余位置，还要生成新的视觉内容。它可以先用文字规划，再生成图像，但“先说对”不代表“最后画对”。文字计划、潜变量采样和最终像素都值得保留与检查。

报告尝试把文字、视觉理解和图像生成放在同一Transformer主干上。理解“统一”最好的入口，不是从参数榜单开始，而是逐一问：每种输入怎么编码，每种输出预测什么，哪些位置可以互相注意。

## 2. 图像有两条输入路径，输出不是一串颜色词

理解图像时，ViT提供视觉语义特征，VAE提供连续潜表示。生成时，主干预测潜变量空间里的连续更新方向，采样完成后再解码成像素。两条输入路径共同服务理解，不意味着生成端要逐个输出ViT特征。

文字仍使用下一token预测。假设计划里先写“上排保持两个蓝圆”，每一步选择一个离散文字token；图像端则需要更新一组实数。把这两种位置装进一个序列，是组织计算的方法，不会自动把实数目标变成词表分类。

报告使用A13B MoE骨干：64个路由专家，每次选8个，并有共享专家。某个token只激活部分专家，是节省计算的机制；所有专家组成的检查点仍有自己的存储成本。

理解配置还要跟到调用处。当前MoE的两条执行分支都选择`easy`路由，直接保留所选专家；另一个带容量限制的路由函数虽然存在，却不是这两处实际调用的函数。因此配置或README里出现`moe_drop_tokens`，不能单凭这个字段就宣称当前推理丢弃了超容量token。这个结论只针对固定源码的调用路径。见[主干与路由](https://github.com/Tencent-Hunyuan/HunyuanImage-3.0/blob/6e9113a692a27a0751d82aba3b2015a876646c03/hunyuan_image_3/modeling_hunyuan_image_3.py)。

## 3. 训练为什么要在旧图像位置挖洞

看一个简化序列：T0、G1、C1、T1、G2。T是文字，G是正在学习生成的加噪图像槽，C是干净条件图。G1的噪声时间和G2可能不同。

如果G2可以随意读取G1，它读到的是训练时构造的某个加噪状态，而不是稳定的已完成图像。报告的掩码使较早的Gen对后续查询不可见；供后续使用的图像信息放在独立的Cond表示中。推理时，同一阶段只处理当前生成图，完成后可作为后续条件。

下面是本书为解释这个原则画的块级玩具掩码。1表示允许读取列，0表示禁止；省略控制token、padding、具体Cond内部掩码和实际缓存布局。

| 查询 \ 键 | T0 | G1 | C1 | T1 | G2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| T0 | 1 | 0 | 0 | 0 | 0 |
| G1 | 1 | 1 | 0 | 0 | 0 |
| C1 | 1 | 0 | 1 | 0 | 0 |
| T1 | 1 | 0 | 1 | 1 | 0 |
| G2 | 1 | 0 | 1 | 1 | 1 |

这个表帮助我们找到“旧Gen列里的洞”。它不是从作者程序导出的完整mask。当前训练forward接收外部掩码；生成辅助函数建立因果掩码，再打开指定图像区间内部的方块。后一个函数不实现上表的多Gen训练规则，二者必须分别讲。干净条件图的VAE时间取0，ViT与VAE特征有各自区间，联合双向区间还可以包含二者之间的分隔标记。

实际打包方法可以缩小后检查。我们的固定夹具共有27个位置：前19个是文字、条件图和生成边界等前缀；19、20、21号是当前时间、引导强度和下一时间，22至25号是4个生成图像位置，26号是结束标记。首步计算全序列；后续只选19至25号这7行查询，但它们仍读取掩码允许的完整键序列。小注意力层中，这7行的缓存计算与全序列重算一致，前缀KV保持，当前图像KV被原位覆盖。这里的边界标记来自真实打包方法，token编号和预先分好的文字片段是透明夹具，不冒充实际分词器词表。见[打包与掩码](https://github.com/Tencent-Hunyuan/HunyuanImage-3.0/blob/6e9113a692a27a0751d82aba3b2015a876646c03/hunyuan_image_3/tokenization_hunyuan_image_3.py)。

<ImageConditionMaskLab initial-mode="published" />

## 4. 文字位置为什么放在二维对角线上

普通文字位置是0、1、2……。图像却同时有行和列。如果直接把一张图按行拉平，序列相邻不总等于空间相邻，例如一行末尾和下一行开头。

报告的二维RoPE让图像使用两个坐标，文字则取相同的两轴位置，例如第7个位置用(7,7)。旋转的每对维度仍有对应频率；当所有选用的坐标都等于7时，文字相位可以退化为原来的一维形式。

这项兼容性有条件：频率分配、维度配对与顺序必须一致。固定实现交错安排两轴频率；小规模对照已验证文字的对角坐标与原一维频率顺序等价。图像的位置重新排成二维，也不等于整张图只占一个一维位置；后续文字仍继续推进。

坐标里还有取整。前面有2个文字位置、图像高2宽3时，代码生成的图像坐标依次是(4,3)、(4,4)、(4,5)、(5,3)、(5,4)、(5,5)，后面文字从(8,8)继续。公式中的半整数平移被转成整数，不能画一张连续坐标图就当作逐项相同的实现。实际注意力先RoPE、再按头做RMS归一化；这也与HunyuanDiT先归一化再旋转的顺序不同。

## 5. 四个训练阶段不是同一个开关

报告先训练主干，再单独训练视觉及对齐模块，随后联合训练并提升VAE图像分辨率，最后加入更多高质量与推理数据。表中VAE侧从256到512再到1024，ViT侧的512不随它一起按同样方式变化。

要解释“分阶段”，应同时列出哪部分参数可更新、哪种输入分辨率、哪种任务目标。只写“先预训练再微调”会丢掉冻结视觉模块与冻结主干之间的区别。

配置里的旧字段也不能替代表中的运行事实。固定processor使用ViT patch大小16与最多1024个patch的预算，不能拿遗留的`vit_input_resolution=224`当作当前处理的固定边长。生成侧配置未显式写出的patch大小由类默认值补为1；1024方图在VAE缩小16倍后得到64×64，也就是4096个图像位置。patch为1并不表示视觉输入输出模块退化成恒等映射，它们仍有可学习的变换。

报告描述33种分辨率，当前注册表则有33种常规项和4种扩展项，共37种。应注明版本，不能强行统一成一个数字。输入格式也有区别：`1280x720`按高×宽解析，是竖图；`16:9`按宽:高选择，对应1280宽、720高。条件图预处理以及最终恢复原比例还可能调整尺寸，所以应同时记录模型实际采样尺寸和交付图片尺寸。见[图像处理器](https://github.com/Tencent-Hunyuan/HunyuanImage-3.0/blob/6e9113a692a27a0751d82aba3b2015a876646c03/hunyuan_image_3/image_processor.py)。

后训练章节涉及DPO、MixGRPO、SRPO、ReDA等方法。报告对它们有概述，但完整损失、采样过程和超参数不能从方法名称补出来。只有本书确实采用的目标才进入后续原文核查。

## 6. 采样少几步与剪掉专家不是同一项实验

固定模型卡里的Instruct-Distil仍保留与Instruct相同的主要骨干尺寸，配置开启MeanFlow和CFG蒸馏，默认8步。论文还描述了另一条20B剪枝路径。它们都可能减少部署成本，作用位置却不同。

继续拿原创示意图解释：减少采样步数，是用更少轮更新完成一张图；减少模型参数，是让每轮使用的网络结构变小；CPU卸载则是改变权重放在哪里。三件事可以组合，但不能把一条路径的质量、另一条的内存和第三条的时延拼成一个未真实运行过的“配置”。

论文中的4–8次函数评价、README中的步数参数和完整请求的模型调用次数，也应分别记账。是否有条件/无条件双分支、文字规划、解码与其他调用，要看实际推理路径。

当前Euler路径从噪声端t=1走向图像端t=0，用当前状态加上时间差乘预测方向。启用MeanFlow时还传入下一时刻r，末步r=0；它不是只把循环计数从50改成8。代码的图像生成入口读取`generation_config.diff_infer_steps`。在透明分发对照中，配置50而额外关键字写8，实际仍送50给管线；显式更换生成配置才送8。保存最终配置比只保存命令行文本更能解释一次运行。

条件与无条件分支也有固定顺序：Image 3.0先条件后无条件，HunyuanDiT和Image 2.1的相关批量路径先负条件后正条件。复用引导公式时，必须连同拼接与拆分顺序一起核对，否则代码能运行也可能算错。文字规划的随机性另有入口，不能只固定图像噪声seed就宣布整条请求可完全重放。

## 7. 读评价与专家图时，先检查归一化

SSAE把提示拆成固定检查点。逐图平均与全局按点平均权重不同：只有1点的简单图和有9点的复杂图，在前者中权重相等，在后者中相差9倍。作者的500提示、3500点是其评测样本规模，不是本书运行规模。

GSB则报告较好、较差、都好、都差。图中相对NanoBanana的23.00减20.36得到2.64个百分点；相对Seedream4的20.01减18.84得到1.17个百分点。Instruct图采用的任务、基线和研发/用户偏好子集又不同，不能把这些数排在一条未注明口径的总榜上。

专家偏好图也有分母问题。设某专家接到10次图像路由与100次文字路由，但全层总量分别为100和1000。那么它在两种模态中各占10%，按pI/(pI+pT)应为0.5。直接用10/(10+100)约0.091，会把不同的总体token量误当专家偏好。

如果两种模态都从未选择某专家，这个比值是0/0；本书例子保留为未定义，不随手填成0或0.5。报告没有充分给出KL方向与零频处理，因而不会重造图中没有公开的路由计数或KL数值。

## 8. 六个检查问题

<details class="check-question"><summary>1. 统一主干是否意味着图像与文字都做词表分类？</summary>

不是，连续图像更新和离散NTP目标仍不同。

</details>

<details class="check-question"><summary>2. 后一张图为什么不直接读前面的加噪Gen槽？</summary>

避免把训练加噪状态当成稳定条件；干净条件另行表示。

</details>

<details class="check-question"><summary>3. (7,7)一定与一维位置7完全等价吗？</summary>

还需要频率、维度配对、顺序一致；不能只比坐标数字。

</details>

<details class="check-question"><summary>4. 8步配置能否证明20B剪枝版已经下载到了本地？</summary>

不能，配置身份和权重来源需单独核对。

</details>

<details class="check-question"><summary>5. 图像路由10、文字100，能否断言偏好文字10倍？</summary>

不能，要先按两类总体路由量归一。

</details>

<details class="check-question"><summary>6. 2026年修订论文结尾仍说I2I未来开放，能否据此忽略已发布的Instruct？</summary>

不能。报告结尾与发布记录不一致，需要把版本和日期并列保留。

</details>

继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。

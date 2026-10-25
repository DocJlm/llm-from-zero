---
{
  "id": "model-hunyuan-image",
  "title": "混元图像生成：一句要求经过了哪些模型",
  "description": "沿HunyuanDiT、Image2.1与3.0检查文字、潜空间、采样和评分。",
  "kind": "model",
  "part": "图像生成与条件编辑",
  "order": 148,
  "sourceChecked": "2026-10-24",
  "prerequisites": [
    {
      "id": "course-unified-multimodal",
      "title": "理解和生成，究竟共享了什么",
      "link": "/zh-cn/course/16-multimodal/unified-multimodal"
    }
  ],
  "related": [
    "paper-hunyuan-dit",
    "paper-hunyuan-image30",
    "lab-preserve-edits",
    "course-image-diffusion",
    "course-latent-image-generation",
    "course-diffusion-transformer",
    "course-flow-matching",
    "model-hunyuan-3d",
    "paper-hunyuan3d25",
    "model-hunyuan-world"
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
  "family": "Hunyuan",
  "versions": [
    "HunyuanDiT",
    "Image 2.1",
    "Image 3.0"
  ],
  "navTitle": "混元图像生成"
}
---

# 混元图像生成：一句要求经过了哪些模型


## 1. 从一张展览海报开始

假设我们要一张海报：“白底，上排是两个蓝色圆，下排是一个红色方块；标题写‘三件作品’，不要其他文字。”

读者能逐条检查这个要求：蓝色对象是否有两个，圆与方块有没有混淆，上下位置是否正确，标题是否逐字相同，有没有凭空多出标语。色彩漂亮和这些约束都成立，是不同的评价维度。

如果把提示交给改写器，它可能增加纸张纹理、灯光和版式细节。这些补充可以帮助绘图，也可能悄悄把“白底”改成渐变背景，或者在标题下面加一句文案。因此我们要保留原始要求，把改写后的提示作为中间产物，而不是覆盖原文后只检查新提示。

混元的图像路线可以用这个例子连起来：HunyuanDiT重点展示双语编码、细粒度提示和数据迭代；Image 2.1增加高压缩潜表示、字形相关编码及细化路径；Image 3.0把文字预测、图像理解和连续图像生成放到统一主干。它们处理了相邻问题，但不是一个网络只换了名字。

## 2. HunyuanDiT：两路读提示，图像块反复更新

在[2024年报告](https://arxiv.org/abs/2405.08748v1)中，CLIP和mT5各自产生一串文字特征。可以先把它们理解为两位读者的笔记：同一句话经过不同训练目标，留下的信息不完全相同。

两份笔记的特征宽度不同，先投影到可拼接的宽度，再沿序列长度拼接。假设第一份有3条、第二份有5条，每条都变成4个数，那么拼接后是8条、每条4个数；不是3条或5条、每条8个数。这只是解释形状的玩具数字，不是原模型实际长度。

固定代码的默认设置更具体：第一路77个位置、宽1024；mT5一路256个位置、宽2048，经过2048→8192→1024的两层投影，最终是333个位置、宽1024。短提示也有填充位置。主干用学到的向量替换这些位置，然后让交叉注意力读取整条序列；不能把它讲成“把空位全部删掉”。mT5还有一路不带掩码的池化，用来形成全局条件，不能从前一个分支推断全模型对填充值都不敏感。见[默认设置](https://github.com/Tencent-Hunyuan/HunyuanDiT/blob/bf37693476a86e281006173ddd364debbb3c3624/hydit/config.py)与[主干](https://github.com/Tencent-Hunyuan/HunyuanDiT/blob/bf37693476a86e281006173ddd364debbb3c3624/hydit/modules/models.py)。

图像先通过VAE进入较小的连续空间，再切成视觉块。DiT块既让视觉块彼此交流，也通过交叉注意力读取文字特征。深层之间有长跳连，帮助信息跨层传递；这里的长跳连不能直接画成U-Net那样一层层缩小再放大图像。

报告还介绍了重写描述、数据分类和多轮提示系统。这些工作影响输入质量与交互方式，不能全归因于DiT主干的一次前向计算。2024年的报告也不等同于后来仓库默认的v1.2权重，版本比较需要同时写明报告、代码与检查点。

## 3. Image 2.1：文字有两路，图像也有两级表示

[Image 2.1模型卡](https://huggingface.co/tencent/HunyuanImage-2.1/blob/e435da11d9e8795a25e224c5ba27b099ed45c55b/README.md)给出了MLLM和ByT5两路文字输入。架构图中，MLLM特征经过Token Refiner，ByT5特征经过MLP，再与图像特征进入后续模块。两路的训练来源和作用不同，“同时接收文字”不意味着可以任意删除一条而保持相同能力。

图中前一段为双流：文字与图像保留各自的调制和更新分支，在注意力中交流。后一段为单流：合在同一序列里更新。固定代码是20个双流块、40个单流块；基础模型把每个潜空间位置作为一个图像token，隐藏宽度3584、28个注意力头。图中的1/3和2/3在这里才落到具体层数。

字形路径先找出引号内的片段，再交给ByT5和映射网络。它不是一个能自动纠正任意拼写的保证。当前解析器识别英文双引号、中文单引号和中文双引号，按这三组收集；英文单引号不在这一规则中。两路文字特征合并时，把有效字形、有效普通文字放在前面，填充放在后面，随后注意力按掩码处理。读者可以用同一句含多种引号的提示检查“输入顺序”和“模型收到的顺序”是否相同。

还有一个容易忽略的差别：内部研究使用的最新HunyuanMLLM没有随该仓库发布，下载指南推荐社区使用Qwen2.5-VL-7B-Instruct替代。字形路径也涉及ByT5基础模型与Glyph相关权重。把这些替代依赖组合起来，不等于完整复现作者内部训练系统。

## 4. “压缩32倍”究竟压缩了什么

对2048×2048静态图，Image 2.1基础VAE的空间缩小因子是32，得到64×64个空间位置；每个位置有64个通道，共262144个标量。

细化VAE的空间缩小因子是16，得到128×128个位置；单帧原生表示的每个位置有32个通道，共524288个标量。这个表示的空间位置多4倍，通道减半，所以标量总数多2倍。

| 假设输入为一张2048方图 | 基础VAE | 细化VAE |
| --- | ---: | ---: |
| 潜变量网格 | 64×64 | 128×128 |
| 通道 | 64 | 32 |
| 标量数 | 262144 | 524288 |
| 每标量2字节时的纯数据大小 | 524288字节 | 1048576字节 |

原图若按RGB、每通道1字节计算，是12582912字节。两种潜表示的纯数据大小分别小24倍和12倍，而不是小1024倍或256倍。后两者只比较了空间位置数，丢掉了通道与每数占用字节。

这也不是GPU峰值显存估算。真正运行还要保存模型权重、激活、注意力中间量等。Image 3.0虽然也有16倍空间缩小、32潜通道，其VAE缩放常数与2.1细化器不同；形状一样也不能把两套潜变量直接互换。

细化模型的实际输入还多了一次重排。基础模型先解码成8位PIL图片，细化VAE再编码；代码复制首帧，把两帧的32通道并成64通道条件，再加噪，并与另一份64通道的待生成潜变量拼接。因此细化主干接收128通道、输出64通道。解码前反向拆帧并去掉复制的首帧，才回到VAE的32通道格式。当前patch大小为1，基础与细化阶段分别有4096和16384个图像位置。上表算的是VAE原生单帧数据，不能拿来直接代替细化主干全部输入。见[基础管线](https://github.com/Tencent-Hunyuan/HunyuanImage-2.1/blob/307df8801d176740dafb67b2872c831cb9362cf9/hyimage/diffusion/pipelines/hunyuanimage_pipeline.py)与[细化管线](https://github.com/Tencent-Hunyuan/HunyuanImage-2.1/blob/307df8801d176740dafb67b2872c831cb9362cf9/hyimage/diffusion/pipelines/hunyuanimage_refiner_pipeline.py)。

<ImageLatentPathLab />

## 5. Image 3.0：文字逐词写，图像连续更新

[Image 3.0报告v3](https://arxiv.org/abs/2509.23951v3)以A13B MoE为骨干。理解图像时，它同时利用ViT特征与VAE潜表示；生成图像时，主干输出连续潜变量上的更新方向，再经VAE解码。

“统一主干”描述的是共享计算结构，不是把所有输出都变成相同类型的符号。标题规划可以逐个文字token产生，图像潜变量却要经过连续采样。把图像切成块，也不等于这些块变成了离散词表里的“像素词”。

交错训练还要防止错误信息流。训练序列中可能出现“文字、加噪待生成图、干净条件图、文字、另一张待生成图”。前面的加噪生成槽不能直接成为后面样本的图像条件；需要另放干净条件表示。这是论文的多图训练规则。当前生成代码构造的是因果掩码，再打开指定图像区间内部的双向读取；训练入口另接外部掩码，不能拿这个生成函数证明训练中所有“旧生成图位置的洞”已经实现。

一次图像采样里，干净条件图和前面的文字不随每一步变化。代码先算全序列，后续只更新当前图像以及时间、引导强度等控制位置，复用前缀的键和值。小注意力层对照已验证这种查询裁剪可以与全序列重算一致；这项结果不证明整个生成模型的质量或多轮编辑能力。实际接口允许传入消息历史和条件图，是否稳定保留海报中的每个对象，仍要检查生成结果。

## 6. 8步、13B和20B说的是三个量

当前固定版本的3.0、Instruct、Instruct-Distil配置保留相同的32层、4096宽、64路由专家等骨干尺寸。Distil配置增加MeanFlow、CFG蒸馏开关，默认图像步数由50减到8。它减少的是这条采样路径的步骤，不能据此把80B检查点叫作20B模型。

A13B里的13B是每次计算激活参数的口径。未被当前token选中的专家仍属于整个模型的权重，不会因为某一步没用到就自动从存储和显存预算中消失。

论文另述把80B压到20B的剪枝路径，以及优化后的设备部署主张。这与已核三份80B模型配置是不同身份。20B参数若每参数2字节，仅纯权重就需要400亿字节，约37.25GiB；部署到24GB设备需要额外的量化、卸载或其他细节，不能只拿参数名判断。

50/8=6.25只是步数比。总延迟还包含文字处理、规划、各步不同计算、解码与数据搬移。步数比不能直接贴成实测加速倍数。

运行时还要记录真正生效的配置。当前Image 3.0的图像入口从`generation_config`读取步数；同名参数随意放进其他关键字参数，不一定覆盖它。Image 2.1的基础与细化路径也有不同的时间位移默认值。一次可比较的实验要保存最终时间序列、实际条件分支数和模型身份，不能只保存命令里写过“8”。

## 7. 评价海报时，先固定问题和分母

对前面的原创海报，我们可以分别记录数量、形状、位置、标题和多余文字。若一张图有1个检查点、另一张有9个，第一张全对、第二张全错，那么“每张图先评分再平均”是50%，“把10个点放在一起算”是10%。两者回答不同问题。

人类偏好比较又是另一种口径。Image 3.0与一个基线的作者图示中，较好23.00%、较差20.36%，剩余是两类平局；净差为2.64个百分点。只在非平局中计算胜率，要另用23/(23+20.36)，约53.04%。不能把净差当这个条件概率，也不能删除平局后仍称原始总体比例。

原始提示、检查点、图像与评分必须保持配对。挑出一张标题正确的展示图可以帮助讲解，却不能代替完整样本集的文字准确率。


继续阅读：[混元视频模型](/zh-cn/models/hunyuan-video)、[HunyuanVideo带读](/zh-cn/papers/hunyuan-video)、[Video 1.5带读](/zh-cn/papers/hunyuan-video15)与[纸船转弯实验](/zh-cn/labs/turning-boat)。先备概念见[视频生成](/zh-cn/course/16-multimodal/video-generation)、[视频时间证据](/zh-cn/course/16-multimodal/video-time-evidence)与[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

## 8. 六个检查问题

<details class="check-question"><summary>1. 两路特征都是“文字”，为什么不能直接按通道拼接？</summary>

先回答它们各自的序列长度与宽度如何对齐；论文采用的是投影后沿长度拼接，不是只看模态名称。

</details>

<details class="check-question"><summary>2. 基础VAE空间缩小32倍，能否宣布文件缩小1024倍？</summary>

不能，空间、通道、数值格式和实际文件编码是不同因素。

</details>

<details class="check-question"><summary>3. 同为16倍、32通道的两套VAE能否互换latent？</summary>

不能，编码器、训练分布、数值缩放等还不同。

</details>

<details class="check-question"><summary>4. 8步模型是否只有原来8/50的参数？</summary>

没有这个关系；检查配置与检查点身份。

</details>

<details class="check-question"><summary>5. 较好23%、较差20.36%时，“赢了2.64%”哪里含糊？</summary>

它混淆净胜百分点与胜率，并丢失平局定义。

</details>

<details class="check-question"><summary>6. 改写器给海报加了一句标语，评价应以哪份要求为准？</summary>

原始要求；改写是待检查的中间产物。

</details>

继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。

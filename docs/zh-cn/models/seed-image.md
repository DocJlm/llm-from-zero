---
id: model-seed-image
title: Seed图像路线：写清文字，改对目标，保住其余部分
description: 用海报制作串起Seedream与SeedEdit的双语字形、数据与奖励、生成编辑统一，以及新版产品公开信息的边界。
kind: model
part: Seed与多模态
order: 174
family: Seed
versions: [Seedream 2.0, Seedream 3.0, SeedEdit, SeedEdit 3.0, Seedream 4.0, Seedream 4.5, Seedream 5.0 Lite, Seedream 5.0 Pro]
sourceChecked: 2026-10-27
code: labs/151-preserve-edits/seed-image-v1
prerequisites:
  - id: course-flow-matching
    title: 从噪声走向数据，速度该怎样学习
    link: /zh-cn/course/16-multimodal/flow-matching
related: [model-seed-vision, paper-seedream, paper-seededit, paper-rewarddance, paper-hyper-bagel, lab-preserve-edits]
sources:
  - title: Seedream 2.0报告
    url: https://arxiv.org/abs/2503.07703v1
    version: v1，2025-03-10
  - title: Seedream 3.0报告
    url: https://arxiv.org/abs/2504.11346v3
    version: v3，2025-06-28
  - title: SeedEdit 3.0报告
    url: https://arxiv.org/abs/2506.05083v2
    version: v2，2025-06-06；早期SeedEdit与中间修订另见带读
  - title: Seedream 4.0报告
    url: https://arxiv.org/abs/2509.20427v3
    version: v3，2025-12-10，包含4.5新增节
  - title: Seedream 5.0 Lite官方发布
    url: https://seed.bytedance.com/en/blog/deeper-thinking-more-accurate-generation-introducing-seedream-5-0-lite
    version: 2026-02-13，产品功能说明
  - title: Seedream 5.0 Pro官方发布
    url: https://seed.bytedance.com/en/blog/beyond-generation-it-understands-design-introducing-seedream-5-0-pro
    version: 2026-07-08，产品功能说明
  - title: Seed官方训练数据披露
    url: https://seed.bytedance.com/transparency
    version: Seedream5.0 Pro摘要v1.0，2026-07-31更新；不是架构报告
---

# Seed图像路线：写清文字，改对目标，保住其余部分

## 1. 一张活动海报，为什么会连续难住模型

先要求模型画一张海边读书会海报，写上“周六见”。接着要求只把日期改掉，其他文字、人物与构图保持不变。最后再给一张场地照片和一张标志图，希望把二者准确放进海报。

这三个请求依次增加了约束。第一步要让文字内容与笔画同时正确；第二步要修改指定部分，又不能顺手重画整张图；第三步还要区分多张参考图的身份与作用。只看“图片很漂亮”，无法判断是否完成这些任务。

Seedream与SeedEdit的演进可以沿这条任务线阅读。Seedream从双语图像生成、文字渲染和分辨率出发；SeedEdit专门研究指令编辑中的改变与保留；后来的Seedream把生成、单图编辑和多图任务接入更统一的系统。它们与[Seed视觉理解路线](/zh-cn/models/seed-vision)有关联，但能读懂图像不自动等于能生成或编辑图像。

## 2. 语义懂了，字为什么还会写错

“周六见”既有一句话的含义，也有三个字各自的笔画。语言编码器可能把短语的语义表示得很好，却不保证图像中的每个字符都准确。反过来，只给字符细节，又可能不知道文字该怎样与画面布局配合。

Seedream 2.0用双语LLM提供语义特征，并加入Glyph-ByT5提供更细的字形相关特征。后者经过映射再与LLM特征拼接，送入扩散主干。这里不要求用户先画好文字图片或手工提供固定文本框；字的位置、颜色、字体等要求也可以来自文字描述。

这仍然是学习问题。模型需要见过可靠的图文对应数据，才能把语义和字形落实到像素。长描述更丰富，也可能加入图片里没有的细节。数据清洗、OCR、重写描述与采样分布，都直接影响模型最后学到什么。具体结构与训练阶段见[Seedream带读](/zh-cn/papers/seedream)。

## 3. 提高分辨率，改变的不只是输出文件大小

2.0先用主模型生成512分辨率图，再经Refiner提升到1024并修饰结构和纹理。Refiner可以改善细节，也可能改变字形或人脸。它是一段额外的生成过程，不能理解为把原图每个像素复制四遍。

3.0转向更高的原生分辨率训练，并取消这段Refiner。变化涉及训练尺寸、数据筛选、位置表示和损失，不能把收益只归给“像素更多”。例如，一张局部有缺陷的训练图，其余区域可能仍有价值；保留它需要告诉训练过程哪些区域不应提供错误监督。

如果一张图只有十个有效位置，另一张有一百个有效位置，简单平均两张图各自的平均损失，与把一百一十个位置放在一起平均，得到的训练目标并不相同。分辨率和缺陷掩码一变，损失分母也需要明确。

## 4. 编辑要同时满足两个方向的要求

把海报中的蓝杯子改成红杯子，要求模型改变杯子颜色；“其他保持不变”又要求它不要改变杯子的形状、旁边的书和海报文字。两种要求需要共同评价。

早期SeedEdit通过成对数据、源图条件与迭代筛选学习编辑。后续修订加入更贴近真实照片的专家数据和身份保持监督。SeedEdit 3.0进一步组合合成、专家、传统处理和视频来源的数据，用任务与保留条件减少不同数据规则之间的冲突。

“保留得越多越好”也有例外。用户明确要求换掉人物身份、重排布局或改变风格时，继续强奖励原身份或原布局，反而可能阻碍任务。奖励要与请求对应。[SeedEdit带读](/zh-cn/papers/seededit)会把编辑目标、保留目标和奖励启用条件分开推导。

## 5. 把生成、编辑和多图放进同一个请求流程

Seedream 4.0把文字生成图像、单图与多图编辑接入共同系统。输入侧的提示处理模型会理解任务、决定处理路径、补充或改写提示，并处理长宽比等要求；扩散与图像解码负责把条件变成图像。

这让用户可以用较自然的请求组织工作，却也增加了系统评价的范围。一个错误可能发生在参考图理解、提示改写、图像采样或输出格式环节。提示改写模型更快，并不说明扩散主干执行了更少的步；多图进入同一请求，也不证明每张图的身份都被准确保持。

4.0报告后续版本包含4.5的扩展说明，描述模型和数据共同扩展。它没有提供把两者完全分开的单因素实验。比较版本时，应说明是系统整体变化，避免给某一个未隔离的因素分配全部功劳。

## 6. 5.0公开功能应怎样放进家族图谱

截至2026-10-27核到的官方资料，5.0 Lite发布说明包含可开关的搜索能力，5.0 Pro强调区域交互、图层与多语言设计。搜索可以把外部信息送入当次生成流程；这不等于模型权重永久记住搜索结果。区域交互也应分别看指定区域是否改对、区域外是否保持。

官方数据摘要称5.0 Lite与Pro采用相同架构，并给出文本与图像数据的规模下界。相同架构不等于相同参数量、权重或训练数据；“超过10万亿文本token”和“超过10亿图像”也不能相除得到每图固定caption长度。两个下界没有提供真实比值。

这些材料支持介绍公开功能及披露范围，还不足以重建5.0完整训练配方。产品功能、训练披露、论文机制、可执行代码是不同证据层次。后续新版本应重新核对官方来源，不能沿用这里的日期冒充实时状态。

## 7. 奖励提高了，真正的质量提高了吗

给模型一个奖励，模型会寻找能提高这个分数的输出。但裁判可能偏爱特定风格、漏掉文字错误，或只在某类图片上可靠。分数升高之后，还要看独立评价与失败案例。

RewardDance把奖励写成一个带条件的问题：根据给定提示和标准，候选图是否比参考图更好？它用VLM的判断token概率作为分数，并研究更大的裁判和更丰富的上下文。该概率依赖参考图及标准，不是脱离条件的绝对质量值。

可以在[奖励口径交互](/zh-cn/papers/rewarddance#reward-contract)中看到：同样两组原概率，仅改变归一化方式，候选的排名就可能反转。报告中训练期奖励波动较大，也不能独自证明模型没有投机取巧；需要结合固定请求、独立评分和输出多样性检查。

## 8. 少调用几次，不等于所有过程都快同样倍数

Hyper-BAGEL分别加速文字预测和图像生成。文字侧由小模型提出若干token，再交给原模型核验；图像侧用蒸馏减少函数求值次数，保留部分条件控制。

从100次调用降到6次，调用数比例约16.67。如果两种方案都还要花固定工作量读取图片、预填上下文和解码输出，总请求的加速会小于这个比值。更少调用也可能改变分项质量：总体分数接近，不代表文字、位置、颜色都保持不变。

[Hyper-BAGEL带读](/zh-cn/papers/hyper-bagel#acceleration-contract)提供可操作的成本账本，并解释为什么生成图改变后，即使后续文字仍用原权重，也不能保证整段对话输出完全相同。

## 9. 用小实验检查论证，再决定是否训练模型

下载[Seed图像原创伴随包](/labs/seed-image/seed-image-v1.zip)，解压后进入包目录：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

只需Python标准库。程序检查奖励概率、完整请求分母、字符距离、掩码梯度、速度路径、投机辅助损失及成本比例；保存每个案例的输入和结果。公开报告数字与原创反例分开列出，不把算术核查当模型生成成绩。

[Lab151](/zh-cn/labs/preserve-edits#seed-image-companion)提供已有小编辑模型和本包的接入说明。进一步训练先冻结世界划分、条件标签、修改与保留评分、同预算和恢复状态，再从CPU协议检查走向单卡及多卡设计。模型运行结果与实验设计分别记录。

## 10. 自检：哪些结论还需要更多证据

<details class="check-question"><summary>1. 模型知道一句话的意思，为什么文字仍可能画错？</summary>
语义、字符细节和空间布局是相关但不同的约束。句子理解正确，不保证每个字形与笔画正确；还需可靠数据、相应表示和独立文字评价。
</details>

<details class="check-question"><summary>2. 原图复制得一模一样，能否得到最高编辑分？</summary>
只有保持部分正确。若没有执行修改，编辑目标失败；严格整图成功必须同时满足合法输出、修改正确与规定的保持条件。
</details>

<details class="check-question"><summary>3. 搜索能力是否意味着模型永久学到了刚搜到的信息？</summary>
搜索结果可以成为当次请求的外部条件。除非有额外训练或明确持久化机制，不能推断权重或长期记忆已经更新。
</details>

<details class="check-question"><summary>4. 两个版本架构相同，能否认为它们是同一组权重？</summary>
不能。架构描述计算结构，权重是训练得到的数值；模型规模、数据、训练阶段及服务配置也可能不同。
</details>

<details class="check-question"><summary>5. 更大的奖励模型是否在每个指标上都更好？</summary>
不是。RewardDance所列ID准确率与某些生成结果存在局部下降，规模趋势不能替代逐项比较或不确定性分析。
</details>

<details class="check-question"><summary>6. 下载包通过后，哪些事情仍没有得到证明？</summary>
没有证明真实图像质量、官方模型可重训、GPU速度或整书验收完成。它只证明包内明确输入、数学计算、记录和校验满足所列合同。
</details>


## 继续阅读Seed视频机制与评价

[Seed视频专题](/zh-cn/models/seed-video)把首帧条件、连续动作、联合音画与参考编辑连接起来。[Seedance 1.0带读](/zh-cn/papers/seedance#causal-video-budget)可操作首帧形状与分阶段耗时，[音画带读](/zh-cn/papers/seedance-audio-video#av-timeline)区分时间和人物错配，[评价带读](/zh-cn/papers/seedance-evaluation#video-evidence)比较均分、门槛与联合通过。

下载[Seed视频原创伴随包](/labs/seed-video/seed-video-v1.zip)，解压进入目录后执行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

标准库入口提供11组固定核查，包含2,008个历史数值结构与范围、163个校验子集、80个支持标记及原创反例。DESIGN.md另给双角色路径修改、声音时钟/身份消融、240请求服务评价和CPU至八GPU方案；新增B/C/D入口仍是设计，尚未实现或执行。既有实验结果不因此改变，也没有默认云GPU费用。


## 继续阅读Seed空间机制

从一张图走到可换灯资产，还需分清形状、底色与光照。[Seed3D1.0](/zh-cn/papers/seed3d-1)解释多视图RGB到PBR的级联，[Seed3D2.0](/zh-cn/papers/seed3d-2)进一步合并材质生成并分解部件；总览见[Seed空间路线](/zh-cn/models/seed-spatial)。

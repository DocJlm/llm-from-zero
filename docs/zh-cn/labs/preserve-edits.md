---
{
  "id": "lab-preserve-edits",
  "title": "改一格，留住其他格",
  "description": "用原创四格图比较条件、恢复与保留质量，附完整CPU至八GPU设计。",
  "kind": "lab",
  "part": "图像生成与条件编辑",
  "order": 165,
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
    "paper-hunyuan-image30",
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
  "code": "labs/151-preserve-edits/README.md",
  "hardware": "CPU短程诊断已运行；完整学习与1至8GPU为实验设计",
  "goals": [
    "区分目标编辑与保持",
    "验证完整恢复与合法信息路径",
    "按冻结分母评价失败"
  ]
}
---

# 改一格，留住其他格

原图右下角是蓝圆，要求是“把它改成绿色”。生成图若把圆改对，却删掉左下角的三角形，这次编辑仍然失败。本实验用可以逐像素重建的原创小图，把修改目标、保留其余对象、写对标签和程序可靠性分别检查。

先看真实进度：数据、训练、生成、恢复和评分入口都已实现；三种条件各训练了6步，18条主要诊断输出的编辑、保持和整图成功数均为0。这个短流程检验程序是否按约定工作。完整的三组、三个种子学习矩阵与多GPU实验有完整设计，尚无学习结果。

## 1. 一张小图怎样变成一组可检查的问题

画布是64×64 RGB。四格中恰好三格有彩色形状，一格为空，底部是两个点阵字符。形状只有圆、方、三角；颜色只有红、绿、蓝；字符来自A–D和0–3。这些限制让我们能独立重建正确像素，不需要另一个语言模型猜答案。

![原创图像：每行包含源图、六类单步编辑和链式第二步](/labs/151-preserve-edits/data-v1/visuals/samples.png)

每个世界有六个单步任务：改颜色、改形状、删除、添加、改首字符、改次字符。再加一条“先改颜色，再改形状”的第二步。比如先把右下蓝圆变成绿圆，再把它变成绿三角；第二步的输入究竟是真实绿圆，还是模型第一步的结果，是两个不同实验。

实际生成512个世界、3584条请求、4096种不同像素图。物理文件有4608张，因为部分目标图也是链式第二步的合法源图。相同世界、相同像素身份与整条编辑链保持在同一划分中：训练402世界、验证53、测试57。训练单步2412条、验证318条、测试342条，测试另有57条第二步。

独立校验器用另一套几何判定和编辑实现重建所有图片，核对修改区外每个像素不变。它不调用生成器的渲染函数。共享的是公开的颜色、坐标和字形规范。下面的字符是本实验定义的点阵，不代表开放词表文字能力。

![A–D和0–3的原创点阵字形](/labs/151-preserve-edits/data-v1/visuals/glyphs.png)

## 2. 模型有137个位置，哪些内容不能进入输入

每张图切成8×8像素的patch，共64个位置；每块先是8×8×3=192个数，再投影到64维。8个指令槽加64个条件图位置组成72位置前缀。后面接1个时间位置、64个待生成图位置，总长137。三层、四头、前馈宽128的原创Transformer共有155744个参数。

三组使用相同参数结构和训练预算。text只给指令，条件图位置用可学习空向量代替；clean给原图；noisy给随当前时间重新加噪的原图。noisy的一次请求固定噪声η，原图是c，条件为：

$$
c_t=(1-t)c+t\eta.
$$

模型只能收到指令、该请求合法的源图、当前生成状态和时间。目标图、场景对象表、编辑mask、世界ID与评分答案均不进入网络。损失可以使用目标和像素权重，并不意味着可以把它们作为条件输入。

前缀彼此可见，但不能读取当前待生成图。动态段读取全部有效前缀和整张当前图。PAD作为键被屏蔽：5个有效指令时前缀有69个有效键，动态查询可读134个；6个有效指令时则是70和135。位置槽总数仍为137。

<ImageConditionMaskLab />

试着选择noisy，再选“强行沿用首时刻前缀”：后续条件已经改变，界面会把应提供值和实际采用值并列显示。这个错误不一定产生异常退出，却会改变计算。clean和text前缀不随生成状态变化，可以复用；noisy必须重算。这里的双向前缀与时间行规则是本实验设计，不能直接冒充Image 3.0的控制词元规则。

## 3. 从噪声走回图片，每一步学什么

把像素映射到[-1,1]，令目标图为y，标准噪声为ε。训练随机选t，构造当前状态与监督速度：

$$
x_t=(1-t)y+t\epsilon,\qquad v^*=\epsilon-y.
$$

采样从噪声端t=1走到图像端0。Euler一步是：

$$
x_{\mathrm{next}}=x_t+(t_{\mathrm{next}}-t)\,v_\theta(x_t,t,c,\mathrm{instruction}).
$$

时间差为负，所以速度方向与推进方向必须一起检查。这里使用像素空间，未接上游VAE、预训练语言模型或蒸馏权重。完整设计16步，短诊断8步；步数减少不自动给出相同比例的实际加速。

白色背景占多数，如果只看全图平均误差，模型可能保住背景却画不出对象。训练对源或目标中的非白像素加权，令对应像素w=4，其余w=1；RGB共用像素权重：

$$
L=\frac{\sum_{b,p,k}w_{b,p}(v_{\theta,b,p,k}-v^*_{b,p,k})^2}{3\sum_{b,p}w_{b,p}}.
$$

微批累计必须共享整个全局batch的分母。若一个微批只有1单位权重、另一个有9单位，直接平均两份局部均值会把它们变成等权，改变目标。模型核心检查含这个反例，也核了patch重排、位置旋转、源图梯度、前缀独立性和错误旧缓存。

## 4. 下载后，先完成短流程

[下载完整CPU包](/labs/151-preserve-edits/preserve-edits-complete-cpu-v1.zip)包含5223个源、数据与结果文件，不含模型/优化器张量或依赖环境。[文件校验表](/labs/151-preserve-edits/SHA256SUMS.txt)与[资源映射](/labs/151-preserve-edits/asset-map.json)可核对下载。内容遵循[本书许可](/labs/151-preserve-edits/BOOK-LICENSE.txt)，上游来源和原创区别见[SOURCES](/labs/151-preserve-edits/SOURCES.md.txt)。

需要Python、PyTorch、NumPy、Pillow；当前记录使用PyTorch2.9.1 CPU、NumPy2.3.5、Pillow12.3.0。解压后在能看到verify-workflow.py的目录运行以下命令。输出目录必须不存在，每条命令结束成功后再运行依赖它的下一条。

```powershell
python -B verify-workflow.py --data data-v1 --out workflow-new
```

它先派生train/val/test真值视图，再做三组短训练、生成恢复、文件评分与对照图。运行器不先读取统一测试答案再按ID过滤；离线准备程序负责拆分，训练/验证只读相应视图，生成只读当前合法源图和指令。实际open记录覆盖采用的Python路径，三个越界探针被拒绝；这不等于通用操作系统沙箱。

要拆开运行，可以从数据和机制检查开始：

```powershell
python -B build-data.py --out data-new
python -B check-data.py --data data-new --out data-check-new
python -B check-protocol.py --data data-new --out protocol-new
python -B check-model.py --out model-new
python -B check-score.py --data data-new --out score-new
```

最后写出的manifest才标记数据生成完成。只有图片目录出现时就启动下游，可能读到未完成数据。包内保留了这类真实失败及后续成功记录。

完整学习入口示例是clean、种子151；它会按默认3000更新、global16运行，不能与上面的6步诊断混为一谈：

```powershell
python -B prepare-views.py --data data-v1 --out views-new
python -B train.py --data data-v1 --views views-new --arm clean --seed 151 --out learning-clean-151
python -B generate.py --data data-v1 --views views-new --checkpoint learning-clean-151/checkpoint.pt --algorithm cached --selection single --limit 0 --out generated-new
python -B evaluate.py --data data-v1 --views views-new --predictions generated-new --selection single --limit 0 --out scores-new
```

只加载自己运行得到的检查点。下载包保留校验值与结果，但不带pt张量；重新运行workflow会产生自己的张量，随后再评分。noisy使用full算法，拒绝cached。limit=0代表该选择下全部请求；链式选择的limit按链计，rollout每链产生两个输出。

## 5. 恢复成功，具体对上了什么

训练的6步连续与2+4恢复逐项核对模型、Adam、最优选点、验证历史、洗牌游标、Python/NumPy/Torch和专用随机流。text状态有254张量，clean/noisy各257；这些计数包含优化器、最佳模型与随机状态，不是参数个数。

text不使用condition_proj，clean/noisy不使用null，所以Adam实际有49或50个参数状态。把“每个参数都有Adam状态”作为恢复条件会误报；正确条件是该分支应使用的状态完整。

生成恢复包含13用例，覆盖0/1/7步、跨请求和链式第二步。相同算法的完整payload、原始张量与PNG精确一致。full与cached输出最大差分别约9.54×10⁻⁷（text）、7.15×10⁻⁷（clean），小于预设5×10⁻⁶，PNG相同。这些是数值一致性结果，没有测量缓存加速倍数。

PyTorch容器的根目录名可随保存路径变化。我们分别核每个文件自身hash，再比较规范化ZIP成员、完整payload和张量内容，不能只因整个容器hash不同就判定参数不同，也不能只比张量而丢掉文件完整性检查。

下载包此前已在独立目录完成完整短流程，三组训练状态、33个生成作业、七份评分与两张图均对照通过。当前包只修正README中“12条单步加6条clean链式输出”的表述与页面连接，运行源和其他5222成员保持。完整学习与GPU运行不在这份证据内。

## 6. 保留失败图片，才能知道模型还缺什么

![三组6步训练后的实际单步输出；源图和真值清楚，模型输出仍是噪声](/labs/151-preserve-edits/results/gallery-v1/single-comparison.png)

三组各4条单步，共12条；另有clean组2条正确中间图第二步和4条真实链式步骤，合计18条主要输出。8条cached对照是重复执行检查，不作为新增独立质量样本。这18条都有合法图片，修改、保持、对象、标签和严格成功数都为0。

![clean组真实链式输出和正确中间图条件的对照](/labs/151-preserve-edits/results/gallery-v1/chain-comparison.png)

真实链式第二步确实接收第一步实际导出的像素。正确中间图对照使用同一第二步请求，能帮助区分上一步错误传播与本步编辑问题。当前两条路径都失败，不能从短诊断得出某组更善于保持的结论。

评分分别检查修改区内目标误差、区外相对实际源图误差、对象和字符。严格成功还要求全图MAE≤0.02、区外MAE≤0.02、支持框外新增非白比例≤0.005，以及所有对象位置与标签正确。阈值先冻结，不能看到输出后调宽。

缺图、重复ID、坏PNG、错尺寸、非有限值和交换图片仍留在原请求分母中。连续误差只在有效图片上定义，另报有效分母。15项文件协议反例检查覆盖这些情况。评分器的oracle/复制原图/全白控制只是机制校验：正确答案能通过，并不意味着学习模型已经成功。

## 7. 从CPU到八GPU，保持同一个问题

完整设计三组×种子151/152/153，每模型3000更新、global16，按冻结验证loss选点，最终测试不回改超参。世界是bootstrap单位，同世界内编辑一起重采样，避免把相关变体误当独立样本。

| 设备数 | 每设备微批 | 累计次数 | 全局请求数 |
| --- | ---: | ---: | ---: |
| 1 | 4 | 4 | 16 |
| 2 | 4 | 2 | 16 |
| 4 | 4 | 1 | 16 |
| 8 | 2 | 1 | 16 |

全局请求列表先固定再分设备；损失分母跨设备求和，不能各设备独立平均后直接当成同一目标。DDP还需处理前述未使用参数。设备数改变时，恢复是另一个迁移实验，不能承诺逐位一致。

按155744参数，FP32纯权重622976字节。若所有参数均分配梯度和两份Adam矩，四部分共2491904字节；本实验分支实际有未分配状态。每请求三层前缀KV110592字节，单层显式attention分数300304字节。它们都未包含完整激活和临时内存，不能写成峰值显存或云硬件价格。

下面保留完整九节设计，包括故障注入、选择冻结、损失分母、恢复状态和多GPU测量条件；也可[下载原始设计](/labs/151-preserve-edits/training-design.md.txt)。

<details id="full-design"><summary>展开完整九节实验设计</summary>

### 1. 要回答的问题

一张小图有四个位置，三个位置放着彩色形状，底部写两个字符。指令说“把右上格改成绿色”，其他对象、位置和标签都应保留。仅让目标格变绿还不够：如果左下对象消失，编辑仍然失败。

三个主训练组使用相同模型、初始化、样本顺序、更新数、全局batch与损失：text组只给指令，64个条件图位置用可学习空条件替代；clean组给干净原图；noisy组每步给按当前t重新加噪的原图c_t=(1−t)c+tη。同一请求固定η，t变化时条件也变。这里的η不来自目标图，不用“加噪目标答案”作条件。后一个组模拟把尚在变化的图像状态当作稳定前缀的风险，不声称等同任何上游训练方法。

预期clean较text更能保留未指定内容；noisy可能在高噪声阶段丢失保持信息。若提升只表现为复制原图而不执行修改，或靠背景多数像素提高分数，假设没有得到支持。三个种子151/152/153全部报告，不能按测试成绩挑种子。

缓存另作同权重的执行对照：clean/text的前缀不依赖当前图像，可以预填一次；noisy前缀每步改变，必须重算。故意缓存noisy首步是错误实现反例，只用于数值差异演示，不加入正常质量榜。原图条件编码与生成图之间的信息可见性必须由mask体现。

### 2. 场景、指令和冻结划分

画布64×64 RGB，背景白，四个中心为(16,14)、(48,14)、(16,38)、(48,38)，每个中心独立偏移−1/0/1像素。形状为圆、方、三角；颜色为红(230,65,65)、绿(45,170,95)、蓝(55,100,220)。公共颜色、坐标和字形在spec.py；render.py用整数像素定义圆x²+y²≤36、13×13方形，以及−6≤y≤6且2|x|≤y+6的三角形，oracle独立实现。这里x/y相对各对象中心，不用抗锯齿或系统字体。标签为A–D之一加0–3之一，用本书定义的5×7点阵，起点(26,54)、(34,54)。不声称这是开放词表文字生成。

seed151生成512个不同基本世界，每图恰好3个对象和1空格。每个世界六个单步编辑：改一个非空格颜色、改其形状、删除该格、在空格添加指定形状/颜色、改标签首字符、改标签次字符。另建“先改颜色，再改形状”第二步，条件是已完成的颜色版本。共计划512×7=3584个请求，其中3072单步、512第二步；每世界最多8个不同场景图。实际去重数量与文件字节生成后登记。

指令有中文展示句和固定最多8token语法：BOS、操作、位置或字符槽、目标值、EOS、PAD补齐。词表与解析规则冻结，不学习分词，不把世界ID、答案、对象表、评分mask或目标图片传给模型。模型输入只有指令token、当前源图和t/当前加噪生成图。无条件图组不能从其他元数据恢复被隐藏的原图。

所有世界派生图先渲染并按原始RGB像素hash去重；若两个世界共享任何源/目标像素图，以并查集合并为同一成分。成分最小world hash的前8字节模10：0–7训练、8验证、9测试。由此同世界、同像素、链式前后状态均不跨split；不能仅按随机文件名划分。实际各split至少20世界，否则生成失败而非重抽到好看的测试集。

public保存请求与其合法源图片；private保存场景、目标图片、修改区域和world/component映射。颜色编辑结果作为链式第二步的源，允许在public存在，但运行器每次只能读取该请求指定的源，不能遍历素材寻找答案。训练只选train的single请求；验证只选val的single请求；test在检查点冻结后使用。链式请求单列“正确中间图条件”与“模型上一步输出条件”，后者必须实际传第一步输出，不能偷换成真值。

独立校验器另写几何判定、像素重建与操作应用，不调用生成器的渲染/编辑函数。共享的仅是明示输入规范：颜色、字形、坐标和操作词表。它逐请求检查目标、源、允许修改区、区外逐像素不变、变化非空、正确分组和重复hash。接触图要实际查看，不能以生成成功代替目视。

### 3. 原创小模型与信息路径

8×8 patch把每图变为64个192维向量，线性投影到H64。前缀为8个指令位置和64个原图位置，动态段为1个时间位置和64个待生成图位置，总长137。四类type embedding区分文字、条件图、时间、生成图。text组用同一可学习null向量替换条件图patch，保留相同64位置与参数结构。

3层Transformer、4头、每头16维、前馈宽128、dropout0。块为pre-LayerNorm attention与pre-LayerNorm GELU两层MLP残差；Q/K各按头先二维RoPE再可学习RMS归一化。每头前8维按行旋转、后8维按列旋转，每对维度共角度；文字坐标(i,i)、条件/生成图坐标(r,c)、时间(0,0)。独立类型嵌入区分相同坐标的不同模态。它是本书的明确布局，不冒称上游内核逐字复刻。

前缀有效位置彼此双向可见，但不能读动态段；动态段可读全部有效前缀与全部动态位置。PAD作为key不可读，PAD query仍有有效key避免空行；不把padding写入输出。每层缓存保存72个前缀位置的K/V，3层均在该层的归一/旋转后存储。动态段65行随后使用前缀K/V和当前65行K/V，不缓存变化的图像。改变生成噪声不得改变前缀输出/缓存；改变clean条件图应改变动态输出。

输出头将64个生成位置投影回192维并反patch为RGB速度。没有预训练编码器、VAE、语言模型、MoE、蒸馏或外部生成API；不为了匹配作者压缩率把小图缩成单格。参数量由实现实际统计，各组完全一致。

### 4. 连续目标与训练预算

像素由uint8线性映射到[-1,1]。目标图y、独立标准噪声ε，x_t=(1−t)y+tε，t均匀采样[0.001,0.999]，监督v*=ε−y。模型预测vθ(x_t,t,c,instruction)。采样从x_1=ε沿t=1→0，固定线性网格Euler：x_next=x+(t_next−t)vθ。默认16步，短流程8步；改步数另列，不把步数比当加速实测。

训练像素权重w=1+3·1[源或目标有非白像素]，RGB三个通道共享权重。全batch损失为sum(w·(vθ−v*)²)/(3·sum(w))，同时记录未加权MSE。不把每个微批局部均值直接平均；梯度累计需要整个全局batch的总分母。权重只用于训练loss，不能送入模型；test的保持/编辑mask也不能进入生成。

完整计划每组每种子3000更新、全局16请求，AdamW lr3e-4、beta(0.9,0.95)、weight_decay0.01、clip norm1，前100步线性warmup，之后cosine到3e-5。norm、bias、null/type embedding不衰减，其余矩阵衰减。所有组相同样本、t、ε、η随机流；η为每个样本独立流，text/clean也推进同样流以维持可比性。训练以每轮洗牌顺序循环，不从测试选模型。

每100步在全部val single请求上用冻结t/ε/η计算同一加权loss，按最低验证loss选点，同分取更早一步。三个组各自选点，记录被选更新数；最终测试不回改超参。短CPU诊断只跑6更新、全局4、2微批，仍使用计划标识与有效参数，不称收敛或完整三种子结果。

### 5. 评分与错误分母

评分独立读取预测图和private真值。合法输出须为对应请求唯一的64×64 RGB图，无缺失/重复/未完成。保存原始连续张量身份，导出PNG按clip到[-1,1]、缩放并四舍五入；记录clip比例和非有限值。非有限输出视失败，不能替换为白图后计成功。

逐图报告总MAE、允许编辑矩形内目标MAE、区外相对源图MAE。保持区域非空；允许矩形是整格或单字符框，区外真值必须等源图。单看总MAE会被白色背景掩盖，不能作为唯一质量分数。

独立识别在每个固定格内匹配空、3形状×3颜色及−2…2的中心偏移模板；相同距离并列则判不确定。最低归一化像素平方误差>0.02判拒绝，非空位置允许与真值中心差最多1像素。字符各在固定框比较8种点阵，误差>0.02或并列判拒绝。由识别结果计算修改目标命中、所有对象属性/数量正确、两字符逐字正确；空格也按位置评分，不只数集合。

严格整图成功同时要求：输出合法、修改目标正确、所有对象/位置与标签正确、区外MAE≤0.02、总MAE≤0.02，以及对象/字符支持框外的新增非白像素比例≤0.005。阈值在运行前冻结。它只定义此合成任务，不是通用美学或真实海报质量。

缺图、坏图、重复ID、错误尺寸、非有限、部分完成均保留在冻结请求分母，成功记0。重复提交不能挑一个正确版本。世界是重采样单位，全部编辑/链式版本一起bootstrap；三种子原分数、均值与世界区间单列，不把7个相关变体当7个独立世界。

评分反例包括：原图直接复制（保持好、修改错）、全白（背景MAE可能低）、正确目标、改对目标却抹掉另一格、错误标签、交换请求图片、缺图/重ID/坏PNG。原图和oracle只是机制校验基线，不与学习模型混报为训练成绩。

### 6. 训练与生成恢复

CPU训练必须验证6步连续与2+4恢复的model、Adam动量、scheduler/step、最优选点、验证历史、洗牌/游标、Python/NumPy/Torch RNG及各专用Generator完整payload一致。保存schema、源码/数据/模型/有效计划hash；先验证再运行，不能用新默认值覆盖旧计划。动态梯度累计只在完整optimizer边界保存；不能把半微批状态伪装成完整一步。

生成保存请求清单/游标、当前x、时间网格和下一个step、初始ε与条件η身份、实际源图/指令/model/配置hash、已完成输出身份、前缀缓存和条件编码、所有RNG。clean/text可重建前缀并与保存缓存对照；noisy不允许沿步复用前缀。暂停在0/1/7步以及跨请求边界，恢复后逐张原始张量与PNG应与连续运行一致；CPU同设置精确一致，缓存与full按FP32预先设5e-6容差，实际差另报。计时、重复预填工作和调用计数不要求一致。

应拒绝：缺字段、错shape/dtype、NaN、step越界、非单调网格、错图/指令/模型/数据/代码hash、改arm/步数/seed、错cache长度或前缀数值、负Adam方差、重复完成请求、未完成状态冒充完成、旧缓存用于noisy组。检查点hash只用于一致性，不是来源认证；只加载自己的文件。原子写新目录、拒绝覆盖；失败源/日志保留。

真实读取审计按训练/生成/评分角色记录；生成只允许当前请求指定源图和公开指令，评分才读测试真值。至少用越界读取private目标、其他请求源、测试答案三个探针验证采用路径。它不是通用OS沙箱。

### 7. CPU到八GPU

CPU先完成所有数据/像素/划分/字形目视，独立patch与RoPE/attention参考、梯度和有限差分、前缀因果性、缓存/full、文本组输入不敏感、noisy旧缓存反例，随后6步训练和生成恢复、坏状态、独立评分与包外复跑。

资源按实际P参数计：FP32权重4P、梯度4P、Adam两矩8P共16P字节，不含激活/临时/序列化；混合精度另列master副本，不能简单减半。eager每层attention分数为B·4·137²·元素字节。每请求3层前缀KV为3·2·4·72·16·元素字节。动态KV、QKV/MLP/反向另列，不能当峰值显存。PNG、未压缩像素、数据清单分别计数。

完整学习设计保持global16：1GPU micro4×accum4；2GPU每rank micro4×accum2；4GPU每rank micro4×accum1；8GPU每rank micro2×accum1。样本列表先全局确定再分rank。全局权重分母all-reduce，DDP平均梯度前各rank使用world_size·local_sum/global_denominator；梯度累计同样只除一次总分母。余数不复制样本凑数，要明确drop或变长全局batch。

各规模先FP32一致性，之后BF16单列质量/误差；固定硬件、软件、精度、global batch、warmup与测量窗口，记录总wall、更新/秒、样本/秒、峰值allocated/reserved、通信和保存耗时。小模型可能通信主导，不承诺八卡快八倍。4/8卡额外FSDP仅作扩展设计，记录reshard/通信/峰值，不用16P除卡数冒充实测。无默认云GPU费用。

DDP恢复先要求相同world size、rank数据游标与每rank RNG，并由barrier约束同一步原子提交；改变world size是单独迁移实验，不能承诺bitwise相同。1/2/4/8卡设计各有6与2+4状态对照与故障注入，实际未运行时保留设计状态。

### 8. 可保存与复查的产物

完整包包含原始数据、协议、模型、训练、生成恢复、独立评分、资源估算和workflow入口。每次运行使用新目录，保存有效配置、数据和代码身份、实际读取记录、失败与图片。张量由读者自己的流程产生；示例结果和新运行分开保存。

完整CPU包之外，可下载本页交互的[计算源](/labs/151-preserve-edits/image-generation.mjs.txt)和[独立参考表](/labs/151-preserve-edits/interactive-reference.json)。它们只计算形状与可见性，不执行神经网络。

### 9. CPU实施中明确下来的约定

离线prepare-views把统一private/truth.jsonl拆成train/val/test三个文件，train/val只保留single。运行时使用2412/318/399条视图，图片不重复复制；训练、验证、生成、评分按角色打开各自文件。`source_data_hint`只是原始默认目录布局提示，实际加载路径由显式`--data`给出，数据身份绑定原manifest及视图manifest。生成不读取测试或统一真值，恢复核验可以重读已经提交请求的合法源图。

短诊断采用updates6/global4/micro2/warmup1/每2步验证/验证前4条，完整训练仍采用原3000/global16/warmup100/每100步全验证。验证噪声按请求ID固定，三组训练共用相同样本和epsilon/time/eta流。重采样区间固定1000次、seed151、世界为整组单位、95%百分位；缺失/无效输出只在未定义的连续误差中缺值，在成功率分母中仍计失败。

text分支的condition_proj没有梯度，clean/noisy分支的null没有梯度；实际Adam覆盖按分支验证49/50个参数状态。架构参数总量相同，实际条件投影算量及已分配状态不完全相同，不能称相同FLOPs。16P是所有参数均分配状态时的条件算术。未来DDP实现先按这些未用参数处理归约，例如显式`find_unused_parameters=True`并核对每rank梯度；不能直接假定默认包装能处理该图，也不在未经验证时开启static_graph。[PyTorch 2.9参数说明](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)。

恢复比较以完整tensor/primitive payload、原始张量和PNG为准，同时验证每份文件自己的hash。PyTorch将tensor storage和pickle元数据放在ZIP成员中；不同路径入口可以改变容器根名，容器字节不同不自动意味着张量不同。[保存格式说明](https://docs.pytorch.org/docs/2.9/notes/serialization.html)。本次对所有差异核了规范化成员内容与实际tensor值，没有省略文件完整性检查。使用weights_only加载不保证损坏文件不会触发解析异常，文件评分须将该失败留在分母，不能临时改为加载任意Python对象。

oracle_chain和rollout_chain从同一冻结链清单取前N链，第二步请求逐条配对。rollout的第二步输入为第一步实际输出按同一规则导出的像素；评分的保持误差也相对这个实际提供的源图，整图目标仍是原始两步指令的真值。分别报告首步、最终步和两步都成功，不用正确中间图替代真实链式结果。

</details>

## 8. 六个检查问题

<details class="check-question"><summary>1. 蓝圆变绿但另一格消失，是否编辑成功？</summary>

修改目标命中不够。还必须保留其他对象、位置、标签及区外像素；应分别记修改与保持，再判断严格成功。

</details>

<details class="check-question"><summary>2. 为什么测试图重复文件名改一改仍不能跨划分？</summary>

身份由像素与世界关系决定。相同像素、同世界派生状态和编辑链必须在同一划分中，改文件名不会创造独立信息。

</details>

<details class="check-question"><summary>3. noisy首步缓存为何不能一直用？</summary>

固定η只固定噪声样本，c_t仍随t变化。前缀输入改变，旧K/V不再代表当前条件；完整重算是正确对照。

</details>

<details class="check-question"><summary>4. 两个微批的loss直接平均，总能等于大批量吗？</summary>

不能。非白像素数量不同时权重分母不同。应累计加权误差的分子，并用整个全局batch的统一分母归一。

</details>

<details class="check-question"><summary>5. 缺失两张图片，能否只在剩下的图片上报告成功率？</summary>

不能，缺失仍算失败并保留冻结分母。只有无法定义的连续误差才另列有效样本分母，两者不能混用。

</details>

<details class="check-question"><summary>6. 6步连续与2+4恢复相同，证明模型学会了什么？</summary>

它证明采用状态和随机流可重放，不证明图像质量。当前实际输出仍失败；学习假设要在完整矩阵、冻结评分与多个种子下检验。

</details>

回到[混元图像专题](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)和[Image3.0带读](/zh-cn/papers/hunyuan-image30)，可以对照哪些机制借鉴了研究问题，哪些布局是本书原创。连续路径的推导见[flow matching](/zh-cn/course/16-multimodal/flow-matching)。


## Seed图像增量：分数、任务条件与调用预算

<div id="seed-image-companion"></div>

[Seed图像专题](/zh-cn/models/seed-image)、[Seedream](/zh-cn/papers/seedream)、[SeedEdit](/zh-cn/papers/seededit)、[RewardDance](/zh-cn/papers/rewarddance)与[Hyper-BAGEL](/zh-cn/papers/hyper-bagel)把本实验接到生成、编辑、奖励和加速原文。网页上的两套交互分别比较奖励分母与完整请求成本。

下载[Seed图像原创伴随包](/labs/seed-image/seed-image-v1.zip)，解压后在包目录执行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

标准库程序运行20组固定数学核查，包含199个公开数值转录及原创反例。随包实际记录可以用`python -B verify_saved.py reference-run`检查。复核器不调用生成计算模块，而按固定已知答案逐字段核对；浮点容差与范围在README中明示。它不产生神经模型或GPU成绩。

包内DESIGN.md冻结三组任务信息消融：无标签、任务标签、标签加准确指令，共9个作业；512个既有世界各派生局部改色、整体配色、指定格移动，保持原划分。三组共享主干与新增640参数，按同预算训练和独立修改/保持/联合成功评分。A组刻意缺任务信息，因此解释为信息消融，不声称同等输入下架构更优。

设计另给342个中英请求、每题4候选的可选服务评价合同，以及CPU、1/2/4/8GPU的全局分母和状态恢复。新增训练、服务导入和多卡入口仍为设计，尚未实现或执行；当前原Lab151诊断与完整学习矩阵状态不变。没有默认云GPU费用。

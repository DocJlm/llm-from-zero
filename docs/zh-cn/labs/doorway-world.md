---
{
  "id": "lab-doorway-world",
  "title": "门后还有什么：观察、不确定性与持久世界",
  "description": "原创门后书架实验：成对观测、概率、M/S/V、持久PLY、独立评分、恢复队列与CPU至多GPU设计。",
  "kind": "lab",
  "part": "世界生成与重建",
  "order": 169,
  "sourceChecked": "2026-10-25",
  "prerequisites": [
    {
      "id": "course-video-time-evidence",
      "title": "视频中的时间证据",
      "link": "/zh-cn/course/16-multimodal/video-time-evidence"
    },
    {
      "id": "model-hunyuan-3d",
      "title": "混元三维",
      "link": "/zh-cn/models/hunyuan-3d"
    }
  ],
  "related": [
    "model-hunyuan-world",
    "paper-hunyuan-world1",
    "paper-worldmirror",
    "paper-worldplay",
    "paper-hunyuan-world2",
    "model-hunyuan-video",
    "model-hunyuan-image",
    "lab-star-surface",
    "resource-memory-ledger"
  ],
  "sources": [
    {
      "title": "HunyuanWorld1.0 v2",
      "url": "https://arxiv.org/abs/2507.21809v2",
      "version": "22页；全景、分层资产与实验"
    },
    {
      "title": "WorldMirror v1",
      "url": "https://arxiv.org/abs/2510.10726v1",
      "version": "21页原始方法"
    },
    {
      "title": "WorldMirror v2",
      "url": "https://arxiv.org/abs/2510.10726v2",
      "version": "后修订选段采用，15页文字/12页图，不宣称全文"
    },
    {
      "title": "WorldPlay v1",
      "url": "https://arxiv.org/abs/2512.14614v1",
      "version": "18页原始动作、记忆与上下文蒸馏"
    },
    {
      "title": "WorldPlay v2",
      "url": "https://arxiv.org/abs/2512.14614v2",
      "version": "后修订选段采用，12页文字/10页图，不宣称全文"
    },
    {
      "title": "HY-World1.5系统技术报告",
      "url": "https://3d-models.hunyuan.tencent.com/world/world1_5/HYWorld_1.5_Tech_Report.pdf",
      "version": "20页；与WorldPlay研究论文分列，WorldCompass独立正文未纳入"
    },
    {
      "title": "HY-World2.0 v1",
      "url": "https://arxiv.org/abs/2604.14268v1",
      "version": "44页；生成关键视图、重建与逐场景优化"
    },
    {
      "title": "HY-World2.0固定源码",
      "url": "https://github.com/Tencent-Hunyuan/HY-World-2.0/tree/df9988efb87bfc0f4947eb3889411cf957478b06",
      "version": "采用坐标、先验、RoPE、对齐与高斯优化范围"
    }
  ],
  "code": "labs/155-doorway-world/README.md",
  "hardware": "CPU诊断/恢复与独立评分已核；完整训练和多GPU为执行设计，DDP/BF16运行时未实现",
  "goals": [
    "区分观察与生成假设",
    "保存一个场景再回读几何与碰撞",
    "固定失败分母与成对布局汇总"
  ]
}
---

# 门后还有什么：观察、不确定性与持久世界

站在入口，一块隔板挡住后墙。隔板后可能有书架，也可能只有空墙。先给模型一张入口照片，再加一张侧面照片，最后要求它交出可以保存、回访和做碰撞查询的场景：哪一步增加了证据，哪一步只是把猜测保存下来？

本实验用原创小房间把这些问题分开。数据、训练恢复、文件回读与评分已有短诊断；M双视图的两个测试世界仍为0/2联合成功。完整训练预算另行给出，不用短流程代填学习效果，也不声称复现HY-World的大模型。

## 1. 先造一对入口完全相同的房间

两间房共享隔板、墙色、灯光和相机，唯一差别是后方书架有无。书架被隔板完全挡住时，两张入口图逐像素相同。训练材料中两个分支各占一半，因此同一入口不能唯一决定隐藏答案。

设模型给“有书架”的概率为p，同一预测要同时面对真值0和1。成对Brier误差是：

$$
\overline L_{\rm Brier}=\frac{p^2+(1-p)^2}{2}.
$$

它在p=0.5时最小，为0.25。若必须选一个分支，相同输入就会选同一个答案，所以每对恰有一半正确。不能为了让测试好看，依据文件名、调用次序或真值分支改变随机数。

<HiddenBranchLab />

加上侧面C1后，书架会露出来。在这两个候选之间，输入已经能区别答案，双图模型才有理由被要求区分它们。原本的单图预测仍要独立保存，不能一边看侧面，一边把结果记成只用了入口。

## 2. 米、相机和数据划分都要固定

房间X向右、Y向上，内部X从−3到3米、Y从0到3米、Z从−6到0米。入口位于Z接近0的一侧，沿负Z向里看。六面墙有厚度；隔板也是实体盒，不是没有背面的图片。

隔板中心为`(px,1.5,pz)`，半尺寸`(pw,1.5,0.1)`。px在[−0.12,0.12]，pw在[0.75,0.95]，pz在[−2.7,−2.3]米之间；墙的三个线性颜色通道各在[0.25,0.75]之间。书架由固定六个盒组成，其形状是解码器公开的任务先验。模型学习隔板三个数、墙色三个数和书架概率，不能宣称从照片恢复了任意家具结构。

图像为96×64像素，针孔相机`fx=fy=80,cx=47.5,cy=31.5`。相机坐标向右、向下、向前；c2w把相机坐标变到世界坐标。给定像素和相机Z深度d，先恢复相机中的点：

$$
\mathbf x_c=dK^{-1}[u,v,1]^\top.
$$

再用c2w变到世界中。这个d不是相机到点的欧氏距离；越靠图像边缘，两者越不一样。保存的浮点深度保留米数，显示PNG只帮助看图，不能当米制数组使用。

每个世界保存入口C0、侧面C1、12个训练目标相机和12个保留相机。只给C0时，C1也属于未提供的观测，报告中另列，不伪装成已见视角。训练之前先检查入口相同、入口无书架像素、侧面书架至少可见1%；失败就修数据构造，不删掉困难布局。

| 数据档 | 训练布局对 | 验证布局对 | 测试布局对 | 分布外布局对 |
|---|---:|---:|---:|---:|
| 独立短诊断 | 2 | 1 | 1 | 无 |
| 完整CPU | 128 | 32 | 40 | 64 |
| GPU扩展设计 | 2048 | 256 | 512 | 本版本未生成 |

一对包含两个世界，同一布局绝不跨划分。CPU的OOD一半把隔板半宽增加到[0.96,1.10]米，另一半把一个墙色通道改到[0.76,0.90]，一次只变一个因素。它们有意超出模型输出的训练范围；表现不好不能通过测试时扩大输出范围来掩盖。

渲染只采用固定无阴影Lambert模型，没有间接光或投影阴影。因此隐藏书架不会通过地上的阴影泄露到入口图。这个限制是保证不可辨识条件的实验设计，不是完整真实世界的光学模型。

## 3. 三个小模型交出不同的东西

每张RGB经过四个3×3卷积，通道16、32、64、96，步幅2；图像逐层缩小，最后96×4×6展平为2304个数，再变成128维。已知相机的12个位姿数和4个归一化内参数也进入编码。多张图先各自编码，再对实际有效视图取平均。

| 配置 | 接收什么 | 输出什么 | 参数数 |
|---|---|---|---:|
| M | 训练时一半完整布局只用C0，一半用C0+C1；测试分开报告 | 六个连续参数与书架概率 | 409991 |
| S | 始终只用C0 | 同一参数形式，但独立训练 | 409991 |
| V | 与M相同的观测模式，另给目标相机与像素位置 | 该目标视图的RGB、Z深度和命中概率 | 430597 |

M/S的前六个输出经sigmoid映射到规定区间，第七个数变成概率。选定分支后，解码器生成墙、隔板和可选书架。默认p严格大于0.5才选书架；p=0.5选空墙。

V把128维条件、16个目标相机数和18个像素位置编码数拼成162维输入，经两层128宽MLP输出5个数。它可以画新视图，却没有提供持久网格和碰撞几何；这些项目记null，而不是零误差。

M/S每世界的损失为归一化六参数均方误差加书架BCE：

$$
L=\frac16\sum_{j=1}^{6}(\widehat q_j-q_j)^2
-b\log p-(1-b)\log(1-p).
$$

q表示按训练范围归一后的参数，b是真值分支。V使用真实有效像素上的RGB绝对误差、按10米缩放的深度误差和命中BCE；预测把像素判成无效，不能免去真值本应有效位置的误差。

分支采样另用16个公共取点`u=(i+0.5)/16`，当u小于p时选书架。原始概率按输入摘要缓存一次，选中的场景在整个回访期间保持不变。改变观察位置不能顺便重抽答案，否则检查的就不是同一个世界。

## 4. 先确认选点和恢复，再讨论学会了没有

[下载评估练习包](/labs/155-doorway-world/doorway-evaluation-v1.zip)，解压后进入155-doorway-world目录。包内有当前源码、四布局对诊断数据、明确分开的truth，以及三个原创微型推理权重。完整训练状态与依赖环境没有随包分发；成员与省略文件摘要见PACKAGE_MANIFEST.json。环境组合为Python3.13.7、PyTorch2.9.1+cpu、NumPy2.3.5、Pillow12.3.0。

本实验采用AdamW，目标学习率3e−4，前100次更新线性warmup，之后余弦降到3e−5，weight decay为0.01、梯度裁剪1。诊断只有12步，仍保留同一warmup，不为了制造好结果偷偷改成另一个训练问题。

step0也参加验证选点。M/S按归一化参数MSE加BCE选择，V按固定验证相机和像素损失选择；每100更新及预算末次验证，差不超过1e−9时取更早步。M的单/双观测各占一半，S只单图。测试与OOD不参与选点。

如果要复验连续12步和5+7恢复，可在PowerShell中运行下面的完整短检查。输出放新目录，循环中的模型名会展开为M、S、V：

```powershell
foreach ($model in @('M','S','V')) {
  python -B cli.py train --profile diagnostic --model $model --seed 17 --data data-diagnostic-v1 --out "my-runs/train-$model-v1"
  python -B cli.py train --profile diagnostic --model $model --seed 17 --data data-diagnostic-v1 --stop-after 5 --out "my-runs/half-$model-v1"
  python -B cli.py train --profile diagnostic --model $model --seed 17 --data data-diagnostic-v1 --resume "my-runs/half-$model-v1/local-checkpoints/step-000005.pt" --out "my-runs/resume-$model-v1"
}
python -B check_recovery.py --results my-runs --out my-recovery.json
```

已有真实比较中，M/S各85个、V为91个张量叶以及完整状态、后七步采样/loss/学习率相同；这些重复检查共执行72次优化更新，最长一次12步。检查点保存模型、优化器、调度位置、随机状态、采样历史、最佳选点和数据/源码签名。只有模型权重相同，不足以证明训练可以正确续接。

M/S最终选step0，V选step12。保留step0说明短流程没有改善该验证目标，不能为了符合“训练应该有效”的预期改选最后一步。旧训练结果中的完整checkpoint路径是历史记录，包中没有相应状态；要恢复训练，应使用自己刚保存的checkpoint。

## 5. 输出文件能重新打开，还要查里面是否正确

M/S导出`scene.json`、带颜色三角形的`mesh.ply`和独立`collision.json`。场景是多个闭合盒的集合，允许接触和重叠，不声称是布尔并集后的单一流形。

网格回读路径直接读取PLY中的顶点与面，通过三角形/BVH求交生成画面；不能再拿原预测参数走一遍真值生成器来冒充独立检查。真值使用解析盒和表面片，几何主分数只看隔板与可选书架，六面固定墙另列，防止大面积正确墙掩盖目标物错误。

<PersistentWorldLab />

两个正确解析场景的联合门通过。错误分支可以在入口几乎看不出区别，回访差也是零，但目标几何F1约0.7494、隐藏分支与碰撞门失败。整体放大三倍的F1为0；黑色资产仍挡住光线，几何与覆盖可以通过，RGB却失败。颜色为零不能被当成没有表面。

球的半径固定为0.2米，沿64条预定线段探测：32条通道、16条隔板、16条书架路径。解析球—盒与输出三角网格分别做连续距离判断，包含面、边、角和起点已在内部的情形。把盒沿各轴扩0.2米只是一种宽阶段近似，会在角部多报，不能直接充当精确球碰撞。

只想看模型凭观测能生成什么，可以单独下载[推理资产包](/labs/155-doorway-world/doorway-assets-v1.zip)。里面有观测、原创选点权重、预测、四份场景和导出、回读入口。要与真值对照打分，请用上面的评估练习包。原推理资产包有 80 个文件，在项目目录外重新渲染时，116 个输出文件逐字节一致。现用资产包多了一份来源说明，共 81 个文件。

在推理资产包的根目录、评估练习包的 `155-doorway-world` 目录里，`BOOK-LICENSE.txt` 和 `THIRD_PARTY_NOTICES.md` 放在一起。旧包少了后一份文件时，先[核对版本并补存说明](/zh-cn/resources/#lab-package-notices)。

## 6. 把失败也放回分母

双图联合成功要同时满足以下门：

| 项目 | 固定要求 |
|---|---|
| 已见RGB | MAE≤0.05 |
| 12个未见视图 | RGB MAE≤0.08，Z MAE≤0.10米 |
| 真值有效像素覆盖 | 至少99% |
| 目标物几何 | 0.05米阈值下F1≥0.90 |
| 隐藏分支 | 正确且与实际网格中的书架相符 |
| 64条碰撞 | 两种表示均无漏碰，误碰最多1条，盒与网格内容相符 |

表面按每个面16×16位置采样，剔除埋在其他目标盒内的面元，按真实面积加权；重合外表面只计一次。精度从输出表面出发，完整性从真值表面出发，F1逐世界计算。主评分没有逐帧重新缩放或对齐来改善误差。

图像分母固定为真值有效像素。输出缺命中的位置分别罚RGB误差1、Z误差10米，并降低覆盖率。书架ROI取两分支真值的差异区域，无书架世界也使用同一区域。重投影另报共同可见比例、拒绝率和匹配误差；没有共同点时误差为null，不能填零。

| 真实短诊断M双图 | 目标几何F1 | 未见Z MAE | 联合成功 |
|---|---:|---:|---|
| 无书架输入 | 0.3356 | 0.5811米 | 否 |
| 有书架输入 | 0.6702 | 0.1399米 | 否 |

只有一个独立布局对，0/2不能解释成完整CPU测试成功率。按整对布局做2000次bootstrap时，每次只能重新抽到这一对，区间退化为[0,0]，并不证明总体成功率一定为零。世界计数的Wilson95%参考约为[0,0.6576]，也带有忽略对内相关性的限制。

单图不要求通过完整隐藏真值的联合门，报告C0约束、几何误差与概率校准；V没有网格/碰撞，也不参加资产联合率，仍保留共同图像结果。跨seed均值和样本标准差只有17、29、43三个完整报告齐全才产生。目前仍缺29和43，不能把相同布局重复运行三次冒充三个独立训练seed。

## 7. 可恢复队列与CPU至多GPU设计

从练习包先使用已有选点，暂停在一个世界后再继续：

```powershell
python -B run_cli.py evaluate --data data-diagnostic-v1 --run results/train-M-v1 --mode single --split test --out my-evaluation --max-worlds 1
python -B run_cli.py evaluate --data data-diagnostic-v1 --run results/train-M-v1 --mode single --split test --out my-evaluation
python -B run_cli.py evaluate --data data-diagnostic-v1 --run results/train-M-v1 --mode dual --split test --out my-evaluation
python -B run_cli.py evaluate --data data-diagnostic-v1 --run results/train-V-v1 --mode dual --split test --out my-evaluation
```

对象清单在开始时固定，第一条命令仍保留全部两个世界的分母。相同输入按内容摘要复用，同一预测分别与两个真值评分。完成后再次执行相同命令，只验证已保存文件，不再推理。工作进程明确失败时留下失败行；数据或完成记录被改坏时停止，不能把实验损坏当成模型误差悄悄跳过。

恢复检查实际发现过Windows启动器已退出、工作解释器仍在运行的情况。当前由真正工作进程记录身份和终态，核对操作系统中的进程状态，不能只看锁文件。详细缓存与未知部分工作量的边界见[运行说明](/labs/155-doorway-world/RUN_GUIDE.md.txt)。

| 档位 | 全局世界数/更新 | 每配置每seed更新预算 | 数据 |
|---|---:|---:|---|
| CPU诊断 | 4，即2完整布局对 | 12 | 独立4对 |
| CPU完整 / 单GPU等价 | 16，即8对 | 4000 | 同一CPU数据 |
| 单至多GPU扩展 | 64，即32对 | 20000 | 独立扩展数据 |

三个模型、三个seed的完整CPU预算为36000更新，GPU扩展为180000更新；这些仍是设计预算。先生成完整CPU数据，再开始对应训练：

```powershell
python -B cli.py generate --profile cpu-v1 --out data-cpu-v1
python -B cli.py train --profile cpu-v1 --model M --seed 17 --data data-cpu-v1 --out my-M17-cpu
python -B run_cli.py evaluate --data data-cpu-v1 --run my-M17-cpu --mode dual --split test --out my-cpu-evaluation
python -B run_cli.py evaluate --data data-cpu-v1 --run my-M17-cpu --mode dual --split OOD --out my-cpu-evaluation
```

多卡时必须先生成同一张全局组清单，再按完整组切分。CPU等价档1/2/4/8个rank分别拿8/4/2/1对；扩展档分别拿32/16/8/4对。默认DDP对rank梯度平均，局部损失和应按全局世界数N缩放：

$$
L_r^{\mathrm{backward}}=\frac{\mathrm{world\_size}}{N}\sum_{i\in r}L_i.
$$

microbatch之间累积，no_sync覆盖前向与反向，最后才同步、裁剪和step。精度、scaler、每rank随机状态和全局采样游标都属于恢复合同；改变设备数后需要单列数值等价检查。

本包的多卡材料是[分组与恢复执行设计](/labs/155-doorway-world/distributed-contracts.json)，DDP/BF16训练运行时尚未实现，也未实跑。现有CUDA入口是单设备分支，不提供一个看似可执行却没有实现的多卡命令。完整CPU/GPU学习效果、吞吐、峰值内存与费用没有用诊断日志外推。

参数内存只是起点：FP32权重约4P字节，权重、梯度与Adam两矩合计通常至少16P；还要加图像特征、V的像素查询、网格/BVH和多视图数组。分开计编码、查询、导出、渲染、评分的耗时，才知道瓶颈在哪里。进一步看[资源与实测记录](/zh-cn/resources/memory-ledger)。

## 8. 六个检查问题

<details class="check-question"><summary>入口图片相同，确定性分支分类为什么恰好50%？</summary>

每对有一个0和一个1，却共用相同预测。因此恰好一对一错。把真值分支藏进文件名、seed或调用次序会破坏这个条件，不能算识别能力。
</details>

<details class="check-question"><summary>侧面看见了书架，可以把新结果记成单图测试吗？</summary>

不可以。它增加了区分答案的信息，必须归入双视图条件。原来的单图预测单独保存，才能衡量额外观测带来什么。
</details>

<details class="check-question"><summary>回访误差为零，为什么还要测几何与碰撞？</summary>

错误场景也能每次渲染成同一幅图。独立真值几何与固定路径能发现稳定的漏书架、尺度和碰撞错误。
</details>

<details class="check-question"><summary>预测把困难像素标成无效，为什么误差不能就不算它？</summary>

否则模型可以通过删除困难区域降低均值。真值有效像素决定固定分母，缺命中受到RGB/Z惩罚，并同时降低覆盖率。
</details>

<details class="check-question"><summary>两张卡各自把损失平均，再把两个microbatch平均值相加，必然等价吗？</summary>

不必然。局部有效样本数和累积次数会改变权重。要按完整更新的全局分母缩放，匹配DDP的rank平均，再只做一次更新。
</details>

<details class="check-question"><summary>一个布局对的bootstrap得到[0,0]，能证明总体成功率为零吗？</summary>

不能。重采样没有创造新的独立布局，每次只能抽回同一个失败例子。它提醒我们数据不足，而不是消除了不确定性；还需要完整训练和预定的独立测试。
</details>

继续阅读：[混元世界专题](/zh-cn/models/hunyuan-world)、[World1带读](/zh-cn/papers/hunyuan-world1)、[WorldMirror带读](/zh-cn/papers/worldmirror)、[WorldPlay带读](/zh-cn/papers/worldplay)、[World2带读](/zh-cn/papers/hunyuan-world2)与[门后世界实验](/zh-cn/labs/doorway-world)。还可对照[混元三维](/zh-cn/models/hunyuan-3d)、[视频中的时间证据](/zh-cn/course/16-multimodal/video-time-evidence)和[资源记录](/zh-cn/resources/memory-ledger)。


## 继续阅读Seed空间机制

[Seed空间路线](/zh-cn/models/seed-spatial)区分资产补全与已观察空间重建。[DA3相机交互](/zh-cn/papers/depth-anything-3#spatial-camera)检查Z深度与坐标方向，[评价交互](/zh-cn/papers/depth-anything-3#spatial-evaluation)检查共同尺度和固定分母。下载[空间CPU伴随包](/labs/seed-spatial/seed-spatial-v1.zip)，解压运行`python -B run.py --out outputs/my-run`，再用`python -B verify_saved.py outputs/my-run`复核保存结果。增量训练设计不改变本实验既有失败结果。

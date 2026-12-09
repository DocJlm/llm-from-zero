# Lab109：潜表示与条件图像生成

## 从一次生成读懂整组结果

给模型一个请求，画一个右下角的绿色方形。它有可能画出了绿色方形，却把它放在左下角。也有可能三个属性都对，图形边缘却离最近模板太远。这两类图都留在原始结果里。

四条路线各用三个训练种子。对每套训练完成的权重，再交叉使用两种步数、两档引导和两个采样种子。每个作业包含 24 种请求，每种请求 128 次。一个作业就是 3,072 张图。

| 路线 | 正式采样作业 | 生成张数 | 通过模板判定 | 通过且符合请求 |
| --- | ---: | ---: | ---: | ---: |
| 原图像素 | 24 | 73,728 | 0 | 0 |
| 普通 AE | 24 | 73,728 | 0 | 0 |
| KL | 24 | 73,728 | 0 | 0 |
| VQ | 24 | 73,728 | 45 | 11 |
| 合计 | 96 | 294,912 | 45 | 11 |

另外四个初始去噪器对照各生成 3,072 张，共 12,288 张，均未通过模板判定。全部输出都保留。对训练后的 2,304 组请求，按原先指定的条件成功率、变体覆盖和总变差距离逐组判断，没有一组同时达到三项要求。12 套去噪器的开发集有条件噪声预测误差却都低于零预测。知道怎样从含噪数据中估计噪声，还不能保证从随机起点出发就能画出足够精确的图。

先看[每个设置的分母和评分](../../research/first-edition-review/part16-conditional-diffusion/all-repeats/summary.json)，再用[逐条件表](../../research/first-edition-review/part16-conditional-diffusion/all-repeats/by-condition.csv)查同一个条件的三个训练结果。若想固定路线、模型和初始噪声，只切换步数和引导，可查[四格联合计数](../../research/first-edition-review/part16-conditional-diffusion/all-repeats/factorial.json)。

在完整仓库根目录可从原评分重新生成这两份表。下方下载包聚焦潜空间的 72 个作业，包内命令按 `START.txt` 执行。

```powershell
python -B -X utf8 research/first-edition-review/part16-generation-statistics.py --out all-runs
python -B -X utf8 research/first-edition-review/part16-generation-factorial.py --summary all-runs/summary.json --out all-runs/factorial.json
```

## 同样生成 3,072 张，计算量为什么不同？

取像素路线、训练种子 202、采样种子 11，每批 32 张，一共 96 批。16 步时，模型每批调用 16 次，合计 1,536 次。引导强度为 3 时，同一次调用里拼入有条件与空条件两份输入，所以每次调用要算 64 份。右边两列分别记录程序里计时段的实测秒数和整个进程的峰值工作集。

| 步数 | 引导 | 模型调用数 | 按单分支计的样本评估次数 | 计时段（秒） | 进程峰值（MiB） |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 1 | 1,536 | 49,152 | 425.2 | 329.5 |
| 16 | 3 | 1,536 | 98,304 | 798.4 | 380.0 |
| 64 | 1 | 6,144 | 196,608 | 1,469.9 | 331.3 |
| 64 | 3 | 6,144 | 393,216 | 2,917.8 | 378.4 |

采样计时从准备好模型、起点和计划文件后开始，包括评分和分片写盘。潜路线还包含解码，原报告没有单独测量解码耗时。作业之间有并行，时间受其他进程负载影响。上述数值适合对照这里的调用方式，不能直接外推成其他设备的耗时或费用。

训练侧，第一阶段有 27,000 次更新，去噪阶段有 72,000 次更新，每次各取 24 个样本。样本可以重复出现。去噪器在 1,728,000 次样本呈现中有 173,249 次使用空条件。另有 280 次更新专门核对恢复过程。[逐作业原件](../../research/first-edition-review/part16-lab109-job-inventory.json) · [资源核算](../../research/first-edition-review/part16-b-resources.json) · [计数与检查程序](../../research/first-edition-review/part16-b-resources.py)

## 同一批图，独立训练三次会差多少？

把普通 AE 用三个种子各训练 3,000 次更新，分别重建相同的 216 张训练图，模板接受数为 216、0、216。先看图上的竖线。每条曲线在这里的高度就是相应种子的接受数，因为这一批的最近距离都没有并列。种子 101 和 303 的最大误差分别为 0.00881 和 0.00860，都在接受半径内。种子 202 最接近模板的一张也有 0.01183，超过了 0.00967 的门槛。

![三次普通 AE 训练在相同 216 张训练图上的最近模板误差累计计数](results/b-training-repeats-v1/ae-training-errors.png)

下表每格斜杠左边的三个数依次对应训练种子 101、202、303，右边是各自的分母。KL 后验抽样每张原图解码四次，先逐张评分再汇总。

| 模型与解码方式 | 训练集 | 开发集 | 组合留出集 |
| --- | --- | --- | --- |
| 普通 AE | 216、0、216 / 216 | 42、0、53 / 72 | 11、0、12 / 96 |
| KL 后验均值 | 0、0、23 / 216 | 0、0、1 / 72 | 0、0、0 / 96 |
| KL 后验抽样 | 280、41、74 / 864 | 34、2、3 / 288 | 41、0、1 / 384 |
| VQ | 195、150、137 / 216 | 1、1、0 / 72 | 0、0、1 / 96 |

若问训练之间的波动，先给每个种子算一个通过率。普通 AE 在训练集上的三次平均通过率为 66.67%，样本标准差为 57.74 个百分点。这里把三个通过率分别减去均值，平方后相加，除以 2，再开平方。KL 同一组权重的四次抽样共用一次训练，计算训练之间的样本标准差时仍有三个值。

[逐项结果](results/b-training-repeats-v1/summary.json)保留各划分、各次训练的全部计数、通过率和整图、前景、背景、细线误差。可在仓库根目录用 Python 3.11 或更新版本从 8,064 份重建评分复算。

```powershell
python -B -X utf8 research/first-edition-review/part16-first-statistics.py --out my-reconstruction-stats.json
```

进入去噪训练前，还要核对每份缓存属于哪组权重。九份缓存的 216 行原图顺序完全相同。只把缓存数组换成同路线另一种子的数组，18 种错配在载入时全部被拒绝。这个对照在临时目录完成。[载入记录](../../research/first-edition-review/part16-conditional-diffusion/cache-control.json) · [复核代码](../../research/first-edition-review/part16-denoiser-cache-control.py)

## 同一套权重，换两份随机数

在开发集的 72 张图上，先把同一张图在八个加噪时间的噪声均方误差等权平均，再对图片求平均。给模型颜色、形状和位置，用最终 EMA 权重作预测，得到下表。每列使用该次训练登记的评估随机数。原图每张有 3,072 个坐标，潜表示每张有 256 个，不能直接用这一列数给生成图像的质量排序。

| 路线 | 101 | 202 | 303 |
| --- | ---: | ---: | ---: |
| 像素 | 0.043513 | 0.041072 | 0.042659 |
| 普通 AE | 0.216573 | 0.214248 | 0.202949 |
| KL | 0.526263 | 0.523981 | 0.523435 |
| VQ | 0.291037 | 0.276944 | 0.281754 |

把时间固定到 64，KL 的三个种子分别有 60、66、54 张图在提供条件后误差下降。比较两种权重时还要注意另一件事。固定第一套 KL 模型，光把两份标准正态数组从 101 换成 202，给定条件的误差就从 0.40376 变成 0.39058。两份数组分别用于从后验抽样和向潜数组加噪。交叉对照保留三套编码器、各自的缩放系数和对应去噪器，三行三列中原先的三格逐坐标核对，另外六格是补充实验。

[每次训练的全部去噪评分汇总](../../docs/public/labs/training-repeats/denoising.json) · [九格交叉对照](../../research/first-edition-review/part16-conditional-diffusion/kl-dev64-grid/grid.json) · [下载实验包](../../docs/public/labs/training-repeats/training-repeats.zip)

解压后从含 `research` 与 `labs` 的目录执行。第一条只读取已有评分，第二条会载入随包提供的 KL 权重，使用 `START.txt` 中指定的 CPU 环境。输出目录需使用新名称。

```powershell
python -B -X utf8 research/first-edition-review/part16-denoising-statistics.py --out my-denoising.json
python -B -X utf8 research/first-edition-review/part16-kl-diagnostic-grid.py --out my-grid
```

## 三次训练，换两批起点

先只看 VQ、16 步、引导强度 1。把采样种子从 11 换成 22，三套模型的成功张数分别从 0 到 1、从 0 到 0、从 1 到 0。差值的平均数为零，样本标准差为一张。两次命中分别在第 1377 槽和第 1512 槽。后者属于右下绿方形的第 104 个组内序号，从零起算。该组 128 张图只覆盖 12 个训练变体中的 1 个，总变差距离为 0.9921875。

下载包的采样部分只列三条潜空间路线，合计 1,728 组请求，每组保留 128 张。初始网络与像素路线另计。[全部 72 个作业](../../research/first-edition-review/part16-conditional-diffusion/latent-repeats/summary.json) · [按条件查原值、配对差、均值和样本标准差](../../research/first-edition-review/part16-conditional-diffusion/latent-repeats/by-condition.csv)

在仓库根目录复算。第一条只需要标准库。第二条在配套 CPU 环境运行，按原始浮点数组制作[固定联系表](../../research/first-edition-review/part16-conditional-diffusion/sample-contacts/index.json)，包括已复核的像素和初始网络对照。每张图从左到右分红、绿、蓝三组，每组四列对应各条件的前四个输出。前四行是方形，后四行是圆形，各按左上、右上、左下、右下排列。未命中的有效图仍然显示，无效输出留透明格。

```powershell
python -B -X utf8 research/first-edition-review/part16-generation-statistics.py --routes AE KL VQ --out my-generation
python -B -X utf8 research/first-edition-review/part16-generation-contacts.py --checked-only --out my-contacts
```

## 换一套训练权重，步数与引导的关系还一样吗？

固定 VQ 和采样种子 22，追踪每一个起点。下表每格是 3,072 张图中，唯一最近模板的颜色、形状和位置都符合请求的张数。多走 48 步时，第一行在弱引导下增加 18 张，在强引导下增加 53 张。最后一列写这两个增量的差。

| 训练种子 | 16 步，引导 1 | 64 步，引导 1 | 16 步，引导 3 | 64 步，引导 3 | 强引导增量减弱引导增量 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 101 | 301 | 319 | 534 | 587 | 35 |
| 202 | 260 | 300 | 320 | 454 | 94 |
| 303 | 229 | 255 | 432 | 475 | 17 |

现在多加一道要求，输出必须同时进入接受半径。第一行的四个数就变成 1、2、1、1，两个增量的差变成 −1。沿用这个更严格的标准，第二、第三行的差分别是 0 和 2。一个指标下三次都是正值，换一个指标符号却会变。

还可以追问第二行的 0 是怎样来的。四格命中数为 0、0、1、1。按起点逐个比较，有一个起点只在强引导 16 步时成功，另一个只在强引导 64 步时成功。二者在总差值里正好抵消。只看四个总数，也可能误以为两次成功的是同一张。

## 逐图对照与分批运行记录

对照两次独立训练时，先看同一张原图。训练种子 101、202 的普通 AE 在同一批 216 张训练图上分别有 216 张、0 张通过模板判定。种子 202 的普通 AE 全图平均均方误差为 0.000294，画纯背景的误差为 0.021628。表中 `rmse` 衡量输出到最近模板的距离，`source_image_mse` 衡量输出相对原图的均方误差。选择 `route`、`split` 和 `source_id` 可定位同一幅图的两份结果，KL 使用后验均值。[1,152 对逐图评分](../../docs/public/labs/first-reconstruction/seed-101-202.csv) · [种子 202 的重建与缓存复核](../../research/first-edition-review/part16-first-stage/independent-202.json)

[B 计划的逐项进度](../../research/first-edition-review/part16-lab109-job-inventory.json)列出原始报告的路径、摘要和质量判定。种子 202 沿用种子 101 对应的[训练源码原件](../../research/first-edition-review/part16-first-stage/training-source/b_first_train.py)和恢复记录。下载包中的现行入口可用新生成的构建和恢复记录从头训练。

训练种子 101 的 32 个训练后采样作业已经齐全。四条路线各有 16/64 步、引导 1/3、采样种子 11/22 的八种设置。合计 98,304 张；另有 4 个初始网络对照、12,288 张，单独计数。VQ 在引导 1、采样种子 22 时，16 步有 4 张被模板接受，64 步有 5 张；同槽配对后两次均接受 2 张，仅 16 步接受 2 张，仅 64 步接受 3 张。第 2210 槽的同一最近模板误差从 0.01726 降至 0.00892。[16 对逐条件计数](../../research/first-edition-review/part16-conditional-diffusion/sample-steps.json) · [步数配对实验包](../../docs/public/labs/conditional-ddim/ddim-step-pairs.zip) · [第 2210 槽计算原件](../../research/first-edition-review/part16-conditional-diffusion/step-example.npz)

2026-12-09。训练种子 101 的四条路线完成 20 个训练后 DDIM 采样作业和 4 个初始网络对照。每个作业按 24 种条件各生成 128 张，保存了全部 73,728 张浮点输出及逐槽原始评分。16 步实验比较引导强度 1/3 和采样种子 11/22，64 步实验固定强度 1、采样种子 11 比较有无去噪训练。按单一设置报告质量：VQ 在种子 11、16 步、强度 1 的 3,072 张中有 3 张进入接受半径，3 张的条件都不符。换种子 22，此设置有 4 张被接受，其中 1 张符合请求。其余采样设置及训练种子使用各自的计划和记录。[采样程序](b_conditional_sample.py) · [配对评分与全部分母](../../research/first-edition-review/part16-conditional-diffusion/sample-summary.json) · [读者实验包](../../docs/public/labs/conditional-ddim/conditional-ddim.zip)

2026-12-09。像素、普通 AE、KL、VQ 各用种子 101 完成 6,000 步条件去噪训练，共 24,000 次参数更新、576,000 次样本呈现。对训练、开发、组合留出分别取八个固定时间，逐图比较零预测与四种模型预测。开发集有条件 EMA 的八点均值依次为 0.04351、0.21657、0.52626、0.29104，对应的零预测为 1.00238、0.99705、1.00131、0.99420。另核 KL 开发集照抄含噪输入的误差，从第 1 个时间的 1.95160 降至第 256 个时间的 0.00000174。[训练与评估原件](../../research/first-edition-review/part16-conditional-diffusion) · [八点诊断程序](b_denoising_measure.py) · [种子 101 复算包](../../docs/public/labs/denoising-diagnostics/denoising-diagnostics.zip)

2026-12-09。四个条件去噪训练恢复实验已经完成。每条路线把连续 20 步与两个进程分别完成的 7 步、13 步逐项比较，总共执行 160 次诊断更新。像素路线用原图，三条潜路线读取种子 101 的冻结缓存。打开报告中的 `ema_exercise`，可查看用原始权重顶替第 7 步 EMA 对两张固定输入的影响。终点探针包含原始模型和平均模型各自的噪声预测。[训练程序](b_diffusion_train.py) · [连续与断点对照](b_diffusion_resume.py) · [四路结果](../../research/first-edition-review/part16-conditional-diffusion/recovery) · [读者实验包](../../docs/public/labs/conditional-denoiser-recovery/conditional-denoiser-recovery.zip)

2026-12-09。普通 AE、KL 与 VQ 已分别完成 20 步连续训练和第 7 步恢复对照，并各用种子 101 完成 3,000 步 CPU 训练。三条路线在 216 张训练、72 张开发与 96 张组合留出图上重建。普通 AE 在三个划分的模板通过数依次为 216、42、11，VQ 为 195、1、0，KL 后验均值为 0、0、0；KL 另存四次独立抽样的逐图结果。216 条训练记录各用自己的最终权重导出潜缓存。本次训练覆盖第一阶段的一个种子，条件去噪与生成另计。[运行记录与缓存](../../research/first-edition-review/part16-first-stage) · [训练入口](b_first_train.py) · [重建与导出](b_first_measure.py) · [读者实验包](../../docs/public/labs/first-stage-reconstruction/first-stage-reconstruction.zip)

2026-11-15。G-AE、G-KL、G-VQ、G-PIX-denoiser、G-LAT-denoiser 五项构建实验已按原名称完成。在单线程 FP32 CPU、CPython 3.12.16、Torch 2.9.1+cpu、NumPy 1.26.4 下，用两张训练侧原图及固定探针核对逐变量初始化、前向、反向和状态重载。潜去噪器用给定 8×8 潜输入检验接口，未使用训练过的编码缓存。VQ 两张图的 128 个位置命中 18 个码；码本无来自重建项的直接梯度。五个模型的优化器更新数均为零。下文保留早期设计与核验范围。[实际结果](../../research/first-edition-review/part16-latent-gates) · [计算入口](b_gate.py) · [读者下载包](../../docs/public/labs/latent-construction/latent-construction.zip)

原 B 规格中“同名同形张量”的初始化说明还需要相同的取值范围。两种去噪器的 `stem.bias` 都有 32 个数，专用随机种子也相同，但对应卷积的输入通道分别为 3 和 4，fan-in 为 27 和 36。按冻结算表缩放均匀样本后，两个偏置的值不同。其他共享参数可按名称、形状、初始化规则和 fan-in 逐一比较。

> 2026-10-18类别映射补充：核Lab110八类时发现旧LDM index_synset的360（水獭）/417（气球）WNID冲突，见[两项勘误](../../research/reading/multimodal-imagenet-classmap-errata-v1.md)。本Lab原选25/187/448/992四类另核一致；完整1000类目录映射仍须逐项核验，不能由四类正确推断全表正确。旧源/规格/结果保持，所有模型作业仍未启动。

早期设计固定了原创图形输入、划分、评分合同、A 层算例索引及 B/C/D 的分层实验。D 补齐了 C 跨表资源门槛的定义，实际运行情况见本页开头的分项记录。新建环境先读[版本补充说明](ENVIRONMENT_ADDENDUM_V1.md)，旧运行报告的观测版本不直接充当安装配方。

配套章节为[怎样在潜空间按条件生成图片](../../docs/zh-cn/course/16-multimodal/latent-image-generation.md)。[候选稿](../../research/reading/multimodal-latent-image-course-candidate.md)保留制作状态与记录。先从[A读者入口](A_GUIDE_V1.md)选择一个能手算的案例，再读[原创材料规格](B_INPUTS_V1.md)；[既有算例范围](A_SCOPE_V1.md)保持历史说明。新材料是按整数规则画出的32×32图形，不是生成模型输出。

`b-inputs-v1.json`固定24个颜色/形状/位置条件、每条件16种几何与细线变体。6个完整条件组合留出；其余18条件每个12张训练、4张验证，共216/72/96张。验证集是已见条件下未见变体，组合留出集是未见的完整条件组合；二者分别报告。

`b_materials.py`只生成这些原创数组、逐图来源、供人工查看的联系表和评分器对照，不联网、不导入训练框架、不下载权重。需要生成自己的材料时，选择不存在的输出目录：

```powershell
python -X utf8 labs/109-latent-image-generation/b_materials.py --out labs/109-latent-image-generation/results/my-materials
```

依赖是NumPy与Pillow；执行前版本由实际报告记录。数组是uint8、NHWC，训练时再按规格转NCHW float32并映射到[-1,1]。联系表不能作为训练原件。评价模板全集位于独立的`evaluation-library.npy`，训练器只能读取`train.npy`与train记录，不得把评价模板或留出图送进训练。

首次材料生成已有保存结果：[11项检查报告](results/materials-first-v1/report.json)、[24条件联系表](results/materials-first-v1/contact.png)和[评分阈值](results/materials-first-v1/scorer-contract.json)。384张原图均从像素识别回原模板，384个错颜色请求和384个抹去细线反例按合同拒绝；最近模板对的中点、阈值内外和坏输入也已检查。供机器核对的15个产物保留，联系表只展示每条件的v00，并未人工逐张检查全部384图。

执行前合同里的`actual_results=null`保持原样，实际结果写在独立目录。没有模型质量、耗时或显存结果时，这些字段继续为空；不以材料检查代替完整实验运行。研究接收记录见[本批范围与下一步](../../research/reading/multimodal-latent-image-materials-v1.md)。

## B：四条路线的完整设计

[B_SPEC_V1.md](B_SPEC_V1.md)固定像素扩散、普通AE潜扩散、KL潜扩散和VQ潜扩散，给出网络、损失、缓存/尺度、条件丢弃、初始化与随机流、训练预算、采样、评价、恢复和资源记录。输入规格中“B未冻结”是其写成时状态，原文件保持；现在以这份B规格和[机器设计](b-design-v1.json)为准。

[163 个作业的执行前登记](b-plan-v1.json)包含 9 个第一阶段训练、12 个扩散训练及构建、缓存、重建、去噪、采样和恢复作业。登记时每项状态均为 `not_started`，总预算为 99,000 次主训练更新、280 次恢复诊断更新和 307,200 个生成槽。实际执行进度可从[第一阶段记录](../../research/first-edition-review/part16-first-stage)和[条件去噪与采样记录](../../research/first-edition-review/part16-conditional-diffusion)逐个作业查阅。

[首次设计检查](results/b-design-first-v1/report.json)的 18 项涵盖依赖无环、参数形状、预算分母、调度和有限算术。[逐变量形状](b-layout-v1.json)中五个模型的参数量依次为 449095、449355、449351、267523、268100。该轮只做设计核算。后续模型构建、九份冻结缓存和终点 KL 的实际检查记录见本页前部。

若要检查自己的设计副本，使用一个新目录：

```powershell
python -X utf8 labs/109-latent-image-generation/b_verify_design.py --out labs/109-latent-image-generation/results/my-b-design
```

此命令不会启动163个作业、导入Torch或重新生成384图。已有首轮直接读取。[B设计接收记录](../../research/reading/multimodal-latent-image-b-design-v1.md)保存实际检查、自审和下一步范围。

## C：原始类别条件LDM

[C_SPEC_V1.md](C_SPEC_V1.md)采用作者cin256-v2代码/配置与权重入口，固定类别映射、ImageNet验证预处理、原DDIM规则、重建、生成/人工条件评价，以及独立的CPU移植与终点修改对照。[35作业](c-plan-v1.json)全部not_started，[运行绑定](c-bindings-v1.json)中的runtime_satisfied=false：权重只做过HEAD查询，完整权重/数据/特征器与历史环境尚未取得或验证。

[修正后的有限报告](results/c-design-v2/report.json)15项通过。实际只执行手工填值的512512参数ClassEmbedder前向、指定配置的调度算术，以及旧预处理函数配当前OpenCV的小数组；没有完整LDM、权重加载、训练、真实图像FID或GPU运行。第一次过严浮点容差导致的[失败报告](results/c-design-first-v1/report.json)保持原样；修正比较容差并加入错误schedule对照，未改变实验协议。

需要另行复核时，先按[来源说明](C_SOURCES_V1.md)准备固定源码快照，再使用新目录：

```powershell
python -X utf8 labs/109-latent-image-generation/c_verify_design_v2.py --out labs/109-latent-image-generation/results/my-c-design
```

该命令不会获取checkpoint或运行35作业。已有报告可直接读取；[研究与阅读记录](../../research/reading/multimodal-latent-image-c-open-v1.md)区分实际选读、获取失败、局部检查与未执行项。

## D：多阶段、分布式与恢复

[D_SPEC_V1.md](D_SPEC_V1.md)固定53个训练配置和[250个作业](d-plan-v1.json)，覆盖全局批量/累积、FP32/BF16/FP16、EMA/缓存、双优化器顺序、完整检查点、激活重算，以及保持规范批次的多GPU推理。[跨表绑定](d-bindings-v1.json)将21个完整训练登记映射到B，执行一次、计数一次；C门槛definition_resolved=true，runtime_satisfied=false。旧C绑定中的pending是当时状态，原文件保持。

[首轮有限报告](results/d-design-first-v1/report.json)23项通过，包含452节点跨表依赖、槽位/尾批分配、预算去重和有理数反例。缓存方差合并得到49/3，错误平均分片方差是27/4；先更新生成器再重算fake会改变判别器的下一次更新。它们是有限算术，没有Torch导入、模型训练、进程组、GPU、显存或吞吐实测。

```powershell
python -X utf8 labs/109-latent-image-generation/d_verify_design.py --out labs/109-latent-image-generation/results/my-d-design
```

此命令只核设计并写入新目录。D 计划保留执行前的状态。D06 的 21 项单进程 CPU 训练已经逐一对应到 B 的训练和评分报告，合计 99,000 次更新，只在 B 计一次。D 的环境、恢复、计时、等价性等独立要求仍要分别验证。这次映射没有启动 D 的额外训练、多进程或 GPU 作业。[21 项映射与尚待检查的依赖](../../research/first-edition-review/part16-d-alias-check.json) · [D 研究记录](../../research/reading/multimodal-latent-image-d-resources-v1.md)

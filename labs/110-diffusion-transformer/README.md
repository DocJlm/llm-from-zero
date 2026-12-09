# Lab110：用Transformer预测扩散噪声

本实验配套[第 1614 节](../../docs/zh-cn/course/16-multimodal/diffusion-transformer.md)。[下载实验包](../../docs/public/labs/dit-gradients/dit-gradients.zip)后先读 `START.txt`。A 可直接查旧报告，B 可在 CPU 重做网络与梯度检查。B 的 419 项正式作业和 C 的 54 项作者模型复现作业尚未运行。D 的计划保留执行前状态，实际核验按下文分项列出。

## 先数输出头、门和分支的梯度

对同一份含噪输入连续做三次反向传播，每次记录裁剪前的梯度，前两次之后各用 Adam 更新一次。下表每格是在 54 个可学习张量中，至少有一个元素的梯度非零的张量数。三个初始化种子 101、202、303 的计数一致。

| 块调制权重 | 输出头权重 | 第一次 | 第二次 | 第三次 |
| --- | --- | ---: | ---: | ---: |
| 零 | 零 | 2 | 14 | 54 |
| 随机 | 零 | 2 | 54 | 54 |
| 零 | 随机 | 14 | 54 | 54 |
| 随机 | 随机 | 54 | 54 | 54 |

打开[原始记录](../../research/first-edition-review/part16-lab110/probe-v1/gradients.json)，查 `nonzero_names` 和 `gradients`。第一块门控的梯度取自调制矩阵里对应的行。默认设置第二次有 14 个张量出现非零梯度，同时 QKV 投影的梯度仍为零。用下面的标准库命令核对具体名称。

```powershell
python -B -X utf8 labs/110-diffusion-transformer/b_verify_probe.py
```

[网络实现](b_models.py)逐项匹配既有张量布局。[输入和采样函数](b_inputs.py)分开网络索引与数学时间，按全部噪声通道做引导。[实验程序](b_probe.py)构造一个自编码器和十五个去噪器，测量各层输出形状，据此重算主要矩阵乘加次数。共检查 930 个梯度张量，重载后输出逐元素相同。这里的 36 次反向记录来自额外的四组初始化对照，每组 3 个种子，各更新 2 次，合计 24 次诊断更新。潜数组是固定的坐标算例，没有使用已训练编码器。完整训练、缓存、续训和生成质量需要各自的运行证据。

[逐层计数](../../research/first-edition-review/part16-lab110/probe-v1/layouts.json) · [反例和采样检查](../../research/first-edition-review/part16-lab110/probe-v1/controls.json) · [环境和依赖](../../research/first-edition-review/part16-lab110/probe-v1/environment.json)

## A：先读一个保存结果

从[A读者指南](A_GUIDE_V1.md)进入，或在仓库根目录运行：

```powershell
python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py
python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py --group foundations --case 1
python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py --group components
```

读取器只核五份旧报告的身份并显示内容，35个已完成案例不重跑。组件首轮的FP64失败会原样显示，因此总览的`all_saved_reports_passed`为false；后续FP32两项接续不改写旧失败。这不表示读取失败，也不表示已经完成生成训练。

[六题与入口检查](../../research/dit-answers-check-v1.json)的9组已通过，五份旧报告35完成案例与一次FP64失败原样保留；没有重跑模型。正式页的搜索、目录、收藏、阅读恢复、手机和交互验证见[正式验收记录](../../research/reading/multimodal-dit-formal-v1.md)。作者CFG批量入口要求s≥1；s<1拒绝采样，s=1单路，s>1双路。此前交互遗漏断言的部分已按[勘误](../../research/reading/multimodal-dit-cfg-entry-errata-v1.md)修复，旧历史报告不再作为该边界的证明。

## D：一次更新的24个样本怎样分到多张卡

单进程 CPU 先有两种分法。第一种把 24 个样本一起交给网络。第二种每次只送 2 个，做 12 次反向传播，把梯度累积起来。D01 的[整批](../../research/first-edition-review/part16-lab110/environment-v2/D01-B-cpu-full/result.json)和[累积](../../research/first-edition-review/part16-lab110/environment-v2/D01-B-cpu-accum/result.json)各完成两次相同输入的算子检查。每种配置内部两次的结果一致。这一步检查了 FP32、确定性和梯度裁剪，没有载入模型权重或执行优化器更新。

接着做 D02。每套网络的两种分法都与一次只取一个样本的结果比较。双方各自从相同初值进行 4 次更新，随后另用固定的参照权重计算一次只有 17 个有效位置的梯度。16 套网络共 32 个配置，做了 256 次诊断更新和 160 次梯度比较。61,111,700 个坐标里有 38,344,964 个与参照数值不完全相同，但全部落在各自的误差限内。整体相对误差最大约为 2.565×10⁻⁶。这里检验的是裁剪前的梯度。断点续训的逐位相同要求另行验证。

若仍按 24 个位置取平均，基础 DiT 的两种分法各有 4,677 个梯度坐标超出容差。保持分母 17，只替换最后 7 个位置的输入与目标，则 32 个配置各自的梯度都与替换前相同。[下载基础模型的填充对照](../../docs/public/labs/dit-gradients/dit-padding.zip) · [全部配置的独立复算](../../research/first-edition-review/part16-lab110-d02-audit.json) · [错误分母对照](../../research/first-edition-review/part16-lab110-padding.json)

在完整仓库中，使用前述 CPU 环境运行以下命令。小型下载包只包含第一条命令需要的基础模型数组。

```powershell
python -B -X utf8 labs/110-diffusion-transformer/d_padding.py --out my-padding.json
python -B -X utf8 labs/110-diffusion-transformer/d_padding.py --all --out my-all-padding.json
python -B -X utf8 research/first-edition-review/part16-lab110-d02-audit.py --out my-gradient-comparison.json
```

### 第 8 步损失相同，为什么第 9 步会不同？

[下载断点恢复实验](../../docs/public/labs/dit-resume/dit-resume.zip)，解压后在含 `labs` 和 `research` 的目录运行前两条命令，查看已有证据。最后一条需要前面配置的 CPU 环境和新的输出文件名。

```powershell
python -B -X utf8 labs/110-diffusion-transformer/d_read_traces.py --step 8
python -B -X utf8 labs/110-diffusion-transformer/d_read_traces.py --step 9
python -B -X utf8 labs/110-diffusion-transformer/d_resume_lesson.py --out my-replay.json
```

四条轨迹使用相同的第 7 步检查点，各继续 13 次更新。下面列出相对完整恢复，第一次发生变化的步号。损失和梯度在本步更新前算，权重和 EMA 在本步更新后比。

| 只改变一件事 | 损失 | 梯度 | 原始权重 | EMA |
| --- | ---: | ---: | ---: | ---: |
| 清空 Adam 两矩与步号 | 9 | 9 | 8 | 8 |
| 加噪随机流退回起点 | 8 | 8 | 8 | 8 |
| 用原始权重覆盖 EMA | 未变 | 未变 | 未变 | 8 |

这里的「未变」只覆盖第 8 到 20 步。四条轨迹合计 52 次补充更新，在同一进程中逐条从检查点载入。[原始记录](../../research/first-edition-review/part16-lab110-resume-lesson.json)

正式 D03 用不同进程分别完成连续训练、保存前 7 步、从已提交检查点继续 13 步。单进程 CPU 的 32 个配置共完成 1,280 次诊断更新，逐项复核 416 对恢复后记录。每个配置还在临时副本上分别去掉进程分片、改变分片字节、伪造未完成的累积窗、更改运行身份、改版本、错置数据游标及移除提交清单。224 次异常输入都被拒绝。没有运行多进程梯度同步、混合精度或 GPU 恢复。

[跨进程入口](d_cpu_resume.py) · [检查点实现](d_checkpoint.py) · [逐配置审校](../../research/first-edition-review/part16-lab110-d03-audit.json) · [完整作业清单](../../research/first-edition-review/part16-lab110-inventory.json)

### 同样一次更新，为什么速度会不同？

[下载 CPU 计时记录和复算脚本](../../docs/public/labs/dit-resume/dit-profile.zip)，在解压后的目录中运行下面两条命令。只需要 Python 标准库，第二条会把全部窗口另存到新文件。已有同名文件时请换一个文件名。

```powershell
python -B -S -X utf8 labs/110-diffusion-transformer/d_read_windows.py
python -B -S -X utf8 labs/110-diffusion-transformer/d_read_windows.py --model AE --csv my-windows.csv
```

以基础 DiT 的整批结果为例。打开[第一次计时](../../research/first-edition-review/part16-lab110/d05-v2/D05-D64-L4-P2--B-cpu-full--fp32/repeat-1/timings.json)，找 `measured` 下的 `wall_ns`。把 1,653,875,300 纳秒换算成 1.6538753 秒。第 11 到 60 步的 1,200 个样本位置除以这段时间，约为每秒 725.57 个。三次速度的中位数是每秒 728.09 个。改为每次处理 2 个，累积 12 次，三次速度的中位数为每秒 281.85 个。参见[第 8.17 节](../../docs/zh-cn/course/16-multimodal/diffusion-transformer.md#dit-profile)。

用[原始内存读数](../../research/first-edition-review/part16-lab110/d05-v2/D05-D64-L4-P2--B-cpu-full--fp32/repeat-1/resources.json)区分三个问题。想知道计时段内每次更新结束时训练进程最多驻留多少内存，看 `steady_sample_peak_bytes`。若要纳入启动和保存等阶段，另有系统报告的进程历史峰值 `process_peak_bytes`。把同时采到的训练、启动和协调进程工作集相加再取最大值得到 `sampled_combined_peak_bytes`，其中共享页面可能重复计数。三种口径均不提供 GPU 显存估计。

这里保留每个进程的 10 步热身，吞吐量只用接下来的 50 步。CPU 输入已经在内存中，未发生设备传输。窗口里包含准备输入、训练及写日志、资源采样和检查限额。启动与初始化、诊断前向、发布检查点各自单列。脚本复算已有记录，不在读者设备上重新测速。

[原计时程序](d_cpu_profile.py) · [复算脚本](d_read_windows.py) · [逐窗口明细](../../research/first-edition-review/part16-lab110/d05-summary/windows.csv) · [训练状态独立复核](../../research/first-edition-review/part16-lab110/d05-summary/audit.json)

[D完整设计](D_SPEC_V1.md)与[数值/门槛/产物细则](D_NUMERIC_DETAILS_V1.md)共同规定CPU、梯度累积、单卡/多卡、BF16/FP16、成功更新时钟和恢复。先固定全局输入再分片；显式区分零梯度与未使用参数、失败尝试与成功更新、训练状态恢复与激活重算。

[126训练配置](d-profiles-v1.json)、[660作业计划](d-plan-v1.json)、[资源预算](d-resources-v1.json)和[B/C门槛绑定](d-bindings-v1.json)包含62项新完整训练、66个只复用B的别名、B/C生成计量、CPU指标资源与PR分块等价。B/C/D合并1133作业无依赖环；加载门槛先于资源计量，完整运行再依赖相应计量。C两个跨表资源门槛的定义已补齐，实际runtime仍false；冻结的B/C文件保持原样。

[首轮13组有限检查](results/d-design-first-v1/report.json)已通过，包括分母反例、规范批分片、H尾批、状态/磁盘字节、缓存方差合并及联合依赖图。首轮只用标准库，没有构造模型、启动通信或调用GPU。后续单进程 CPU 诊断另见上文。其他设备的峰值、速度、费用和模型质量不能从这些记录推定。细则在复读后另行补充，未倒填为13项已经验证的运行行为。

D新增完整训练计划243000更新，另30096诊断更新；B原338301更新仅复用，不因设备矩阵重复计数。计量的重复图和热身也不算独立质量样本。空间预算保留初始/最终潜、PNG/NPZ以及特征，PR整行缓存不能只靠减小列块消除。A入口与A/B/C/D路线现已写入1614第8节，六份解答也已形成；六类交互、全章作者复读和正式整页验收均已完成。

## C：同一权重为何可能得到不同指标

[C完整设计](C_SPEC_V1.md)、[门槛输入细则](C_INPUT_DETAILS_V1.md)、[来源与许可](C_SOURCES_V1.md)固定作者DiT、两种VAE和原五指标评测器。H保留作者循环的随机流；P按样本ID固定输入，比较CFG通道/尺度、采样步数/更新器、同潜换decoder和同浮点换量化。两种协议不混称逐图相同。

[54作业计划](c-plan-v1.json)和[运行合同](c-contract-v1.json)包含独立分辨率门槛、8类小诊断、9个50K指标批、条件人工审查和恢复对照。全部not_started/null，完整环境、模型/参考实际hash和D资源运行门槛仍未通过；计划数量不是已生成图片。没有默认下载大模型、真实参考图集或启动GPU运行。

[首轮8项有限检查](results/c-design-first-v1/report.json)已通过：独立计数/DAG、小整数NPZ读取/损坏拒绝、原FID统计函数的二维合成输入等。二维理论值7不是模型FID；没有导入TensorFlow或提取真实图像特征。检查发现原读取器会信任NPZ自带mu等统计，故生成图归档明确禁止这些键；当前NumPy缺少旧np.bool也如实保留为环境门槛。

[八类映射勘误](../../research/reading/multimodal-imagenet-classmap-errata-v1.md)保留旧LDM的360/417 WNID冲突及采用的核对来源；原class ID不变。VAE模型卡六图未看，权重/参考文件只核HEAD和元数据，不给它们模型运行或图像阅读信用。固定上游缓存不提交，复跑来源函数检查需按manifest取得缓存；附带报告可直接阅读。

## B：两个标记与一条关系

先看[材料与划分](B_INPUTS_V1.md)、[完整B设计](B_SPEC_V1.md)和[数值/产物细则](B_NUMERIC_DETAILS_V1.md)。原创512图分为train288、dev96和组合留出128；模型只得到方向、形状、颜色次序和连接关系四个条件，不使用未训练的联合类别表。

![32个条件的实际输入模板](results/materials-first-v1/contact-v2.png)

这张图展示程序生成的输入，不是模型生成结果。同条件16种变体见[变体图](results/materials-first-v1/variants.png)，关系翻转/颜色互换/缺端点见[反例图](results/materials-first-v1/controls.png)。最初contact图的长标签裁切记录与原图保留；v2仅缩短显示标签，材料及11组校验没有重跑。

[材料首轮报告](results/materials-first-v1/report.json)保存 11 组检查，包括全部模板自匹配、连接、颜色、缺端点反例和无效输入拒绝。[B 设计检查](../../research/dit-b-design-check-v1.json)另有 9 组，用独立公式核对参数、乘加次数、作业依赖、预算与分母。网络构造和前后向是后续的独立检查，见本页开头。像素输入末端 KL 实际约为 0.0019388 nat/样本，潜表示要等训练缓存产生后再测。

[参数布局](b-layout-v1.json)、[作业计划](b-plan-v1.json)和[产物合同](b-artifact-contract-v1.json)固定同更新、同主要矩阵预算、patch/深宽/条件/初始化与像素/潜域对照。419项含63个独立去噪训练，另有3个只复用训练的别名；所有status为not_started，actual_results为null。计划里的286720个图槽是未来采样总量，不是已有生成图。

材料程序`b_materials.py`、显示修补`b_materials_visual_v2.py`、布局计划生成`b_design.py`及合同生成`b_contract.py`已各自运行并拒绝覆盖已有产物。阅读所附材料无需重复执行。需要复做时在个人副本中换输出版本，并保留实际环境、失败与新旧身份。

## 已保存的A证据

`a_foundations.py`只用Python标准库，真实首轮结果在`results/a-foundations-v1.json`，8组通过：

1. 两通道4×4数组的切块、块内顺序和原始数组逆重排。
2. 两个不同patch被指定线性映射映成同一向量的反例。
3. 32/64潜空间与2/4/8三种patch的六组形状。
4. 主体矩阵乘法MACs与注意力矩阵元素数的不同增长率。
5. 标量链式法则：零输出头先有梯度，再到零门，最后分支权重；不是DiT训练。
6. 三通道/四通道CFG结果及保留方差输出。
7. 零方差参数对应几何平均方差、无clamp时可外推。
8. 固定更新数与固定计算预算的区别。

运行命令为`python -X utf8 labs/110-diffusion-transformer/a_foundations.py`。脚本拒绝覆盖已有结果；阅读本项目附带证据无需重跑。需要重做时，在自己的副本中明确换一个输出版本，保留原记录。

作者扩散代码有限核查使用`research/check-dit-execution-v1.py`和`research/dit-execution-check-v1.json`。它依赖本地未提交的固定源码缓存；仓库读者可查看保存报告和来源SHA，不能误以为只克隆本仓库即可运行该研究脚本。该检查不实例化DiT、timm或VAE；当前Python/Torch结果不等于作者历史环境复现。其实际通过与失败以报告为准。

## A的组件与预算补充

此前的[组件首轮报告](../../research/dit-components-check-v1.json)保留前10项通过与整网float64首次前向失败；[梯度与CFG接续报告](../../research/dit-gradient-cfg-check-v1.json)只补余下2项，使用原始float32路径，前10项没有重跑。原脚本保持未修改，失败没有被后续成功覆盖。

新检查覆盖实际patch投影、非整除尺寸漏边、位置、双头权重、CPU SDPA、逐位置MLP、LN/调制、时间频率、15104可学习参数与64固定位置、输出重排、空类别、零头到门控再到分支的梯度和前三通道CFG。共构造两个微型DiT实例；首个因类型不匹配未完成整网前向，第二个完成三次固定数组更新。这些是机制证据，不能当作生成训练或论文复现。

采用的timm1.0.22相关7个文件与官方固定tag逐字节相同，实际阅读范围和当前环境边界见[依赖核查记录](../../research/reading/multimodal-dit-timm-v1.md)。研究脚本依赖未提交的来源缓存；仓库内保存报告和校验值供核对。当前版本不是作者历史环境锁文件。

B现在已固定原创任务、输入划分、U-Net/DiT对照、patch/深宽/条件/初始化与两类预算，并要求在本任务重新训练第一阶段；不使用Lab109的未运行权重作为已存在输入。C已固定作者提交、依赖目标、权重元数据、采样器、解码器与评测设计。D现已补齐CPU到多GPU、累积/EMA/随机恢复/尾批及C跨表资源合同；B/C/D模型结果仍未产生。A入口与第8节/六答案已形成；正式网页与作者全章复读已完成，后续制作转到独立flow matching单元。

第5—7节新增的[10组预算与协议算术](../../research/dit-budget-check-v1.json)由标准库脚本首次核对，覆盖12组配置计数、同预算步数、分辨率、状态存储、采样尾批、三/四通道CFG差异与uint8量化。没有调用模型或重跑前述检查；图像指标字段中引用论文的值明确标为author_reported，预算对应的新实验分数仍为null。

制作合同与来源见`research/reading/multimodal-dit-intake-v1.md`和`research/reading/multimodal-dit-primary-v1.md`。原创教学脚本不复制上游实现；固定作者代码在`.references/`只作核查，原作者仓库声明CC BY-NC4.0，后续复用须保留原许可、来源与修改说明。

# Lab108：从给定噪声到图像扩散

## 学习去噪器的读者实验

2026-11-15。B-v1 的 60 个作业已有单线程 CPU 运行记录，原设计清单保留执行前状态。B00 检查两个网络的注册参数、梯度与重载；B06 以不同 Python 进程运行连续 20 步和退出后 7+13 步的轨迹。八峰点网络的 10 个参数张量共有 54,274 个标量，条纹网络的 46 个张量共有 50,929 个。两种任务的每一步都复现。另各执行两次第 8 步，观察只清空 Adam 状态造成的权重差异。

B01 的六次完整训练共 21,000 次优化器更新。B02 保存两种权重在开发和测试集八个时间的逐行误差；B03 的最终 EMA 生成 54,144 个槽，B05 的初始权重对照生成 3,008 个槽。加上此前 B04 的 12,288 个解析采样槽，三组合计 69,440，均保留实际浮点输出。测试去噪误差有改善，预设生成质量门槛仍未通过。三个训练种子各自的结果、跨训练种子的样本标准差和未训练参照可在 research/first-edition-review/part16-denoising-record 中复核。

1612 第 8 节提供八峰点、条纹两份能分别运行的下载包，以及查看原始样本和固定测试误差的交互。每个包的 START.txt 给出构造、训练、恢复、采样及复核命令。每个新作业写入新目录，模型检查点从完整更新边界恢复。下文按制作顺序保留早期结果与设计范围。

本次 B 训练和两份包的复跑使用 CPython 3.13.7、PyTorch 2.9.1+cpu、NumPy 2.3.5，读取既有原创输入并复核摘要。包内说明给出这套组合的依赖版本。早期材料的生成环境与 C 的新环境规格分别保留在原记录中。

## C 部分的权重和数据读者入口

2026-11-15。C01 已在全新的 CPython 3.12.16 CPU 环境中通过。31 份 wheel 与发布方摘要一致，Diffusers 0.35.2 从本地 safetensors 读回 328 个张量，全部 35,746,307 个参数值与原数据段吻合。固定版本的 Clean-FID 对 CIFAR-10 测试集第 0 行做逐通道浮点双三次缩放，从 NVIDIA 特征器计算出可重复的 2,048 维向量。Windows 中文路径通过二进制文件流加载 TorchScript，再运行上游包装器的前向计算。

C02 的 DDPM1000、DDIM100、DDIM50 各生成四张图，每槽独立起点种子为 119000000 加槽号。三种方法合计 4,600 次网络调用。DDIM100 的第 0 槽在第 7 步退出后继续。每种采样器的第 0 槽另外通过库原生管线核对全部网络输入、最终显示数组和随机流。对十二张最终图在五万张原训练图中检索，两种距离定义有七次选中不同的近邻。[逐槽结果](../../research/first-edition-review/part16-c-native/samples) · [最近邻](../../research/first-edition-review/part16-c-native/nearest.json) · [复跑包](../../docs/public/labs/cifar-native-sampling/cifar-native-sampling.zip)

从第 1612 节第 8.9 节的下载包取得核验器与参考清单，另从固定模型快照和数据作者处取得原始材料。在解压目录可用 Python 标准库执行以下命令。

```powershell
python -B -X utf8 labs/108-image-diffusion/c_assets.py --weights diffusion_pytorch_model.safetensors --cifar cifar-10-binary.tar.gz --out my-assets
```

核验器读过 328 个 float32 张量的实际数据，逐一比对结构并保存摘要，其中 48 个注意力参数需要从旧名映射到固定实现的名字。CIFAR-10 的 60,000 条原始记录有 60,000 个不同的像素摘要。按冻结规则得到 45,128 条训练、4,872 条开发和原有 10,000 条测试记录。逐行去向和三个排序后的 ID 表可下载复查。C03 的大样本评价及后续从零训练仍保留完整设计。[实际材料清单](../../research/first-edition-review/part16-c-assets/dataset.json) · [读者核验包](../../docs/public/labs/cifar-diffusion-assets/cifar-diffusion-assets.zip)

## 早期设计与分阶段运行记录

目前完成A1有限CPU算术、独立U-Net形状/参数算表、DDIM标量算术和评价反例算术的首次运行；B完整设计/原创材料、C固定开放实现设计/有限接口检查、D CPU至多GPU完整设计均已完成。本目录不代表模型已经学会画图，也没有真实图像FID评测。新建环境先读[环境补充说明](ENVIRONMENT_ADDENDUM_V1.md)，不要把旧报告中的观测版本直接当作安装配方。

配套正文：[从噪声到图片，扩散在学什么](../../docs/zh-cn/course/16-multimodal/image-diffusion.md)。来源范围：[DDPM原文及采用代码阅读](../../research/reading/multimodal-image-diffusion-ddpm-primary-v1.md)、[历史来源和旧笔记本配图](../../research/reading/multimodal-image-diffusion-history-v1.md)。八节正文、六份完整解答及七交互已完成作者整章复读，正式1612已接入源码；整页构建和浏览器检查见研究验收记录，不以源码接入代替网页验收。

## A1做了什么

使用Python标准库，计算作者给定的12个算例：加噪条件矩、两步路径、闭式边缘、跨时间协方差、已知原图后验、双点条件均值、高斯平稳反向、clip、MSE与梯度、256个离散像素bin、显示副本、噪声损失权重。没有抽随机数、训练神经网络、导入TensorFlow、下载权重或计算生成质量指标。

输入和参考在实现之前固定：[A_SPEC_V1.md](A_SPEC_V1.md)、[a-inputs-v1.json](a-inputs-v1.json)、[a-reference-v1.json](a-reference-v1.json)。这些文件保留执行前状态；其中actual_results=null指作者材料内不填运行结果，实际结果保存在独立目录。

[A_IMPLEMENTATION_V1.md](A_IMPLEMENTATION_V1.md)说明额外实现边界。`schema.py`校验输入，`core.py`独立计算，`verify.py`在计算后比较参照，`run.py`负责环境/来源/结果保存。原作者代码仅作为研究资料，不复制进本目录。

## 已保存的结果

- [首轮报告](results/first-run-v1/report.json)：12/12正常算例、17/17预期拒绝，1199个字段/数值/结构核对点。核对点数量不是独立实验数量；其中1045点来自A10的逐bin检查。
- [A10实际全部bin](results/first-run-v1/cases/A10.json)：保存全部256个区间与概率，总和1，正概率，无下溢bin。原比较核选定解析概率、边界、相邻关系与对称性；另有[独立保存结果检查](../../research/image-diffusion-a-saved-validation-v1.json)，用复合Simpson积分检查全部254个内部概率，与erf/erfc实现最大差约1.17e−16，两个尾部另核。
- [命令行保护报告](results/cli-guards-v1/report.json)：10/10预检拒绝，覆盖输出已存在、缺文件、坏JSON、重复键、非有限值、数值溢出、超限文件、未知输入/参照字段及布尔时间。没有重跑正常算例，首轮23个文件字节保持。

首次实际运行环境为Python3.13.7，开始/结束UTC时间见报告。报告中的平台信息用于复现记录，不是读者运行本实验的硬件要求。

## 怎样运行一个新的结果目录

```powershell
python -X utf8 labs/108-image-diffusion/run.py --out labs/108-image-diffusion/results/my-run
```

`--out`必须不存在。输入/参照可分别用`--input`和`--reference`传入；这个版本严格采用A1合同，不会自动接受任意新实验格式。正常退出码0表示本轮全部符合参照；计算或比较失败为1，文件/输入预检错误为2。旧结果不可覆盖，不应为了得到绿色结果而修改既定参考。

给定数字正确，只能说明这些数学与程序合同得到有限核对。学习是否成功、图像质量如何、模型实际显存和运行时间是多少，都需要各自的完整设计与运行证据。

## U-Net形状与参数算表

这是另外固定材料、另外执行的整数/形状算术，没有重跑A1，也没有构建或运行TensorFlow网络。[UNET_LAYOUT_SPEC_V1.md](UNET_LAYOUT_SPEC_V1.md)和[unet-layout-input-v1.json](unet-layout-input-v1.json)列出32×32×3、base128、倍率[1,2,2,2]、固定方差输出的采用配置，以及人工列明的22个残差块、6个注意力块、12份跳接参照。

[unet_layout.py](unet_layout.py)按配置生成逐变量形状/计数，再用人工通道列表的独立分块公式核对。[首次报告](results/unet-layout-first-v1/report.json)保存10项结构/参数检查通过，时间嵌入和教学GroupNorm数组另核；[完整算表](results/unet-layout-first-v1/layout.json)有328个语义变量条目、35,746,307个参数。名字是本算表的语义路径，不能当作TensorFlow图变量名导出。输入、脚本与合同的执行前身份见[冻结清单](../../research/image-diffusion-unet-layout-freeze-v1.json)，首次目录还保存它们的副本。

缓存12份稠密float32跳接按单张图计为2,473,984字节；所有六份注意力分数矩阵若各保留一份，另为1,311,744字节。两者是指定保存假设下的算术，不是实际峰值。时间嵌入只算给定0/1/999的sin/cos，不执行512维MLP；另设四数两组的GroupNorm例子也不代表原网络前向。

需要自行复算时，使用一个新的输出目录：

```powershell
python -X utf8 labs/108-image-diffusion/unet_layout.py --out labs/108-image-diffusion/results/my-layout
```

这个工具只服务固定的结构算表，不是通用模型配置解析器。其首轮结果已保存，续作可直接读取。[采用源码与作者审校范围](../../research/reading/multimodal-image-diffusion-unet-v1.md)说明归一化来源、参数公式和未执行的模型部分。

## DDIM有限标量算术

[DDIM_ARITHMETIC_V1.md](DDIM_ARITHMETIC_V1.md)与[给定输入/参照](ddim-arithmetic-input-v1.json)在执行前固定，原始actual_results=null保持；实际输出另存。[ddim_arithmetic.py](ddim_arithmetic.py)只用标准库，按给定的累计系数、状态、预测噪声和z计算，不调用训练模型或上游脚本。

[首次报告](results/ddim-arithmetic-first-v1/report.json)有28/28数值/结构比较和8/8预期拒绝；[逐项结果](results/ddim-arithmetic-first-v1/result.json)包含eta0/1、大方差DDPM、干净端点、两种clip约定、已知x0的条件协方差、原文损失系数的有理数复核、源码uniform表达式的列表算术、整批数量和另设EMA小例。

在a_t=.36、a_s=.64、x_t=.5、预测噪声.25下，eta0结果.55；eta1均值.484375，另加指定z=.5后约.73241419。两种clip约定另例给.2与1.1。完整均值差KL和噪声加权KL均为175/288，原文打印的系数不能通过这组独立算术。说明见[DDIM阅读与技术核对](../../research/reading/multimodal-image-diffusion-ddim-primary-v1.md)。这不是图像质量、精确模型恢复或GPU性能验收。

自行复算时使用新目录：

```powershell
python -X utf8 labs/108-image-diffusion/ddim_arithmetic.py --out labs/108-image-diffusion/results/my-ddim-arithmetic
```

本工具只接受既定标量合同，eta限制在[0,1]；没有定义任意形状的通用采样API。既有首轮输出可直接阅读，续作不需要再次运行。

## 评价反例算术

[EVALUATION_ARITHMETIC_V1.md](EVALUATION_ARITHMETIC_V1.md)与[输入/期望](evaluation-arithmetic-input-v1.json)先于执行固定。[evaluation_arithmetic.py](evaluation_arithmetic.py)用标准库计算一维统计与有限集合，不使用Inception/CLIP，不导入FID库或处理真实图片。

[首次报告](results/evaluation-arithmetic-first-v1/report.json)17/17数值结构比较、4/4预期拒绝通过。[完整结果](results/evaluation-arithmetic-first-v1/result.json)保留：不同八点经验分布均值0/样本方差8/7相同，其高斯距离0而经验平方Wasserstein距离1；错误平均小批距离15/7与全组自身距离0不同；M2合并恢复方差8/7；均值平方偏差的穷举；A/B模式合法率1但覆盖1/2等反例。

这些结果是教材给定数值的实际算术，不能被写成图片模型FID、生成质量或复制检测结果。对应来源/阅读缺口、两次PDF文本提取失败和离线恢复范围见[评价资料与审校](../../research/reading/multimodal-image-diffusion-evaluation-primary-v1.md)。需要自行复算时用新目录：

```powershell
python -X utf8 labs/108-image-diffusion/evaluation_arithmetic.py --out labs/108-image-diffusion/results/my-evaluation-arithmetic
```

首轮五文件与三个执行前材料保持；续作直接读取，不重复运行已接收的有限算例。

## B：低维分布与原创小图的完整设计

[B_SPEC_V1.md](B_SPEC_V1.md)固定二维八峰高斯和16×16条纹两任务，包含数据划分、解析去噪参照、两个网络、训练/EMA/随机流、三采样器、质量判据、恢复、资源记录及失败处理。[机器可读设计](b-design-v1.json)与[60个作业](b-plan-v1.json)均为执行前材料；网络训练器尚未实现，全部模型/解析采样/恢复作业保留not_started。

[材料首轮报告](results/b-materials-first-v1/report.json)记录22项检查通过，保存22文件：12,288个二维点与标签、1,440张原创条纹与逐行来源、调度、逐变量算表、12组解析控制和[原创图案联系表](results/b-materials-first-v1/b2-original-contact.png)。这些图案按公式绘制，不是模型生成图。全部条纹正对照识别正确，四种反例被拒绝；两个网络的54,274/50,929参数是形状算术，没有构建网络。

冻结身份见[五文件清单](../../research/image-diffusion-b-materials-freeze-v1.json)，实际范围与来源见[B设计/验证记录](../../research/reading/multimodal-image-diffusion-b-design-v1.md)。B2测试的是共享几何中的亮度插值；B1标准高斯起点与有限步反向仍有近似，不把oracle采样当作精确目标。完整训练、模型质量、实际CPU/GPU资源均保持未执行。

需要生成自己的材料副本时使用不存在的目录：

```powershell
python -X utf8 labs/108-image-diffusion/b_materials.py --out labs/108-image-diffusion/results/my-b-materials
```

此命令只生成材料和有限核对，不启动60作业、不联网、不下载权重或图集。已有首轮可直接读取，不必重跑。

## C：固定开放实现与真实图像实验设计

[C_SPEC_V1.md](C_SPEC_V1.md)给出Diffusers0.35.2、固定CIFAR公开模型、数据读取/去重划分、采样、从零训练、评价及完整输出协议。[28作业计划](c-plan-v1.json)全部not_started，完整执行器未实现；图集、生成权重、Inception权重尚未下载，相关本地SHA与真实划分数保持空。

[有限库检查合同](C_LIBRARY_PROBE_SPEC_V1.md)与[首次结果](results/c-library-first-v1/report.json)分开保存：18项检查通过，一次随机初始化CPU网络前向确认35,746,307参数/328张量和逐模块形状。没有训练或完整反向链。DDIM时间表目标不一致、截短DDPM末步噪声、clip和EMA的真实行为保存在[逐项检查](results/c-library-first-v1/checks.json)，不把这些有限检查当作模型质量验收。

实际源码/许可阅读范围、取得清单与环境修正见[C研究记录](../../research/reading/multimodal-image-diffusion-c-open-v1.md)。D已补齐分布式/累积/恢复/资源门槛的定义，实际运行门槛仍未通过；章节和七交互已接入正式1612源码。已保存首轮直接读取，无需重复执行。

## D：CPU、单卡、多卡、累积与恢复

[D_SPEC_V1.md](D_SPEC_V1.md)固定16配置、[102作业](d-plan-v1.json)，涵盖损失分母、DDP分工、AMP溢出时钟、精确恢复、内存/通信与计时、激活重算及推理分工。[跨表绑定](d-bindings-v1.json)去重9个B/C完整训练别名，并补齐C外部门槛的定义；全部模型作业仍未启动，runtime_satisfied=false，完整执行器未实现。

[首轮设计检查](results/d-design-first-v1/report.json)40项通过，[保存结果](results/d-design-first-v1/result.json)包含分工、预算与给定有理数反例。全局梯度21/5与两种错误均值19/4、41/8不同，裁剪后却都为1；它解释为何必须比较裁剪前梯度。这些是有限算术，不是DDP/GPU训练实测。

[研究记录](../../research/reading/multimodal-image-diffusion-d-resources-v1.md)说明686行实际源码选读、文档范围、修订和验证边界。需要复核自己的副本时使用新目录：

```powershell
python -X utf8 labs/108-image-diffusion/d_verify_design.py --out labs/108-image-diffusion/results/my-d-design
```

此命令只核声明与给定算术，不执行102作业。已有结果直接读取；八节正文、六份完整答案及七交互已接入正式1612源码，采用资料补读和作者整章复读已完成。网站验收与模型执行分别记录，不能互相代替。

## B04 六组解析采样的实际结果

2026-11-15。按已冻结的 B04 清单，以同一个八成分混合分布的解析预测器跑 DDPM256、DDIM64、DDIM16，各用种子 11、22，每项 2048 点。两组种子对应的圆外点数，DDPM 为 1、1，DDIM64 为 12、9，DDIM16 为 165、141。六组都覆盖八个模式，DDIM16 的两组均低于 95% 圆内率。固定分层测试集的 2048 点有 5 个落在圆外。

命令入口为 b_oracle.py。点、选定中间时刻、逐槽归属、每步随机数身份和评价保存在 research/first-edition-review/part16-diffusion-oracle。核对器独立重算全部槽的分类与总变差，每项另取槽 0、71、2047 走完 float64 标量轨迹，最大坐标差 0.000038 以内。1612 第 8.4 节提供两组完整点图与下载包。这一批没有训练去噪网络。

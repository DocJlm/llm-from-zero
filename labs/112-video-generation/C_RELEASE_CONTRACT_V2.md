# C采用合同v2：原版SAT发布路径与明确的读者适配

取代v1合同中“在后期主分支强配原5B配置”的拟议路线；原合同和C1—C3结果保留为历史。完整C实验设计还需输入/样本矩阵、权重取得与本地身份、完整启动/恢复与评测协议。本文件不宣称真实模型已经运行。

## 采用的源码与配置

- SVD14沿用e8cd657656fa5d61688191730d0e03242bf4ed44及已读配置；输入图像输出1024×576，14帧的I2V路线，不是文本到视频。
- Cog原5B T2V/I2V采用官方v1.0提交4aebdb4b661d351f35c329d8433dfce3b3929907。后期7a1af715继续保留作为原始检查/版本差异来源，不是本版模型的运行基底。
- 本版T2V/I2V分别使用该提交的cogvideox_5b.yaml和cogvideox_5b_i2v.yaml，模型与VAE/T5/tokenizer使用SAT兼容格式。代码Apache全文与原版MODEL_LICENSE身份单列；不默认替换为Diffusers或1.5检查点。

## 已收束的接口

| 项目 | 当前合同 | 实际证据 |
| --- | --- | --- |
| patch | 原版标量2，逐帧Conv2d；T2V权重形状要求3072×16×2×2，I2V3072×32×2×2 | C401受控卷积/原unpatchify；没有加载真实权重 |
| 帧数 | 基准13潜帧→49像素帧；扩展11→41、9→33；原第一块3位置，后续每块2位置 | C402原采样入口语句与原无卷积Upsample；非完整VAE |
| 轴序 | 采样BTCHW，VAE BCTHW，I2V通道拼接 | 原sampling_main全文，配置和有限shape检查 |
| latent scale | 原版encode单帧/多帧均乘.7，decode除.7；图像条件同一路径 | C403原包装方法+记录适配器 |
| 预处理 | 显式EXIF方向、透明白底、RGB、cover/center、ceil尺寸/floor裁剪、BICUBIC、PNG与像素SHA | C407实际只覆盖65×64 RGB几何/写入/覆盖拒绝；没有声称覆盖所有EXIF与透明组合 |
| 默认求解器 | VPSDEDPMPP2MSampler，50步、shift1、1000训练档、fixed_frames0；保留原时间表及随机调用 | C404完整CPU求解循环+受控预测，非学习模型 |
| CFG原版 | N−训练索引送入DynamicCFG，记录其实际非单调系数，不重命名为修复 | C404首轮构造失败后限定复核通过 |
| CFG教学变体 | i/(N−1)，N50、s6、p5，首1末7，始终两个分支；显式命名reader-progress-v1 | C405原solver配新denoise策略；未声明画质提升 |
| 恢复 | 同代码/配置/精度，保存x、旧预测、时间表位置及RNG | C406同进程内存快照恢复；磁盘序列化、完整模型/分布式恢复尚待完整C/D |

接口在[c_release_interfaces_v1.py](c_release_interfaces_v1.py)。`cog_plan`只生成形状和解码计划，不构造模型、不下载文件。`prepare_image`仅保存预处理PNG；`make_progress_sampler`接收固定原版solver类，只替换CFG策略，要求固定frames0、固定实例步数。本合同采用2≤步数<1000，避免原调度器全档return_idx分支的未定义变量；不是全部调度器修复。

输入准备例子须在项目根目录的Python中显式导入该文件，然后调用 `prepare_image(source, destination, 'svd14')` 或 `prepare_image(source, destination, 'cog5b-i2v')`。目标PNG必须不存在，源图按原样保留；完整模型入口未来消费这个已保存的图像及其记录，而不是重新猜测裁剪。

## 有限检查的真实状态

[C4首轮](results/c4-release-first-v1/report.json)四过三失败，三项均在构造前因检查脚手架遗漏DEFAULT_GUIDER常量而停止。原件冻结。[限定复核说明](C4_SAMPLER_RECHECK_V1.md)和[复核报告](results/c4-sampler-recheck-v1/report.json)只补跑C404—C406三项，全部通过；不能把首轮重写为七项全过。

复核中原策略最后系数约1.12339794，reader策略为7；两者50个去噪batch调用、100个逻辑分支、97次randn_like。恢复完整/正确续跑均8.553137779，丢历史8.511298180、错RNG8.504354477，均为线性预测函数的机制值，不是生成质量。

原先R的tensor复制警告、C2的异常类型误判与单项复核、C3的旧patch不兼容，继续保留；本组没有重跑它们。

## 完整C继续交付的内容

1. 三条模型路线固定全部输入、提示/首图/种子/条件变体，定义样本矩阵、所有输出与失败分母，明确各比较能归因什么。
2. SAT官方原权重入口是云盘Transformer/VAE及T5/tokenizer文件，具体文件未下载。实际权重bytes/SHA、张量键/shape、格式转换（若采用）、完整依赖安装与加载状态仍为未知，不能用代码提交假装权重身份已核。设计应要求用户自备本地权重并在执行前生成可校验清单；无需默认下载来完成实验设计。
3. 完整启动、独占输出目录、样本级重试、采样中断文件、条件/VAE缓存清理、媒体写入与读回、计时/OOM记录以及评测程序接入。
4. C使用真实模型但无需默认跑实测；D补CPU/单卡/多卡、资源组成与恢复。未运行的任务保持not_started/null，不生成虚假时间、显存、质量或成功日志。

本版解决的是采用路径与若干入口合同，不是完整C验收。B family-v2和全书后续范围保持。

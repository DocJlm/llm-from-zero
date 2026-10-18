# C：三条真实视频模型路线的完整作业设计

采用[C发布合同v2](C_RELEASE_CONTRACT_V2.md)，补齐原先待定的输入、作业、权重身份、启动、恢复、输出与评价。本文件交付可执行前的完整实验方案；真实模型、依赖安装、权重加载、磁盘采样恢复和视频质量仍是未执行状态。`c_job_plan_v1.py`只生成原创首图、预处理图和96条`not_started`请求，不下载模型或启动GPU。

## 模型与对照矩阵

| 路线 | 固定来源/输出 | 变化因素 | 请求数 |
| --- | --- | --- | --- |
| SVD14 I2V | e8cd657656fa5d61688191730d0e03242bf4ed44；14帧1024×576；25步；fps_id6、cond_aug.02、decoding_t14；原逐帧引导1→2.5 | motion_bucket_id127/200，其他不变 | 4首图×4种子×2桶=32 |
| Cog原5B T2V | SAT v1.0 4aebdb4b661d351f35c329d8433dfce3b3929907；13潜位置→49帧720×480；50步，scale.7，bf16，8fps | 原CFG/reader-progress-v1，两者系数轨迹单列 | 4提示×4种子×2策略=32 |
| Cog原5B I2V | 同提交专用I2V配置与独立I2V权重；首图通道拼接，不混用T2V输入权重 | 相同两种CFG策略 | 4首图及其提示×4种子×2策略=32 |

种子固定101、103、107、109。原始输入为本项目程序绘制的720×480场景：青色缺口方块向右、橙色缺口方块向左、红球向右越过白线、蓝三角向上。具体英文提示、对象框、画布规则、PNG/原RGB SHA全部进入计划。首图是人造输入，不是模型生成结果。SVD没有文本接口，提示只作记录：不得按从未传给SVD的方向/越线指令计算其提示遵循率。

只在同一路线、同提示/首图、同seed内部作参数对照；不同模型的输入信息、帧数、训练数据、架构和许可证不同，横向展示只能描述完成各自任务的表现。比较两种CFG时须保存实际初始latent SHA、条件输入和随机流；相同seed不自动证明所有内部抽样完全相同。

## 运行前清单与允许的未知

先建立隔离目录，按固定commit取得完整源码，不在.references上打补丁。保存Git commit及dirty diff、Python与依赖锁定清单、操作系统、设备、驱动/CUDA/cuDNN、精度。SAT5B采用其发布依赖（包含torch2.4.0等），不要把B的torch2.9.1 CPU环境冒称SAT安装成功。SVD另用其依赖环境。完整环境实际安装状态目前为`not_started`。

权重由运行者自备本地路径；不默认下载。逐文件建立role、相对路径、大小、SHA256、来源URL/revision、许可证、格式、实际加载器。SVD清单含svd参数、图像编码器与原入口所需过滤器等资产；Cog含T2V或I2V Transformer、3D VAE、T5全部分片及索引、tokenizer词表/配置。SAT目录要求transformer/latest及对应mp_rank文件，不能用Diffusers目录替代。读入前校验文件SHA与缺片，构造后核对state_dict缺失/多余键、patch权重形状、latent通道及配置；严格不符应失败，不能静默随机初始化。

代码许可、模型许可和输入素材权利各自保留。SVD原水印/过滤流程保持，记录其依赖、通过/拒绝及实际对输出的修改；不把过滤拒绝当生成成功。不将代码Apache/MIT许可推为所有模型权重许可。未取得的权重bytes/SHA填null，状态`awaiting_local_weights`；不填猜测摘要，也不把“设计可接受未知”写成“运行已通过”。

## 启动与每样本隔离

单模型先用单个请求完成完整加载/生成/解码/输出/读回，再放开剩余计划。这个预检输出仍属于预定96个请求之一，保留完整结果，不能只用成功预检另起一个更有利的测试集合。每job_id有独占目录，每次尝试另建attempt-01/02；配置、输入SHA和stdout/stderr落盘。

SVD官方入口已观察的调用形状如下（路径由具体job替换，在采用源码根执行）：

```text
python scripts/sampling/simple_video_sample.py --input_path PREPARED_IMAGE.png --version svd --num_frames 14 --num_steps 25 --fps_id 6 --motion_bucket_id 127 --cond_aug 0.02 --seed 101 --decoding_t 14 --device cuda --output_folder NEW_ATTEMPT_DIR
```

该版本最终`imageio.mimwrite(video_path, vid)`没有显式fps；**fps_id是模型条件，不保证容器播放fps**。本设计的发行适配在已过滤/加水印的RGB输出边界明确编码7fps，另存该边界uint8数组并读回媒体元数据。不能凭fps_id6宣称官方输出已是7fps，也不虚构一个原函数没有的`--playback_fps`参数。使用未适配原入口时，记录实际容器fps并标记与本设计不同的协议，不混入7fps主比较。

Cog官方入口单进程采用明确环境WORLD_SIZE/RANK/LOCAL_RANK/LOCAL_WORLD_SIZE=1/0/0/1；不要沿用inference.sh的随机`$RANDOM`。T2V命令形状为：

```text
python sample_video.py --base configs/cogvideox_5b.yaml JOB_INFERENCE.yaml --seed 101
```

I2V改用原`cogvideox_5b_i2v.yaml`，JOB_INFERENCE设置image2video=True，输入文本行为`prompt@@prepared_image_absolute_path`。每文件只含当前请求一行，禁止用提示文本拼shell命令。input_file/output_dir/load指向该请求与已校验模型；13潜位置、[480,720]、16通道、batch1、bf16、sampling_fps8、force_inference按合同固定。

原CFG路线保留原采样类。reader路线需在模型构建后以`make_progress_sampler`提供的派生类承接原solver与配置，明确记录适配代码SHA；不会自动因为配置里写一个标签就生效。首次运行记录50个系数与初始latent身份，核对首1末7及两分支策略，再运行完整模型。C4只验证了受控预测下的这一接口，不意味着真实加载/替换入口已经执行。

## 状态、重试与缓存

事件依次记录planned→preflight_passed→model_loaded→condition_encoded→sampling→decoded→media_written→media_verified→evaluated，失败保存在哪个阶段及exception/退出码。OOM、权重不匹配、条件编码失败、非有限latent、过滤拒绝、媒体失败、指标失败分别统计。96个原请求永远保留在分母；按协议全部完成与只对成功输出平均分别报告。

最多两次同协议尝试；重试从同seed与相同输入开始，记录父attempt。若减少帧数、换解码块、降低分辨率或精度来解决OOM，那是新profile、新job_id，不覆盖原失败。文件锁或旧`running`状态不是活进程证据；重新启动前核对具体PID/启动时间/主机或调度器作业状态。

每个请求开始前清空上一条的VAE时序缓存、条件字典和求解器历史；条件缓存键必须含模型/文字编码器/tokenizer/提示原字节/首图像素SHA/预处理/精度。原文件名、提示前缀或seed都不足以区分条件。任何异常退出之后，下个请求先重置缓存或新建进程，不沿用未知状态。

## 中断恢复设计

官方入口没有本书可直接宣称可用的中途resume参数。默认可实现的是样本级重启；要继续同一次采样，需要显式加入下列适配后做验证。不能把C406同进程内存恢复证据扩展为完整模型磁盘恢复。

在完整solver更新边界同步设备，保存当前x、旧denoised预测、上一次噪声位置、下一个步索引、完整训练索引/alpha表、CFG策略和进度、CPU与所有CUDA设备RNG、每rank身份，以及模型/权重/条件/代码/精度SHA。条件embedding可保存带SHA的tensor，或从绑定输入重建后验证身份；不能只存prompt并假定所有tokenizer版本等价。时间VAE解码中断另存缓存或从完成的latent重新开始全部解码，不把部分缓存接到新样本。

先写临时文件、flush并关闭，再原子发布数据与完整清单，最后写COMMITTED标记。读取只接受有标记、所有SHA正确、rank齐全、world_size/代码/权重/精度匹配的状态。若中断发生于优化器更新或通信中间，不发布半个状态。实际GPU/文件系统持久性和跨设备确定性需单独验证。

验收设计：同一请求连续完成，与第47步后保存/终止进程/重启继续各做一次；比较输入身份、实际时间表、随机数、latent最大差、解码RGB与容器统计。期望同环境下在预定容差内一致，不能预填成功。丢历史、错RNG、换CFG或错条件SHA各作拒绝/差异负对照；恢复失败不删除连续基线。当前执行状态均为not_started。

## 输出、媒体读回与评价

保存原latent（若空间预算允许）、解码float越界/非有限统计、过滤前后状态、最终RGB数组、媒体编码参数、最终媒体SHA。SVD14@7fps覆盖2秒，Cog49@8fps覆盖6.125秒；两者同时保存首末时间戳跨度。媒体读回核对实际codec、尺寸、帧数、fps/timebase、逐帧时间戳和duration；压缩媒体像素不会要求与原RGB逐位一致，而应比较解码误差并保留原数组。缺帧、重复末帧或可变帧率异常应标明，不能仅凭播放器能打开就验收。

本96样本设计采用**自定义评价**，不声称完整VBench/FVD排行榜。模型自带条件、窗口和样本数不同，FVD只列为可选扩展：另冻结足够参考集、I3D权重/层/预处理、样本数与协方差实现，再运行；本批不编造分数。

对每段保留成像/一致性/运动相关的所选VBench原始维度、有效覆盖和失败，用已读E协议防止静态取巧与颜色漏检分母。Cog局部窗口固定帧[0..31]与[17..48]（均32帧4秒，重叠15帧），不得把两窗口当独立视频扩充样本数；SVD使用完整14帧窗口。两种模型窗口时间不同，不直接排行。若指标代码内部再采样，保存实际索引，不重复尾帧冒充新内容。

人工全段复核三个层次：图像主体/背景保持、时间连续与明显失真、实际提供给模型的条件是否满足。Cog按四提示列方向/颜色/对象/越线等约束，明确失败时刻；SVD不评价未提供的文本。两CFG策略做按prompt+seed配对、左右随机、盲模型标签、允许平局的比较；样本少时给全部配对与每提示结果，不给虚假的稳健排名。长时身份与事件顺序看完整49帧，不能被局部窗口均分替代。

## 交付与运行状态

交付的计划含96个请求、12张原始/预处理PNG、全部输入SHA、提示与输出协议；运行记录模板中的权重身份、耗时、显存、媒体与分数均null/not_started。设计完成不依赖下载或执行5B模型；实际执行者必须完成上述前置加载、适配、媒体和恢复验证，不能把计划器当视频生成程序。

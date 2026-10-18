# C2：CogVideoX时间压缩、首帧和缓存

本规格与输入在首次执行前固定。采用官方 `zai-org/CogVideo` 提交 `7a1af7154511e0ce4e4be8d62faa8c5e5a3532d2`，与已通读的论文 `2408.06072v3` 分别记账；不把2025年仓库状态等同于论文每项实验的原始运行环境。

只在CPU单线程执行已读原始AST定义，不下载权重或数据、不训练、不调用完整生成管线。PyTorch为2.9.1+cpu，einops为已固定隔离缓存0.8.1。保留全部来源SHA、实际节点、检查输入和结果；已有输出目录拒绝覆盖。

## 明确的替代依赖

原cp_enc_dec里的卷积、上下采样、归一化、残差块、缩小配置的Encoder/Decoder均保持函数语句不变。SafeConv3d采用原utils定义，只走小张量分支。四个context-parallel查询函数采用原sgm.util定义，将组标记设置为本地哨兵、size设为1；torch.distributed的get_rank/get_world_size仅在检查作用域内分别返回0/1。通信调用一旦发生立即报错。没有初始化分布式后端，也没有验证多卡通信、反向传播或大张量SafeConv分块分支。

C206/C207执行原SATVideoDiffusionEngine.decode_first_stage、原VideoAutoencoderInferenceWrapper类和原Upsample3D，但wrapper父类被替换为只转交decode的记录适配器，decoder只由三个无卷积上采样块构成。此处追踪实际控制路径、参数覆盖、缩放和长度，不宣称运行完整VAE。C205单独执行原Encoder/Decoder的随机小配置，能检验形状与依赖，不能检验预训练重建质量。

## 八组独立预期

| ID | 输入及调用 | 执行前预期 |
| --- | --- | --- |
| C201 | 原DownSample3D，空间8×8、单通道，每帧常数等于帧序号；前两层compress_time=True，第三层False；原Upsample3D反向三个尺度，fake_cp=True；F=1/17/49 | latent时间分别1/5/13，空间1×1；解码时间1/17/49，空间8×8；17帧潜时间值[0,2.5,6.5,10.5,14.5]，后四项各重复4次，首项一次；这种池化/重复不是无损重建 |
| C202 | 同一操作输入16帧 | 时间16→8→4，解码13帧；(F−1)必须与时间压缩组对齐，不能无说明地接受任意帧数 |
| C203 | 原ContextParallelCausalConv3d，核(3,1,1)、单通道、权重全1/偏置0；输入[1,2,3,4,5]；分块2/2/1 | 整段[3,4,6,9,12]；无缓存[3,4,9,10,15]；保留前块尾部再在最后清缓存，恢复整段；只把第3索引加10，不改变索引0—2；检查的是单层stride1卷积 |
| C204 | 原Normalize(32,gather=False/True)，1×32×4×1×1各通道[0,1,2,3]，eval；只改最后值为13；另做2/2分块 | 两种gather设置在size1一致；全段值为[-1.5,-.5,.5,1.5]/sqrt(1.25+1e-6)；改变未来会改变最早输出，分块也改变输出；因此因果卷积不构成整个模块因果性的充分条件 |
| C205 | 原Encoder/Decoder，ch32、四层倍率1、每层1残差块、z16、double_z、无attention、gather_norm=True；输入1×3×17×8×8，seed1121617，取后验mode；仅扰动最后输入帧 | moments1×32×5×1×1、mode1×16×5×1×1、解码1×3×17×8×8；全部有限；最早latent会因GroupNorm跨时间统计而变化（差值>1e-7），只作这个固定网络的反例 |
| C206 | 原engine控制方法＋原wrapper cp_size=1＋记录父类/无卷积上采样，输入0.7*[0..12]的13个latent位置 | engine先丢第0位置、剩12分6块每块2；请求use_cp为True/False…，wrapper实际全覆盖成False；每块恢复8帧，总48帧；去缩放后1..12各重复4次；最后块clear_cache=True。不能称为完整模型实测或49帧推理验收 |
| C207 | C206同一原控制方法仅给1个latent位置 | fake_cp_size为0，空recons在torch.cat处产生RuntimeError；作为预期输入边界异常，不计模型功能通过 |
| C208 | 纯算术比较空间8倍、SVD C4/F与Cog C16/(1+(F−1)/4)，F17与49 | SVD原始标量/latent标量为48；Cog为40.8与588/13约45.23077；固定相同2×2空间patch时位置比为17/5与49/13。未测显存或速度 |

C201—C203使用FP64、绝对容差1e-12；C204 FP32容差1e-6；C205仅检查形状、有限性和反例非零；C206 FP64容差1e-12。报告明确区分七项有限检查与一项预期异常。实际流媒体、任意块尺寸、多卡缓存等价及完整读者入口仍在C/D设计待办内。

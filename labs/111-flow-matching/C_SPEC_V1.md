# Lab111 C：从作者入口走到可检查的复现

本路线给出RF公开CIFAR10权重的采样与指标复现、SD3 Medium的参考推理与配对对照。B已经固定原创训练实验；C不再暗含一轮SD3预训练。FM原论文、2024 Guide、RF代码和SD3发布物是不同证据，不能换一个更新的库就声称复现了旧论文。`c-sources-v1.json`、`c-plan-v1.json`和`c-contract-v1.json`与本规格共同采用。

目前只有小型源码接口核对、CLIP分词和来源获取；没有下载学习权重、真实图像集或Inception，没有执行下述生成与评分。所有175个计划作业为not_started，结果null，D资源档案与真实运行门槛尚未通过。公开权重访问条件不影响本轮设计推进，也不能被写成已获访问许可。

## 1. 三类证据不要互相冒充

RF采用`gnobitab/RectifiedFlow@5a1fd4dd3ea7db764ce370a84ce35f9c8b15fde6`。原README给出六个CIFAR10发布权重：1RF/2RF/3RF及各自一步蒸馏。C选这六个已训练对象，观察同一骨干怎样受配对与蒸馏阶段影响。README分数只保存为author_reported，不设置“达到该数才算成功”的门槛。文件是否确为对应阶段、EMA列表长度、训练步等须在权重读取时核；没有读取就不填实际SHA、张量数或历史训练证明。

SD3采用参考库`Stability-AI/sd3-ref@883b836841679d8791a5e346c861dd914fbb618d`与模型库`stabilityai/stable-diffusion-3-medium@19b7f516efea082d257947e057e6f419e26fd497`元数据。选择Medium单独MMDiT+VAE文件与三个分离文本编码器，T5使用FP16发布文件再按参考入口升为FP32。参考README那条注释写8B、命令却指向medium，不据注释认定参数规模；实际深度等由已校验的权重shape读取并与代码构造核对。论文8B实验与这份公开Medium检查分栏。

FM论文的CNF/ImageNet原表与Guide Notebook不在C中假装成同一套历史运行。Guide已读Notebook服务A/B的机制解释，尚未执行其训练；FM原论文实验所需未公开或未冻结资产不能借RF/SD3成绩补齐。SD3原始训练/偏好数据和论文整套训练轨迹也不由公开推理权重重建。本书完整训练操作设计由B/D承担；原研究能核实的结论、预算和缺口继续在正文第7节逐项解释。

## 2. 文件、许可与环境先成为输入

来源JSON保存固定源码清单、六个RF发布链接、RF参考特征链接、TFHub句柄、SD3四个文件的发布LFS SHA/长度与tokenizer固定revision。发布SHA是远端元数据，不是本机下载实算值。四个SD3文件发布字节合计15,761,034,658；另加分词文件、环境、临时副本和输出，不能把这个文件和当作显存需求。

SD3主文件4,337,667,306B，CLIP-G 1,389,382,176B，CLIP-L 246,144,152B，T5-FP16 9,787,841,024B。本地映射将`t5xxl_fp16.safetensors`仅改工作路径名为`t5xxl.safetensors`，字节不变。其余打包版本未采用，不推定它们逐张量相等。文本编码器升FP32会增加驻留大小；原参考把它们放CPU，主模型/VAE依次搬GPU。

固定版本的SD3 raw文本请求返回401，公共模型页可见卡片说明；元数据的实际许可文件名为LICENSE.md，目录示意的LICENSE不作精确文件名。模型API标gated=auto与stabilityai-ai-community；尚未接受条件、下载权重或阅读固定版许可全文。C资产门槛要求届时核实该版本完整许可及编码器各自条款，只保存核验状态/公开条款链接，不保存凭据或联系信息。代码MIT/Apache来源不替代权重许可。卡片的宣称只按发布者说明记，不能当作本书实测。

RF历史环境候选保留作者Python3.8、Torch1.11.0+cu113、torchvision0.12.0+cu113、TensorFlow2.9.0、TFP0.12.2、TF-GAN2.0.0、TFDS4.6.0、JAX0.3.4/jaxlib0.3.2、NumPy1.21.6、ninja1.11.1、matplotlib3.7.0、ml_collections0.1.1；本书指定SciPy1.7.3、TFHub0.12.0、six1.16.0作待验证补齐目标。README未锁所有传递依赖，也未保证现在仍能取得全部wheel。先在隔离Linux环境解析完整lock、记录包/源码hash和兼容结果；不能全局改现有环境。若无法满足，原H门槛失败，另立移植版本，不默默升级后沿用H名称。

SD3采用明确的移植目标：Python3.12系列、Torch2.9.1、transformers4.57.3/tokenizers0.22.1、safetensors0.7.0、NumPy1.26.4，Pillow/fire/einops/sentencepiece/protobuf及补丁版本需在环境门槛锁全。已做的CLIP分词在当前Python3.13.7+transformers4.57.3完成，不代替整个目标环境验收。三编码器CPU FP32，MMDiT/VAE CUDA FP16，原CUDA autocast保留，禁compile与TF32、cudnn benchmark关闭，SDPA统一采用MATH backend，设备/线程/确定性设置入清单。这是本书固定数值配置，非原作者未记录环境的逐位重现。其他内核/精度交D另命名。

## 3. 加载成功需要证明什么

RF先核checkpoint实际SHA和受控来源，隔离进程读取tensor/state结构；转换器及转换前后身份必须保留。不能为了兼容pickle自动执行任意对象或静默忽略缺键。按固定config构造NCSNpp/DDPM++：nf128、ch_mult(1,2,2,2)、每层4残差、16分辨率attention、biggan残差、positional时间、无FIR、centered=true、scale_by_sigma=false。`conditional=true`指时间条件，不是CIFAR类条件；不输入类别标签，不加CFG。

核原始DataParallel键前缀、模型每张量shape/dtype/有限性和所有buffer；如需去`module.`前缀，只允许一一映射并保留清单。EMA列表按同一构造参数次序逐项核长度和shape，再copy。作者恢复函数model strict=False、EMA zip不检查完整覆盖，不能单凭返回成功认定加载完整。评测使用发布EMA，不随机初始化未加载部分；记录raw/EMA身份与checkpoint step，不根据评测分数挑权重。

SD3参考`load_into`会跳过未知键，缺少的参数保持原值，set_甚至可改变参数shape。有限玩具检查已证实这些行为，实际加载前必须先生成完整模块参数/buffer期望表，再核主文件的model.diffusion_model和first_stage_model命名空间及三文本文件。原参考有意初始化、非发布权重项如固定位置/调度表等要明确白名单和构造公式，禁止泛化为“缺键都可随机补”。多余的其他命名空间完整列出，不把它们错加载到当前模块。

SD3 gate保存实际patch、depth、hidden、context、pooled、position grid、VAE通道和权重布局；BaseModel未显式设置qk_norm，不能根据论文推断该路径启用。以零/小斜坡输入核MMDiT [B,16,H/8,W/8]→同shape及VAE→[B,3,H,W]，模型eval/no_grad。尺寸必须为正且可被16整除；主实验固定1024方图。实际tiny forward与CPU/GPU精度核验在运行门槛，当前的小张量接口检查不替代它。

## 4. RF-H：保留原采样与截取行为

六个权重各采样seed42/43/44。1RF、2RF、3RF用原RK45（rtol=atol=1e-5）；三个蒸馏权重用原Euler1。这是预定重评矩阵，不声称README所有分数的原始采样设置已完整公开。每作业batch1024、目标50,000，原循环`50000//1024+1`实际生成49批、50,176图。多出的176图和其计算全部保存/记账。

H按原全局CUDA随机流产生起点；进程加载完成、进入采样前由观察包装设置Python/NumPy/Torch/TF种子（原main没有统一seed传播），记录这一补充。所有作业使用新空目录，begin_ckpt=end_ckpt=该发布文件明确映射编号，不运行默认等待后续checkpoint的长循环。不默认下载真实CIFAR图：原evaluate即便关闭loss/bpd仍构造数据集并可能下载；包装直接调用已锁采样与评测段，跳过与本路线无关的loss/bpd/data迭代器，保存源码差异。这不改变指定权重的生成数学。

Euler沿原时刻`.001+i/N*.999`、dt=1/N，传网络t*999；sigma_variance=0，但原`randn_like`调用仍发生，H保留随机消耗。RK45解区间[.001,1]，SciPy展平整批共享误差控制，每次模型状态转FP32；必须保存solution.success/message、真实nfev/入口计数、最大求值时刻，失败拒绝只取最后列当成功。Euler与RK45的时钟/步长差异保持，不能把终点差全叫同一ODE的离散误差。

先保存原浮点状态/各批RNG摘要，再按inverse_scaler=(x+1)/2及`uint8(clip(255*value,0,255))`量化，NHWC32×32×3。非有限图计失败，整套主指标null；不能把NaN转黑图混入评分。有限越界按作者规则裁剪并另记比例。

H保留原`tf.io.gfile.glob(statistics_*.npz)`实际返回顺序，记录文件列表、逐行slot ID及截取前后集合，拒绝旧attempt文件混入。作者没有显式排序，不能替作者声称必然是数值或字典序。50,176截50,000时，顺序还会改变被排除的图，不只是顺序本身。每个H指标必须绑定这份真实列表。

## 5. RF-P：固定源点的受控对照

六个权重分别采用Euler1/2/8、原RK45 tol1e-5，两个sampling seed11/22，每项128源点，共48个诊断作业。按同checkpoint/seed另作RK45 tol1e-6参考，共12项；逐点相对差`norm(fine-coarse)/(1+norm(fine))`要求全有限且最大≤1e-3后才采用细解作近似参照。12个比较作业读取同seed的四种结果与细解。门槛失败保留所有输出，近似参照差字段null，不能自动加步或放宽。

P全量只选五组：1RF-Euler1、1RF-Euler8、1RF-RK45、2RF-Euler1、2RF蒸馏-Euler1；各seed11/22/33，15作业。batch128，固定391批共50,048源点，全部生成并提特征，按数值global_id保留前50,000。末批仍完整128，避免把最后一批改小而改变RK45整批误差控制；多余48点另存、算实际成本。

P每个源点的CPU Torch generator种子为UTF-8键`Lab111/C/RF/v1|pool|seed|global_id`的SHA-256前8字节大端模2^63，pool为diag/full/restore。每点独立生成[3,32,32] FP32标准正态，按ID升序组batch再搬设备；键不含权重或采样器。固定种子到FP32数组的关系依赖锁定Torch，保存完整起点及SHA。P使用原采样函数的z入口，Euler保留原零系数随机调用，其额外随机流单独保存，不用它决定下一个起点。

小诊断同时保存全部浮点终点、量化图、真实NFE、固定前16图展示和误差；不计算128图主FID。不同权重/采样器的endpoint RMSE不自动解释为质量。高精度RK45只是同一学习场近似参照，Euler原时钟不等价，所以称“端点差”，保留时钟差说明。

## 6. RF指标沿哪份实现

六个权重H的18组及P的15组全量，各有独立指标作业，共33组。采用RF固定evaluation.py、TF-GAN2.0.0 wheel所绑定classifier_metrics.py；CIFAR10使用`tfhub.dev/tensorflow/tfgan/eval/inception/1`，不是另一份torchvision网络，也不是256图时选择的feature_vector/4。下载/展开图模型后才填实际hash、签名和pool_3/logits维度。参考`cifar10_stats.npz`使用发布pool_3全部行，实际行数M未知，不预填50,000，不把文件名当图像数。

生成图[0,255]先按原函数映射[-1,1]再入TFHub模型。H保持原1024一批特征调用与设备发现行为；P明确单GPU、每128图一个特征批，顺序按ID；跨批移植是否改变特征需先作固定16图对照。TF/JAX可见设备必须在环境门槛一致且可用；原实现用jax.local_device_count切批、按jax.devices文本选择TPU/GPU，不保证任意CPU环境原样运行。CPU替代属于D移植档案。

三个主指标为FID、IS、KID。FID将激活提升FP64，协方差乘n/(n−1)，使用该版本的对称SVD矩阵平方根及小奇异值处理，再转回输入dtype；不暗换SciPy sqrtm。IS对完整50,000 logits计算一次边缘类别概率和exp(mean KL)，不是自动10块平均。KID用三次多项式核`(x·y/d+1)^3`，max_block_size=1024、默认输入dtype，依据max(M,50000)决定块数，再将两个集合各均分为近等长块，组内去对角。它不是B的RBF MMD，也不是总按1024切块。

H的KID严格使用记录的原glob顺序，P主KID使用数值ID顺序及参考原文件顺序；另报KID-P-audit：两集合按`Lab111/C/KID/v1|707|reference_or_generated|row_id`完整SHA摘要分别排序、使用FP64，固定block算法。该附加结果只用于观察顺序/精度敏感性，明确两因素共同改变，不能替主KID或称纯精度消融。负KID保留；块标准误另列且不是跨训练运行置信区间。

每个完整指标记录所用50,000 ID、参考M、实际dtype/shape/有限性、特征与模型身份、原始数值和warning。缺任一有效槽则主指标null/incomplete，不删坏图。三seed的逐行、均值、样本标准差ddof1都保存；不同H/P随机流不冒充逐图配对。论文precision/recall并非这份RF evaluate的输出，本路线不伪造它们；论文值的协议核查在正文另记。

## 7. SD3文本与条件必须先固定

`c-prompts-v1.json`保存8个原创英文短请求及逐项可检查要求：主体、左右/上下/前后关系、颜色、数量、HELLO文字、风格。每条seed101/202，共16槽；negative prompt固定空字符串。CLIP-L/G已用固定本地tokenizer和原SDTokenizer核到每条77 token，逐ID保存在有限检查中；T5实际分词尚未运行，需在S-tokenizers门槛完成。

原参考逐词调用tokenizer，先将换行换空格再按空格拆词；不等同直接对整句标准tokenizer调用。CLIP-L用EOS补齐，G用0补齐；代码不截断大于77 token的输入，超长CLIP将与固定位置表冲突。T5没有起始token，最小长度77、可更长，不提供pad attention mask。运行前要求全部CLIP序列恰77、T5序列恰77才进入本主矩阵；若真实T5使某条超长则输入门槛失败，另立prompt版本，不偷偷截断后沿用相同ID。

L/G取倒数第二隐藏层且不作最终层归一化；L pooled不用projection，G pooled使用projection。两隐藏沿通道拼成2048再补零到4096，与T5沿序列拼接，主矩阵应为[1,154,4096]，pooled为[1,2048]。保存token IDs、实际hidden/pooled shape/dtype与SHA。P可将固定prompt条件缓存一次，逐字节核同环境重复编码一致；H保留原每图编码流程。实际文本编码时间/调用与MMDiT去噪分开计量。

## 8. SD3-H/P矩阵和等NFE对照

H一作业：8请求×2seed，原入口设置1024²、50 Euler、CFG5、shift3、无init_image、denoise1。使用原get_noise(torch.manual_seed(seed))，相同seed在各prompt复用相同噪声值；记录这件事，不把16槽当16独立种子。三个编码器CPU FP32，条件转FP16，MMDiT/VAE按第2节。H同时保留参数和原程序差异，仅加入前置严格加载/离线tokenizer和证据保存。

P各作业同16槽、batch1。CPU噪声每槽独立：SHA键`Lab111/C/SD3/v1|seed|prompt_id|initial`前8字节大端模2^63为generator seed，生成[1,16,128,128] FP32后按原代码转FP16；跨P协议相同噪声。空latent为.0609，但全去噪sigma1时不贡献初态。不把P与H叫逐图相同。

| P协议 | 采样器/步 | CFG | shift | 条件变化 |
| --- | --- | ---: | ---: | --- |
| S-P0 | 原Euler28 | 5 | 3 | 无，配对基线 |
| S-P1 | 原Euler4 | 5 | 3 | 无 |
| S-P2 | 原Euler14 | 5 | 3 | 无 |
| S-P3 | 原Euler50 | 5 | 3 | 无 |
| S-P4 | 原Euler28 | 1 | 3 | 保留原given/null双路 |
| S-P5 | 原Euler28 | 7 | 3 | 无；不冒充Diffusers示例逐位复现 |
| S-P6 | 原Euler28 | 5 | 1 | 更改时间网格偏移 |
| S-P7 | 原Euler28 | 5 | 3 | 将正/负条件的T5 hidden区段置零，保留长度和CLIP pooled |
| S-P8 | 中点14 | 5 | 3 | 28 NFE，另外定义的积分器 |

P7仍先真实编码并保存T5再置零，不把它称为“删除T5网络的内存/速度收益”；也不等同作者随机条件drop训练。P8用原get_sigmas(14)网格，每段先算k1=d(x,sigma)，再在sigma_mid=(sigma+sigma_next)/2、x_mid=x+dt*k1/2求k2，更新x+=dt*k2；每段两次CFGDenoiser，末段中点仍正，不在sigma0作to_d。主数学保持x−sigma*v包装后经CFG还原d；中点与Euler28同时改变网格分段，不能声称只有求解器不同且所有求值时间一致。

所有H/P均保留原CFGDenoiser两路拼接，即CFG1也有两分支。每图NFE等于模型批调用数，分支样本=2*NFE；16图作业调用数=16*NFE。P0/P8均28 NFE但不预设谁更好。原get_sigmas最后加0，最后正sigma不一定1/1000；shift1/3分别记录实际数组，避免用论文理想网格替换实现。

终点在原process_out后仅一次`latent/1.5305+.0609`再入VAE。保存process_out前后完整潜、原始RGB浮点及有限/越界比例，量化为`uint8(255*clip((image+1)/2,0,1))`；只量化时裁剪，不增tanh。decode-audit读取H/P0共32图浮点，重算字节与PNG核一致，不再去噪/解码。没有图像权重结果时这些字段均为null。

## 9. 判断提示遵循与数值恢复

这8条受控请求不构成自然图像总体，不计算16图FID，也不用CLIP分数替数量/文字/关系核查。人工审查涵盖H及九个P的全部160图，每图两名独立审阅者，各按请求的固定检查项填满足/不满足/无法判断及可见依据。隐藏协议、seed和文件名，按SHA键`Lab111/C/review/v1|707|protocol|slot`排序并保存逆映射；共320条计划记录，尚未分派或发送任何消息。无法判断/缺失/损坏不算满足，完整条件分母160，按每协议16槽及每prompt/seed再分组。先保存各自判断再讨论分歧，不把一致率当真实性。

RF恢复设计用1RF、P-restore seed11前8源点、Euler8：完整一路，与第3步COMMITTED后新进程恢复余5步一路。SD3恢复用P0前2槽、28步，在第11步COMMITTED后恢复余17步。每个轨迹保存步索引/实际网格/当前浮点状态、下一输入ID、全部CPU/CUDA RNG、条件/权重/源码/环境hash和未完槽。恢复在相同锁定设备/环境要求最终状态与量化图逐位相同；RF原零系数随机调用也要恢复其状态。恢复作业产生的比较图分别16与4张，不混入主质量分母。

不同设备/分块的近似一致另由D定义，不能放宽此处同环境恢复条件。缺失、非有限、模型覆盖错误或参考门槛失败保留attempt和原因；预定门槛不根据图好看与否改动。

## 10. 作业、成本和当前完成边界

20门槛（RF资产/运行/指标资产/指标运行四项，六权重各加载与前向两项，SD3资产/运行/tokenizer/模型边界四项）；RF48小诊断、12细参考、12比较、18H全量、15P全量、33指标、1恢复；SD3 1H、9P、1decode审计、1恢复、1人工；R/S/总汇总3项，共175。每个作业在plan显式列依赖、计划数量、运行门槛与结果null。已做8项小接口检查只是前置证据，不把任何完整门槛改为通过。

RF主/诊断/参考/恢复合计1,661,584个计划路径终点，其中1,650,000图用于33组50K指标；额外样本全部计算。RK45 NFE由运行决定，因此涉及它的总模型调用/MAC/耗时不能填固定值；只有Euler和SD3固定步部分给精确计划计数，最终按每批真实入口数×批大小记分支样本。所有学习权重参数总数、峰值内存/显存和墙钟时间都等实际加载/运行，D提供测量和预检方法。

每个attempt保存sources/env/assets、input-slots与noise、checkpoint覆盖、实际调用/时间/设备、完整输出及SHA；RF指标额外保存特征列表/裁切ID/参考M/原始warning；SD3保存三路token和缓存身份、实际sigma网格、双路调用、原浮点/PNG与逐项人工记录。汇总只读COMMITTED产物，不挑最好seed或覆盖失败。大型模型、来源数据与上游快照不进入本书Git仓库。

本规格完成C的复现设计，D尚待设备/分布式/恢复和资源档案闭合；没有默认启动175项任务，也没有声称作者历史数字已复现。若来源访问或环境锁无法通过，只影响相应运行分支，其他制作工作继续。

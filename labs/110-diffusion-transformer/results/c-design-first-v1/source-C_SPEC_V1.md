# Lab110 C：固定作者模型、解码器和评测协议

本路线设计预训练DiT的复现与受控对照，不把B的原创小任务成绩外推成ImageNet结果。`c-sources-v1.json`固定来源和资产元数据，`c-plan-v1.json`固定作业图，`c-contract-v1.json`固定运行门槛、输入和输出。当前没有下载模型/图集/Inception正文，没有模型采样或指标结果；全部模型和评测作业保持not_started/null。

## 1. 两种协议分别回答什么

H路线保留作者`sample_ddp.py`的类别抽取、CUDA随机流、DDPM循环和uint8量化，采用本书选定的依赖移植配置，观察完整50K流程。P路线显式保存按样本ID确定的噪声与标签，使CFG通道、步数、更新器、解码器能作配对比较。H/P使用相同权重和模型数学，但随机输入的组织不同，不能把两者叫作逐图相同的复现。

H也不是原始JAX/TPU环境的逐位重现：作者代码未锁实际依赖，已发布权重是JAX移植版本。论文256的FID2.27、作者README的PyTorch重评2.21和512的3.04只作为明确标注的author_reported参照。C不规定“接近这些值就通过”或“更低就复现成功”；先验证身份、采样和评测协议，再解释差异。

B的确定性AE、256步时间表、四因素条件和模板评分不用于C。C不新增ImageNet从零训练项目；原训练机制在正文第6节解释，完整可控训练在B设计，真实大模型资源扩展由D承接。

## 2. 资产如何固定

DiT源采用`facebookresearch/DiT`的`ed81ce2229091fd4ecc9a223645f95cf379d582b`，XL/2深28、宽1152、16头，patch2，4潜通道、8输出通道，1000类加空ID1000。256模型对应32×32潜图和256个token；512模型对应64×64和1024个token。两个独立checkpoint不能互换，分辨率比较同时改变了已训练权重，不能仅归因于token数。

| 资产 | 预期字节 | 当前身份边界 |
| --- | ---: | --- |
| DiT-XL-2-256x256.pt | 2700611775 | 作者URL HEAD200；multipart ETag不是SHA，实际SHA未知 |
| DiT-XL-2-512x512.pt | 2704152777 | 同上，实际SHA未知 |
| sd-vae-ft-ema的bin | 334707217 | revision f04b2c4b98319346dad8c65879f680b1997b204a；发布LFS SHA已保存，下载后实算SHA未知 |
| sd-vae-ft-mse的bin | 334707217 | revision 31f26fdeee1355a5c34592e401dd41e45d25a493；同上 |
| ImageNet256参考NPZ | 2037122530 | 官方评测README给定URL；头信息不是内部schema验证 |
| ImageNet512参考NPZ | 857466338 | 同上；不由文件大小猜实际参考图数 |
| classify_image_graph_def.pb | 95673916 | 官方评测源码给定URL；未下载或加载 |

精确URL、Last-Modified、ETag、VAE发布LFS SHA见来源目录。Hugging Face HEAD可能返回Xet标识，它与LFS SHA不同。本方案主路径使用明确的bin文件，不依赖加载器在bin/safetensors之间自动选择；safetensors仅保留元数据，不加入未声明的容器对照或认定逐张量相等。

执行时先单独获取到本地新目录，核长度、实际SHA和发布校验值（存在时），再更新运行输入清单；绝不把未下载的SHA写成已核。模型加载不允许隐式联网下载。参考文件、模型和图像不随本书仓库重新分发；代码许可、模型卡许可和图集访问条件分别记录，详见[C来源说明](C_SOURCES_V1.md)。

## 3. 生成和评测分开锁环境

生成目标配置为Python3.12系列、Torch2.9.1、torchvision0.24.1、timm1.0.22、diffusers0.35.2、NumPy1.26.4。diffusers固定源码commit `b71269675ec1b85193107a691dd35c308e46f0a5`；timm采用已核的1.0.22源码。Python补丁、CPU/CUDA wheel、Pillow及所有传递依赖必须在实际平台解析并逐包绑定hash。这些列出的版本不冒充已经解析成功的完整lock。

评测使用独立Linux x86_64环境，候选Python3.10系列、tensorflow-cpu2.12.0、NumPy1.23.5、SciPy1.10.1；requests/tqdm及全部传递依赖同样要锁。四份PyPI元数据已核对应版本与候选wheel，未安装或执行。选择旧NumPy是保留原评测器两处np.bool用法；禁止在生成环境全局猴子补丁`np.bool`后声称是原环境。需要其他平台或包版本时另立环境版本并做兼容核验。

所有主比较FP32、无AMP、无torch.compile；CUDA matmul/cudnn TF32显式关闭，cuDNN benchmark关闭，确定性设置与线程数入清单。构造DiT前关闭timm fused attention，并逐层核`fused_attn=false`。VAE显式采用固定版本`AttnProcessor`普通注意力，关闭slicing/tiling。这样选的是一份明确的移植数值配置，不假定它等同作者所有未记录依赖。D的内存/速度优化必须另命名，不能静默替换这一配置。

## 4. 先加载和核形状，不先生成50K

G00核源码、生成环境和输入清单格式，权重按各模型门槛所需项逐份校验；G01独立核评测环境与Inception图。G07/G08再分别核256/512参考NPZ。256模型与指标不因512资产尚未获取而被阻止，模型功能门槛也不必等待大参考集。

DiT以CPU `torch.load(..., map_location='cpu', weights_only=True)`读受控发布文件，要求是字符串键到Tensor的state_dict，严格匹配本分辨率XL/2；不静默删键、补随机参数或绕过weights_only失败。VAE从已固定config构造，再以同样weights_only方式读明确bin；仅采用固定diffusers `_fix_state_dict_keys_on_load`中旧attention键改名规则，记录完整前后键映射，随后strict=True加载。对同名冲突、形状不符、非有限权重或任何未解释的缺失/多余键失败。不得为了“加载成功”打开ignore_mismatched_sizes。

G02/G03分别核256/512：实际参数/固定位置表、时间/类别空值、模型输出[B,8,I,I]、4个epsilon和4个variance通道、两种VAE的[B,4,I,I]→[B,3,R,R]解码。使用零数组及预先定义的有限斜坡，不依赖真实图集。全部模型eval/无梯度，VAE权重显式float32；`force_upcast=true`配置本身不是直接decode必然升精度的证明。

VAE实际路径为post_quant_conv→Decoder，没有自动除scale、没有tanh。采样结束后只除一次0.18215再decode；保留未经裁剪的浮点输出，量化阶段才clip。两种卡均使用EMA权重，MSE后缀代表微调损失侧重，不能解释成“不用EMA”。sample_size256不是把512输出裁成256的指令。

G05只做256的一次CPU完整模型前向与同输入GPU参考前向，记录最大绝对/相对误差，预先采用atol=1e-4、rtol=1e-4作逐元素allclose门槛；失败保留、调查，不自动放宽。不承诺CPU全量50K可实用。G06用真实加载模型和显式给定噪声核P适配器一小步：原三通道CFG一致、四通道只改变第四epsilon及其后轨迹、variance原样保留、映射时钟一致；不把这个一步核验叫完整采样复现。G05/G06具体小规模前向次数在运行报告单独计，不混入后面的主采样预算。

## 5. H：作者循环的明确配置

先做两项8类展示，256和512各一项：作者`sample.py`的类别顺序207/360/387/974/88/979/417/279、seed0、MSE decoder、CFG4、250 DDPM；保留其两分支路径、grid行列/padding及保存行为，不能拿grid作FID输入。仅为采用解码器/注意力配置和输出侧证据增加包装，不改变采样数学。每项8图，一次batch8。

H全量四项：256 EMA/CFG1.5/250 DDPM的global_seed 0、1、2，另512同配置seed0。均`world_size=1`、per_proc_batch_size=8、num_fid_samples=50000；每次6250批，正好50000图，不补尾。保留原脚本`seed=global_seed*world_size+rank`，每批先CUDA randn初始潜噪声、再CUDA randint类别，随后扩散循环的随机消耗。每次独立进程、同设备和相同初始化次序，不在循环中额外抽随机数。

这不是每类50图：类别是0…999均匀随机抽取，保存实际直方图和逐槽标签。文件编号继续采用作者`i*world_size+rank+total`。其他world_size/batch会改变随机序列和取整，须在D另作资源配置，不把它当同一组逐图结果。

采样器为原`create_diffusion('250').p_sample_loop`，clip_denoised=false；训练基础链1000步linear beta0.0001→0.02，EPSILON+LEARNED_RANGE。CFG只引导前三个潜epsilon通道，第四epsilon与四个variance输出保持原作者处理。最终t0仍发生原randn调用再被mask，不能擅自省掉随机消耗。只保存conditional半边并解码。

逐槽同时保存最终潜数组、原标签、PNG像素SHA、原始浮点解码摘要与越界比例；观察包装不得改变随机流。完整浮点RGB仅强制保留小诊断，50K主运行保留潜数组和uint8图即可。生成NPZ严格只有arr_0，为uint8、C序NHWC [50000,R,R,3]，从按编号的PNG逐像素核回；不得附带mu/sigma等过期统计。

## 6. P：固定样本ID，再改变一个因素

P的8类诊断，每类4槽，共32图；类别顺序与H展示相同，seed11和22各做一次。global_id=4*class_position+slot。全量P则50000个global_id，类别由独立label随机流均匀抽取0…999，固定seed11。诊断与全量使用不同pool名，不能假定两者前32个ID是相同输入。

每个随机流以UTF-8字符串`Lab110/C/v1|pool|sampling_seed|resolution|global_id|purpose`的SHA256前8字节大端模2^63为CPU Torch generator种子。pool为diag或full，purpose为label、initial、`step:<original_t>:conditional`、`step:<original_t>:null`。label用randint(0,1000,[1]) int64；其余每个ID单独产生[4,I,I]FP32正态。按global_id升序拼batch8，然后移到设备。key不含协议/CFG/decoder，因此同分辨率同pool同seed共享对应噪声；不同分辨率不称逐像素配对。

CFG模型输入初始拼given/null两半，forward沿作者复制conditional输入求两种条件；P为两半分别提供已命名噪声。无CFG只运行given一路，不因少抽null噪声而移动以后conditional随机流。所有t包括0都保存取用噪声摘要，即使该噪声被mask或乘eta0；DDIM也不悄悄借用DDPM状态。原始时间索引而非缩短链位置进入purpose，使不同网格共有时点可追溯。全部输入可在锁定环境精确再生，保存完整初始噪声、标签、各步摘要及种子规则；不强制存放所有50K×250噪声数组。

| P协议 | 分辨率 | 更新器/保留索引 | CFG | decoder/量化 | 对照含义 |
| --- | ---: | --- | --- | --- | --- |
| P00 | 256 | DDPM / '250' | 前3通道1.5 | EMA/作者量化 | 配对基线 |
| P01 | 256 | DDPM / '250' | 1，单路 | EMA/作者量化 | 无指导 |
| P02 | 256 | DDPM / '250' | 全4 epsilon通道1.5 | EMA/作者量化 | 通道选择 |
| P03 | 256 | DDPM / '250' | 全4 epsilon通道1.375 | EMA/作者量化 | 论文经验尺度，不预设等价 |
| P04 | 256 | DDPM / '50' | 前3通道1.5 | EMA/作者量化 | 更少保留步 |
| P05 | 256 | DDIM eta0 / '250' | 前3通道1.5 | EMA/作者量化 | 与P00同网格，只换更新器 |
| P06 | 256 | DDIM eta0 / 'ddim250' | 前3通道1.5 | EMA/作者量化 | 与P05换网格 |
| P07 | 256 | DDPM / '1000' | 前3通道1.5 | EMA/作者量化 | 完整基础链 |
| P08 | 512 | DDPM / '250' | 前3通道1.5 | EMA/作者量化 | 另一分辨率及其独立权重 |
| P09 | 256 | 复用P00最终潜，不再去噪 | 同P00 | MSE/作者量化 | 同一潜图换decoder |
| P10 | 256 | 复用P00解码浮点，不再去噪/解码 | 同P00 | EMA/对称截断量化 | 只改uint8处理 |

四通道对照只把epsilon[:4]作CFG，variance四通道仍按各分支原样保留，不把variance也线性放大。DDIM不使用learned variance控制随机项；模型输出形状及epsilon解释保持。'250'普通网格含原0和999，'ddim250'是0,4,…996；字符串前缀只选择时点，并不会自动把p_sample_loop变成ddim_sample_loop。

11协议×2seed形成22项小诊断。P00/P01/P02/P03另作seed11的50000图全量；P09复用全量P00潜再解码50000图。其余小诊断不自动追加50K，尤其不能用32图FID排名代替它们未设计的全量评测。

## 7. 两种量化必须留住原浮点

作者量化Q0为`uint8(clamp(127.5*x+128,0,255))`，在非负裁剪值上转换即截断。P10的Q1为`uint8(clamp(127.5*(x+1),0,255))`，同样截断；它不是四舍五入。两者仅对同一已保存浮点RGB计算，不能在解码器不同或采样种子不同的图上比较。

所有图都检查有限；正常有限但超出[-1,1]的decoder输出按原Q0裁剪，同时记录每图上下界超出比例。不能添加tanh、动态阈值或先缩放图片。非有限输出不得直接强制转uint8并装成成功黑图；保留失败槽/浮点原件与原因，整批主FID等指标保持null/incomplete，直到按同一预定输入恢复完成。占位展示图永不进入指标。

## 8. 原评测器的完整合同

固定`guided-diffusion` commit22e0df8183507e13a7813f8d38d51b072ca1e67c的evaluator.py。G01核Inception graph身份；G07/G08分别验证对应参考NPZ的arr_0与mu/sigma/mu_s/sigma_s、真实图数与shape/dtype、统计特征维度、无object数组。参考图数按实际文件记录，未知时不能把README概述硬填成10000。256/512只能与对应参考配对，不重新resize输入来掩盖选错参考。

G04在实际评测环境先核导入、np.bool可用、图加载和小批有限特征；pool维度2048，spatial维度由固定图实际输出记录。对同一小批特征和其复制件作自距离/流式读取/统计一致性诊断；小样本的自检值不当作生成质量分数。只有此门槛和资源门槛满足才计算9组完整50K指标。

完整运行保留五项：FID、sFID、IS、precision、recall。图特征输入是NHWC[0,255]，不采用torchvision Inception归一化或另库resize。FID的sample均值与np.cov从完整50000样本产生；reference使用发布的全量统计。sFID采用mixed_6/conv的前7通道展平；IS使用原softmax图和每5000图一块，共10块后平均。precision/recall沿原k=3邻域、平方距离、FP16先尝试/非有限回退FP32、无百分位裁剪的算法。不能把这些细节换成更方便的定义后仍沿用原协议名。

评测batch64，softmax batch512；PR默认row/col10000。D会给出分块内存边界；需要降低行块时另列配置并核数值/归属不变，不能只声明列分块就忽略10000×N全行缓存。保存特征数组、实际统计、逐块日志、版本、输入/graph SHA、全部五指标和失败；警告与sqrtm非有限回退记录不隐藏。没有完整50000有效生成槽则不出主分数，也不挑少数成功样本替代。

H256三个种子的独立结果及均值/样本标准差同时展示。H512和各P全量只有一个设计种子，明确不能据其估计训练/采样跨种子方差。P的四通道等对照可比较同标签/同噪声的差异；H与P只有分布层面的参照，不能伪造逐图配对。FID等主指标均不读取请求类别，条件是否遵循另见人工审查。

## 9. 条件审查与两处标签勘误

八类已核为金毛、水獭、小熊猫、间歇泉、金刚鹦鹉、山谷、气球、北极狐；保留class ID及WNID原文，不将开放类别名字当作位置/数量约束。旧LDM index_synset的360/417有冲突，C采用[c-sources-v1.json](c-sources-v1.json)中已核Keras映射，详见[勘误](../../research/reading/multimodal-imagenet-classmap-errata-v1.md)。不能按错误WNID找图再判模型条件错误。

预定审查22个小诊断的全部704槽，包含失败，不挑选好看的拼图。两位审阅者分别给出“请求类别可辨认/不匹配/无法判断”、是否存在明显图像损坏，以及可见依据；隐藏协议名和CFG/decoder信息，显示请求类别及匿名槽ID。顺序由固定review_seed=707打乱，并保存逆映射。先独立记录再汇总一致率和分歧，分母为704；图像有效/类别正确分开，无法判断不算成功。总1408条计划人工记录，目前未分派、未发送消息、无审查结果。

## 10. 54作业及实际成本的分栏

作业图包含9个前置门槛、2个H展示、4个H全量、22个P小诊断、5个P全量（其中1个仅换decoder）、9个完整指标、1个人工审查、2个恢复诊断，共54。源码/资产的元数据已取得不等于G00/G01运行门槛通过；54项一律not_started，actual_results=null。

主要采样/解码计划单列，不含G02/G03/G05/G06的小规模前向和G04/完整指标的特征提取。4个H全量和4个P全量去噪共400000图；9个50K图批进入指标，共450000图，其中50000来自同潜换MSE。H展示16图，P小诊断704个输出（64个仅重解码、64个仅重量化），两恢复对照共32个路径输出。精确网络调用、分支样本数、解码量和字节下界由计划生成器统一计数，不从图批数量猜算力或墙钟时间。

主全量uint8像素数组裸大小合计117964800000B；这不包括PNG、NPZ封装、潜数组、模型、参考、特征和临时副本，也不是峰值内存。生成代码原先list+stack会同时驻留多份数据；实现流式封装时必须逐像素校验并标注工程改造。D将把这些实际保存要求纳入磁盘与内存门槛，不以“CPU可调用”代替资源设计。

## 11. P恢复、失败和审计产物

256/512各一项恢复诊断，采用P00/P08、diag seed11、前8槽、250步：一条完整路径与一条完成前100次更新→新进程恢复→完成余150次的路径。各产生8+8=16个最终图；两项32图。保存当前压缩时钟位置、next原始时间索引、完整given/null潜状态、每步噪声purpose、输入ID、模型/decoder/环境hash、RNG及数值配置。恢复只能在一步完整更新之后原子提交；t=0仍按其协议处理。

同一锁定设备/环境要求两路径潜数组、解码float与uint8逐位一致；比较张量语义，不比较含路径/时间的容器文件字节。H原脚本没有可靠中途恢复，不能由P通过推断H也可恢复；H的多rank状态保存由D另列工程设计。随机流改成P是显式协议变更，不回写作者源码。

每个attempt用新目录，manifest记job ID、依赖与源/环境/资产hash、参数、开始/结束/失败、planned/actual计数和产物hash。采样保存config、input-slots.jsonl、initial-noise、final-latents、每步摘要、逐槽状态、uint8/PNG与归档；诊断额外保存解码float、量化对比和contact。指标保存五项数值、原始日志、features/statistics及schema核查。人工记录和恢复比较也独立保存，不使用不存在的result.json占位伪装完成。

## 12. C完成的是设计，D补齐资源后才可运行

`c-contract-v1.json`把D-C-inference-resource-preflight与D-C-evaluation-resource-preflight列为跨路线要求，当前定义与运行均待D闭合；C的完整环境lock、权重实际SHA/加载、参考schema和完整runner也尚未存在。不得把来源HEAD200或有限数学检查用来解除这些门槛。

本书实验交付要求是完整设计及必要的小规模机制核查，当前无需执行上述昂贵作业。未来选择执行时须明确选定job、输入和资源包，不默认启动全部54项或产生云GPU费用。设计、作者历史指标、本项目有限函数结果与真实模型运行四类证据始终分开；正文第8节将在B/C/D都闭合后接入。

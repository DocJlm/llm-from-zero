# D：让两阶段模型的每一次更新和每一张输出有归属

本设计把B的七个训练任务、C的固定公开模型和跨阶段缓存连接起来。53个训练配置与250个作业均未启动；完整分布式执行器尚未实现。有限核对只验证声明、分片和给定算术，不启动进程组、GPU、优化器或完整网络。

## 1. 七个训练任务与九个环境门槛

七任务为AE-first、KL-first、VQ-first，以及PIX-diff、AE-diff、KL-diff、VQ-diff。网络、损失和主预算沿B：三个第一阶段各3000更新，四个去噪器各6000更新；全局批量一律24。first不维护EMA，diff每次成功更新后维护.999 EMA。

B环境有cpu1、cpu2/Gloo、gpu1、gpu2/NCCL、gpu4/NCCL五种，每卡/每CPU worker一个进程。C环境另有cpu1适配、gpu1、gpu2、gpu4四种；采用C历史锁，不能混用B的现代Torch安装。NCCL配置固定Linux；cpu2/Gloo也须在所选实际构建执行通信门槛，不沿用旧Lab的失败或成功。

新建环境遵守[环境补充](ENVIRONMENT_ADDENDUM_V1.md)：B及C指标器用CPython3.12系列，实际补丁与wheel/驱动/后端由D01锁定，旧3.13.7观测报告保留。C历史Torch1.7用该版`torch.set_deterministic(True)`；B2.9用`torch.use_deterministic_algorithms(True,warn_only=False)`。两侧均关闭cuDNN benchmark，固定确定性设置，并在CUDA初始化前设置CUBLAS_WORKSPACE_CONFIG=:4096:8。

B采用2.9的fp32_precision=ieee接口；C按1.7可用的旧allow_tf32接口关闭TF32并记录实际开关。不得在同一进程混用新旧控制接口。D01还检查实际设备分配、dtype、小张量前后向；B多进程检查已知整数sum/all_gather/broadcast，进程组超时180秒。C独立进程只核设备隔离、分片和文件清单汇合，不要求建立训练用梯度通信组。未有设备或库能力的配置保持未执行/明确不可用，不默认购买资源。

## 2. 保持同一全局批量

| 环境 | W | 每rank微批m | 累积A | WmA |
|---|---:|---:|---:|---:|
| cpu1 | 1 | 2 | 12 | 24 |
| cpu2 | 2 | 1 | 12 | 24 |
| gpu1 | 1 | 3 | 8 | 24 |
| gpu2 | 2 | 3 | 4 | 24 |
| gpu4 | 4 | 3 | 2 | 24 |

七任务×五环境的FP32为35配置。KL-first、VQ-first、PIX-diff另在三GPU规模各设BF16和FP16，共18配置，总53。混合精度代表了后验、最近码和像素去噪三个不同风险；未列入的组合不声称已验证。

每个更新先生成全局24槽的索引及所需随机数，再按`[(a*W+r)*m,(a*W+r+1)*m)`分给累积轮a、rank r。每rank复建相同CPU计划后只使用自己的槽；计划生成成本计入端到端时间。原训练是有放回取样，两个槽取到同一图片是合法抽样，不能据此误报通信分片重复。

first只消耗indices，KL-first另外消耗posterior流；diff消耗indices/time/noise/drop，KL-diff还消耗posterior。其余已登记generator保持原状态，不为“统一代码”额外抽随机数。KL后验ξ按完整(24,4,8,8)一次生成，不能在每rank重新从同seed抽自己的小形状而导致重复。

## 3. 不同损失先化成每样本项

AE每样本重建MSE在3072坐标上平均；KL另加1e-5倍的256坐标KL和；VQ的码本与.25 commitment各在256坐标上平均。diff每样本噪声MSE分别在3072或256坐标平均。先得到每样本完整ℓ_i，再对全球24样本平均，不能把KL求和项误当已经除以256。

默认DDP对rank梯度平均，所以局部微批反传`W/24 * sum(ℓ_i)`，等价于等量微批mean/A；不要再除W。不同有效数时必须按全局有效N用W/N加权局部sum，并保证所有rank通信顺序一致。完整主训练没有不齐尾批；失败样本不能独自从分母删去。

沿用既有Lab108的有理数分母反例作为阅读证据，不重复运行它。这里D02实际执行时必须比较裁剪前完整梯度、分子/分母和输入槽，再看裁剪后的参数/Adam/EMA。VQ还逐位置比较最近码索引；FP32分片若跨过Voronoi边界，不能只用宽松梯度容差掩盖离散选择已经不同。

DDP在完整模型建好、移到设备之后包装；init_sync=true、broadcast_buffers=true、find_unused_parameters=false、static_graph=false、gradient_as_bucket_view=true、bucket_cap_mb=25。前A-1轮的no_sync同时覆盖forward/backward，最后一轮才同步。没有自定义通信hook/join/额外sampler；不在包装后增删参数。嵌入表某些行没用到仍有整个参数tensor的梯度，与整份参数意外None不同。[DDP合同](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)。

## 4. 精度、溢出与成功时钟

FP32参数、梯度、Adam矩与EMA保持FP32；autocast只覆盖所选网络前向。KL的ℓ裁剪、exp、采样和KL计算、VQ最近码距离/损失、交叉注意力QK/softmax/加权求和，以及加噪/MSE均显式FP32，不把所有数组一概转half。VQ距离按每候选码的逐维差平方和计算，平局取最小索引；保存最低两距与索引变化，便于解释精度敏感性。

BF16不启GradScaler，非有限直接失败。FP16用GradScaler(cuda, init_scale65536, growth_factor2, backoff_factor.5, growth_interval2000)。整个累积窗scale不变，只在最终同步backward后unscale一次；核全rank有限标志/scale一致，有限才裁剪并允许真正optimizer.step，之后update。scaler.step仍负责非有限时的跳过分支。optimizer.step返回None不能当作跳步证据。

若各rank都检测到非有限，按scaler原生step/update执行跳过与缩放，raw/Adam/EMA/成功更新数均不前进；重用已保存的同一个全局批、t/ε/ξ/drop，不能重新抽样。每批最多8次尝试、scale<1则停止，这是本协议的停止条件，不是库保证。rank有限性不一致或梯度范数非有限时整体失败，不修改库私有found_inf来强行继续。

全局随机流只在创建这批时前进一次；重试不再消耗它。若最终失败，失败上下文不是新可恢复检查点，恢复到上一个完整更新后会重新得到同一批。成功计数、尝试计数、样本呈现/重试成本分别记录。EMA只在实际成功step后更新，first没有EMA。

D04比较两个更新与同拓扑FP32参照：loss相对误差≤.02，梯度整体相对L2≤.05，近零分母加1e-12。VQ另要求最近码变化率≤.01、量化误差相对差≤.05；失败应保留距离边界，不能临时改阈值。另注入一次非有限梯度验证FP16跳过/BF16拒绝，注入分支不算真实训练曲线。这些门槛仅用于诊断，不能保证最终质量相同。[AMP累积](https://docs.pytorch.org/docs/2.9/notes/amp_examples.html#gradient-accumulation)。

## 5. 冻结缓存也有自己的身份

为闭合B导出的实现细节，规范缓存固定CPU、FP32、batch1、eval/no_grad，按训练行号顺序编码216图，源为同seed最终raw第一阶段。每图μ/ℓ或连续z_e和原图/权重/代码身份对应。scale的float64统计值与实际s32均保存，解码使用同s32。GPU训练得到的第一阶段也可按这条规范另导出，但不得冒充B已有缓存。

D的完整diff设备比较固定使用B同seed规范缓存，隔离去噪阶段分工影响；GPU first对照各自做重建评价，其输出不会无记录替换diff输入。B CPU主路线仍提供完整的AE→冻结→扩散链。变更第一阶段/缩放/后验策略必须另立缓存身份。

D08为三表示×三seed共9作业：按相同CPU/batch1重算在线编码并对照规范缓存，核参数哈希、逐图值、缩放和行序。KL每图3次访问用独立保存ξ，缓存μ/ℓ后重抽与在线编码后重抽应同值；固定一次ξ重复3次只是拒绝对照，不拿它代替主数据分布。AE/VQ是确定性连续编码，VQ量化索引仅作诊断。

跨rank合并潜统计要合并count、sum和sum_second；KL的second含μ²+exp(ℓ)。不能平均各rank的方差或std。给定分量μ=[0,2,4,6,8,10]、variance=[1,1,4,4,9,9]，全局mean=5、second=124/3、variance=49/3。按2+4分片直接平均两片方差得到27/4，漏了权重和片间均值。这是独立有限例子，不是编码器实测。

## 6. 等价性、恢复与提交边界

D02对35个FP32配置分别比较同设备逐样本累积参照2更新与该配置2更新；完整B网络/损失保持，不能换成小MLP冒充。同一输入下逐元素门槛abs≤1e-6+1e-4*abs(reference)，整体梯度相对L2≤1e-4；同时核VQ索引。相同数学目标不保证不同GPU/归约顺序逐位相同。

D03对53配置分别比较连续20成功更新与7步保存、退出进程、再续13步。环境、W/m/A、精度、初始化/全局输入相同，要求逐张量与语义状态一致；重启DDP建桶造成的差异也必须记录为未通过，不能用跨设备容差替代精确恢复。改变卡数是另外的迁移问题，不属于本v1逐位恢复声明。

保存raw、diff EMA、Adam与每参数step、scaler、成功/尝试计数、各专用及全局Python/NumPy/Torch/CUDA RNG、全局计划游标、模型/数据/缓存/源码/环境身份、DDP参数和rank/world。只在完整step→EMA→scaler.update→清梯度之后提交；先写每rank临时文件，核SHA与公共状态一致，最后由rank0写COMMITTED清单。缺rank、SHA损坏、版本不符、半个累积窗均拒绝恢复。

恢复先验证身份，CPU建模型并加载，移设备后完成DDP初始化，再建立并加载优化器/EMA/scaler，最后恢复所有RNG；各rank确认同一更新号才取新批。不能只保存seed，也不能把某个rank已写完当作全作业已提交。旧有效检查点与失败目录保留，不自动清理。

## 7. 两个优化器的一次循环

D09是单独的原创FP32时钟诊断，采用B的VQ第一阶段作G，加一个小判别器D；不改变B主目标，不声称它复现原LDM的LPIPS/自适应对抗权重。CPU1、gpu1、gpu2三配置均global24，分别用同表m/A。没有混合精度双优化器实测或完整GAN质量训练。

D接收32²RGB：Conv4/stride2/pad1，3→32，LeakyReLU(.2)；Conv4/stride2/pad1，32→64，GN8/LeakyReLU；Conv4/stride1/pad1，64→64，GN8/LeakyReLU；Conv4/stride1/pad1，64→1。全部有bias，输出6×6 logits，不含BatchNorm。参数101281；初始化沿B逐变量哈希，namespace=discriminator，Conv fan_in=输入通道×16，GN1/0。

循环1..4仅更新G原VQ损失，不调用D前向/优化器。循环5..24先更新G：原损失再加.05*(-mean(D(reconstruction)))；D参数临时冻结，但保留对输入的梯度，调用未包装本体（DDP时为D.module，否则为D）避免准备无对应backward的DDP归约。G全局累积/step完成后，解除D冻结，用更新后的G在no_grad下重新生成fake，再detach。

D loss为`.5*(mean(relu(1-D(real)))+mean(relu(1+D(fake))))`，先每样本对36 logits平均，再全局样本平均。每微批将real/fake沿batch拼接，一次调用D的DDP forward后拆成两半，避免在一次backward前重复准备同一DDP包装器；GroupNorm不混合样本统计，仍按m个real/fake配对损失以W/24加权。G、D分别一个Adam2e-4，其他参数/裁剪同B，均无EMA。D阶段调用未包装G本体/no_grad，不能让G参与第二次反传。各自可训练阶段用各自DDP/no_sync；先核两模块初值/参数表一致，所有rank严格同顺序。

每轨迹24循环有G24、D20个成功step；D09比较连续24与7+17恢复，各88个optimizer step，三作业264。只在本循环计划的G/D都完成后提交；循环8的G已经更新但D未更新时，不能保存成已完成循环8，应保留失败上下文并回到循环7的完整检查点。分别比较两优化器矩/step及cycle计数。

用于解释重算fake的标量例：G参数θ=1/2、D参数φ=1/4，G loss=(θ-1)²-(1/20)φθ，G学习率1/5；更新后θ=281/400。用新fake的hinge D梯度=(-1+θ)/2、学习率1/10，得到φ=2119/8000；若偷用旧fake则φ=11/40。这是手算诊断，不是网络训练结果。

AMP的多优化器文档规定各优化器分别step、最后一次update，但允许各自独立跳步；它不提供“G和D一起成功或一起回滚”的保证。因此本D09固定FP32，不能用D04单优化器通过来宣称二者组合已验证。[多优化器说明](https://docs.pytorch.org/docs/2.9/notes/amp_examples.html#working-with-multiple-models-losses-and-optimizers)。

## 8. 资源与完整学习的作业预算

D05每个53配置做三次独立重复，每次重置同初值/输入，10成功更新热身+50计量；加载、计划/缓存准备、训练、验证、保存分阶段计时，CUDA在计量边界同步，统计所有rank共同完成的wall time。allocated/reserved/CPU进程峰值分开，既报冷启动又报稳态；未知项null，不从P猜峰值。

first稠密FP32参数/梯度/Adam两矩为16P条件算术，diff再含EMA为20P；冻结AE权重/缓存另算。autocast不自动将这些状态减半，DDP也不把它们除W。FP32梯度载荷4P，理想ring每rank发送`2*(W-1)/W*4P`，接收另同量；这是模型算术，不是实际NCCL流量。

D06共48完整学习登记：七任务CPU1×三seed=21项是B的AT/DT别名，只执行一次；七任务GPU1/2/4各seed101=21新对照；KL-first/VQ-first/PIX-diff各GPU1的BF16/FP16、seed101=6新对照。CPU2和其余混合精度配置仅作明确诊断，不伪称完整训练。

48项合计222000计划更新，其中99000已在B，新增123000；全局呈现次数5328000，同一别名不重复计。CPU别名记录D的微批和新环境绑定，不能声称与未执行的B整批版本逐位相同。源B的G/R/X等依赖仍须完成；D对照不得从资源热身后的权重接着“完整训练”。

每个新first完整对照按B的AR做全部split重建；每个新diff按B的DE做raw/EMA、given/null诊断，并固定最终EMA DDIM64/s1/seed11的3072图作设备间质量对照，其他S/s不在D重复。新对照合计12672重建槽、43008生成槽，不是实际结果。baseline使用B已有相应作业结果，不重采样凑数。

## 9. 激活重算也要验证恢复

D10在PIX-diff单GPU/四GPU FP32各一项。仅对down、mid1、mid2、up四个Rt块使用`checkpoint(...,use_reentrant=False,preserve_rng_state=True)`；时间MLP、条件嵌入和attention不声称已重算。模块内不切设备、不改变全局状态，参数名/注册顺序不变。

先关/开各2更新比较梯度，再开启重算做三次(10+50)资源窗口，并做连续20 vs7+13恢复，共224轨迹更新/作业。它不能仅凭省显存就并入完整训练；D10只验证本组合，实际报告须同时保留重算开销、精度和恢复结果。这里的activation checkpoint不同于训练状态checkpoint。[重算API](https://docs.pytorch.org/docs/2.9/checkpoint.html)。

## 10. 推理按完整批分片

D07对B四路线和C各做CPU1/GPU1/2/4，20作业。每作业三次同输入计量重复；B加载seed101最终EMA及同seed规范AE，DDIM64/s3/seed11，3072槽/batch32；C加载固定发布模型，四类各16槽，S50/s3/seed11，每类batch4。CPU C需先通过C09适配门槛，不把原强制cuda入口当作CPU可用。

使用独立eval模型副本，不包DDP、不同步梯度。先按B/C原协议形成规范批，批号b分给rank=b%W；保持每批成员与顺序，禁止先按单槽取模再重组批次。B各rank按原完整形状生成同一CPU起点再取分片，C沿逐槽seed；这不是重新定义随机输入。

C原eta0仍消耗设备随机流。D将每个规范批的隔离设备流固定为`SHA256('Lab109-C-device-v1|seed|batch_id')`前8字节大端mod2^63，记录初末RNG；相同规范批不因owner rank改变而换流。中途恢复使用保存的中间状态，不能重新seed后从第17步假装接回。C full的每类50图保留13批，尾批2；合并必须按slot_id核无重/无漏。

各rank先10次相同shape前向热身，三次计量各独立重置输入/RNG；C/B均FP32，不在性能测试临时开autocast。计时包含明确的输入准备/生成/解码/写盘分栏，吞吐用完整N除全rank完成的wall time，不能相加各卡吞吐。保存同槽数值差，不承诺跨设备逐位相等。

计量总148224输出槽（同逻辑输入重复计时）、18951168单分支样本评估、304512次批API调用，另1200次每rank热身调用。它们不是148224个独立质量样本，不混入C50000 FID。

## 11. C的大文件与指标阶段

C每个50000作业需要原始float32图39321600000B、规范uint8副本的原始像素预算9830400000B、潜数组2457600000B、float32特征409600000B，总52019200000B。规范uint8固定存无额外metadata的RGB PNG，不同时再存另一份全量uint8.npy；若实现选择重复副本，必须另加预算。PNG实际字节逐文件记，不能把未知压缩比当保证。

输出可用空间门槛为`ceil(1.1*52019200000)+1GiB=58294861824B`，含约定余量；已有原图/模型/指标权重/参考缓存及其所在卷另核实际占用。并发k个作业要分别预留，不把一份空闲空间承诺给所有作业。写盘中持续核剩余预算，不能为了填够50000而删失败样本或覆盖原件。

每rank只写自己的批分片与SHA，rank0核全局覆盖后发布结果清单。指标在C固定的独立特征环境按规范槽序执行，汇总完整50000；本D不临时分布式改写Inception或FID。原始模型checkpoint的1827378153B是磁盘文件大小，不能除4就宣称得到参数P或运行显存。

`D-C-inference-resource-preflight`定义绑定到选定C环境D01、对应D07（完整批分片/峰值/计时）、C00/C02模型身份与C01数据/指标身份，以及上述输出卷预算。definition_resolved=true只表示合同闭合；runtime_satisfied=false保持，直到真实报告全部通过。C CPU还须C09；多GPU不能拿单GPU报告代替，缺硬件不默认租用。

## 12. 诊断材料、250作业与边界

D02/03/04/05/10使用B初始化seed101和已保存train图的确定循环索引`(24*u+i)%216`，u为下一成功更新的零基号。first输入真实原创小图；PIX-diff同图；AE/VQ-diff用作者规定的连续潜`(((37*i+11*c+3*y+5*x+7*u)%257)-128)/64`，KL-diff把它作为μ、ℓ=-2再按独立ξ构造。它们是同形状诊断输入，不声称是训练AE缓存。

诊断时间/噪声/drop/posterior流用B的哈希规则，stage前加`D-diagnostic-`，seed101；每次比较/重复都重置同一流。调用形状为完整24，原始值和SHA保存。完整D06必须改用B真实训练索引/缓存/随机合同；D08与D07必须有真实完成的对应上游检查点，不能用诊断潜数组顶替。

| 组 | 数量 | 计划范围 |
|---|---:|---|
| D01 | 9 | B五/C四实际环境与必要通信门槛 |
| D02 | 35 | FP32逐样本参照2+候选2更新 |
| D03 | 53 | 每配置20+(7+13)恢复 |
| D04 | 18 | 混合精度2+2与一次拒绝/跳步注入 |
| D05 | 53 | 每配置3*(10+50)资源窗口 |
| D06 | 48 | 21别名、21新GPU FP32、6新GPU混合完整学习 |
| D07 | 20 | 五模型×四执行规模、三次推理计量 |
| D08 | 9 | 三表示×三seed缓存/在线/后验语义 |
| D09 | 3 | 双优化器FP32、连续24 vs7+17循环 |
| D10 | 2 | PIX重算等价/资源/恢复，共224更新/项 |
| 总计 | 250 | 均not_started、actual_results=null |

单优化器诊断12320更新，D09双优化器另264，共12584；与主完整学习分开。D01的基本算子backward没有optimizer step；D07/08也不增加训练更新。所有表都是预先设计，不提供编造的学习曲线、硬件时间或成本。

完整执行器需显式job、已有只读资产、全新输出目录、墙钟/磁盘预算；最长墙钟默认3600秒，可显式调整。超时在安全边界保存并标interrupted，不能减预算后说完成。某rank失败要收集该作业各rank日志并协调退出，只处理已核对的本作业PID，不能盲目重启/清理别的任务。既有失败和旧结果保留。

当前可运行的仅是`d_verify_design.py`的有限声明/有理数核对；它不导入Torch或启动网络/进程组。完成设计不等于250作业通过，也不影响原B/C未运行字段。下一步将A/B/C/D写入第8节并完成六答案、交互及正式章节验收。

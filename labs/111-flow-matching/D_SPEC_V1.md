# Lab111 D：同一批路径怎样分给不同设备

B固定学习对象与随机输入，C固定作者权重和评测入口。D保持这些含义，给出CPU、单GPU、多GPU、累积、混合精度、资源预检与恢复的完整设计。当前仅完成有限机制检查和设计校验；真实模型训练、设备计量、分布式进程组及完整作业均未运行。d-profiles、d-plan、d-resources与d-bindings是本文的机器可读配套，原B/C冻结文件不改。

## 1. 先固定全局批，再选执行配置

向量全局批64，图像全局批24，沿B的29个配置、模型布局/初始化、成功步时钟和loss，不更换数据或增加类别条件。拓扑如下，W为进程数，m为每进程微批，A为累积轮数。

| 配置 | W | 向量m×A | 图像m×A | 设备/后端 |
| --- | ---: | --- | --- | --- |
| cpu-full | 1 | 64×1 | 24×1 | CPU |
| cpu-accum | 1 | 8×8 | 2×12 | CPU |
| cpu2 | 2 | 8×4 | 2×6 | CPU/Gloo |
| gpu1 | 1 | 16×4 | 3×8 | 单GPU |
| gpu2 | 2 | 16×2 | 3×4 | 每进程一GPU/NCCL |
| gpu4 | 4 | 16×1 | 3×2 | 每进程一GPU/NCCL |

29×6=174个FP32配置。另选M8的F-v-uniform、F-v-assignment、P-eps-weighted、P-data-weighted、R-v、D-map，G/F-wide，IMG/I-v-uniform、IMG/I-v-cosine这9个配置，在gpu1/2/4各做BF16与FP16，共54个AMP配置，总228。未列的AMP组合不认领通过；cpu-full是B的规范整批路径，不把cpu-accum当相同浮点顺序的别名。

B目标Torch2.9.1，实际wheel/Python补丁/驱动/后端/线程与全部依赖在运行时锁定。GPU多进程采用Linux/NCCL；cpu2验证实际构建的Gloo，不根据操作系统名字猜支持。B CUDA角色设CUBLAS_WORKSPACE_CONFIG=:4096:8、确定性检查开启、benchmark关闭，使用2.9新fp32_precision="ieee"接口；FP16/BF16 reduced-precision-reduction及FP16 accumulation三项显式false并读回能力。C各历史/移植角色沿C的旧allow_tf32=false控制，与B分进程，不混用新旧接口。[数值接口](https://docs.pytorch.org/docs/2.9/notes/cuda.html)。

## 2. 配对操作不能藏进每rank的数据加载器

每个成功更新u先构造B的完整64/24槽：二维端点按计数器，图像按B的epoch排序与noise/time/drop键。累积轮a、rank r分得`[(a*W+r)*m,(a*W+r+1)*m)`；全体覆盖一次、不漏不重。不叠加DistributedSampler、不按rank另设目标分布或随机seed。

F-v-assignment在rank0用原FP64端点构造完整64×64成本，SciPy1.16.3指派后广播排列、配对ID和SHA，再切微批。所有rank验证原始端点摘要与排列；模型只读配好对的FP32位置/时间。不能四卡各对16点指派，那会换耦合。新有限例子中全局成本97.7718、四个局部成本合计140.2666，虽然两边目标集合都没变，59个源点的配对不同；它只是固定64点证据，不是总体OT最优性的实验。

R/D从同一已提交teacher-pool和teacher-EMA开始；配对池的全局epoch排列先形成再切分。full训练中的warmstart必须严格加载教师，清空Adam/成功步并设置学生EMA，不能把D诊断用的合成教师端点混入完整学习。不同设备做相同配对只保证输入一致，不保证最终权重逐位相同。

## 3. 时间权重不改变样本分母

每样本先对坐标取均值，再乘B规定的时间权重。DDP默认平均rank梯度，局部反传`W/B * sum(sample_loss)`；这里B是全局64或24，不是权重之和。前A−1次no_sync包住forward和backward，最后一次同步；不再额外除W。DDP设置init_sync=true、broadcast_buffers=true、find_unused_parameters=false、static_graph=false、gradient_as_bucket_view=true、bucket_cap_mb=25；无自定义通信hook/join，不在构造后增删参数。[DDP接口](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)。

P-eps/data转换、FP32端点与损失权重沿B数值细则。AMP也不能将1/t²替成归一化权重、裁掉大权重或把P范围扩大到0/1。额外诊断包含向量53有效槽+11padding、图像17+7：dummy输入/时间保持有限，mask后用W/53或W/17乘局部sum；不能先按各rank有效数求均值再平均，也不能靠0×NaN得到0。此mask只用于分母诊断，不改B完整训练分母。

已有六参数FP64仿射残差小例子证实加权噪声残差loss与其转换速度loss的梯度相同，并证实按W/53归约；这是单进程模拟rank平均，无DDP运行。完整配置仍需逐元素梯度门槛，不能由仿射例子推断多GPU实现通过。

## 4. 数值诊断与完整训练分开

174个FP32配置各比较同设备逐样本参照4成功更新和候选4更新，共8。先跑完参照再启动候选进程组，不让rank在collective里等长期参照。每次从B相同初始化seed101开始；四步覆盖零输出头、图像零门逐渐传入分支梯度的阶段。

诊断向量取已冻结diag-dev的第`(64*u+i)%256`条；R/D只为实现检查定义教师终点`.75*noise+[.5,-.25]`，不声称这些端点来自训练教师。图像取已冻结train的`(24*u+i)%288`行及四因素。时间/noise/drop按B键规则、用途前加D-diagnostic，u可从0继续；不含设备或rank。R/D诊断也用新初始化检查损失/分块，不给真实warmstart背书。所有诊断输入在比较前保存身份。

FP32裁剪前梯度逐元素要求`abs(diff)<=1e-6+1e-4*abs(ref)`，整体相对L2<=1e-4；分母max(norm(ref),1e-12)。记录原生loss、转换速度MSE、各层grad=None/全零/范数，再按原clip1、Adam和EMA更新并比较状态。配置改变了实际算子而失败时保留，不放宽阈值。53/17有效槽仅做额外梯度，不加optimizer step。

54个AMP配置各与同拓扑FP32比较4+4更新，loss相对差<=.02，梯度整体相对L2<=.05，同时逐组记录差值、下溢/零值比例和实际dtype。近零loss的相对分母取max(abs(ref),1e-12)，不能只挑大头部梯度掩盖其他层。任何有限短诊断通过，都不证明完整质量无损。

## 5. AMP、EMA与失败重试共用成功时钟

B参数、梯度、Adam两矩、EMA、固定位置都为FP32。autocast仅覆盖明确网络线性/卷积及中间投影；时间特征/路径系数/位置表、加噪/输出转换/权重/MSE、SiLU、LN、adaLN门控/残差、attention QK/softmax/加权和均退出autocast作FP32；投影结果显式回float。这样选定的AMP范围写入profile，不把整模型half。

BF16不使用scaler，非有限直接失败。FP16采用GradScaler(cuda)，init_scale65536、growth_factor2、backoff_factor.5、growth_interval2000；一个有效批的所有累积保持同scale，最后同步backward后只unscale一次，核全部rank有限标志/scale相同，再clip、step、update。optimizer.step返回None不是跳步判据；记录实际调用计数。[AMP累积](https://docs.pytorch.org/docs/2.9/notes/amp_examples.html#gradient-accumulation)。

所有rank梯度均非有限时才按scaler原生skip/update重试，保留同一global ID、时间、噪声、drop与配对；raw/Adam/EMA/成功u不前进。最多8次尝试或scale<1停止。标志不一致、梯度元素有限但范数溢出、裁剪后/更新后状态非有限均整作业失败，不篡改scaler私有found_inf或让个别rank继续。成功后EMA=.99*EMA+.01*raw，固定表复制；教师推理始终eval/no_grad，不更新教师EMA。

每个AMP诊断额外注入一次梯度非有限，FP16核skip、BF16核拒绝；多rank再注入不一致标志，要求协调失败。这些失败尝试不计成功更新，但计真实前向/反向/通信成本。

## 6. 恢复必须有完整状态与原子提交

228配置各比较连续20更新与7更新→退出→新进程恢复13更新，共40轨迹更新。完成optimizer/scaler/EMA、有限性检查、清梯度后才允许提交；不从半累积窗恢复后假装已完成全批。每rank保存参数/Adam/EMA/scaler、成功/尝试计数、实际随机状态、计数器命名空间、全局排列/游标、配对池/教师身份、dtype、W/m/A、代码/环境/输入SHA。

先写临时分片并flush/fsync、核每rank SHA与共同更新号，再原子换名，最后rank0提交COMMITTED。缺rank、坏SHA、半窗、旧版本或只有rank0文件均拒绝。构造、加载、设备迁移和DDP初始化完成后才恢复RNG；同设备/环境/拓扑要求后续日志语义与模型/Adam/EMA/scaler张量逐位一致，排除耗时/路径。不同W迁移是另外协议，不用容差伪装同环境恢复。

C的SD3还保存原s_in和其dtype、实际sigma数组、下一步索引、process_out是否已执行、条件缓存身份。s_in最初Half而中途x已Float；用恢复x重新创建s_in会改变模型时间舍入。新无参数替身的真实save/load例子中，保留s_in可逐位重现，重建则终点差1.32e-5；这不是实际SD3权重/CUDA恢复验收。

C-RF Euler恢复保留原全批随机消耗与所有RNG。RK45不在任意中间solver回调伪造恢复：默认只在完整规范批完成后提交；中断批从已保存初始噪声重新解，并单独计失败尝试成本。若将来保存SciPy内部状态，需新协议和完整验证。

## 7. 资源下界、峰值和磁盘是不同量

设参数P、固定值F。B训练张量载荷20P+8F字节（参数/梯度/Adam两矩/EMA及raw/EMA固定表），checkpoint不存梯度时16P+8F。M64为194600B、M128为716840B、PIX为6729408B的训练状态算术；不是实际RSS/显存。AMP仍保留这些FP32状态；DDP每rank一份，不能除W。理想ring每rank发送和接收各`2*(W-1)/W*4P`字节，仅通信模型，不是实测流量。

另计激活、DDP桶、autocast缓存、临时区、CPU输入、通信和序列化。PIX一张attention矩阵为`m*4*64²*4`字节；只是一张矩阵。F-assignment FP64成本64²×8=32768B，保存FP64端点各64×2、排列/ID与广播开销；不随rank缩成局部成本。源端小不代表矩阵工作、传输或同步没有代价。

C的SD3四发布文件15,761,034,658B是存储元数据。实际三编码器在CPU FP32时比FP16文件大，MMDiT与VAE还有CPU/GPU副本和迁移峰值；加载前先读允许访问的真实header/schema算张量字节，禁止以文件长度等同运行RAM。SD3求解x升FP32、条件输入Half、context缓存CPU Float，分别记dtype。按每张卡及每rank独立准入，四卡合计容量不能批准单卡放不下的模型。

RF全量Ngen为50176(H)或50048(P)，初始/末态FP32各Ngen×3×32²×4，uint8归档与PNG各先预留Ngen×3×32²；特征按实际d_pool/d_logits的Ngen数组与参考M数组、FP64协方差/平方根临时区另计。SD3每图初始noise FP32与量化后初态Half、最终模型域/decoder域FP32、RGB浮点和两份uint8均单列，未保存项不能假报已存。未知维度/压缩率保持变量。

磁盘准入政策为`ceil(1.25*(声明载荷+512MiB元数据预留))+2GiB`，不是格式上界；已有输入、模型、参考、失败attempt及并发预约另算。报告每rank RSS和同一时刻节点进程RSS和（共享页可重复计）、GPU allocated/reserved、系统可用内存和盘余额；不相加不同时间的峰值冒充节点峰值。

## 8. 先做独立于训练结果的容量检查

17角色环境节点分别覆盖B六拓扑、C-RF四拓扑、C-SD3五角色（native gpu1/2/4、CPU FP32 port、GPU FP32 port）、指标CPU/GPU。逐能力记录FP32、所选AMP、通信、确定性和必需属性；某BF16不支持只阻止该配置。源/资产schema与操作者资源上限先核，再分阶段加载并观测真实峰值。默认墙钟上限3600秒；资源比例政策为开始时可用RAM/每卡空闲VRAM的80%，并在批边界复核，不把比例当硬件性能承诺。无设备保持未执行，不默认租用。

228训练配置每项从相同初始状态做3次独立重复，每次10成功更新热身+50计量，共180。采用第4节诊断流，R/D为合成配对；因此训练前可以测容量，不依赖尚未训练的教师。完整学习开始前仍另核真实teacher-pool/EMA。冷加载、输入规划、指派、复制、前反向/通信、状态更新与保存分开计时；GPU在计量边界同步，全rank共同wall time作吞吐分母。

另外对G/F-wide与IMG/I-v-uniform在gpu1/gpu4 FP32做四个重算对照：MLP的三个隐藏Linear+SiLU块或完整DiT block用nonreentrant checkpoint、preserve_rng_state=true，参数/设备/外部状态不在块内修改。每项关闭/开启各4更新，开启后3×60计量，再20与7+13恢复，共228更新；这是单独对照，不偷偷加入全部训练。[checkpoint文档](https://docs.pytorch.org/docs/2.9/checkpoint.html)。

## 9. 完整训练去重与教师链

cpu-full对B的全部87个训练作业建立别名，318450更新只执行一次。新增完整学习：29配置×gpu1/2/4 FP32、seed101，共87项；9个AMP目标在gpu1各BF16/FP16，共18项。R/D主设备对照仍用B规范教师EMA与配对池，隔离学生执行方式，不换教师。

为检查教师也改变的整条链，M8再在gpu1/gpu4各用本拓扑已完成F-v-uniform作教师，CPU FP32按B128/256步门槛生成stage1池，训练新R-v4000步，再用它生成stage2池，训练新D-map2000步。增加4个教师池作业与4个学生训练；配对求解仍固定CPU FP32，不声称整链所有运算都在GPU。

因此新完整训练109项、398450更新；与B别名去重后716900更新。174×8的FP32诊断、54×8的AMP诊断、228×40的恢复、228×180的profiling、4×228的重算对照合计52896轨迹更新，另计mask梯度/失败注入，不能与完整训练数混算。上述均是计划，不是本轮optimizer运行记录。

109新训练各作B相同诊断，再在规范CPU FP32评价最终EMA：向量用Euler16、D-map单次映射，图像用Euler16/CFG3、B原全槽。非D向量与图像各建立自己的粗/细参考（共99项），不是借B旧模型终点作真值；共109质量作业、109诊断作业。新链R/D的诊断与warmstart绑定自己的配对池，不能引用原B教师结果。端点误差、总体/模板指标与训练设备分别解释。

## 10. B训练后推理按完整规范批分片

B29配置seed101最终EMA在cpu1/gpu1/gpu2/gpu4各作3次相同输入计量，共116项；向量保留完整批64、5120源点，图像保留批32、1024槽；P区间、D-map和CFG按B，不为凑GPU数改模型语义。批号b分给rank=b%W，独立eval副本，无梯度DDP。对照E16或直接映射，图像CFG3；所有重复重置起点、计量重复不是独立质量样本。

每rank先10次同形状零输入field前向热身（图像双分支64，向量64）；无VAE。CPU规范结果先保存，GPU同槽比较有限性、绝对/相对L2与模板计数变化，逐元素容差atol=1e-4,rtol=1e-4只用于报告数值对齐门槛，不保证生成质量相同。未训练的bootstrap容量不依赖这些训练后profiling，避免循环。

## 11. C-RF分片的是一次场求值，不是自适应控制器

14个C-RF配置：R1-P/RK45与D2-P/Euler1各在cpu1/gpu1/gpu2/gpu4，规范批128；R1-H/RK45与D2-H/Euler1各在gpu1/2/4，规范批1024。每项3次重复，全部源点与协议固定，共21504计划路径。每rank先用微批16的确定零图和网络时间499.5作10次field热身，不跑求解器、不消耗主噪声流；冷加载与热身独立记录。只选代表同构骨干检查容量，不将R1的实测NFE当R2/R3的上界。

CPU协调器独占一份完整SciPy状态/误差控制。每次rhs按原全局ID切连续块，rank内field微批最多16，返回FP32导数并按原顺序拼完整向量；只有协调器能决定下一时刻/拒绝步。不能每卡各跑solve_ivp，这会改变误差范数与时钟。原总batch不变，拆field本身的数值影响须与同设备原完整field逐元素atol/rtol1e-4核对；未通过不能沿用同协议比较。FP32向量输出恢复原shape后才回给SciPy，不降误差控制精度。

H噪声和原Euler零系数randn_like由协调GPU0维护原完整批随机流；其他rank不得各抽一份。CPU port只用于P，沿完整原时钟/FP32数学、替换设备/只用显式本地输入，不能称原H CPU支持。各profile保存精确源差异、实际库版本和RNG归属；多GPU资源变体不冒充原论文环境。

RF cpu/gpu2/gpu4各为R1/D2建立独立加载/前向实例门槛，不能借gpu1成功状态放行，也不要求CPU路径先完成GPU检查。固定checkpoint、实际输入数组与全批边界进入实例身份。

## 12. C-SD3条件缓存、卸载与CPU路径

七个C-SD3配置：P0 native gpu1/2/4各16槽；gpu1另一个同时驻留MMDiT+VAE的16槽对照；H native gpu1的16槽；CPU FP32 port与GPU FP32 port各P前2槽、Euler4。每项3次计量，共252生成/解码槽。后两项是明确的全FP32移植，移除CUDA专用设备/装饰器，输入noise/s_in也FP32，不与原Half路径宣称逐位相同；两port同输入互比，CPU时间不足保持interrupted，不减少目标后报通过。

native多GPU按完整batch1槽分给rank，副本各占一张GPU；这增加并发，不把单模型显存分摊到多卡。P可由独立CPU条件预处理阶段逐个编码器载入、编码8提示+空提示、保存各hidden/pooled再卸载，组合后与原三编码器同时驻留路径逐位核一致。编码缓存键包含tokens/wrapper/weights/env/dtype，不能只按文本字面索引；T5并未被删去。H保持每图编码行为，不复用P省掉的成本。

native默认保留原采样后将MMDiT移CPU、再将VAE移GPU的顺序；resident对照只改变驻留时机，必须同潜/同RGB逐位一致后解释峰值差。每rank各10次双分支field热身与10次batch1 decode，使用独立明确输入，不消耗主噪声流。文本预处理、CPU权重驻留、GPU搬运、主采样、decode和PNG保存分别计时，不只报最短的去噪片段。

native gpu2/4与两FP32 port各建独立资产/文本/模型边界实例，CPU port不依赖原CUDA S-runtime。bootstrap先按实际张量与空闲资源允许受控加载，模型/文本通过后才做采样profiling，完整C-H/P再按对应profile放行。

## 13. 指标的省内存方案不能偷偷换估计量

指标CPU/GPU各一容量探测：C-Rmetric-assets先给实际参考行M、pool维d、logit维k与TFHub身份。按明确合成公式`(((97*i+17*j)%257)-128)/128`造所需特征，测N=50000、M、协方差、SVD与KID分块的真实峰值；固定16张uint8常值/斜坡图测特征提取，不输出生成质量。字段尺寸未知则等待该schema门槛，不填想象值。

RF FID输入FP64转换、参考/生成矩阵、d²协方差和SVD工作区另计。KID保留C的1024最大块、原等分块、样本顺序/dtype；改成512会改变估计量，不能当透明内存优化。可将相同块逐个求值、保存全部block estimates，再用原TensorFlow均值/标准误归约；这是显式待验证的实现变体，不修改任何块成员。

两项完整特征等价性在C的H-R1/seed42与P-R1/RK45/seed11产物之后进行，分别比较原指标与逐块KID执行：每块值与最终输出逐位相同，保持负值/单块stderr规则；不通过不替换C主路径。CPU指标实例另验证设备/特征容差，不能因原JAX路由写GPU就假定CPU可跑。CPU/GPU容量probe不依赖尚未生成的50K，完整等价性则必须等真实同身份特征。

## 14. C恢复与联合门槛不能成环

RF在四拓扑各作C-Rrestore协议（8槽Euler8，完整与3+5）；SD3在native三拓扑及两port各作2槽、28步、完整与11+17，共9项恢复。其中规范gpu1的两项作为C现有恢复作业的别名，不重复执行；其余七项新增。port仍是明确FP32协议。按规范槽归属保存所有rank的完成/空槽状态，含原s_in、实际sigma、下一编号、条件及RNG；同环境要求最终float/uint8逐位一致。无样本rank也写空状态参与COMMITTED，不被误判丢失。

联合图分阶段：环境/输入/bootstrap诊断→加载/短资源probe→完整学习或生成→质量/指标。B训练依赖本配置D梯度/恢复/AMP（若适用）/训练profile，R/D另依赖真实教师池；B训练后才依赖推理profile。C资产/模型加载用bootstrap上限与实例环境，不先依赖需要这些模型的采样profile；完整生成再依赖profile，完整指标再依赖指标容量。原B/C占位由d-bindings补齐**定义**，runtime仍false。

87别名指回B作业，不再执行，也不让B反向依赖自己的别名。独立C实例不是“复用gpu1已通过”的标志；CPU实例无隐藏CUDA祖先。静态检查必须实际拓扑排序整个B/C/D依赖图，并对故意反向边及缺依赖拒绝，不能只数每张表行数。

## 15. 每次尝试的产物与中断政策

每个job/attempt唯一新目录，包含identity、完整resolved环境/资产/配置、输入/配对/缓存、全rank事件、planned与actual计数、状态/资源、检查点/COMMITTED和输出manifest。实际缺失的时间、峰值、NFE、质量字段为null，不能用0表示没测。每个失败注入、越界、溢出、超时及放行失败单独保存。

达到墙钟/资源上限时在允许边界提交并标interrupted；RK45在完整批之外无恢复合同，中断批保留attempt后从输入重做。只协调本作业登记PID，不停止其他用户任务。磁盘不足不删失败图或覆盖旧报告，不在成品正文写用户电脑配置。

本D覆盖B全部配置的FP32与所列AMP、C所列复现角色和设备对照；不默默引入FSDP/张量并行或别的数学算法。更大模型的系统方法在第12编既有内容衔接。所有设计任务的当前状态未启动，机制示例与静态校验不替代真实设备/模型/全书验收。

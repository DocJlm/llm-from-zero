# C：固定原始LDM的类别条件模型

本实验采用作者公开的`cin256-v2`模型。目标是把代码、配置、权重、类别、预处理、采样和评价逐项对应，设计出别人能审查的复现路线。这里没有下载1.83GB权重、ImageNet图片或特征器，没有构造完整网络或执行生成。35个作业保持not_started；完整执行器尚未实现。B负责原创任务的从零训练，C负责固定公开模型的加载、采样、重建和评价，D补多GPU与恢复。

## 1. 一组不能互换的身份

LDM代码固定`CompVis/latent-diffusion@a506df5756472e2ebaf9078affdde2c4f1502cd4`；配置为`configs/latent-diffusion/cin256-v2.yaml`；示例为同提交的`scripts/latent_imagenet_diffusion.ipynb`。taming依赖固定本书已读的`3ba01b241669f5ade541ce990f7650a3b8f65318`，这是后来固定的兼容性候选，不声称论文当年锁定了这个提交。

作者Notebook的权重地址为`https://ommer-lab.com/files/latent-diffusion/nitro/cin/model.ckpt`。2026-10-18的HEAD响应200，Content-Length=1827378153，Last-Modified为2022-03-30，ETag为`"6ceb93e9-5db6bed07cb6f"`。这只说明当时的服务端元数据；ETag不是已核SHA，权重正文读取字节为0。取得权重时须保存实际完整SHA、字节数和时间，后续所有作业复用同一身份，不能只靠URL。

同README里的`cin.zip`是另一份f8/分类器引导模型，不能替换此处的f4/CFG模型。一次Hugging Face作者模型检索没有得到此类别模型的可用镜像身份，本版不猜测转换权重等价性，也不把其他模型卡的许可套过来。

| 项目 | 本C固定值 |
|---|---|
| 原图/连续潜形状 | 256×256×3 / 64×64×3，空间倍率4 |
| 第一阶段 | VQModelInterface，8192个3维码，连续encode，默认decode量化 |
| 去噪器 | base192，channel_mult=[1,2,3,5]，每层2残差块，attention_resolutions=[8,4,2] |
| 条件 | ClassEmbedder，1001×512；0..999真实类别，1000为空条件 |
| 扩散 | T1000、epsilon目标、源码名linear但实际在sqrt(beta)上等距后平方，端点.0015/.0195 |
| 潜尺度 | 配置未覆盖默认scale_factor=1、scale_by_std=false |
| EMA | 配置use_ema=false，因此示例的ema_scope不切换权重 |

“不切换EMA”不等于知道发布权重在训练时是否经过EMA导出；这个来源细节仍未知。1001行embedding与作者CFG调用支持这份发布接口，但不独立证明具体空条件训练概率。不能借用B中原创的.1丢弃率补写它的训练历史。

## 2. 权重和环境门槛必须得到什么

C00产出资产身份与完整依赖锁：原代码提交/dirty patch、配置SHA、完整权重SHA、taming提交、全部运行包与二进制构建、OS/驱动/设备、图像与指标依赖，以及运行命令。旧environment.yaml给出Python3.8.5、Torch1.7.0、torchvision0.8.1、NumPy1.19.2、Lightning1.4.2、Albumentations0.4.3等，但taming/CLIP是浮动分支，若干依赖没有固定，不能把它称为现成的严格lock。

主参考路线以这个历史环境为起点，在隔离Linux x86_64环境解析并冻结缺失依赖，再验证导入。不能改用户当前Python环境。尤其encoders模块顶层导入CLIP/kornia，即使只采用ClassEmbedder也会受其导入依赖影响；不把文本模型权重列为本类别模型的下载要求。依赖解析失败应保存实际冲突，另建明确patch/环境版本，不无记录升级整个栈。

权重检查先用单独的现代读取工具以`map_location='cpu', weights_only=True`尝试只读张量和基本metadata。若需要额外类型，先检查实际类型及来源；不自动退回任意pickle执行。允许把经过核对的纯tensor state_dict导出为本地中间件，绑定输入/输出SHA，再单独检查旧运行时兼容性；不能仅因能读出字典就声称旧模型已加载。[PyTorch读取接口](https://docs.pytorch.org/docs/2.9/generated/torch.load.html)、[受限反序列化说明](https://docs.pytorch.org/docs/2.9/notes/serialization.html#torch-load-with-weights-only-true)。

C02实际构造网络后，完整登记checkpoint的key/shape/dtype/有限性和模型期望表，报告missing/unexpected，不照搬Notebook的strict=False后忽略结果。所有参与前向的参数必须被准确加载；多出的训练状态或EMA影子必须单列用途与舍弃理由，不能猜测哪个分支“效果更好”。模型进入eval/no_grad，不重新初始化缺失权重。数据/权重未取得、lock未形成、加载未核对时，runtime_satisfied保持false。

## 3. 类别ID先对上含义

采用同LDM提交的`data/index_synset.yaml`及`data/imagenet_clsidx_to_label.txt`，机器解析各1000条并绑定文件SHA；本批只人工核对以下四条，不把1000条解析称为通读。

| 0起始ID | synset | 作者标签 |
|---:|---|---|
| 25 | n01629819 | European fire salamander, Salamandra salamandra |
| 187 | n02094433 | Yorkshire terrier |
| 448 | n02843684 | birdhouse |
| 992 | n12998815 | agaric |

这里不从目录子集重新编号为0..3；嵌入仍接收25/187/448/992。完整基准顺序是0..999。空条件1000没有图片类别或ImageNet synset，不加入1000类统计。输入强制int64、范围0..1000，真实请求不允许1000，空分支显式使用它。

## 4. 参考图与预处理

完整参考是官方ILSVRC2012验证50000图及官方标签映射，经C01核对每图文件身份、原标签到synset到0起始ID的转换和50图/类计数。保留重复图及重复组记录，不擅自去重改变公开集合。图片由读者按官方访问条款准备，程序不触发原数据类的自动下载/解压；数据本体不进入本书Git仓库。[ImageNet官方入口](https://www.image-net.org/download.php)。

采用taming ImagePaths的validation路径：PIL打开，非RGB转RGB，转uint8；Albumentations0.4.3 `SmallestMaxSize(256)`，再`CenterCrop(256,256)`，不开随机翻转/随机裁剪、不自动EXIF转置。SmallestMaxSize默认OpenCV INTER_LINEAR，缩放比256/min(H,W)，两边长度使用该版本py3round的最近偶数取整；中心裁剪左上坐标分别为(W'-256)//2、(H'-256)//2。最后`(image/127.5-1).astype(float32)`，HWC转NCHW。

这一条与LSUN先裁成方形再PIL bicubic缩放不同，也不能用“长宽都是256”证明预处理相同。正式运行须固定PIL、OpenCV、Albumentations及其源码/二进制；本批只用0.4.3发行包核采用函数，未安装旧包。原Git0.4.3引用不可解析的失败保留，采用PyPI sdist SHA358318cc2f8b5ef5a2cb9834d751172cc4c64fa1ef9c8ed9bb9a0ac7afa25b87。

先保存规范256图的uint8与归一化tensor SHA，再把同一uint8图送入评价预处理。编码/重建和真实FID参考使用同一批规范图，不一边中心裁剪、一边拿未裁原图算参考统计。decode失败或标签对不上时不静默跳过；完整50000参考未闭合则完整指标不完成。

## 5. 保留原作者的采样数学

主路线直接采用已固定DDIM实现，所有参数显式记录：eta0、temperature1、noise_dropout0、repeat_noise=false、quantize_denoised=false。S只取20/50/250；对应作者uniform表为`arange(0,1000,1000//S)+1`。它们恰好各有S个索引，分别从951/981/997反向到1；这不是B的含干净端点时间表。

模型索引0已经有一次噪声。原`ddim_alphas_prev[0]=alphas_cumprod[0]`，不是1；主路线保留这个终点。原eta0仍调用noise_like生成随后乘0的噪声，所以随机状态仍前进。不能把“结果确定性”误写成“没有随机调用”。这些细节需在恢复和跨batch比较中记录。

有条件embedding为(B,1,512)，空条件使用同shape。CFG为`eps_u+s*(eps_c-eps_u)`。原源码s1只算conditional，s0和s3都算两分支，沿batch拼接[unconditional,conditional]。s0是无条件诊断，不能因它不遵循请求就认定加载失败。class embedding不是自然语言编码器。

终点潜变量经decode_first_stage除scale_factor=1，再默认VQ量化和解码。原Decoder默认不以tanh限制结果；保存未经clip的FP32输出和越界比例。显示/生成FID副本按Notebook路径`clip((x+1)/2,0,1)*255`后uint8截断，不擅自改四舍五入。原始浮点、显示副本与各自SHA一一对应。

## 6. 起点、批次和两种明确的对照

主采样每槽独立CPU Torch generator，seed为`SHA256(UTF8('Lab109-C-v1|'+seed+'|'+class_id+'|'+slot_in_class))`前8字节大端整数mod2^63；按(1,3,64,64)抽FP32 x_T，保存hash后传给原sampler。相同采样seed/class/slot在不同S/s下共享起点；不同类别使用不同流。原每步无效z仍由隔离的设备RNG生成，其初始状态与结束状态保存，不影响下一槽起点。

诊断与完整采样均按类顺序，每类batch4，尾批保留实际大小；完整每类50槽需要13批，不能以ceil(50000/4)替代类内批次数。Notebook入口试通保留每类6张、整类batch6；四类×6=24，S20、s3、seed11。它复现入口合同，不承诺重现Notebook已有历史PNG，因为原示例没有完整随机身份。

C09只做device移植：把sampler的buffer移动目标改为model.device，取消调用端强制cuda；数学/权重/索引/精度不改。四类各1张，以batch1分别跑原GPU和适配CPU，明确是移植对照。首个去噪前向逐元素要求abs误差≤1e-4+1e-4*abs(reference)；完整链另报潜/原始图的最大与平均误差，不承诺跨设备逐位相同，不用肉眼相似代替数值。

C10只改最后一个a_prev为1，其他索引、系数、起点均保持原路线；S50/s3/seed11生成四类各16张，与同条件主诊断64槽配对。它是终点修改实验，不能把它冒充“原作者算法复现”，也不同时把最高索引改成999。B的完整新时间表不是本对照。

## 7. 重建与rFID

C06在四选定类别的全部验证图（应为200张）各做默认量化重建和force_not_quantize=True重建，两个独立作业各200槽。编码结果只读复用，跳过量化是消融，不叫作另一份训练模型。C07对全50000图仅做默认量化重建，算rFID及配对误差。

配对MSE/PSNR按原始归一化float输出报告，PSNR数据范围为2；零误差以显式exact_match计数表示，JSON不写Infinity。另报clip/uint8副本的MSE，不能两者混用。逐图PSNR均值与全图平均MSE换算PSNR分开命名。非有限/未输出的连续误差为null并保留分母；完整rFID要求完整参考和重建槽位都闭合，不删坏图后继续叫50000。

rFID描述这份编码器/解码器对固定真实输入的表现；不把它当所有生成分布FID的严格下界。C06的200图不报告与全量FID并列的“可靠小样本FID”，只提供重建/量化误差和固定图示。

## 8. 生成质量与条件遵循

完整C05的50000生成图按1000类各50槽均衡；S250，s1/3，seed11/22/33，共6作业。它们是同一发布模型的采样重复，不是六次训练。每作业计算Clean-FID clean模式与50000规范真实验证图的FID，命名`Lab109-C-ImageNet-val-clean-v1`；不将其直接与README历史FID3.6判等，因为原评价、随机身份和参考协议没有被此命名补齐。

Clean-FID固定`e88c4d6269a4bbf04c04deeb578475b57719acee`的已读文件夹特征路径，2048维Inception；真实和生成uint8都按逐通道float PIL bicubic到299，模型归一化(x-128)/128。指定NVIDIA的`inception-2015-12-05.pt`；C01必须先记录实际完整权重SHA、运行环境和特征稳定性，不自动下载或换另一种Inception。指标环境目标为Python3.13.7、Torch2.9.1、NumPy1.26.4、Pillow12.0.0、SciPy1.16.3，与历史LDM环境分开；这些是协议版本选择，尚未执行完整特征器，输入规范数组身份仍须对齐。

统计使用完整样本float64均值/协方差（分母n-1），不能平均小批FID。保留非有限、PSD、矩阵根/虚部和负分数诊断；旧源码直接取实部的行为不能替代数值核查。每个seed原值保留，三seed均值/样本标准差只描述固定模型的采样变化。IS、KID、CLIPScore不在本v1主指标中，避免临时增加未固定模型。

C11人工条件审查采用每个完整生成作业的每类第0槽（6×1000），每个小诊断作业四类各前4槽（18×16），以及Notebook全部24槽，共6312槽；两名评阅者各标一次，共12624个计划标注。展示目标类别/synset解释，隐藏s、S、seed；按slot_id哈希排序，不挑最好图。标“目标可确认/不可确认/不确定”，真实感1..5另记。两人都确认的比例为严格确认率，同时报告各人判断、分歧、不确定及缺失率；没有响应不当作已评。人工工作仅是设计，未安排人员、未发消息、未产生费用。

生成FID衡量边缘图像统计，不能替代这些逐条件判断；本批也没有安装分类器来伪造条件准确率。评价脚本须保留各类请求/完成/有限/确认计数。完整50000作业若缺槽，保留样本和失败报告，但完整FID阶段不标完成。

## 9. 35作业和实际预算

| 组 | 数量 | 固定内容 |
|---|---:|---|
| C00 | 1 | 源/完整权重/历史环境lock及许可记录 |
| C01 | 1 | 官方验证图/标签/预处理/特征器身份与参考统计 |
| C02 | 1 | 真权重加载与encoder/quantizer/decoder/条件/去噪前向门槛 |
| C03 | 1 | Notebook四类各6图，S20/s3/seed11 |
| C04 | 18 | 四类各16图，S20/50/250×s0/1/3×seed11/22 |
| C05 | 6 | 1000类各50图，S250×s1/3×seed11/22/33及FID |
| C06 | 2 | 四类200输入，默认量化/跳量化各一次 |
| C07 | 1 | 全50000默认量化重建与rFID |
| C08 | 1 | 64槽连续S50，与17步保存+33步恢复各一轨迹 |
| C09 | 1 | 四类各1槽，原GPU/适配CPU各一次，S20/s3 |
| C10 | 1 | 64槽，只修改干净终点，S50/s3/seed11 |
| C11 | 1 | 6312槽×两人条件与真实感审查 |
| 合计 | 35 | 全部not_started，actual_results=null |

模型生成301376槽、重建50400槽，共351776个计划图像输出；生成单分支样本评估112725280，API调用19533360（按上文类内批次，不把两分支stacked调用算成两次API）。解码单图数为351776，另不包含C02少量门槛前向；没有优化器更新或从零训练。所有数量是设计，不是完成数。

完整作业每份50000原始256²RGB float32图为39321600000B（约39.32GB），uint8规范图另9830400000B，2048维float32特征409600000B；还需原始潜变量、检查点、参考图、分片和日志。逐批分片写盘并校验槽号，不把这些数组全部装显存，也不以PNG压缩后未知大小替代原始预算。C/D需先满足磁盘/时间预算再执行，默认不运行整矩阵、不租云GPU。

## 10. 恢复和失败必须可见

C08采用四类各16槽、S50/s3/seed11，固定batch4。连续轨迹与中断轨迹都从相同x_T和RNG开始；每批反向17步后保存x、下一步位置、选定时间表/系数、cond/uc、原模型/代码/配置身份、CPU/CUDA RNG和计数，另进程重建后从余下33步继续。比较逐步latent hash、最终原始/显示图、RNG结束状态和槽位状态；同环境/设备/确定性设置要求逐位相同。不能只比较最终PNG。

长作业在完整批结束保存已完成槽清单和输出校验；失败不覆盖旧分片，恢复需拒绝权重/数据/协议/设备身份不兼容。checkpoint或数据门槛未过，依赖作业保持not_started；已运行失败则记录failed，不能为了填齐表把两者混称blocked。设计状态表不回填实际结果，实际run目录另存。

C02细化门槛：batch1输入分别为归一化空间的全零tensor，以及原创非均匀测试图R=x、G=y、B=(x+y)%256（整数x/y=0..255，按第4节映射[-1,1]），后者不冒称ImageNet图片。encode输出(B,3,64,64)，decode输出(B,3,256,256)，条件含四真实ID及1000，检查shape/有限性；去噪在k=1/951/999分别给相同已保存latent并核输出同形。这样C02不依赖C01的真实数据门槛；内存不足记录失败，不悄悄缩网络。全部参数/算子兼容必须靠这一步证明，而非HEAD200或YAML解析。

## 11. CPU/GPU、许可与公开边界

原DDIM的register_buffer强制cuda，本参考路线是GPU入口；有限CPU算术并不使它自动变成CPU程序。C09的device适配有单独patch身份和数值检查；D再定义独立样本分片、多GPU资源和恢复，不能用B小模型的峰值冒充这个约1.83GB检查点的运行需求。记录实测参数/缓冲区、模型/解码/指标阶段耗时和峰值，未知值保持null。

LDM、taming及此次采用Albumentations源许可记录保留，软件MIT不自动扩展成全部训练图或独立权重的授权说明。当前所读Notebook/下载响应没有给出这个独立checkpoint的专门许可文本，登记为未确认；本书不再分发权重、ImageNet图片或大批生成样本。发布教材代码/配置说明与发布这些外部资产分开处理。

ImageNet按其官方入口所列访问条件使用；研究设计不替用户接受条款或登录。数据仍可由已有合法本地副本提供，缺数据不会阻止完成设计，但会阻止相应实际指标被标完成。所有已授权的本地写作和私有备份照常推进，不因未运行外部资产门槛暂停整书。

## 12. 怎样核对这份设计

机器配置与作业表保存为`c-design-v1.json`和`c-plan-v1.json`。有限核对只解析已固定配置/类别和35作业，核具体DDIM表、预算和旧预处理函数；若构造手工ClassEmbedder，只是512512参数的局部CPU接口，不加载上述权重或完整LDM。旧A/B结果直接引用，不重复训练或重跑旧检查。

源码/标签/下载响应/采用阅读范围在研究台账，原获取失败保留。C各运行门槛未满足、完整执行器未实现；这不改变本文件已经明确的复现步骤与验收合同。随后D完成资源/分布式矩阵，再把A/B/C/D接回第8节、六题和交互。

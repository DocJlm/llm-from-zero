# Lab109 C：原始cin256-v2的完整设计与采用证据

日期2026-10-18，父79ccda5442c21109b5fe1115e83ad99d90634bed。0f8350核洁净且HEAD=origin/main；上一goal轮B完整设计已提交推送，分类progress。本批接续C，不修改B163作业或重新运行A/B/384图检查。

## 模型身份与获取

28a043定点读回已读README/配置/environment/许可证/Notebook代码，e902f3、b1e9e8、e089a6、1e9f03、3dea9b回查已读采用路径；这些不增加LDM或taming通读信用。模型固定cin256-v2：64²3连续潜、f4 VQ8192×3、context512、1001类、scale_factor默认1、use_ema=false。与旧cin.zip的f8/分类器引导分开，不能照搬SD尺度或CLIP文本编码器。

d0f217的HEAD检查取得作者nitro/cin/model.ckpt HTTP200、Content-Length1827378153、ETag"6ceb93e9-5db6bed07cb6f"、Last-Modified2022-03-30。读取权重正文0字节，SHA未知，实际加载/专门权重许可仍未知。当前HF作者模型检索返回另外3个LDM模型，不能据此制造本类别模型的转换身份；网页工具对猜测的ldm-imagenet-256入口报Internal Error，不将它当404或全站不存在证明。

eac40a获取inputs-v1时，两份固定LDM类别表成功后，GitHub commits/0.4.3返回422，脚本exit1。原manifest complete=false保持；其failures数组因异常发生在gh调用而没有自动填入，终态由本记录及deps-v1.previous_attempt补充，不能据空数组说无失败。e5445a查到PyPI0.4.3唯一sdist，f38df6用正确SHA取得3172871B归档，101成员只展开LICENSE/transforms.py/functional.py，并取得ImageNet和Torch两文档HTML。没有安装旧包或下载模型/真实图集。

## 实际新阅读范围

Albumentations许可21行全文由cfac9b实际读，MIT版权信息保留；LDM/taming许可是旧已读来源，本次28a043/e88edf读回并复制，不重计。742d08实际读transforms.py两类，共71行；functional.py九个函数共87行，补读981aaf/3901cd。其余代码不计已读，归档101成员不是101文件通读。

| 文件/范围 | 具体观察 |
|---|---|
| transforms.py 367—401 | SmallestMaxSize默认INTER_LINEAR、p1；以短边决定比例，不是PIL bicubic。 |
| transforms.py 666—701 | CenterCrop固定尺寸和p1，图像apply转交functional中心裁剪；bbox/keypoint函数名不代表其依赖实现已读。 |
| functional.py 61—75 | preserve_channel_dim只恢复单通道虚拟维，不改变RGB插值。 |
| functional.py 90—91 | get_num_channels按第三维或单通道判断。 |
| functional.py 154—183 | 多于4通道才拆块，RGB直接调用传入OpenCV函数。 |
| functional.py 197—200 | resize显式dsize=(width,height)，默认INTER_LINEAR，不能交换长宽。 |
| functional.py 287—292 | 中心crop用整数向下取整偏移；奇数余边不对称。 |
| functional.py 295—306 | 图小于裁剪尺寸会抛ValueError，正常路径返回切片。 |
| functional.py 693—701 | _func_max_size以比例决定新两边长度，比例1时跳过resize。 |
| functional.py 709—711 | smallest_max_size传min作为决定短边的函数。 |
| functional.py 1792—1797 | py3round使.5平局取偶数，与简单加.5取整不同。 |

两份1000条类别表由cfac9b机器解析，仅人工查看ID25/187/448/992对应synset和名称：欧洲火蝾螈、约克夏犬、birdhouse、agaric；每表其余996条不记人工通读。验证子集必须保留这些原ID，不能被数据类重编号成0..3。空ID1000没有真实类别映射。

官方ImageNet下载/访问条款可见正文由网页工具及3901cd读过，采用50000验证图与访问入口，不替用户接受条款；没有看/下载图片或devkit。Torch2.9 load页面只采用CPU映射/weights_only部分，serialization页面只采用weights_only默认变化、allowlist与静态检查不能覆盖动态类型的部分；不是整份序列化文档或源码通读。原始HTML保存在c-deps-v1，网页标题/URL与采用范围入ledger。

## C设计的具体完成范围

C_SPEC_V1.md十二节固定35作业：来源/权重/环境门槛、参考集/指标门槛、完整模型门槛、Notebook24槽、18个四类诊断、6个50000全量、200输入两种量化重建、全量rFID、恢复、CPU移植、单一终点修改及6312槽×2人条件审查。没有发消息或安排人员；人工工作也只设计。

865967生成机器合同、35作业和runtime_satisfied=false绑定。原模型权重SHA、完整环境lock、数据/特征器身份均空；D-C-inference-resource-preflight仍待D定义。主参考保留作者索引表、最终a_prev=abar[0]、eta0仍消耗噪声流及uint8截断。CPU设备/最后a_prev=1单列，不暗中改变原模型。

e0b432/ed8f08全文作者自审规格。审查发现C02如果要求真实规范图会隐含C01依赖，1544ec改为归一化零tensor及明确原创RGB斜坡，使其能独立于真实图集验证加载接口；同时实际核Decoder的tanh_out默认false。没有通过删掉真实评价来掩盖门槛，C05/C06/C07仍依赖完整C01。

## 有限执行：首次失败与修正后通过

1544ec先冻结21文件。163dcb启动v1、e38c14确认exit1：前7项设计核对通过，第8项噪声表双路径比较失败，后续ClassEmbedder/预处理尚未执行。原freeze/script/report保留。c995ac诊断最大绝对差1.0408340855860843e-17，旧阈值为1e-17；最大约3.01个相对float64机器epsilon，来自linspace与逐项算式计算顺序，不能将其当不同噪声协议。

a2f89a另建v2检查器，使用逐元素`8*eps64*max(abs(source),abs(formula))`容差，并要求错误的均匀beta表被拒；6c4bae冻结25文件，原C_SPEC/design/plan/bindings及旧失败全部字节保持。8b0699首次运行修正版exit0，15项通过，12产物在results/c-design-v2。没有修改原函数、模型数学或质量判据来取得通过。

实际运行范围：解析/图依赖/预算；原make_beta_schedule与两个DDIM辅助函数在具体C输入上执行；手工填值的原ClassEmbedder一实例512512参数、(5,1,512)前向与1001越界检查；0.4.3的九个选定函数在当前OpenCV4.12.0上处理4×6 RGB数组，无完整旧库导入/安装。首个a_prev=.9984999895095825，selected dtype float32/previous float64；这些是当前CPU局部函数的实际类型，不保证旧Torch全部一致。

手工线性梯度图先缩后裁结果第一行红通道20/100，先裁后缩为60/140，直接展示顺序差异；.5取整例为2/4/4。没有真实图像预处理、模型推理、checkpoint读取、FID/特征器或GPU运行。当前Python3.13.7/Torch2.9.1+cpu/NumPy1.26.4/OpenCV4.12.0，不冒称原1.7.0/4.1.2.30环境。

f59065读报告首尾，a7b010逐项读15个结果和时间表摘要；长索引/完整系数数组由程序核对，不写成逐行人工阅读。此为作者自审，非独立代理。C02实际完整模型门槛仍未通过，35作业全部not_started。

## 交付与下一步

本批C主复现规格和有限证据完成，D须闭合跨表资源门槛，制定B的CPU/单GPU/DDP累积与AMP/EMA/缓存/恢复，以及C独立样本分片、解码/指标/磁盘预算；不再重读已核源码或重跑C15。然后A读者入口、第8节/六答案/交互/整章与网站验收。已有上游软件许可按原字节复制到Lab109/licenses，THIRD_PARTY_NOTICES补来源与修改说明，不将软件MIT泛化到权重/图像授权。

8a9f5a核PRIVATE；本批没有新论文/Datawhale通读，无docs正文/构建/浏览器改动。原B163作业、A121检查、384图及候选前七节保持；Lab108 B60/C28/D102及C门槛false保留。17方向/家族/带读/真实Datawhale阅读和完整首版公开全部继续，goal active。

# DiT 正式论文、补充材料与采用代码：实际阅读记录

2026-10-18。主作者读取，不是独立审阅；接续父提交 `757218ce1aad7dbd14bc030336501118c3437ce3`。本批阅读服务1614，不提前给后续flow matching、SiT或视频生成论文记已读。

## 身份与实际范围

- [ICCV2023正式论文](https://openaccess.thecvf.com/content/ICCV2023/papers/Peebles_Scalable_Diffusion_Models_with_Transformers_ICCV_2023_paper.pdf)：11页，出版页4195–4205，6422951B，SHA256 `29cc26d5497bb7d40ff2d02fdf6e6c9cdebd1167a8b7c3b1ecf012336768a6bf`。全部页文字和120dpi页图实际读取，包括引文页；不把引文所列论文算本批通读。
- [补充材料](https://openaccess.thecvf.com/content/ICCV2023/supplemental/Peebles_Scalable_Diffusion_Models_ICCV_2023_supplemental.pdf)：14页，38892848B，SHA256 `83344f0f6c1380e80119418f5970af9fe3ff0d2ec7c48b4e29f38f764a9a5387`。全部文字、表4–6、图11–33及整页样本图均已查看。样本拼图中的小缩略图只按页分辨率查看，未逐张放大或做像素测量。
- [作者仓库固定版本](https://github.com/facebookresearch/DiT/tree/ed81ce2229091fd4ecc9a223645f95cf379d582b)：提交 `ed81ce2229091fd4ecc9a223645f95cf379d582b`，API所报提交时间2023-06-02T16:01:00Z。下表12个文本文件全文及Notebook全部7单元文字/代码/输出字段已读；Notebook三个代码单元execution_count均null、outputs均空。本批没有运行Notebook、原训练器、模型或下载权重。
- 两份获取manifest保持`acquired_not_read`的历史含义，实际新状态由本记录及`multimodal-dit-primary-ledger-v1.json`给出。缓存`.references/multimodal-dit/primary-v1/`不提交。

获取过程中官方HTML的web.open返回403，普通公开URL直接读取随后HTTP200；未涉及账户或权限绕过。PDF工具报告Symbol/ArialUnicode字体提示，补充PDF有两个指向offset0对象提示，但渲染/文字提取成功、25页实际可见。文字提取的公式和表格发生排布损失，以页图核对。本轮第一组图文输出曾整体截断，不记阅读信用；重发后的完整工具块才计入。一次读取不存在的旧intake文件名失败，改读实际带`-v1`路径；未改旧文件。宽泛文件搜索产生截断，未从搜索结果给文件记已读。

## 正式论文逐页观察

| PDF页 | 具体观察及采用边界 |
| --- | --- |
| 1 | 图1明确是挑选样本，256与512混排。摘要的2.27是作者历史ImageNet256 FID，不是当前最优、不代表本项目复现。先用完整管线定位Transformer替换哪一段。 |
| 2 | 图2左固定400K更新，气泡表示网络单次前向计算；右含不同架构和指导条件。不能把气泡大小理解为整个训练成本或实时延迟。文字提出U-Net归纳偏置在其设置中并非必要，不外推为卷积处处无效。 |
| 3 | 图3把noise与协方差分两路输出。前向加噪、epsilon MSE与方差项分开。原文负变分目标首项在页图上写成`-p(x0|x1)`，缺少log；本书须用规范负对数似然，不能照抄这处简写/疑误。 |
| 4 | 潜空间32×32×4是256图对应例子，patch按潜坐标取。p减半，T变4倍。CFG段用比例号混合score和epsilon，不能照抄为有相同单位和符号的等式；沿用1613已推导的score到epsilon关系。in-context是附加t/c两个token，与文字模型提示学习不是一回事。 |
| 5 | 表1列四组深宽头数；adaLN将同一条件调制广播到所有位置，但归一化输入仍各位置不同。adaLN-Zero门控使残差块初始恒等；正文另说最终线性层置零，须区分块与整个网络。 |
| 6 | 图6控制patch或模型配置看训练曲线。AdamW常数1e-4、weight_decay0、batch256、EMA .9999；1000步linear .0001→.02。论文原训练JAX/TPU，FID通常50K、250 DDPM、ADM TensorFlow套件；不能用本机CPU或另一个FID实现的数冒充。 |
| 7 | 图7固定起始/采样噪声和类别，横向增模型、纵向减patch，动物与景物逐渐清晰；这是挑出的可视化对照，不是覆盖所有样本的统计保证。 |
| 8 | 图8报告单次GFLOPs与400K时FID相关系数-0.93；图9另按GFLOPs×batch×steps×3估总训练计算。原文已经区分固定步数与总算量，教学也必须区分；3是反向约两倍前向的近似，不是设备计时。 |
| 9 | 表2的256 CFG1.5得到2.27/IS278.24/precision.83/recall.57；512表3为3.04，StyleGAN-XL为2.41，所以512只能说胜于表中先前扩散模型。图10是FID-10K且400K权重，不能与表2的7M/FID-50K混排。 |
| 10 | 引文1–33覆盖JAX、GAN、ViT、DDPM、CFG、VAE等来源；正文来自哪些前作可追溯，但这些条目不是额外正文阅读。 |
| 11 | 引文34–63包含LDM、U-Net、Mask/AR图像与规模规律。后续模型扩展需另取得原文，不能由此推断实现已读。 |

正式页文字工具块：`68b008`(1–2)、`01b82e`(3–4)、`92ac2a`(5–6)、`3715d0`(7–8)、`ab29b8`(9–11)。对应页图均紧随这些读取实际查看。

## 补充材料逐页观察

| PDF页 | 具体观察及采用边界 |
| --- | --- |
| 1 | 图11仍是精选样本，512用CFG6、256用4，与表中1.5不同。附录A披露只引导前三潜通道；四通道1.375与三通道1.5得到相近FID是经验观察，不是可逐样本替换的恒等式。 |
| 2 | 表4列12配置及更长训练版本，参数/GFLOPs不含84M VAE；分析用ft-MSE，表2/3最终用ft-EMA。表5给原始/ft-MSE/ft-EMA FID2.46/2.30/2.27，解码器属于完整协议。512无指导11.93与主表12.03对应不同decoder设置，不能随意选一个覆盖另一个。 |
| 3 | 图12五种指标随总训练计算及前向GFLOPs变化；相关系数分别-0.93/-0.86/.90/.93/.86。precision与recall并非完全等价，不把相关性改写成精确幂律。 |
| 4 | 图13明确训练loss含MSE与KL，图中迭代范围不一。不能把训练loss曲线当FID，或从光滑趋势推断所有种子同样稳定。 |
| 5 | 图14北极狼/15火山，512、CFG4，多个视角/背景；作者标为uncurated，仍不等于给出了完整抽样随机协议。 |
| 6 | 图16哈士奇/17凤头鹦鹉，512、CFG4；可见正侧脸及多主体构图，类别控制不等于可控制数量或方位。 |
| 7 | 图18悬崖/19气球，512、CFG4；场景远近、气球数量变化，不可用类别标签代替位置或计数评测。 |
| 8 | 图20狮子/21水獭，512、CFG4；水獭干地/水面均有，标签未限制背景。 |
| 9 | 图22小熊猫/23熊猫，512、CFG2；姿势/背景不同。不能跨类别与CFG4拼图做严格指导强度因果比较。 |
| 10 | 图24珊瑚礁/25金刚鹦鹉，512、CFG1.5；复杂纹理/多鸟。页图展示不同条件下多样性，不提供固定噪声的同类引导消融。 |
| 11 | 图26金刚鹦鹉/27狗拉雪橇，256、CFG4；大量小图保留，无法仅凭拼图判断对象关系始终正确。 |
| 12 | 图28北极狐/29红海龟，256、CFG4；雪地和水下背景明显，但无独立真实样本基准供本批量化。 |
| 13 | 图30金毛/31湖岸，256、CFG2；主体、光照与景物变化。阅读样本不是生成或人工质量评分实验。 |
| 14 | 图32航天飞机/33冰淇淋，256、CFG1.5；发射/停放和盛装形态丰富，不据缩略图声称细节无错。 |

补充文字块`22938b`(1–2)、`5d6dea`(3–6)、`4bd660`(7–10)、`5bef08`(11–14)；所有14张页图随后实际查看。

## 代码逐文件观察

| 文件/行数 | 实际阅读所得与后续采用 |
| --- | --- |
| models.py /370 | `modulate`用1+scale；两个LN无可学习affine，eps1e-6；六组调制输出全部置零，final modulation与final linear也置零。位置参数requires_grad=false；`unpatchify`文档称NHWC但实际返回NCHW，块内像素顺序p,q,c，不能与输入卷积权重的c,p,q展开混用。只实现adaLN-Zero，不含论文全部四种block。 |
| train.py /269 | CUDA+NCCL必需；种子依world_size/rank，ImageFolder/中心裁剪/随机翻转，VAE posterior.sample×.18215，uniform t；AdamW/每优化步EMA。DDP用device_ids=[rank]而前面device=rank%本机卡数，原入口描述单节点；不能声称多节点无修改。保存无所有rank RNG/数据游标，也无resume入口。EMA更新包括冻结pos_embed，作者TODO已提醒微小数值漂移。 |
| sample.py /83 | CPU可用不代表低成本；默认XL/2权重和VAE自动下载。默认decoder mse/CFG4/250步；永远拼两路，即使CFG1。只给8个固定类别，空类写死1000；扩成自定义类别时须同步。 |
| sample_ddp.py /166 | 此处默认ema/CFG1.5，与sample.py不同。仅CFG>1拼两路；按global batch向上取整生成，最后npz取前N。每rank先随机抽z再随机抽类别，world_size改变流；不是固定50/类。量化用clamp(127.5*x+128)后uint8；列表加stack使峰值内存高于裸数组。 |
| download.py /50 | 两个固定权重名会自动下载；自定义检查点优先取ema。没有发布SHA校验或受控权重反序列化策略；当前只读源，未调用。 |
| environment.yml /13 | Python>=3.8、Torch>=1.13、CUDA11.7，但timm/diffusers/accelerate均未锁版本；它不是可复现环境lock。实际采用依赖和权重身份留后续门槛。 |
| README.md /163 | 作者说明权重JAX移植，PyTorch FP32重评2.21；训练对照400K且TF32关闭，当前脚本开启TF32。resume/AMP为TODO。外链fast-DiT速度是另一仓库声明，本批未读/未验证，不采用为资源实测。两张README外链样本图片未获取，不记像素阅读。 |
| LICENSE.txt /400 | 全文标题CC BY-NC4.0；记录作者版权/修改标识/来源要求。后续若复用源码保留原许可，不把上游改成项目默认许可；当前只缓存不提交上游实现。 |
| diffusion/__init__.py /46 | 默认1000linear、EPSILON、LEARNED_RANGE、MSE。默认不是纯MSE：gaussian实现会额外加vb；未启用rescale_learned_sigmas。 |
| diffusion/diffusion_utils.py /88 | normal_kl、离散Gaussian端点CDF和mean/std语义可核；continuous helper不在实际import路径，且其返回标准化变量log_prob没有减log_scale，不将它作为正确连续密度教材。这里只记录疑点，不扩成无关工具全面审计。 |
| diffusion/respace.py /129 | 普通字符串250按含端点分段舍入，不等同ddim250整数步长；新beta由相邻保留alpha累积比值构成；WrappedModel把缩短时钟映回原始t。重排时钟和DDIM更新器不是同一选择。 |
| diffusion/gaussian_diffusion.py /873 | 训练每样本mean_flat MSE+vb，vb把epsilon输出detach后仍经variance分支传到共享网络，不能称全主干不受vb影响。learned-range值未clamp；零输出v=0对应对数方差中点，不是方差0。t0用离散像素NLL函数处理潜变量，不称为严格连续潜密度下界。p_sample即使t0仍抽噪声再mask；最终alpha_prev=1，与Lab109旧DDIM端点不能混淆。 |
| run_DiT.ipynb /7单元 | 4 markdown/3 code完整读取，所有代码无执行计数、无保存输出图。克隆main与pip upgrade不锁版本；slider允许采样0但下游不是有效零步生成。它是采样教程，不是训练课/配套练习；本批不执行。 |

代码读取块：`ff252b`、`1fc5f1`、`f36db8`、`9ba23f`、`614ceb`、`813df5`、`bc5b88`、`e73690`。未读/未获取的仓库部分：`diffusion/timestep_sampler.py`（当前训练入口没有采用），贡献/行为文档，两张visuals图片；timm/diffusers实际依赖正文、权重、ImageNet及外链项目也未计入。

## 相关Datawhale旧记录的准确接续

`research/reading/language-batch11o.jsonl`中的diy-llm第9章旧记录已是940行全文阅读，快照commit `3afe8d3883167c1417d796f50c24e1f039f34a01`。本批只读回该记录及原章548–567行（工具`364964`），不新增一次全章通读。该段9.5讨论扩散规模，远程两图像素仍未看；“严格/精准预测”的措辞和两处论文ID不一致应保留疑点，不能转抄。本书采用DiT本身已读图8/9说明固定更新与固定总计算两个比较。相关教程阅读范围不决定本书目录，也不因一句旁引就扩张为所有扩散语言论文审计。

## 已得到的教学决定及剩余项

1614单讲Transformer去噪骨干。首个原创例子用4×4×2潜数组切2×2patch，区分输入通道展开与输出拼接；再走到32²×4/patch2的256token。采用完整epsilon+方差形状，但先隔离训练目标不变的骨干替换。后续分别讲位置、四种条件路径、门控初始化/梯度、计算预算、固定实现和评价。

待办：实际timm PatchEmbed/Attention/Mlp选定依赖与来源核查；原创小任务与完整B/C/D规格；CPU固定张量小检查不等于历史版本复现；八节正文/六答案/交互/作者全章复读/正式网站验收。模型、数据、特征器权重和全训练均未执行。flow matching/rectified flow、视频生成、统一多模态及整书余项保持。

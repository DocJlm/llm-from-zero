# Lab113 C：固定Janus采用、计划和有限实现

2026-10-19。父670427d69f586c62c23b6cfcd37e6cf29ae48731。完整设计，不等实际模型质量验收；用户没有要求默认执行全部模型请求或云GPU作业。

## 采用身份与必要阅读

采用原版Janus-1.3B源码78aa8ad49dfb6f97470b230e0c4258a3454f65f7、模型非权重资产2cf2f4092e27d56c18860bb21ff910fb54cd77cb。沿用此前已读16源文件和7非权重资产，新增三个包入口共77物理行全文阅读（含重复许可），不是新增77行独立技术内容。root入口检查Python>=3.10并补collections兼容名；models导出三个采用类；utils只有许可。完整代码身份与实际阅读分别存manifest和reading ledger，不修改取得时not_read状态。

d2201b实际读完三入口。5d65da只读Transformers4.38.2 processing_utils.py第64—132、493—524行，核ProcessorMixin参数检查与from_pretrained参数转交，不称框架文件全文。其余旧源码复读：2faaa6生成/理解入口与pyproject，1bf66c图像处理/模型尾段，e95784视觉编码器，8087fa处理器前半与全部模型许可，f1ab18后半/VQ选段/config，bc9a59配置/requirements/SigLIP选段。复读不重复记首次阅读。

固定HF README的pad修复与许可段、Transformers4.38.2 from_pretrained的local_files_only/output_loading_info/use_safetensors参数段，以及Pillow Image.resize的NEAREST参数段已核。Pillow网页当前文档版本与有限执行Pillow12.0.0并不相同；具体整数放大由98图片像素检查支撑。Context7返回的新Janus-Pro片段没有当原版实现采用。新增通读模型论文0、Datawhale0。

公开API再次声明权重4178706382B、LFS SHA6e49e46b89583b401f957b1ada267c9d5656e3a463672cdf5ba80bc771974175；未下载、未本地哈希、未加载。19源及7非权重文件本地核验，不把服务端声明当权重本体已验证。MIT代码原许可与修改说明已保留；模型许可另列，无权重再分发。

## 请求、运行与评价合同

51f419生成98张原创384 PNG及6预检+1440主请求。主请求Q1152/G192/codec_R96，全部模型作业not_started。Q full/no_image/swap_color和384个配对；swap更新实际真值，no_image不插虚构槽位。G24条件×4种子×CFG1/5，同条件相同随机种子，两分支共享生成历史，576图码。codec_R只用VQ，不经过语言骨干，不冒称统一R/E。

人工16图用24倍NEAREST整数映射，原处理器do_normalize=false；VQ另用[-1,1]。G保存原生384、raw浮点、16探针和图码列表。原生前景面积/bbox与缩图模板结果分开，不借缩图掩盖原生瑕疵；codec_R分开记442368坐标的原生MSE。解析器严格枚举，不用关键词包含；缺失/错误保留分母，重复ID拒绝。

运行器只读明确本地source-dir/model-dir，先核资产及候选环境，再按原类加载，local_files_only/offline；明确eager、device/dtype、输入槽位、加载键检查。候选Python3.10环境未安装，非锁全部传递依赖。当前CPU检查环境沿用既有Python3.13.7/PyTorch2.9.1+cpu等，不冒称历史整模型环境通过。

多卡采用独立完整模型、固定请求序号分片和rank无关种子。每条请求可在新目录重试；汇总选择唯一最终记录并保留尝试，未实现图码中途KV恢复。CPU/单GPU/多GPU资源及OOM设计完整，但没有GPU实跑。当前运行器只按请求记时间/CUDA峰值，CPU RSS空缺；设计中的分阶段测量还需实际运行时加测，不能当现成实测功能。记录文件SHA覆盖图码及设置，README给归档命令，当前没有独立图码数组摘要字段。

## 七组首轮及后续缺陷

d5e69c原七组首次PASS：C01核19源/7资产、错SHA/缺权重拒绝；C02独立repeat像素重建/98 PNG读回/缩图回原；C03矩阵、配对和1/2/4/7worker无漏重；C04四接受五拒绝；C05两次三步替代logits检查CFG/cache/历史/seed；C06绘图控制、错颜色和细微原生瑕疵被缩图消除、截断127而非round128、缺失/重复分母；C07元数据CLI退出0但model_ready=false，缺权重CLI预期退出1。

首轮未导入Janus、无权重/optimizer/GPU。控制图片/答案是规则产物，不是模型输出。505c16编译通过并不证明加载后所有路径正确。

312095/ed5bf3作者随后读回完整运行器，发现execute引用hashlib却没有导入。先写C_RUNTIME_ADDENDUM_V2.md，再保存仅新增import的c_runtime_v2.py，旧源码和七组报告全部保留。941029补充检查重现v1 NameError；以替代模型对象调用真实execute，六条正常落盘、普通错误后其余五条继续、模拟OOM后1错误5缺失，全部保持六分母。它没有执行Janus或实际OOM，未重跑既有七组。

正式README入口已转v2，旧v1只供历史重现。有限检查发现的是运行期名称缺陷，不能因为修补通过就把未知完整模型环境写成通过。

## 作者复核与交接

2d5a9d完整读8.1—8.8，86348c读8.9—8.16；a078ff读C设计，405bf0读README。8.5将“看带噪目标”与“偷看干净答案”分开，0ff800读回修订且静态v14通过。README旧“C待补”已更新；v2/归档/分阶段测量边界另补。

两张输入s000/s050人工看图：前者深灰背景左上暗绿纯色方块，后者深灰背景左下暗蓝棋盘方块。只对这两张有人工可见证据；98张全量是程序像素/PNG核验，不称98张人工看图。

候选现1—8节110小节、209公式/59显示/9表/44来源，149126B，SHA1899f7d123fcd442baa707d23aeff1404b87efd01f5860886657e45d8ef17b2e。旧1—7节119106正文bytes原样。尚缺六完整题解、机制交互、全章审校、正式1617及网站验收。当前正式242内容+7导航，无新build/browser。本批是作者复核；旧1503–1514独立审阅已完成且无未闭合项，不重派、不扩大授权。

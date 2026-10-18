# 1616第6节与原版SAT运行路径

2026-10-18，接续45672f7f6b812c807c881b15f92d5d38f5db1982。4c682b确认开始洁净。上一轮与本轮均有具体写作、来源或运行进展；Goal保持active，完整首版未完成，3188fc核仓库PRIVATE。

## 改变采用方案的一手证据

较晚提交7a1af715的[sat/README](https://github.com/zai-org/CogVideo/blob/7a1af7154511e0ce4e4be8d62faa8c5e5a3532d2/sat/README.md)明确说该主分支支持1.5，并把原版2B/5B/I2V导向[v1.0发布](https://github.com/zai-org/CogVideo/releases/tag/v1.0)。turn857view1/turn858view0核对说明，11d57b把tag解析为4aebdb4b661d351f35c329d8433dfce3b3929907，提交日期2024-11-06。C采用路线据此调整：不继续以修改patch参数的方式把原5B配置强配后期构造器。旧源码/检查仍是有效版本差异证据，不改写为当前原版模型运行结果。

ab1ae5取得固定发布18个文本文件，ace448补3个工具文件；只在.references中，不下载模型。采用源码实际阅读19文件2682行，其中11文件全文，精确行范围、逐项观察、SHA在[release-code ledger](multimodal-video-generation-release-code-v1.json)。v1.0的LICENSE与此前已读Apache原字节一致，单列复用、不增加新行数。vae_modules/utils.py仅下载未读；其它部分阅读的文件不计全文。没有新增论文或Datawhale阅读信用。

ffaf3e最初检查命令因旧ledger字段不统一而KeyError、猜错sample_video缓存位置而找不到文件；只读操作没有改动。beec30/2c0ef7按实际ledger核对；随后直接依官方版本入口取得新文件，避免依赖路径猜测。旧README本次全文输出不重复增加此前内容的阅读信用。

MODEL_LICENSE固定版71行中英文已读；[官方HF许可页面](https://huggingface.co/zai-org/CogVideoX-5b/blob/main/LICENSE)turn857view0也核对。代码Apache与模型参数许可分开，本批没有注册商业授权、下载或分发模型；许可采用说明不代表完整法务审查。

## 进入正文的差异与疑点

- 原v1.0用Conv2d的空间patch2，T2V预期权重形状3072×16×2×2、I2V3072×32×2×2，非后期三元patch的Linear；只换tuple不能证明检查点兼容。
- 采样脚本保留首位，用3+2+2…潜位置切块；13→49、11→41、9→33。后期engine删首位置的48帧控制路径不能挪到本版解释。
- 原encode_first_stage单帧与多帧都乘.7，原decode除回；后期单帧分支的scale问题不推广到此版。I2V两条CFG分支都保留图像。
- 原5B默认VPSDEDPMPP2M，是带历史预测和随机数的求解器，不是只因继承VideoDDIM就当DDIM。standard未采用候选仍消费随机数。
- 版本选对并未消除DynamicCFG的N−训练索引；明确的reader-progress-v1另命名，不能称官方修复或质量提升。
- v1.0ZeroSNR在n==num_timesteps且return_idx时缺timesteps定义；本合同使用2≤N<1000。覆盖num_steps与self.num_steps判断也可能不一致，读者派生类拒绝在同实例改变步数，未修复整个上游库。
- wrapper的is_context_parallel_initialized判断没有括号，cp_size>0仍调用broadcast；完整运行需检查实际初始化，当前没有执行分布式或整个VAE。sampling_image_size存在配置中，但所读入口实际固定480×720。
- 原版官方权重入口为SAT云盘文件及T5/tokenizer。具体权重未取得，身份/shape加载核对仍未知；此状态不妨碍继续完成要求本地权重输入的实验设计。

## C4实际运行与修正

[预先规格](../../labs/112-video-generation/C4_RELEASE_SPEC_V1.md)、[输入](../../labs/112-video-generation/c4-inputs-v1.json)和[首轮脚本](../../labs/112-video-generation/c4_release_probe.py)先落盘，56262e首次运行。首轮为四过三失败；33525d逐项读取所有值与栈。C401受控原卷积/原unpatchify、C402原解码语句/双原Upsample、C403原scale包装、C407新预处理通过。C404—C406因为作者AST环境未加入原sampling.py:23的DEFAULT_GUIDER而NameError，构造即停止，不能当作上游算法失败。

[限定复核](../../labs/112-video-generation/C4_SAMPLER_RECHECK_V1.md)只补脚手架常量，选择原失败三项，不修改上游函数体和原预期。864d9b三项通过，5ca7ac全部系数、计数与恢复值读回。原首轮脚本/报告与规格保持；复核脚本记录其对脚手架AST的变更，不重复四个已过项目。

| 运行范围 | 结果 |
| --- | --- |
| 原patch | 小输入1×2×1×4×4→8视觉token，首patch[0,1,4,5]，原unpatchify逐位恢复 |
| 原解码语句 | 原3+2…循环49/41/33帧，cache标记只最后true；由原无卷积Upsample模拟形状，非完整VAE/cache |
| 原encode/decode包装 | 单帧与九帧输入2均编码为1.4、撤销scale后2，first_stage为identity adapter |
| 原solver/CFG | 50去噪batch调用、100逻辑分支、97次randn_like；训练索引999→19，原CFG24次下降，最后1.123397946 |
| reader-progress-v1 | 原solver保留，CFG按i/49首1末7不下降，最后输出7；同样50/100/97，不测生成质量 |
| 内存恢复 | 完成47步保存状态后续跑3步，与不中断逐位相同8.553137779；丢old_denoised为8.511298180，错RNG为8.504354477 |
| 预处理 | 原创65×64梯度图到SVD1024×576、Cog720×480，cover中间1024×1009与720×709，crop分别[0,216,1024,792]/[0,114,720,594]，输出拒绝覆盖 |

5ca7ac已逐张查看原始图及两个PNG，颜色梯度与裁剪比例符合输入；它们是程序素材，不是模型图。C407只实际覆盖RGB单帧几何与写入，不宣称测试了全部EXIF/alpha组合。C406把状态留在同一进程内存，完整时间表/配置仍由相同外层环境提供；报告checkpoint_fields列的是所需合同，不是已经写出的持久化检查点文件。磁盘序列化、跨进程/设备/分布式恢复仍待完整C/D。

首轮实际12个来源文件/23个AST项（其中5个为原入口语句）；限定复核11源/18个定义。没有完整模型、T5、原GPU注意力核、检查点、训练、优化器更新或实际视频生成。当前CPU环境与原v1.0 requirements的完整环境分开记录。

## 正文与完整后续

候选第6节14小节写完。0b4b71读6.1—6.7，1dc1e3读6.8—6.14；7045d5严格检查370公式/97显示/6表/33来源，候选112424B，SHA f511041c88030eadd994b5a76eb90a53e8d2f746e9c0f93807f044187cef1088。以前84337正文bytes保持；主线目前1—6节78小节。正式1616仍未接入，站点240内容+7导航不变，无build/browser或新16xx代理。

[C采用合同v2](../../labs/112-video-generation/C_RELEASE_CONTRACT_V2.md)收束版本、尺度、帧数、预处理与声明的CFG变体，完整C仍需样本矩阵/模型身份输入/启动与恢复/媒体和评测协议。7045d5合同全文复读后把“不读取或改写源图”误句改为“源图按原样保留”，不改实验输入或结果。

下一步第7节评价来源：FVD及采用的VBench等需要实际原文/必要实现阅读，不能把已读论文引用表当作通读。然后第8节、完整B/C/D设计、六题解、交互、全章作者审读、正式1616及站点验收。B family-v2已完成的原创260段与隔离证据、旧C/R失败和警告均保留。统一理解生成/收束/17方向/模型家族/论文博客/Datawhale/完整首版公开目标不缩减。HANDOFF历史后缀保持、实施日志仅追加、每批继续私有commit/push。

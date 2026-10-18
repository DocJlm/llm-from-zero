# 1616第7节：视频评价的采用来源与有限验证

本批接父提交`a006b46be5f2dab498630896a60d1d5ebc99bb3a`，完成候选第7节16小节，不接入正式1616，不把备份推送当首版验收。Goal active；完整B/C/D设计、第8节、六份题解、交互、全章审校，以及整书其余17方向/模型家族/原文/Datawhale/最终公开范围保留。

## 实际阅读

原始下载与逐页图文身份见[论文manifest](../manifests/multimodal-video-evaluation-primary-v1.json)。获取时的`not_read`字段是获取时快照，阅读状态以独立逐页台账为准；没有因下载成功直接改成通读。

| 来源 | 固定版本与范围 | 实际记录 |
| --- | --- | --- |
| FVD | arXiv1812.01717v2，2019-03-27，17页全部图文 | [17条逐页记录](multimodal-video-evaluation-fvd-v2.jsonl)，工具92da52至84a547；包括参考与附录，不含被引文献通读 |
| VBench正文 | CVPR2024正式版，12页全部图文 | [12条逐页记录](multimodal-video-evaluation-vbench-cvpr2024.jsonl)，b6f267/1caea4/42b77c/f90d87 |
| VBench补充材料 | CVPR2024官方supp，18页全部图文 | [18条逐页记录](multimodal-video-evaluation-vbench-cvpr2024-supp.jsonl)，8ab3ae至8f34a3 |

FVD原件7299504B，SHA256 `6802a958cb841e1de093969b2814fc3e0c79978152d279cd78af5ff0379edadd`。VBench正文8871350B，SHA `392751e119caa9c2408e99c0dc60a21cf4af70d49e9ab08ebffb8bb8f869d818`；supp14679380B，SHA `7499b247d434462ba306c5ae389adf312124ebc8c4e3a3da5e0bac8ef2f083c4`。全文与页图仅在.references，不提交。

发现VBench arXiv2311.17982只有v1入口后，本批选择会议正式版及其补充，不把版本混用。CVF网页工具403后，普通读取官方portal得到已观察的PDF链接并取得原件，不是阻塞。当前repo提交通过4e6aff固定；此前搜索/入口只有定位信用。

代码实际阅读[台账](multimodal-video-evaluation-code-v1.json)涉及21文件、2736独立阅读行，19全文、1部分README、1许可空白等价去重映射。google-research固定`3ef52111c1fabc301880818f5a547570e926a76b`，VBench固定`fd18b3d055cb0fc6f066ca90fe2c3c8cbb698490`。这些2026快照不被称作论文当年精确实现。manifest是21下载文本，阅读范围由逐项观察决定。

utils中途输出截断遗漏42—97行，18eefa已补读1—107；README只读35—118、178—266、308—335、363—399。另一次大输出因上下文截断完全不可见，不授予阅读信用。FVD Apache许可650c9a全文读，VBench许可按空白分词与之完全相同，保留两份独立SHA和去重关系。没有读取I3D/TF-GAN内部实现或DINO/RAFT/AMT/GRiT等第三方骨干全体。

本批不播放论文视频、不下载真实数据和模型权重、不新增Datawhale或VBench++/2.0论文通读信用，也未新启16xx代理。此前1503–1514独立审阅授权不扩张到本章。

## 进入正文的技术判断

FVD是整片段特征高斯拟合的平方W2，不能当作原视频分布完整判别；不同分布同均值方差可得0，忽略条件时互换输出可得相同集合。批次特征可以合并，批次距离不能随意平均；样本数、独立场景、协方差口径、I3D层与预处理都属于协议。官方辅助函数batch16、224双线性、Kinetics400 logits已核对，内部TF-GAN协方差实现未读，因此原创代数例明确ddof0，不反推官方分母。BAIR的2条件+14生成、best-of-100 PSNR/SSIM和约50FVD感知差异均只作历史条件下结论。

VBench按原16维解释，区分全帧特征代理、静态前置过滤、AMT插帧、top5%光流布尔判据、颜色可用帧分母及任务覆盖。固定subject单进程T−1加权与多rank视频等权在变长输入上不同，background则保留分子/分母合并；不笼统说全套分布式都错。单帧闪烁NaN、T2动态计数0、颜色零覆盖除零是具体输入边界，不能把源码核查扩张为所有产品审计。

总分是归一化加权政策：Q内动态.5，Q:S=4:1，未截断归一化不一定落在[0,1]。原提交包装补0不构成完整覆盖。补充雷达图显示归一化与总分公式不同。正文图5标Spearman，supp A4四点的Spearman=.8而Pearson≈.965075706，后者与表值96.51%相符；只保留可复查差异，不猜作者未公开内部代码。

原FAQ短片<5秒；49帧8fps覆盖6.125秒、首末时间戳相距6秒，必须用单独自定义或明确长视频协议，不冒称全套原VBench。middle取帧可能重复尾帧，动态fps整数间隔并不保证8fps。保存索引、覆盖与失败原因。

## E的执行、失败与修正

先写[规格](../../labs/112-video-generation/E_EVALUATION_SPEC_V1.md)与[输入](../../labs/112-video-generation/e-inputs-v1.json)，后执行[原检查器](../../labs/112-video-generation/e_evaluation_probe.py)。首轮ac8b13在最终JSON序列化遇NumPy int32 TypeError；目录存在但没有report，未取得各项结果，不记九项通过。[失败证据](../../labs/112-video-generation/results/e-evaluation-first-v1/failure.json)保存原输入身份与报错。

[修正规格](../../labs/112-video-generation/E_REPORT_RECHECK_V1.md)和[修正包装](../../labs/112-video-generation/e_evaluation_report_recheck_v1.py)只为报告JSON增加标量.item转换，不变原AST检查与预期。由于首轮结果未落盘，f36671重跑这九项；[新报告](../../labs/112-video-generation/results/e-evaluation-report-recheck-v1/report.json)九项全过，91a517全部值与AST身份读回。没有重跑旧A/C/R。

| 组 | 实际结果 | 范围 |
| --- | --- | --- |
| E01 | 一维2；非交换协方差.7712204476543398；同矩不同分布0 | 原创矩阵代数，不是I3D/FVD网络 |
| E02 | pooled0、分批4、条件互换误差4 | 标量分布反例 |
| E03 | 静态1、闪变0、单帧NaN和两条RuntimeWarning | 原MAE函数+人工数组，cv2真实执行，无解码/静态模型 |
| E04 | top5%=10、T16计数4、T2计数0使零流True | 原方法+人工流，不启动RAFT |
| E05 | 单进程.375，模拟多rank分支.5833333333，负cos截0 | 原包装+恒等特征、内存帧、模拟gather，非多卡/DINO |
| E06 | 条件.5，覆盖.25，全帧.125；排除零覆盖，全零除零 | 原方法+人工检测标签，无GRiT |
| E07 | midpoint.5、Q1/S0总.8、dynamic单改后.530769；scene原1归一1.216249 | 四个原纯函数与七常量，不运行submission |
| E08 | Spearman.8，Pearson.965075706 | 表A4已舍入四点，不重跑人评 |
| E09 | 3取8重复末帧；12/20fps间隔2有效6/10fps | 原middle函数；fps算式不含媒体解码；原创预检拒绝边界 |

运行环境Python3.13.7、NumPy1.26.4、torch2.9.1+cpu、OpenCV4.12.0、1线程。实际7来源文件22AST节点，其中15函数/方法与7常量。原检查器/输入/规格/适配按首轮失败身份冻结；补充修正保存独立文件。预训练权重、指标完整入口、视频生成、优化器更新、GPU和真实分布式均0。源码函数体不改，依赖替身明示，不称上游修复或指标质量验证。

## 候选验收与续作

新增7.1—7.16于591f67/c42fb9全文作者复读；检查Gaussian根/分批例、两种分母、颜色覆盖、权重、相关方法、时长单位与实验范围。严格静态8759c7通过：候选94小节、406公式（105显示）、7表、42来源；前1—6节正文103073B原样。新candidate140199B/SHA `64d131e5b9c3a7423a22936593b6c09a7a4af2543d152cff07f64016a9b86866`。正式240内容+7导航，无1616，未进行本批全站build/browser。

下一步从第8节与完整B/C/D设计继续。B以已审计family-v2的160/40/40/20段、9帧64²为基底，补明确小模型、目标、训练/采样/基线/成功分母/恢复与参数；C以SAT v1.0合同v2明确真实模型作业、条件缓存、媒体输出/读回和自定义评测协议；D分CPU、单GPU、多GPU与资源记录。完整设计不要求默认下载权重或执行全训，未知资源不能编造。随后六题完整解答/交互/全章审校/正式1616，再接统一理解生成、综合收束、17方向与全书其余工作。

验收记录器首次4054bb把catalog总长度误断言为内容页240，9c7211确认catalog同时含7个navigation，实际共247项。仅修正新验收脚本的分类计数；正式目录、内容与E结果均未改动，也没有重跑机制检查。此项不属于站点构建失败。

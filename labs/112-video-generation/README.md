# Lab112：从一串画面到连贯的视频生成

第 1616 节用 family-v2 合成方块做了两种网络、三个种子的完整 B 训练。验证和留出共 15,360 段，八帧预测全部计入，122,880 个待预测帧均未检出合格方块。首帧逐字节保留。C 的 96 条真实模型请求只有计划，未执行 GPU 或多卡作业。早期 A、C1—C4、R、E 和 B 的各项检查、失败与材料反例保留。

[查看原始输出](../../docs/zh-cn/course/16-multimodal/video-generation.md#video-observed) · [下载读者包](../../docs/public/labs/video-motion/video-motion.zip) · [运行约定](../../research/first-edition-review/part16-lab112-protocol.md) · [全部结论和分母](../../research/first-edition-review/part16-lab112-summary.json)

在读者包或仓库根目录，先用 Python 标准库运行下列两条命令。第一条从像素重查数据划分，第二条复算网页上的全部 144 段联合条件输出。

```powershell
python -B -S -X utf8 labs/112-video-generation/b_read_splits.py
python -B -S -X utf8 labs/112-video-generation/b_read_motion.py
```

正式训练用[单进程 CPU 入口](b_cpu_train.py)逐个绑定实际微批和检查点身份，六个作业并行。每组第 200 至 2,000 步按 200 步间隔检查。每个候选在 160 个验证请求上成功数均为 0，水平定位误差全部无定义，最终由平手规则选取第 200 步。测试用[固定选择](../../research/first-edition-review/part16-lab112/selection-v1/selection.json)与[评价程序](b_cpu_matrix.py)。以下只列联合条件，共 1,440 条。误差按量化 RGB 的 0 到 255 数值在未来八帧上计算。越界率在裁剪前计算。

| 架构与集合 | 请求 | 成功 | 未来像素 MSE | 越界率 |
| --- | ---: | ---: | ---: | ---: |
| 逐帧，常规测试 | 480 | 0 | 8676.35 | 42.87% |
| 耦合，常规测试 | 480 | 0 | 8625.87 | 42.93% |
| 逐帧，速度外推 | 240 | 0 | 8662.62 | 42.94% |
| 耦合，速度外推 | 240 | 0 | 8613.01 | 43.01% |

另有 4,320 次消融。原始颜色阈值没有放宽。每一组的逐条输出、逐帧指标和检查点可从[完整记录](../../research/first-edition-review/part16-lab112)复查。用 [b_replay_motion.py](b_replay_motion.py) 从已选权重重放，见下载包的 `START.txt`。[输出层误差诊断](../../research/first-edition-review/part16-lab112-head-protocol.md)是看到验证失败之后另做的结构分析。

从项目根目录运行：

```powershell
python -X utf8 labs/112-video-generation/a_mechanisms.py --output labs/112-video-generation/results/my-a-run
```

只需要 Python 标准库。输出目录必须是新的；所有结果写入其 `report.json`，不会覆盖已有报告。查看已保存首轮证据不需要重新运行：[七组首轮报告](results/a-first-v1/report.json)。

建议先读 [A 规格与独立推导](A_SPEC_V1.md)，再对照 [输入](a-inputs-v1.json)、[预期](a-expected-v1.json) 和 [实现](a_mechanisms.py)。

| 组 | 操作 | 能回答的问题 |
| --- | --- | --- |
| A01 | 枚举两条联合轨迹与16条独立轨迹 | 四个逐帧分布完全相同，为何运动合格概率是1与1/8 |
| A02 | 用同一整段数据构造两个噪声状态 | 去噪步骤与媒体帧时刻如何分开 |
| A03 | 比较独立与共享有限噪声的协方差 | 相同逐帧方差是否足以保证相同联合噪声 |
| A04 | 视频三槽加两张独立图片的时间掩码 | 哪些内容可以交互，哪些会错误混合 |
| A05 | 计算全时空及分解注意力得分槽数 | 增加帧数为何改变计算规模；为何载荷不等于显存峰值 |
| A06 | 精确二维高斯条件计算 | 干净已知帧提供什么额外信息；近似重建引导为何仍是近似 |
| A07 | 参数化与CFG约定核对 | 同一符号或权重在不同公式中是否含义一致 |

首轮七组全部通过，逐项结果已经读回。A03用有限 Rademacher 分布展示协方差，不作为实际高斯扩散噪声。A06用解析导数，未执行自动微分、训练或反向采样。注意力载荷是公式计算，不是设备测量。

SVD的有限代码路线见 [C1规格](C1_SVD_LATENT_SPEC_V1.md)、[输入](c1-inputs-v1.json)、[检查脚本](c1_svd_probe.py) 和 [首轮结果](results/c1-svd-first-v1/report.json)。脚本读取指定的上游缓存及隔离einops依赖；环境、来源和替代范围都在规格中说明，不是完整视频生成入口。

C1验证了空间编码/解码的小随机配置、时间卷积边界、分块包装、归一化、逐帧CFG与输出参数化；还复现了原采样脚本的65×64输入异常。该异常被保留为缺陷证据，没有当作输入处理成功。没有加载预训练权重或生成视频，详见 [采用来源与实际检查范围](../../research/reading/multimodal-video-generation-svd-v1.md)。

CogVideoX的时间压缩路线见 [C2规格](C2_COG_TEMPORAL_SPEC_V1.md)、[原输入](c2-inputs-v1.json)、[首轮脚本](c2_cog_probe.py) 和 [首轮结果](results/c2-cog-first-v1/report.json)。其中七项有限检查涉及首帧、压缩、缓存、归一化、小随机Encoder/Decoder、采样包装和标量计数；它们已在首轮通过。C207在预期的空列表拼接处得到ValueError，原规格猜成RuntimeError，故首轮是七过一失败。原脚本按原断言重跑仍会在这一项报失败，保留它是为了复核历史，不将它作为完整生成入口。

随后只复核C207，见 [异常类型修正说明](C2_BOUNDARY_RECHECK_V1.md)、[单项脚本](c2_cog_boundary_recheck.py) 和 [复核结果](results/c2-cog-boundary-recheck-v1/report.json)。这次正确确认了输入边界异常；没有修复上游、没有重跑其他七项，也不计视频生成成功。C206仅用原控制方法/包装器和明确的形状适配器，C205才执行原Encoder/Decoder的小随机配置，两者不可混称预训练VAE实测。完整研究范围见 [CogVideoX采用记录](../../research/reading/multimodal-video-generation-cog-v1.md)。

C3的[规格](C3_CONDITIONING_SPEC_V1.md)、[输入](c3-inputs-v1.json)、[脚本](c3_conditioning_probe.py)和[首轮报告](results/c3-conditioning-first-v1/report.json)覆盖七项有限检查及一项预期接口异常。它核对v目标/加权clean误差、条件丢弃、patch/调制、真实CFG调用索引和分层抽样覆盖。旧5B配置的patch标量与较晚构造器不兼容已复现；原CFG调用50次有24次系数下降，未把它改写成递增曲线，也未测画质影响。

B素材当前采用 [family-v2合同](B_DATA_CONTRACT_V2.md)、[输入](b-data-inputs-v2.json)、[生成器](b_build_data_v2.py)和[数据索引](results/b-data-family-v2/clips.jsonl)。共有160段训练、40段验证、40段常规速度测试、20段速度外推测试，均为程序绘制的9帧方块平移。可重建像素，默认保存索引和拼图，不下载真实视频或训练模型：

```powershell
python -X utf8 labs/112-video-generation/b_build_data_v2.py --output labs/112-video-generation/results/my-b-data
```

[首版合同](B_DATA_CONTRACT_V1.md)与[首版结果](results/b-data-first-v1/report.json)保留为划分反例：首帧没有重叠，全部帧却有重叠。[独立像素审计](results/b-data-independent-audit-v1.json)重构两版各2340帧，确认v2训练/验证/测试及训练、验证与OOD之间的全部帧精确重叠为0。test与OOD有意共用场景；零重复仍不等于真实视频泛化。

[C采用合同v2](C_RELEASE_CONTRACT_V2.md)按官方发布说明将原版5B的运行基底固定为SAT v1.0，补明确的预处理、帧数、scale和CFG教学变体。[v1合同](C_ADOPTION_CONTRACT_V1.md)保留历史；不继续把后期1.5实现与旧5B配置强配。完整实验方案现见[B设计](B_EXPERIMENT_DESIGN_V1.md)、[C设计](C_EXPERIMENT_DESIGN_V1.md)与[D资源/恢复设计](D_RESOURCE_AND_RECOVERY_V1.md)。方案交付与实际训练、权重加载、完整模型/多卡运行分开记录。

C4见[预先规格](C4_RELEASE_SPEC_V1.md)、[输入](c4-inputs-v1.json)、[首轮脚本](c4_release_probe.py)及[首轮报告](results/c4-release-first-v1/report.json)。首轮四项通过、三项因检查脚手架缺少DEFAULT_GUIDER常量而失败；保留原件。[限定复核](C4_SAMPLER_RECHECK_V1.md)只重查失败三项，[结果](results/c4-sampler-recheck-v1/report.json)通过，没有重跑原已过四项。它执行原solver的小张量循环和明确的预测替身，不是完整模型视频生成。读者适配单独在[c_release_interfaces_v1.py](c_release_interfaces_v1.py)，不改上游快照。

续接与缓存的R检查见 [预先规格](R_CONTINUATION_SPEC_V1.md)、[输入](r-inputs-v1.json)、[检查脚本](r_continuation_probe.py)和[首轮报告](results/r-continuation-first-v1/report.json)。八项在CPU上通过，分别检查准确条件均值与近似引导、输入梯度、跨噪声级条件、重叠帧与运动反例、误差传播、原Flow时间表、原KV状态逻辑和截断梯度。R06/R07从固定Self Forcing快照提取四个定义；R07明确以受控CPU注意力核替代上游GPU依赖。没有运行完整Self Forcing训练、Wan或视频生成。

首轮保留一条PyTorch复制tensor的构造建议警告，不影响八项断言；原脚本和报告保持以便核查，未为消除该警告重跑。读取上述报告不需要重新取得上游源码；执行R脚本需要规格所列Python/PyTorch环境与固定缓存。采用与未读范围见 [续接研究记录](../../research/reading/multimodal-video-generation-continuation-v1.md)。

正式课程见[怎样让生成的画面连续发生](../../docs/zh-cn/course/16-multimodal/video-generation.md)，从标准库算例开始的读者入口见[视频生成实验手册](../../docs/zh-cn/labs/video-generation.md)。采用依据仍保留在[1616制作路线](../../research/reading/multimodal-video-generation-intake-v1.md)和[VDM实际阅读记录](../../research/reading/multimodal-video-generation-vdm-v1.jsonl)。整书仍为私有制作状态。

E评测检查见[预先规格](E_EVALUATION_SPEC_V1.md)、[输入](e-inputs-v1.json)与[原检查器](e_evaluation_probe.py)。首轮在报告JSON序列化时因NumPy int32失败，未留下逐项报告；[失败记录](results/e-evaluation-first-v1/failure.json)和原文件保持，不能将其记为九项通过。

[限定修正](E_REPORT_RECHECK_V1.md)只修报告保存，九项重跑后的[结果](results/e-evaluation-report-recheck-v1/report.json)全部通过。复现应使用新目录：

```powershell
python -X utf8 labs/112-video-generation/e_evaluation_report_recheck_v1.py --output labs/112-video-generation/results/my-e-run
```

需要固定上游文本缓存、NumPy、PyTorch CPU和OpenCV，实际版本见报告。原[E适配](e_evaluation_interfaces_v1.py)提供透明矩距离和覆盖预检。E执行原MAE、汇总、条件分母等选定方法，人工替代特征、光流和检测标签；没有下载权重、解码真实视频或运行完整FVD/VBench。原警告、单帧NaN、短序列动态误判和零覆盖除零均作为边界证据保留，不当作模型失败。完整采用与范围见[评测研究记录](../../research/reading/multimodal-video-evaluation-v1.md)。

## B小模型的训练、采样与评价

[完整设计](B_EXPERIMENT_DESIGN_V1.md)、[配置](b-experiment-v1.json)、[程序](b_flow_experiment_v1.py)采用同首帧+[方向,速度]预测后8帧。逐帧版45488参数，时间耦合版45872参数，目标是原创直线路径流匹配。训练/采样均需显式调用，不下载模型。默认CPU；完整GPU与多卡方案见D，当前程序不是DDP入口。

[有限检查脚本](b_design_probe_v1.py)的[首轮报告](results/b-design-first-v1/report.json)六组通过，含真实3次optimizer调用和磁盘恢复逐位对照。`after-step1.pt`仅为这次一步小模型恢复样本；`deliberately-invalid.pt`及`deliberately-wrong-protocol.pt`是拒绝测试材料；`untrained-two-step.npy`是未训练两步输出，均不能当作训练好的模型或质量展示。旧A/C/R/E不重跑。

下面保留原始单作业接口示例，需自行选择新的输出目录。三训练 seed 为 11/29/47，两架构为 independent/coupled，2,000 为目标总步数。

```powershell
python -X utf8 labs/112-video-generation/b_flow_experiment_v1.py train --architecture coupled --seed 11 --updates 2000 --micro-batch 2 --output labs/112-video-generation/results/my-b-coupled11
python -X utf8 labs/112-video-generation/b_flow_experiment_v1.py sample --checkpoint labs/112-video-generation/results/my-b-coupled11/step-000200.pt --split validation --output labs/112-video-generation/results/my-b-val200
python -X utf8 labs/112-video-generation/b_flow_experiment_v1.py evaluate --samples labs/112-video-generation/results/my-b-val200 --output labs/112-video-generation/results/my-b-val200-metrics
```

对所有预定200步检查点依次评价验证集，按成功率、有效定位误差、较早步数选点；无有效定位时误差按最差候选处理，不把null当0。冻结选择后再用`--split test`及`--split test_speed_ood`分别采样评价，四个固定采样种子全部保留。`--mode frame-only`、`motion-only`、`shuffled`用于条件消融，不能拿测试/消融输出再挑选主模型。

恢复示例使用同seed、同架构、同设备、同环境与`--micro-batch 2`，`--updates`为续跑到的总步数，输出目录仍须是新目录：

```powershell
python -X utf8 labs/112-video-generation/b_flow_experiment_v1.py train --architecture coupled --seed 11 --updates 400 --micro-batch 2 --resume labs/112-video-generation/results/my-b-coupled11/step-000200.pt --output labs/112-video-generation/results/my-b-resume400
```

原单作业入口自动校验代码、配置、数据和 torch/device 身份。任意 CLI 微批改动未写入旧格式，恢复时需保持相同微批 2。正式矩阵在同一组更新和生成函数外另加元数据及样本核对。上面三个旧命令未作为一个完整流水线验收，实际证据绑定文首所列入口。

无训练对照可直接运行`controls --split validation --output 新目录`。已有[验证集控制结果](results/b-controls-validation-v1/controls.json)覆盖40条件×真实目标/复制首帧/反向轨迹共120项：真实目标成功率1，复制与反向0；未来水平MAE分别0、6.75、13.5。后两项利用已知生成规则，是评价器对照，不是模型生成成绩。

## C请求计划与资源设计

[计划器](c_job_plan_v1.py)只绘制首图并生成请求：

```powershell
python -X utf8 labs/112-video-generation/c_job_plan_v1.py --output labs/112-video-generation/results/my-c-plan
```

已有[96条请求](results/c-plan-v1/requests.jsonl)、[输入及SHA](results/c-plan-v1/inputs.json)、[计划报告](results/c-plan-v1/report.json)和[运行记录模板](results/c-plan-v1/runtime-template.json)。它们不是已生成视频，实际权重/运行/耗时/显存/分数保持null或not_started。SVD原入口未显式传容器fps，7fps输出适配尚须按C设计在实际运行时实现；原水印/过滤器保留。Cog reader-CFG、完整模型磁盘采样恢复、媒体读回也需按合同实际接入验证。

D给CPU、单GPU、多GPU独立推理/数据并行/模型切分的具体工作分配、全局分母、随机数、通信/恢复和计时边界；不把理论tensor大小当实测峰值，也不默认产生云GPU费用。完整实验设计已经写成独立文件。六份完整题解与六个机制交互已完成全章作者整合审校并接入正式课程，实验入口、导航、构建与阅读功能验收见[正式接入记录](../../research/reading/multimodal-video-generation-formal-v1.md)。

交互涵盖联合轨迹、两时间轴、注意力/mask、潜形状与分块、Gaussian条件修正及分母；使用解析算例和已存证据，不运行模型。公式/边界、键盘、复位、记录复制、空分母、手机宽度和暗色检查见[交互研究记录](../../research/reading/multimodal-video-interactions-v1.md)。原视觉检查末尾的程序化焦点断言失败、真实键盘复核与两行UI修正分别保留。正式页面另有生产构建与浏览器证据；不把局部验收当作整书完成或公开发布。

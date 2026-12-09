# Lab111：路径、速度与生成误差

配套1615《从噪声走向数据，速度该怎样学习》。八节正文、六份完整解答和六类交互已完成作者全章复读与正式网页验收；A读者入口和B/C/D完整设计保持，真实模型与设备作业仍未运行。A旧41项有限核对（11+14+15+1）与一次FP64似然失败保持；B有27项、C有20项、D有21项有限检查。新读者入口另有13项检查通过，旧报告没有重跑；模型训练、完整生成与真实设备计量尚未执行。

网页交互新增10项数值检查与30项实际控件/记录检查，手机与深色图已查看；旧实验报告不重跑。具体范围、保留的剪贴板换行比对失败与修订链见[交互及作者审校记录](../../research/reading/multimodal-flow-interactions-v1.md)。[正式课程页](../../docs/zh-cn/course/16-multimodal/flow-matching.md)已接入并通过整页本地验收，见[正式验收记录](../../research/reading/multimodal-flow-formal-v1.md)。

## 先试两个起点，看看误差的方向

[下载标准库算例](../../docs/public/labs/flow-errors/flow-errors.zip)后解压，进入同时含有 `labs` 和 `docs` 的目录。先试起点 1，然后只改成 −1。每次把步数从 5 增为 64。

```powershell
python -B -X utf8 labs/111-flow-matching/a_playground.py gaussian --start 1 --mean 2 --bias 0.2 --nfe 5
python -B -X utf8 labs/111-flow-matching/a_playground.py gaussian --start 1 --mean 2 --bias 0.2 --nfe 64
python -B -X utf8 labs/111-flow-matching/a_cancellation.py
```

第一条命令的求解误差约为 −0.255747，给定速度偏差带来的终点偏移约为 +0.249290。求解误差缩小时，两者抵消的部分也变小。换成 −1 后两项同号。对照[第 8.4 节](../../docs/zh-cn/course/16-multimodal/flow-matching.md#flow-error-sign)，先看 `solver_error_vector` 和 `endpoint_error_vector` 的符号，再看长度。[复算脚本](a_cancellation.py)用分数递推核对直接调用速度函数得到的 45 个 Euler 终点。所有速度都按解析式给出。小包不含下文历史报告及其读取程序。

## 从这里开始：四个数、一个准确场、一份原报告

先读[A操作指南](A_GUIDE_V1.md)，在仓库根目录依次试下面的标准库命令：

```powershell
python -X utf8 labs/111-flow-matching/a_playground.py pair
python -X utf8 labs/111-flow-matching/a_playground.py budget --nfe 16
python -X utf8 labs/111-flow-matching/a_playground.py gaussian --method rk4 --nfe 64 --bias 0.2
python -X utf8 labs/111-flow-matching/a_read_evidence.py
```

前三条重新计算小数组，显示路径、等NFE误差与已知场偏差，不训练模型。最后一条只读12组历史报告；索引包含110条记录、109通过与1原失败，混合多种有限检查，不能称为110次模型实验。它核对文件身份、不需要上游缓存。需要保存自己的新计算，在子命令后加`--output`和新文件名；默认只打印，拒绝覆盖已有文件。

入口的[13项新检查](results/reader-interface-v1/report.json)覆盖数学预期、实际NFE、防覆盖、无缓存副本读取与篡改检测。下面各节保留旧证据的来源与复做条件；旧脚本是历史生产程序，不能当作首次学习时必跑的启动入口。

## 先读已保存的机制证据

首轮输出在[results/a-foundations-v1.json](results/a-foundations-v1.json)，由原创标准库脚本[a_foundations.py](a_foundations.py)产生，11组通过：四坐标插值/MSE、时间反向与非线性变换、正终点噪声、条件平均损失分解、准确高斯整体轨迹、非零回归损失下界、连续性方程有限差分、等NFE求解器比较、原论文score符号核对、独立配对与平移配对的成本、上游棋盘密度注释核对。

首轮这里没有Torch模型、优化器更新、网络调用或GPU操作。小型标量ODE的数值积分不算生成模型采样；论文表格和Notebook自带训练日志也不算本项目结果。

```powershell
# 仅在已准备对应缓存的新结果版本中复做；日常阅读用a_read_evidence.py。
python -X utf8 labs/111-flow-matching/a_foundations.py
```

脚本拒绝覆盖首轮报告。阅读保存结果不必重跑；需要复做时在个人副本中明确更换结果版本，保留原报告。报告绑定脚本与来源校验值，其中上游缓存位于未提交的`.references/`，仅克隆仓库不代表已具备这些核查输入。

## 路径、参数化与reflow的第二组证据

[a_paths_reflow.py](a_paths_reflow.py)生成[results/a-paths-reflow-v1.json](results/a-paths-reflow-v1.json)，14组通过：四种路径下的输出转换、误差权重、端点拒绝、条件/边缘score区别、路径导数、时间密度补偿、线性至余弦的尺度时间转换、逆时钟、平方成本的S+V分解、解析高斯reflow、直而非全局OT的二维旋转反例、三点批内指派、教师偏置继承、作者配置算术。

```powershell
# 历史程序的复做入口，已有报告时会拒绝覆盖。
python -X utf8 labs/111-flow-matching/a_paths_reflow.py
```

同样拒绝覆盖已有结果。该轮只用Python标准库，未导入作者训练模块。核对作者配置时用AST读常量，其余采用原创公式；没有模型权重、更新、采样或图像质量测量。4096区间Simpson求积是解析函数的数值积分，尾批/训练循环计数是源码算术，不是作者实验的历史运行记录。新脚本绑定两份新清单中的缓存身份，缓存须按清单另行取得。

## 真实求解器与SD3接口的第三组证据

[a_solvers_sd3.py](a_solvers_sd3.py)的首轮[报告](results/a-solvers-sd3-v1.json)包含16项，15通过、1失败。实际调用固定torchdiffeq源码与已读Guide/SD3缓存中的指定定义，给定解析函数和小张量：内部步/输出网格/NFE、插值额外调用、自适应拒绝步/越过输出端点、RMS判据、场偏置、似然符号/源密度归约/随机迹、SD3网格/CFG/缩放与文本形状算术。

失败发生在Guide图像形状的Hutchinson分支：输入FP64、内部随机符号投影FP32，einsum类型不匹配。原报告和脚本保持。[a_likelihood_fp32.py](a_likelihood_fp32.py)只补这一范围，FP32检查1项通过，见[定点报告](results/a-likelihood-fp32-v1.json)。它同时保留图像形状在精确散度分支越界的证据；未修改上游，也未证明FP64分支已修复。阅读结果无需重跑原失败脚本。

```powershell
# 在具备清单绑定的缓存、Torch和Scipy的个人副本中运行；输出存在时会拒绝覆盖。
python -X utf8 labs/111-flow-matching/a_solvers_sd3.py
python -X utf8 labs/111-flow-matching/a_likelihood_fp32.py
```

本轮Torch2.9.1+cpu，求解器源码固定`657943ac`（自报0.2.5），只加入本次进程的路径，没有全局安装包。SD3采样器的CUDA autocast装饰器在抽取时明确移除，保留no_grad，以CPU固定数组核对；没有加载SD3、VAE或文本编码器权重，没有优化器更新。自动微分仅用于已知场的空间导数，不能称作生成模型训练。所得NFE是这些指定数值程序的真实计数，不是图像模型耗时测量。

## B：先固定比较，再看未来结果

采用入口是[b-adopted-v1.json](b-adopted-v1.json)，同时阅读[B主规格](B_SPEC_V1.md)、[数值细则v2](B_NUMERIC_DETAILS_V2.md)、[输入](b-inputs-v1.json)、[模型布局](b-models-v1.json)与[完整作业计划](b-plan-v1.json)。v1数值细则保留作历史，v2明确FP32端点检查，不改训练矩阵。

二维输入包括平移的非等方差高斯G、八个不等质量的高斯混合M8；训练定义为计数器驱动的连续总体，已存128条training-witness只代表第一种子的头两批。全部材料共23296条记录、42个数组；图像层复用Lab110的512张原创关系图与288/96/128划分，未生成或复用模型权重。

![固定前512条输入的源、线性中点与目标](results/visual-v2/populations-all-points.png)

![独立配对下M8的解析速度场，颜色与箭头共用尺度](results/visual-v2/oracle-fields-shared-scale.png)

29个配置分成全程生成F、内部区间运输P、教师重配对R、一步蒸馏D及三种图像路径。87个训练作业计划318450次成功更新；其余作业分别保存诊断、教师配对、同一模型数值参照、解析参照、采样和汇总。1249是设计作业数，不是完成数。P从p_.02走到p_.98，不能与纯噪声到数据的F混排名；独立配对的解析场也不能替批内指派或学习教师作真值。

实际证据是[材料报告](results/materials-first-v1/report.json)、[16项设计检查](results/b-design-check-v1.json)与[1项时间边界检查](results/b-time-boundary-v1.json)。新检查未实例化网络、执行优化器或全量采样计划。第一版图片/报告和原数值细则保持；修订图避免色阶不一致和一个点落在旧坐标范围外的问题。所有训练与质量结果仍为null，实际前向/梯度/恢复门槛尚待，D定义见下文，阅读现有报告不必重跑脚本。

## C：作者权重、实际输入与评测分开锁定

采用[c-adopted-v1.json](c-adopted-v1.json)、[C主规格](C_SPEC_V1.md)与[数值细则](C_NUMERIC_DETAILS_V1.md)，配合[来源](c-sources-v1.json)、[8条固定提示](c-prompts-v1.json)、[175作业图](c-plan-v1.json)。RF有原采样/截取行为H与按ID配对P；SD3有原50步入口H及9种P对照，含28 NFE的Euler/中点比较。全量统计、固定提示审查和恢复分别设计，不把它们混成一个分数。

实际运行仅为[8项接口核对](results/c-interfaces-v1.json)、[11项设计核对](results/c-design-check-v1.json)及[1项类型探针](results/c-dtype-probe-v1.json)。真实CLIP分词已执行，T5仅以假分词器核包装长度规则；小参数加载器与无参数替身core不是预训练模型。源码显示并经类型探针核到FP16初态随后升FP32，而s_in保留原dtype；恢复要同时保存它。process_out本身完成一次缩放，之后直接VAE解码。

六个RF权重、SD3权重和Inception均未下载；RF参考特征实际M未知，SD3固定许可全文与文件访问条件仍是运行门槛。来源/分词资产只在忽略目录保存，正文信用见[C阅读记录](../../research/reading/multimodal-flow-c-sources-v1.md)。所有175项仍not_started/null，D资源档案定义已补齐、实际门槛未通过，无默认训练或模型生成。

## D：保留实验含义，再比较设备

采用[d-adopted-v1.json](d-adopted-v1.json)、[D主规格](D_SPEC_V1.md)和[资源细则](D_NUMERIC_DETAILS_V1.md)，配合[228配置](d-profiles-v1.json)、[作业计划](d-plan-v1.json)、[资源算术](d-resources-v1.json)、[FP32移植补充](d-resource-addendum-v1.json)与[B/C有效门槛](d-bindings-v1.json)。原B/C文件保留历史状态，新绑定只补齐定义，runtime仍false。

全局64点指派在分rank前完成；加权损失按全局样本数归约；自适应RF求解器保留一份完整误差控制；SD3恢复保留原s_in的dtype。CPU实例单独核环境和模型，不要求先取得GPU成功标志。87个B训练和2个C恢复作业明确复用；D新增109完整训练的398450更新仅是计划，与B去重后的716900也不是已完成量。

实际证据是[4项机制例子](results/d-mechanisms-v1/report.json)和[17项设计校验](results/d-design-check-v1.json)。前者有真实CPU仿射autograd和无参数ODE替身checkpoint，后者是完整联合图与有限算术/状态检查；无DDP、optimizer更新、真实模型或GPU计量。22544384/23068672B只是两种SD3保存策略的每图数组载荷，不是实际显存。全部1390个D逻辑作业保持not_started/null。

A操作指南、1615八节、六份解答和六类交互已完成作者复读、正式构建及整页本地验收；内容完成不表示全部模型实验已经执行。来源与作者复读范围见[D研究记录](../../research/reading/multimodal-flow-d-resources-v1.md)。阅读既有报告不必重跑已完成检查。

## 当前计划与未完成项

| 路线 | 要回答的问题 | 当前范围 |
| --- | --- | --- |
| A | 时间/路径/条件平均/数值求解怎样分别改变结果 | 41完成项与1份FP64失败保留；新标准库操作指南与只读入口完成，13项新入口检查通过 |
| B | 同一原创分布上怎样比较路径、配对、模型误差与求解误差 | 两种连续总体与512张旧原创图输入；29配置/1249作业完整设计冻结，全部not_started/null，运行门槛未通过 |
| C | 原论文、后续Guide、RF与SD3实现各实际规定了什么 | 六个RF发布权重与SD3 Medium的175作业完整设计冻结；20项有限核对通过；真实权重、生成、评分、人工审查均未运行 |
| D | CPU、单卡、多卡怎样保持训练目标与计量一致 | 228训练配置/1390逻辑作业，联合2814节点定义闭合；21项有限检查通过，真实设备/模型门槛均未执行 |

不默认执行完整训练、下载权重或真实图像数据，也不产生云GPU费用。完整设计已区分有限检查与未运行模型；没有用未训练模型编造质量曲线。

来源范围、已发现的符号/注释差异和后续队列见[研究入口](../../research/reading/multimodal-flow-intake-v1.md)、[首轮阅读记录](../../research/reading/multimodal-flow-primary-v1.md)、[RF/Guide记录](../../research/reading/multimodal-flow-rf-guide-v1.md)及[求解器/SD3记录](../../research/reading/multimodal-flow-sd3-solvers-v1.md)。固定Guide源码声明CC BY-NC4.0，SD3参考与torchdiffeq分别有MIT声明，SD3注明部分依赖来源Apache2；代码许可不代替权重许可。RF若干文件保留Apache2来源头，不概括全库许可。上游源码保持缓存原样，仅通过记录明确的AST抽取与源码目录做有限调用，不把训练实现复制进入本实验。

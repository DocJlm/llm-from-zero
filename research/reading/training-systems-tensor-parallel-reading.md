# 1212 张量、序列与上下文并行：实际阅读台账

2026-09-20 开始。状态：资料定位与获取阶段，尚未完成原论文阅读；后续每一实际阶段追加范围，不把下载、索引或摘要算正文通读。本任务不写课程正文，不执行模型、Torch、通信或数值实验。

## 任务与去重

实际读过 `research/curriculum-training-systems.md` 的 145–160、185–204、224–232 行，确定本章范围：列/行并行 MLP 的前后向布局、初始化对应关系、所选实现的 SP/CP 定义、跨上下文注意力及通信组；实验共用 TS-F，最多一份小 MLP fixture 和一份短注意力 fixture，不另搭大型分布式模型。

用 `rg` 检索 `research/reading`、`research/manifests` 中的 `1909.08053`、`Megatron-LM`、`sequence parallel`、`context parallel`；另检索包含忽略文件的 `.references` 文件名。结果只有课程入口、MiMo 等专题对 Megatron 的引用、OLMo3 的 CP 范围描述，以及 Datawhale zero-to-sglang 的 TP 教程文件。未发现本项目原始 Megatron-LM 1909.08053 的完整论文阅读台账或 PDF 缓存，因此本轮补读原文；不把上述其他来源当原论文已读。

已读 PDF 技能说明，使用其逐页文本与图像对照方法；本轮只做阅读，不创建或编辑 PDF。临时参考材料仅置于获准的 `.references/training-systems-tensor-parallel/`。

## 版本发现，尚非正文通读

- 官方 arXiv 摘要页显示 1909.08053 最新修订为 v4，日期 2020-03-13；本任务选择明确的 `1909.08053v4` 作为历史原论文，不将其与现代 Megatron Core 功能混为同一版本。
- 打开 NVIDIA/Megatron-LM 官方仓库页面，用于确认官方项目和文档入口；未将整个 README/仓库计作已通读，未执行其中命令。
- `latest/api-guide/context_parallel.html` 的浏览入口返回错误。现代 SP/CP 以之后固定 tag/commit 的官方小文本和必要源码为准，不凭失效入口推定不存在该功能。
- 当前正获取固定论文 PDF/摘要页及官方 tags 元数据。来源身份另存 `training-systems-tensor-parallel-acquisition.json`；获取不等于阅读。

## 尚待完成

1. 解析固定 PDF 页数，逐页全文与图表/附录阅读，记录具体技术要点及疑问。
2. 选定一个官方 Megatron Core tag/commit，仅获取本章必要 TP/SP/CP 文档和实现；逐项记录实际完整函数或行范围，明确依赖外部 attention 实现时的证据边界。
3. 推导两层 MLP 分片和对应反向，列明复制参数/分片参数初始化与张量布局，不推测跨版本统一行为。
4. 设计两份有限 fixture，先固定参照/候选与 F/B 数量、保存边界。设计不产生实测误差、吞吐、内存峰值或模型成绩。
5. 最终一次来源清单与交接，保留未读范围，不扩为整个 Megatron 仓库审计。

## 阶段一：Megatron-LM v4 物理页 1–6

PDF 共 15 页，3850425 字节，SHA-256 `fa89e54e23c0cea5cbd9d24720db7647c61af299afdb9a170c7119160e6d207a`。已逐页读取以下六页的完整 TXT，并实际查看对应完整 PNG；其余 7–15 页尚未读。渲染采用 pypdfium2 scale=1.7，文本用 pypdf layout；提取器提示旋转文字会遗漏，图内内容因此以 PNG 核对。下表物理页均对应缓存 `megatron-lm-v4/page-NNN.txt/png`。

| 页 | 实际范围 | 教学观察与待核 |
|---|---|---|
| 1 | 摘要、作者信息、引言两栏与页边版本标识 | 论文解决层内参数/优化器状态放不下的问题；不是把数据并行改个名字。8.3B/512 V100、39TF 基线、15.1PF 等均是特定历史结果，不能迁移成现代硬件性能保证。 |
| 2 | Figure 1、引言贡献、2.1 和 2.2 开头 | 图 1 蓝线为模型规模随 TP 扩大、绿线另加 64 路 DP；是弱扩展口径，不是固定同一模型的速度倍数。摘要/引言写 76%，需与后面具体表图按原范围分别引用。官方代码入口明确为 NVIDIA/Megatron-LM。 |
| 3 | Figure 2、2.2 剩余及 2.3 全文 | 图 2 明示作者采用的 pre-LN 结构和 MLP H→4H→H。图中文字/后文的 BERT 归一化改动不能概括成“所有原始 BERT 都是 pre-LN”；本文仍待后续 BERT 段核对。DP 复制与层内分片、流水线是不同切分维度。 |
| 4 | §3、Eq 1–3、Figure 3a/b、代码 1、词表分片开头 | 第一 GEMM 列切分让逐元素 GeLU 本地计算；先按输入维切分则 GeLU 前要先求和。第二 GEMM 行切分产生可相加的输出部分。f 前向恒等/反向求和，g 前向求和/反向恒等；应按逻辑张量与损失是否重复解释，不能照搬成任意 all-reduce 的导数定义。注意力按头分配且每头仍看其合法完整上下文，并非 CP。 |
| 5 | Figure 4、§3 余文、4.1、4.2 开头 | 图 4 的四次通信是每 Transformer 层 F+B 合计，不是每前向四次；词表 embedding 另有通信。LayerNorm 参数及层外 dropout/residual 在 TP rank 复制。174GB 清洗语料、泄漏排除、混合精度/动态缩放/逐层重算与初始化缩放均有条件，资料阅读不等于本章要复刻数据集。 |
| 6 | 4.2 余文、Table 1、§5/5.1、Figure 5、5.2 开头 | 缩放试验固定每头维度96；TP组1/2/4/8对应1.2/2.5/4.2/8.3B，TP-only batch8、TP+DP global batch512=64 DP。图5明确TP效率100/95/82/77%，TP+DP为96/83/79/74%；正文也写最大配置74%，与摘要76%不强行统一。需读附录D才能解释具体不同条件。 |

获取补记：arXiv 两文件成功，GitHub tags API 返回 HTTP 403 rate limit exceeded，未保存 tags。获取中途异常后仅从已落盘原文件补建来源清单和逐页 TXT/PNG，没有重下载覆盖 PDF。文档入口错误和 API 限流都不计为已读或实现不可用证据。

## 阶段二：物理页 7–9；暂暂停接受 Lab72 只读结果审查

以下三页也已完整读 TXT 并实际查看各页 PNG。当前真实完成范围为 1–9 页，10–15 页尚未读；现代实现亦尚未读。

| 页 | 实际范围 | 教学观察与边界 |
|---|---|---|
| 7 | 表2/3/4、Figure6、5.2余文和5.3开头 | 训练8.3B配置为24头、每头128，与缩放表1的32头/96不同，不能把两表拼成同一性能配置。300k迭代横轴并非相同设备时；8-gram重叠检查也不是严格证明完全没有训练污染。BERT稳定性结论是后续架构对照，不能从模型规模单独推因果。 |
| 8 | 表5所有行、Figure7、5.3与结论开头 | 表5区分开发集/测试集、单模型/5模型集成；RACE90.9属于集成，单3.9B为89.5。用开发集选5seed中位对应checkpoint再报测试，不是挑最好测试seed。Figure7对照336M/752M及归一化/残差布置，不能当任意模型的稳定性保证。正文336M/1.3B为2M迭代、3.9B为1.5M且仍训练中，引用表5训练token比时需保留这个上下文。 |
| 9 | 结论余文和整页参考文献 | 作者把混合层内/层间并行列作更大模型方向，并提蒸馏、小模型等未来工作；这些没有在本论文作为完整实验实现。读到参考文献不等于本轮已读所引GPipe、PipeDream等原文，不由此扩张研究。 |

## 阶段三：物理页 10–15，原论文完整读完

2026-09-21（北京时间）继续。Lab72 Linux 结果独立只读审查已另交接，不属于本研究的模型运行。论文 10–15 页的完整 TXT 与每一页 PNG 均已实际阅读；至此 15 页正文、参考文献、附录 A–E、全部图表和生成样本均读完。旋转图中文字对照 PNG，不仅依靠文本提取。没有把任何被引用论文算成本次已读。

| 页 | 实际范围 | 观察与教学边界 |
|---|---|---|
| 10 | 整页参考文献 | 记录训练/并行工作的引用关系；没有逐篇打开所引论文，不扩成全部并行文献通读。 |
| 11 | 参考文献余文，附录A和表6全部，B.1与B.2开头 | B.1明确TP组同一服务器，DP组跨相同分片位置，例如8路TP时1/9/…/505。B.2明确复制的残差dropout用相同随机状态，而头内dropout采用各TP rank独立随机流；这不等于全部初始化统一同seed或全部不同seed。 |
| 12 | B.2余文、Figure8所有组连线，附录C首个完整生成样本 | 图8的TP与DP是不同分组维；随机状态说明是dropout合同，不能据此补出未给出的权重切片算法。生成新闻是模型输出，并非已核实的历史事实或正确性测验。 |
| 13 | 两个完整生成样本（花卉、GPT文字） | GPT样本含不正确的机构/时间说法；这里只说明长段生成展示不等于内容可信。无需为本章逐条查新闻或评价语言质量。 |
| 14 | 两个完整生成样本（ICML、飞机），附录D.1和D.2开头 | 性能变化不仅由总参数量决定，head数改变矩阵形状；D.2开始讨论固定模型强扩展，与主文弱扩展分开。 |
| 15 | 表7/8、D.2余文、附录E全部含Eq4 | 表7为8.3B、TP8，16/24/32头对应效率82/80/77%；表8固定1.2B、batch8，TP1/2/4/8加速1/1.64/2.34/2.98。仍不能据此“修正”摘要76%与正文混合74%。E按原始词数245566归一化子词270329的logprob，窗口1024步移32，LAMBADA整词所有子词都须正确；这些评测口径不进入本章实验目标。 |

## 现代版本已固定，读取继续中

以只读 `git ls-remote --tags` 查询官方远端，未修改本项目Git：`core_v0.15.0` annotated tag对象为 `103851dcf4c380fe93463e2c128cbfba9bd84e37`，解引用commit为 `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`。选择这一个明确版本解释TP/SP/CP，不宣称它是当前最新版。

已获取8份必要候选源码和2份0.15.0版官方文档，身份见 `training-systems-tensor-parallel-code-acquisition.json`。取得完整文件不代表全文阅读；下一阶段按实际范围登记。不会执行/导入这些上游文件，不读取整个框架，不把外部Transformer Engine后端当已审读。

## 阶段四：现代官方文档与采用源码范围

2026-09-21。下列阅读均在固定commit `0d7e02bd26d3eb347ad8d1bef625002babfa6df7` 的缓存字节上进行。文件先获取、后按实际范围阅读；未import/执行任何上游文件。SHA/字节/总行数见code-acquisition；这里只列真正阅读过的范围，范围之外不标已读。

### 文档正文和图

- 0.15.0 `user-guide/parallelism-guide.html`：完整article正文，提取TXT199行已读，包括其它策略列表/推荐表；课程只采用TP/SP/CP相关概念与入口。DP/FSDP/EP性能建议没有因此进入本章。
- 0.15.0 `user-guide/features/context_parallel.html`：完整article正文，提取TXT12个长段已读；实际查看原图 `CP_overview.png`（3101×1384）与 `CP_results.png`（2685×1251），工具缩放后文字/标记可辨。图1区分黄色TP/SP通信与蓝色CP通信；图2分BF16 MHA、FP8 GQA及16K/32K，不能脱离基准TP8CP1 full recompute读速度倍数。
- 两个HTML为官方版本化页面的本次快照，不声称文档构建恰好来自所选Git commit；代码和文档身份分别保存。源码据固定commit，版本边界差异见notes。

### 源码实际范围

| 路径（统一在core-v0.15.0/megatron/core下） | 实际完整读取行范围 | 具体所获与未读边界 |
| --- | --- | --- |
| tensor_parallel/layers.py | 95–188、435–1303 | 两种权重初始化完整helper、训练线性F/B与公共wrapper、ColumnParallelLinear/RowParallelLinear两类完整定义。确认物理weight为[out,in]、两种切轴、bias加法、SP AG/RS与输入梯度通信。未读1–94、189–434；词表embedding/冻结权重支路不在采用范围。 |
| tensor_parallel/mappings.py | 1–379、469–521 | TP copy/reduce/scatter/gather及SP边界、首/末维helper、不同输出梯度语义。wrapper注释中的维度/RS简称不优先于所读实际调用；课程按实际first/last轴写。未读380–468、522–596（all-to-all等）。 |
| tensor_parallel/random.py | 326–378 | 完整model_parallel_cuda_manual_seed，default/model/expert随机流接口；只采用前两种关系。未读tracker实现、图捕获/重算/RNG恢复全栈。 |
| parallel_state.py | 212–365、413–490、566–600、688–742、779–822、879–971、1339–1390 | 完整orthogonal rank generator函数与RankGenerator类；初始化函数的dense大小、DP/CP/TP组及CP参数复制说明；读取边界处含部分其它函数注释但不称它们完整。未读整库/专家和PP实现；DP+CP赋值中段未读，不把局部入口当整个同步栈审计。 |
| distributed/finalize_model_grads.py | 310–378、388–488 | 完整非TP参数梯度归约函数与finalize_model_grads：sequence_parallel标记SUM、独立标记AVG；DP+CP token分母入口。未读其余helper/DDP finish_grad_sync实现，因此不据此断言全部优化器缩放默认值。 |
| extensions/transformer_engine.py | 831–1110 | TEDotProductAttention完整类（831–1081），含CP组/stream/ranks/comm类型版本门槛及forward委托；1084–1110仅后续GroupedLinear开头，不采用。其余未读，外部TE源码未获取/未读。 |
| transformer/attention.py | 123–210、858–923 | Attention构造片段的head分片/输出投影、forward末段的core attention委托。不是完整Attention类或整个forward；QKV/RoPE/cache路径未审读。 |
| model_parallel_config.py | 1–95 | TP/SP/CP字段与CPU/GPU初始化说明。其余配置/校验未读。 |

### 采用与不采用

1. 原论文完整阅读与现代局部源码阅读是两条记录，不能合并称“Megatron整个实现已通读”。原论文中的f/g配对与现代自定义autograd均按单个逻辑目标解释。
2. 现代SP沿TP组复用设备轴；CP需要远端KV和梯度汇总，不能直接将每chunk当独立文本。密集模型world-size公式按固定源码，EP折叠不在1212展开。
3. 文档CP的“没有OOM/重叠顾虑”不作保证；不采纳缺少完整环境的加速比作为本书实测。
4. TS-F仅两份候选fixture，数据/预算已落design.md/json；没有执行候选、参照或任何数学扫描。完整参照计划采用dense/autograd、候选计划采用标准库解析，不冒称当前已有独立数值验证。

本轮研究阅读已完成；设计仍是待root接收的方案，无实验结果。已落notes/design，最后做文件身份清单与交接后停止修改本包。

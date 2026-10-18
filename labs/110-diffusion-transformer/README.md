# Lab110：用Transformer预测扩散噪声

本实验配套1614。当前正文候选完成前七节，A有限核查与B原创材料/完整实验设计已形成；C作者路径、D资源/分布式设计、正式章节与网站交互尚待完成。B的419个模型作业均未启动，完整训练执行器尚未实现。除已记录的三次小型固定数组SGD演示外，没有完整任务训练、权重/数据下载或图像质量成绩。

## B：两个标记与一条关系

先看[材料与划分](B_INPUTS_V1.md)、[完整B设计](B_SPEC_V1.md)和[数值/产物细则](B_NUMERIC_DETAILS_V1.md)。原创512图分为train288、dev96和组合留出128；模型只得到方向、形状、颜色次序和连接关系四个条件，不使用未训练的联合类别表。

![32个条件的实际输入模板](results/materials-first-v1/contact-v2.png)

这张图展示程序生成的输入，不是模型生成结果。同条件16种变体见[变体图](results/materials-first-v1/variants.png)，关系翻转/颜色互换/缺端点见[反例图](results/materials-first-v1/controls.png)。最初contact图的长标签裁切记录与原图保留；v2仅缩短显示标签，材料及11组校验没有重跑。

[材料首轮报告](results/materials-first-v1/report.json)保存11组真实检查，包括全部模板自匹配、连接/颜色/缺端点反例和无效输入拒绝。[B设计检查](../../research/dit-b-design-check-v1.json)另有9组，采用独立公式核15种模型及第一阶段参数/MAC、作业DAG、预算与采样/诊断分母。没有构造或训练这些模型。像素输入末端KL实际为约0.0019388 nat/样本；潜表示KL仍需待AE缓存产生，当前为空。

[参数布局](b-layout-v1.json)、[作业计划](b-plan-v1.json)和[产物合同](b-artifact-contract-v1.json)固定同更新、同主要矩阵预算、patch/深宽/条件/初始化与像素/潜域对照。419项含63个独立去噪训练，另有3个只复用训练的别名；所有status为not_started，actual_results为null。计划里的286720个图槽是未来采样总量，不是已有生成图。

材料程序`b_materials.py`、显示修补`b_materials_visual_v2.py`、布局计划生成`b_design.py`及合同生成`b_contract.py`已各自运行并拒绝覆盖已有产物。阅读所附材料无需重复执行。需要复做时在个人副本中换输出版本，并保留实际环境、失败与新旧身份。

## 已保存的A证据

`a_foundations.py`只用Python标准库，真实首轮结果在`results/a-foundations-v1.json`，8组通过：

1. 两通道4×4数组的切块、块内顺序和原始数组逆重排。
2. 两个不同patch被指定线性映射映成同一向量的反例。
3. 32/64潜空间与2/4/8三种patch的六组形状。
4. 主体矩阵乘法MACs与注意力矩阵元素数的不同增长率。
5. 标量链式法则：零输出头先有梯度，再到零门，最后分支权重；不是DiT训练。
6. 三通道/四通道CFG结果及保留方差输出。
7. 零方差参数对应几何平均方差、无clamp时可外推。
8. 固定更新数与固定计算预算的区别。

运行命令为`python -X utf8 labs/110-diffusion-transformer/a_foundations.py`。脚本拒绝覆盖已有结果；阅读本项目附带证据无需重跑。需要重做时，在自己的副本中明确换一个输出版本，保留原记录。

作者扩散代码有限核查使用`research/check-dit-execution-v1.py`和`research/dit-execution-check-v1.json`。它依赖本地未提交的固定源码缓存；仓库读者可查看保存报告和来源SHA，不能误以为只克隆本仓库即可运行该研究脚本。该检查不实例化DiT、timm或VAE；当前Python/Torch结果不等于作者历史环境复现。其实际通过与失败以报告为准。

## A的组件与预算补充

此前的[组件首轮报告](../../research/dit-components-check-v1.json)保留前10项通过与整网float64首次前向失败；[梯度与CFG接续报告](../../research/dit-gradient-cfg-check-v1.json)只补余下2项，使用原始float32路径，前10项没有重跑。原脚本保持未修改，失败没有被后续成功覆盖。

新检查覆盖实际patch投影、非整除尺寸漏边、位置、双头权重、CPU SDPA、逐位置MLP、LN/调制、时间频率、15104可学习参数与64固定位置、输出重排、空类别、零头到门控再到分支的梯度和前三通道CFG。共构造两个微型DiT实例；首个因类型不匹配未完成整网前向，第二个完成三次固定数组更新。这些是机制证据，不能当作生成训练或论文复现。

采用的timm1.0.22相关7个文件与官方固定tag逐字节相同，实际阅读范围和当前环境边界见[依赖核查记录](../../research/reading/multimodal-dit-timm-v1.md)。研究脚本依赖未提交的来源缓存；仓库内保存报告和校验值供核对。当前版本不是作者历史环境锁文件。

B现在已固定原创任务、输入划分、U-Net/DiT对照、patch/深宽/条件/初始化与两类预算，并要求在本任务重新训练第一阶段；不使用Lab109的未运行权重作为已存在输入。C继续固定作者提交、依赖、权重、采样器、解码器与评测；D补齐CPU到多GPU、累积/EMA/随机恢复/尾批与资源合同。C/D仍未冻结，B模型结果也尚未产生。

第5—7节新增的[10组预算与协议算术](../../research/dit-budget-check-v1.json)由标准库脚本首次核对，覆盖12组配置计数、同预算步数、分辨率、状态存储、采样尾批、三/四通道CFG差异与uint8量化。没有调用模型或重跑前述检查；图像指标字段中引用论文的值明确标为author_reported，预算对应的新实验分数仍为null。

制作合同与来源见`research/reading/multimodal-dit-intake-v1.md`和`research/reading/multimodal-dit-primary-v1.md`。原创教学脚本不复制上游实现；固定作者代码在`.references/`只作核查，原作者仓库声明CC BY-NC4.0，后续复用须保留原许可、来源与修改说明。

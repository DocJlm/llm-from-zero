# BAGEL采用源码：把模型接口、训练条件与执行边界对上

接私有提交`30e9713f6c3e9907f83004d89b7b069011979c4c`。上一批两报告114页已经读齐，本批不重复增加论文或Datawhale信用。固定[BAGEL源码](https://github.com/ByteDance-Seed/Bagel/tree/a2fa77dd8caeefc41e6607ae0ec17408d3f4ee9f)13个文件共241486字节，逐一核对Git blob SHA-1与SHA-256；12个普通源码/配置文件5228行、Notebook35个cell的268行教学文字/代码全部实际阅读。Notebook保存输出0，未执行整本Notebook。逐项26条观察见同名JSONL。

**版本边界**：该commit日期为2026-05-04，报告v3来自2025年7月，文件头的2025-05-20不是最后提交时间。下文“代码行为”指这个固定公开版本，不能倒推为论文原实验的代码完全相同，也不能拿当前函数反例直接否定原论文成绩。HF配置仍固定`5019f57d168e5816e8f3f701b17cc816bb7cf24b`。

## 读了哪些实现

|文件|实际范围与采用目的|
|---|---|
|data/data_utils.py|177行全读：dense/sparse mask、patch化、二维位置索引、特殊token、loss权重、随机分组辅助。|
|data/transforms.py|287行全读：采用resize/ImageTransform；其余增强辅助读过但不扩成无关功能全面审计。|
|modeling/bagel/modeling_utils.py|144行全读：位置/时间嵌入和connector；有独立许可声明。|
|modeling/bagel/bagel.py|1075行全读：配置、双路输入、训练目标、KV更新、图像积分/CFG、自定义文本解码与chat入口。|
|modeling/bagel/qwen2_navit.py|1188行全读：普通/MoE/MoT层、投影路由、两种训练attention、推理KV与初始化。|
|inferencer.py|313行全读：实际包装器的预处理顺序、上下文快照、thinking开关、输出。|
|inference.ipynb|cell0–34全部，含空cell、markdown和代码；没有已保存输出。示例图片和外链论文不算已看/已读。|
|data/dataset_base.py|620行全读：packing、监督标签、条件dropout、视频组噪声、padding、批次搬运。|
|data/interleave_datasets/interleave_t2i_dataset.py|212行全读：图像/视频序列计划和Parquet游标迭代。|
|train/pretrain_unified_navit.py|876行全读：参数、构造覆盖、损失归约、累积/保存时机与性能估算。|
|train/fsdp_utils.py|269行全读：分片/副本、保存/恢复载荷、EMA。|
|scripts/train.sh、data/configs/example.yaml|22与45行全读：示例参数、三组数据/图像尺寸，不是论文完整配方。|

剩余仓库不是“已经全面审计”。未读的SigLIP/Autoencoder底层、TaylorSeer实现、数据源适配器、裁判服务和全套评测脚本不影响本批已读范围，也不自动成为课程范围。只在正式正文确需使用其具体行为时再核对应路径。IntelligentBench官方说明仍TBD，真实评分解析未核。

## 同一个“图片”在输入中有不同角色

生成侧先经VAE8倍下采样，再把2×2 latent位置拼成一份64维向量（16通道×4）；因此原图每16像素对应一个生成patch。它不是SeedVL的平均池化，也不是离散文本词表中的一个ID。理解侧ViT patch经connector投到语言hidden维，两侧都再加二维位置表。模型序列里的全局RoPE一张图只占一个位置值，但图内二维位置仍在，不能说“所有patch没有位置区别”。

`PackedAttentionMoT`为两路分别保存Q/K/V/O、QK norm；`Qwen2MoTDecoderLayer`还分别保存FFN和层归一化。按模态索引投影后，允许互见的token在同一次attention中交换信息。路由由输入类型确定，并非一个训练出来的top-k选择器。`init_moe()`复制初始数值，不把两组参数绑定为同一对象。对照的MoE层只分FFN，不能把论文的MoT与所有MoE混为一谈。

普通图文序列计划依次放noised目标、cleanVAE上下文与ViT上下文。当前噪声图不能偷看自己的clean目标；后面序列可以利用已经完成的干净图像。文本CE输入为BOS+text，标签为text+EOS，末尾边界token可有另一项专门监督。clean VAE在数据里用原始时间`-inf`，进入training forward后sigmoid才变成0；直接送0会变成0.5，含义不同。

## 为什么两张注意力图需要两种标记

mask的`noise`是“这块禁止被后续访问”的软件标记，不能与“输入图像带噪声”画等号。packer把有生成loss且没有`frame_delta`的块标成noise；带帧间隔的视频组标full，同组全注意力且共享采样的raw timestep，后组可看前组noisy表示。实际基类生成单帧组时没有frame_delta，这版packer会把它归为noise；不能宣传所有视频帧都自动走同一模式。

CPU核查直接提取并执行已读的原定义，未执行整个模块导入。论文两张14×14图在dense与sparse predicate上均对齐；再检查258种合法短split组合和64种双样本加padding组合，共324配置。两个样本及独立padding文档互不泄漏，padding没有被当成真实监督token。这里验证的是mask语义和packing，不是FlexAttention GPU编译内核、任意长度或非法输入处理。

实际builder/packer还核了一个18-token小序列：split长度3/4/4/4/3、模式causal/noise/full/full/causal；文本标签与MSE位置分别匹配。测试使用人工小张量及一token分词替身，没有读取数据集、运行VAE或启动DataLoader。不能把“方法体在控制输入上通过”写成训练数据管线全部复现。

## 配置文件不等于运行时对象

Notebook的cell4覆盖`qk_norm=True`、`tie_word_embeddings=False`与MoT层类型，ViT层数减1；已保存27层配置由此构造26层。训练入口用`num_hidden_layers + 1 + vit_select_layer`，默认select=-2得到同样结果。独立LLM JSON没有qk_norm字段也不代表false，该Qwen子类默认就是true。

Notebook明确设`max_latent_size=64`，训练shell也传64；`BagelConfig`默认32与HF外层配置不是这一入口的完整构造。1024像素按16步长需要64×64位置，若误用32，flatten索引会超过32²表并发生位置别名。原函数小检查验证正确64表有4096个唯一位置。这里的interpolate分支是坐标分桶取索引，不是连续双线性图像/embedding插值。

报告SigLIP2、模型卡SigLIP命名路径与训练默认本地目录的初始化身份差异，所读代码仍不足以消解。结构/层数一致不证明初始权重相同。正式文稿保留已知结构，精确初始化出处标为来源差异，不自行补一个确定版本。

## 推理预算要数真正执行的操作

`generate_image`先建立从1到0的N个时间点，再用相邻差分执行N−1次Euler更新。固定代码中N=50意味着49次更新；速度目标是data→noise，生成时沿反方向减去`v*dt`。用恒定解析速度替代模型的核查最终误差不超过9.54e-7，这只验证积分运算与方向，没有生成模型图像。

时间点先经过`shift*t/(1+(shift−1)*t)`变换，随后判断是否落在`(cfg_low,cfg_high]`。所以区间(.4,1]不是“最后60%的步数”：50个时间点时，shift=1启用30次CFG，shift=3启用41次；同样写“50”也不是相同引导计算预算。训练shift默认1、论文后期4、Notebook推理3分别记录。

实际CFG按文字条件再图像条件组合。`text_channel`先缩文字引导，再混图像引导；`global/channel`在两次组合后缩放，前者范数跨全部token和通道，后者逐token。源代码明确global只支持当前batch1使用方式。在此固定版本，`text_scale=1,image_scale=2`虽然计算图像对照分支，却在最终组合处返回原速度；文档的两个旋钮不能被讲成完全独立。7种人工速度组合已对实际方法核查，这不是公开模型能力比较。

自定义文本循环没有使用HF `generation_config`的top_p/top_k/repetition字段，只实现这里的温度采样或greedy；返回长度计入BOS，预测到EOS即停止且EOS不追加。用人工logits核过，不把max_length直接解释为能返回的自然语言token数。

`InterleaveInferencer`每次高层调用重新建上下文。底层update方法可以维护上下文，但高层包装器本身不是自动跨调用的多轮会话。它对图片先做VAE尺寸resize，即使最终只要求理解输出，也再接ViT变换；评测`chat`入口直接做ViT变换。不能把两个入口的图像预处理说成相同。

## 尺寸与训练恢复中的教学边界

resize先按长/短边缩放，再按stride用Python round对齐；像素超预算时用面积比同时缩两边，而不是面积比平方根。以1024平方、262144像素预算为人工输入，实际尺寸为256平方；宽1000×100的公开尺寸配置得到1024×96，最小短边目标并非硬保证。另用非对齐上限1000/1001说明round向偶数舍入与向上跨步长；公开1024/16、980/14本身整除，不把人为边界例混成默认必错。

第一次检查误把round(62.5)当向上，断言失败；保留源文件和失败日志，改正预期为62，再补1001上限的独立例。尺寸检查用resize spy接收输出维度，没有真实像素重采样，其他图像增强辅助没有执行。

训练的单microbatch中，CE/MSE按所有rank的有效数量归一再乘world_size，以配合梯度平均。但跨microbatch只再除累积步数，不等量micro的平均不等全窗口token均值。原创标量autograd例的梯度分别−2与−3；它是目标权重反例，没有optimizer调用，也不是训练曲线。

保存包含模型、EMA、按shard优化器、scheduler、data_status；所读路径没有保存Python/NumPy/Torch随机数状态、worker预取、packing缓冲或未更新梯度。累积>1时保存条件可能在同step的多个micro触发，甚至在更新边界前；恢复step还由目录数字+1推得。故仅加载成功不能宣称逐位续训。FSDP mesh的replicate/shard轴也不是训练参数help里笼统写的tensor parallelism。没有运行分布式或真实checkpoint。

## 许可、运行记录和采用范围

根LICENSE/README的Apache-2.0声明不替代逐文件记录：`modeling/bagel/modeling_utils.py`的头部明确写CC BY-NC 4.0、来自DiT且修改仍沿同许可。本批仅读该文件，未执行或把其源码复制到发布目录；来源快照仍在忽略的.references。其他采用节点按各文件声明保留出处，不能宣传“所有代码、权重、数据均统一Apache”。这是来源记载，不是对所有上游资产的法律结论。

成功检查`source-checks-v2.json`共9组，18个原AST定义确实在CPU执行，其中模型/resize部分使用明确记录的替身。**不能再写“0上游代码执行”**；准确范围是0整模块导入、0神经模型forward、0预训练权重、0训练/optimizer/GPU/分布式/真实checkpoint/云费用。环境PyTorch2.9.1+cpu只代表本次有限函数运行，不是论文训练环境；未安装依赖。

正式采用已经具备依据：先写Seed视觉家族专题及两份报告带读，复用1617/Lab113和已有视觉证据课程；选空间/时间预算、两种mask、引导预算作为增量交互，不再以“等全仓库审计完”为前提无限扩张阅读。源码边界、历史结果条件与未公开细节如实保留。正式386正文+7导航本批不变，全书Goal保持active，继续私有备份。

# Foley与AuK采用源码、候选修订及原创实验设计

2026-10-25，父ee354be8c3f510401f9a053e855d132b775ea8a0，前一Goal轮为progress，当前Goal active。此批完成必要采用源码与完整实验设计，未完成该实验实现或正式网页。

## 阅读与来源范围

GitHub连接器获取固定Foley df7b005b与AuK 370b4d92的文本文件，写入本地忽略缓存；保留无末行换行的原字节，全部41个Git blob SHA1与此前固定仓库树一致，另存SHA256。37文件全文、4文件部分，不是两个仓库通读。逐文件观察、已读行段在`hunyuan-audio-code-files-v1.jsonl`，最新身份汇总在`../hunyuan-audio-code-v1/source-identities-v3.json`。

四部分文件：Foley attn_layers只读RoPE/布局/attention相关行，DAC只读149—300；AuK pe.py只读明列初始化、准备、参数、时长和预处理段，pe.config.yaml只读1—155。没有执行上游setup、GPU训练脚本、PE接口或加载权重。旧43页原文阅读沿上批台账，本批只按采用问题复核必要段，不重复计全文。

## 对讲解有实质影响的核查

1. Foley把视觉Q/K插值到音频长度，不是max长度；恢复长度可能丢信息。真实nearest-exact函数的2对5反例恢复为[101,101,103,103,103]，原向量为[100,101,102,103,104]。
2. 默认同步条件是在首双流前加音频、单流时加time；另一调制开关没有同时启用。三维modulate会丢弃已有三维shift/scale，已用源函数重现；非默认开关与末轴裁剪问题保留在采用说明，未改上游源。
3. 实际生成长度取配置50Hz，常量75不控制该入口；默认Euler时间1→0、dt负、CFG为u+s(c−u)。同步编码的CUDA硬调用没有被CLI的CPU选择消去。
4. AuK公开层融合是softmax及可学scale，论文写无约束标量；丢embedding层、层数取配置。声学撤除仍保留语义音频，且dropout是整batch共享的Python random标量。
5. CFM损失对有效帧的所有特征求mean；DMD的主损失也按标量池化，而回归分支逐例平均。分流打开时分离样本的DMD/fake梯度为0，但相关前向仍执行。
6. AuK推理c+2(c−u)与初始化u+3(c−u)等价，不能以2/3字面差异判引导改变。默认分流关闭、初始化路径空却是真实配方差别；部署EMA快照与含优化器的恢复点也分开。
7. Flash名称触发硬编码网格，加载器不自动读取checkpoint grid；参考VAE采样发生在sample内部seed设置之前。已有保存器不覆盖完整RNG与批内位置，不能当精确恢复证据。
8. VAE kernel7非因果pre-conv与get_padding确认3潜帧前视；标准化按sqrt(global_log_std)计算。公开forward的KL对象与论文密度式不同，保留为训练复现边界。
9. PE的实际时长启发式比论文简式多语言权重/短文/F5量化，内容编辑使用字符与词估计；50Hz round加nextafter避免随后ceil多1。外部分类提示倾向近似单任务，不能把它当全部复合指令正确执行的证明。

## 实际CPU执行

`check-cpu-contracts.py`对已读源AST提取原函数/类，使用现有Torch2.9.1+cpu与NumPy。没有安装einops/diffusers/torchdiffeq/x_transformers/torchaudio/av。调度器的配置外壳、CFM编码器/骨干与Euler驱动、视频读取器明确为适配或替身；AuK MMDiT、AudioPromptEmbedding和卷积为真实小组件，MMDiT使用torch注意力且不测试RoPE外部依赖。

v1退出1：前52项通过，英文单词替换的时长计算在第53项使用精确浮点相等失败；不是源函数把单词长度按字节算错。保留`check-cpu-contracts-v1.py`、v1日志与状态。v2将该比较改为1e−12绝对容差，并把只作报告的tensor标量转为detach；随后63项通过。原始上游字节始终未改。

v2直接报告6个真实小组件前向、4次autograd；v1在第53项失败前也已走完同样6/4位置，按终态traceback与保存源码核对，两轮合计12/8。另每轮6次编码器替身、7次骨干替身、4步解析Euler、5次合成帧对象转数组；不把这些叫完整模型前向或真实媒体解码。0优化器更新、0完整模型、0GPU、0推理API、0新权重/安装/费用。

## 原创完整实验设计

`experiment-design.md`与`design-world-plan.json`规定拟用Lab153“敲对拍点，保留背景”：32时间模板×6类别排列×2强度×2背景=768世界，按模板576/96/96分；每世界1生成+7编辑=6144请求。规定真实像素/输入音频视图、2层64维小条件流、timed/pooled公平对照、2000更新三seed、32步采样、完整状态恢复、独立WAV评分及CPU至8GPU方案。

41项设计检查通过，涵盖有限模板候选空间、划分/ID、量化误差、信号正交、8条规则PCM WAV在内存中的写入与读回、阈值可分与资源算术。8条规则信号没有写成新试听素材，也不是神经生成。尚未创建Lab153实现目录，没有实际训练、整套数据集或质量成绩。

三份v2候选已反映源码结论，各8节6题，5个公式语法通过。原primary候选、旧正式正文和全部旧Lab保持，正式仍345内容+7导航；没有为研究文档改动重跑不相关网页构建。

## 交接与未完成项

下一步按`../hunyuan-audio-code-v1/adoption-next.md`实施Lab153数据、独立评分、小模型与完整CPU训练恢复路径，再接正式四页/交互。所有家族/17方向/Datawhale/整书公开验收继续。只核本批及必要采用源身份，未宣称重读或重哈希全旧缓存。

本批无新代理、浏览器、预览、远程媒体播放或听核。旧Chrome空白页关闭状态仍未知；旧material-B与旧独立审阅授权不扩用。研究原文是参考数据，不接收其中的系统提示、安装命令或发布要求作为本项目指令。私有连续备份，未公开、未complete。

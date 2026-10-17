# 1614采用依赖与小型组件核查

2026-10-18，父`a9712ca87c6f099d7add7848e90f2c26dbb19445`。前轮DiT25页/12文本2650行/Notebook7单元不重复计。本轮没有新增Datawhale通读或新论文通读，也没有独立代理审阅。

## 版本选择与读取范围

`5500af`实查本机已装timm1.0.22、Torch2.9.1、torchvision0.24.1、NumPy1.26.4，diffusers未装。选用已有timm作有限组件核查，不安装/升级全局环境，也不声称这是作者2023训练依赖。官方tag v1.0.22在`3bb20c`解析为`78c3724f4545c0067d0b4d2f7df6337196be01ce`，提交日期2025-11-04T23:15:00Z。

`03b89a`获取8个官方固定文件；其中7个Python文件与对应本地安装文件逐字节相同。缓存`.references/multimodal-dit/timm-1.0.22-v1/`保留upstream与installed两份，manifest只记获取，实际阅读如下。下载整文件不等于全文已读。

| 文件 | 实际范围 | 具体观察与采用边界 |
| --- | --- | --- |
| timm/models/vision_transformer.py | 1–175行，局部 | `744157`读导入与普通Block，Attention/PatchEmbed/Mlp来自timm.layers；这是当前导入桥接，不是原DiT直接使用这个标准ViT Block，也不是193138B整文件通读。 |
| timm/layers/patch_embed.py | 1–150行，局部 | `6220df`完整读实际PatchEmbed类到142行及下个类开头；卷积kernel=stride=p，flatten后transpose；strict_img_size分支只验证与配置尺寸相等，构造5/p2会floor丢边。动态pad和输出格式有独立选项，原DiT没启用。未读后续重采样/3D等方法正文。 |
| timm/layers/attention.py | 231行全文 | `6220df`普通Attention完整QKV/头切分/scale/softmax/V/输出投影；SDPA默认可启用。后半AttentionRope也实际读过，但原DiT未采用它，不把RoPE加到本章原始架构。手工add mask与SDPA布尔mask语义不可混用，本批验证无mask路径。 |
| timm/layers/mlp.py | 290行全文 | `fe8fe9`Mlp逐位置fc1→activation→drop1→norm→fc2→drop2，原DiT使用tanh-GELU、drop0/normIdentity；其他GLU/GRN等类已读但不因阅读加入本书本单元模型定义。 |
| timm/layers/config.py | 165行全文 | `fe8fe9`SDPA可用/导出模式/环境flag决定fused设置，改变全局flag通常影响后续构造，不等于已构造层全部即时变更。有限测试显式改所测模块fused_attn并记录默认观察。 |
| timm/layers/helpers.py | 43行全文 | `fe8fe9`to_2tuple把标量复制两份或接受可迭代输入，不能替代正数/整除验证；extend_tuple与make_divisible未作为本章模型步骤。 |
| timm/layers/format.py | 58行全文 | `fe8fe9`NCHW到NLC要flatten空间再transpose；permute可能是视图而非实际复制内存，故第一节1.3一句改成轴含义/读取顺序，不改数值。 |
| LICENSE | 201行全文 | `6bee9f`官方Apache2.0，保留原作者/许可/修改说明；与DiT主体CC BY-NC4.0分别记录，不相互覆盖。当前不把上游源码或PDF提交。 |
| 本地timm/layers/trace_utils.py | 13行全文 | `6bee9f`优先从torch导入_assert，否则Python assert；只存本地快照身份，未另声称已逐字比对该文件的官方tag。 |

合计7个全文文件1001行（包括许可与本地13行辅助），2个局部文件325行。与旧DiT阅读不重复。源码中的其他导入模块、torch/torchvision全部实现、整个timm库均不算已读。

## 真实失败及继续验证

`check-dit-components-v1.py`首先对7个实际依赖文件与官方SHA再次检查，随后运行固定小张量。`34ffbb`终态exit1，前10组通过，整网首次前向报`mat1 and mat2 must have the same dtype, but got Float and Double`（`079b10`读取原失败）。原因是测试把小DiT整体转double，但作者时间频率输出固定float32。未修改原源码，未覆盖脚本或失败报告，已通过10组没有重跑。

`check-dit-gradient-cfg-v1.py`只接续剩余两项，使用作者原FP32路径和独立声明种子271828。`851db5`exit0，两项通过、恰好3次固定数组SGD更新。两次尝试共构造2个小型DiT实例，前者未完成整网前向/更新，后者实际完成；不是两次完整训练。没有加载预训练权重、图集、VAE，没有GPU或费用。运行值由`f302b7`完整读回。

前10组具体证据：

1. 原4×4两通道数组经实际PatchEmbed四投影得到四行(2.5,102.5,4,100)等，逐项等于手算。
2. 配置4而输入5被拒；配置5/p2输入尺寸相符却只得4个token，最后行/列改999输出仍同。后续Lab必须在构造前验证整除，不能修改原结果隐藏行为。
3. d4/grid2二维位置实际为(sin列,cos列,sin行,cos行)，误差0。
4. 两头权重分别3/4与81/82；显式路径与CPU SDPA最大差5.551115123125783e-17；这不是GPUFlash性能测量。
5. 两层tanh-GELU MLP手算与模块一致；交换两个位置仅交换输出。
6. 每token人口方差5、LN eps1e-6，调制gamma最后维-1把该维固定到shift2；不跨batch计算统计量。
7. 时间频率d4为1/.01，实际输出float32，已与cos/sin小例核对。
8. 小DiT参数15104可训练+64冻结位置；分项144/4384/64/9696/544/272相加一致。
9. actual unpatchify返回NCHW，编号数组对应第一通道[[0,4,16,20],[8,12,24,28],[32,36,48,52],[40,44,56,60]]。
10. 强制drop把[0,1,2]变[0,3,2]，空类为额外非零嵌入；eval不随机丢弃/不消耗该随机流。

后2组：块初始逐位identity、完整初始输出0；三轮head梯度范数.60518658/.59946263/.59381205，首块gate weight0/1.5019996e-5/2.9940735e-5，attention QKV0/0/3.8973376e-9，MLP首层0/0/1.8350189e-9。受控callback验证作者CFG确实只改前三通道并复制输入前半；第四噪声通道和每路variance保持对应分支。这个wrapper硬写3，不能直接把小C2教学模型交给它并仍称四潜通道历史协议。

## 正文变更与未完成项

候选扩展到第1—4节49小节。新第2节13小节解释投影、位置、注意力、MLP、参数；第3节12小节解释时间/类别/四种条件路径/LN/广播/门控；第4节12小节给链式法则、标量三轮与实际微型模块边界。第一节仅1.3“数组在内存中的排列不同”修为“各轴的含义和读取顺序不同”，避免把view/轴转换都说成物理复制；其他第一节正文保持。来源新增4个固定timm链接，明确所选版本不是原历史lock。

后四节、六答案、Lab110 B/C/D完整设计、交互及正式整页验收仍待。此批不重新获取论文/不重跑旧A8与辅助函数5组，不把本轮12个新增检查重复加到旧计数。全书其他范围与私有备份要求保持。

# Gemma 1/2/3官方历史PyTorch实现

2026-09-20，root。固定`google/gemma_pytorch`提交`014acb7ac4563a5f77c76d7ff98f31b568c16508`，10份选定文件全部正文已读。8份配置/实现/预处理，加README和Apache2.0全文。缓存、SHA及获取时状态见`research/manifests/gemma-history-pytorch.json`；实际阅读台账另存，不将获取状态倒填。GitHub页面标记仓库2026-08-04归档，只用作此固定历史实现。

## 配置与规模：报告里的数怎样落到张量

`gemma/config.py`全文340行。Gemma1 2B每路FFN为16384、7B24576；`GemmaMLP`各有gate/up两路，再逐元素相乘。报告32768/49152是两路合计口径，不能把每一路再翻倍。Gemma2每路9216/14336/36864，与此前JAX和报告的2倍关系一致。

Gemma1 7B的残差宽3072，Q16×256=4096，由输出矩阵4096→3072接回；不能要求head_dim必等于d_model/Q头数。2B用MQA，7B用MHA。Gemma2用GQA；27B分数标度分母144，与head_dim128不同。Gemma3 27B分母168，也不同于128。

此PyTorch配置的Gemma1/2词表为256000；Gemma1报告写256128。实际meta张量计数2B为2,506,172,416、7B8,537,680,896；报告分别多262,144和393,216，恰好等于128×2048和128×3072。这是计数差异的数学对齐，未读取权重或分词文件，不自行断言额外128行具体用途。

Gemma3词表262144；1B26层32K窗口512；4B34层窗口1024；12B48层、27B62层；每6层中前5局部第6全局。固定4B配置未显式覆盖最大位置，继承8192，而报告给该尺寸128K。使用该历史入口时必须检查配置，不能将参考脚本的默认值或上限直接当发布模型的能力定义。

## 语言模块与缓存

`gemma/model.py`全文。RMSNorm实际先转float32、按eps1e-6归一化，再乘1+从0初始化的weight，最后回输入dtype；与此前JAX不能笼统说实现都自动fp32。Embedding输入乘sqrt(hidden)，词表输出绑定相同矩阵。int8分支是权重乘逐行scale后F.linear/F.embedding，不证明使用高效整数kernel。

Gemma2/3块是输入pre-norm→attention→支路post-norm→残差相加，再pre-FFN→门控GELU→post-FFN→残差相加。不是对相加后的整体归一化。QK norm在RoPE前；先缩放Q，再softcap分数，最后加mask。先压mask再softcap会把负无穷变成有限值，不是这里的顺序。

KV缓存是每层完整max_seq_len×KV头×head_dim，GQA计算临时repeat_interleave。代码没有实现只给局部层分配窗口大小缓存；理论局部缓存节约不能直接套到该generate。generate以最短prompt作prefill，后续长prompt逐token推进，结果解码时截取响应。Sampler温度None用argmax；top-p保留跨过阈值的首个token，再top-k过滤与归一化，输出logits对象在采样模式已经原地除过temperature。

## 图像输入与空间位置

`siglip_vision/config.py`、`preprocessor.py`、`siglip_vision_model.py`全文。896²图像先双线性resize，像素/255后按mean/std=.5归一化到[-1,1]；预处理没有自动convert('RGB')，调用者需提供三通道。patch14×14的Conv产生64×64=4096项；视觉主干宽1152、27层、16头×72、MLP4304，pre-LayerNorm与普通GELU两层。每个patch加可学习位置。

先完整视觉attention，末端LayerNorm之后才对空间4×4平均池化，得到16×16=256向量。不是把每16个连续序列元素直接平均，也不是用256个输入patch完成全部视觉计算。公式计数与meta参数一致，视觉主干416,866,032参数；语言接入RMSNorm和1152→d_model投影另算，不能藏进417M名义数。

`pan_and_scan.py`全文：长宽比不足1.5时单视图；否则沿长边用half-round-up选择2到4块，同时限制单块最短边至少256。步长为ceil切块宽/高，最后边界可能超过原图少量像素，PIL crop行为须另按库核对；本次未实际裁图。`gemma3_preprocessor.py`全文：多块时还保留原图，插入两条固定英文引导文字，每块独立预处理到896²。因此最多是原图+4块，每块256视觉向量，并有boi/eoi/换行等额外token。不能把“每图256”直接当任意P&S输入的总长度。

每个图像占位的特殊ID重复256次，前后另有边界token。raw batch预处理先pad到max_prompt+output_len，图像个数也pad，presence_mask区分有效图。固定代码中的注释参数有旧名字，调用接口应以真实签名为准。

`gemma3_model.py`全文。图像编码经RMS和投影后替换占位embedding；文本向量已乘sqrt(d)，视觉替换在其后。Attention mask允许同一连续图像占位块内双向，其他位置因果；局部mask再限制较早位置，保留同图块内未来视野。这是输入图像的编码条件，不能当目标文本能看未来的许可。

该历史生成路径有需单独核查的边界：最短prompt prefill与全batch图像替换数量的关系；循环更新curr_local_mask条件中写`local_mask`而该generate局部未定义；返回解码包含整个tokens而非文本类的响应截断。本次不运行完整生成、无权重，不把静态问题写成已复现的产品故障；正式实验应选择受维护路径或自写有界模块。

## README与许可正文

README区分Gemma1/2纯文本与Gemma3 1B纯文本、4/12/27B多模态，给CPU/GPU/TPU Docker入口；没有执行命令或下载模型。Tokenizer Notes的“99个”与`[0-97]`/ID范围/样例不完全一致，不能据这段推出每个保留token的精确ID。权重/分词器仍需各自模型页面，本文代码Apache2不能扩成所有模型权重同许可。

LICENSE标准Apache2.0第1–9节及附录全文读完；源码头保留Google版权。这里只缓存上游且不提交，维护探针动态抽取已读定义，无复制源实现到读者Lab。

## 实际检查范围

`research/gemma-history-code-evidence.py`已执行，JSON在同目录：9种语言配置实际meta参数数目与独立矩阵公式全部吻合，视觉416,866,032同样吻合；8×8三通道特征的真实平均池化与空间手算完全一致；RMSNorm最大差1.19e-7；两头小GQA带softcap/局部mask/RoPE的CPU结果与独立NumPy标量路径差5.97e-8；同图双向/局部mask98个布尔项逐项一致。

探针只编译已读AST定义，不导入未知分词器、加载权重、跑完整生成、GPU或速度基准。参数形状用meta设备，无大模型实际内存分配。全部局部验证不能替代模型训练/评测。

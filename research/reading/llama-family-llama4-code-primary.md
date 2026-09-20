# Llama 4：固定官方参考实现与研究边界

2026-09-20，meta-llama/llama-models `0e0b8c519242d5833d8c11bffc1232b77ad7f301`。本文件接已完整读的官方MODEL_CARD/发布博客文字；本次完整读下面8份源码（含注释/loadhook），未import整库/权重、未训练。官方未公开完整Llama4技术报告；不能给博客改名“论文全文”。

## 位置与注意力不是“所有层都RoPE”

**args.py 1—109、model.py 1—438全文：** 每第nope_layer_interval层NoPE；use_qk_norm只在RoPE层启用，且是**旋转后、无可学习weight**的RMS规范化（model213—218），不是L3视觉cross的learned norm。全局mask给NoPE，RoPE层若有chunkmask则用分块同块因果注意力；分块不是滑动最近W个词。在其余条件相同的单层，两者在边界处看到的token数明显不同。

NoPE可选推理temperature tuning：位置p从0起，Q乘 `1 + attn_scale * log(1 + floor((p+1)/floor_scale))`。default floor8192/scale0.1，小于8192边界无变，p8191开始跳到1+0.1log2；不是每层RoPE频率缩放，也不是给softmax分母增大。args若scaled开启补factor16/highfreq1，注释明确只Scout这样；边界波长恰8192触发assert，因为high==low，不是有平滑区间。真实已发布频率是否恰命中需配置/浮点核实，别扩为所有输入崩溃。

Attention实际head_dim=args.dim//n_heads；block虽声明可有args.head_dim，Attention及freq计算仍未用该覆盖值。QKV可从合并权重loadhook拆开。每层K/V按max_batch×max_seq×local_kv_heads×head_dim完整CUDA预分配，NoPE全局与chunk层一样。因而分块理论容量省内存并非该实现已经做到；repeat_interleave还加临时展开。forward支持全batch同start int，不支持不同起点张量，尽管datatype可表示后者。

**已验证的参考掩码边界：** model407—419只有seqlen>1才造mask，decode单token时local/global都None。已缓存超过一个chunk时RoPE层实际看全部旧K，和create_chunked_attention_mask的同块定义不一致。用真实AST forward捕获mask，再用标准SDPA：6个值[0,0,0,3,3,3]，Q=K=0、chunk3、位置5，decode无mask输出1.5，按原定义同块输出3。非零start3新块2token时mask2×2，K缓存5，SDPA形状失败。结论限定这份参考代码，不外推发布模型在其他引擎质量。底座顶层inference_mode，不能据此运行训练。

## 路由怎样进入专家

**moe.py 1—215、ffn.py 1—52全文：** router=xR，token维取top-k，其余score=-inf后sigmoid为0；不是softmax归一成总权重1。routed输入先乘sigmoid，再进入SwiGLU专家；输出加共享专家。令f是带SiLU的非线性，则f(gx)一般≠g f(x)。实际两标量输入例3.148311366与误写输出门3.603213970差别可见，独立math oracle一致。

代码构造[E,A,D]把全部token复制给每个expert，没选中的变零，仍对所有expert做batched matmul；无bias的SwiGLU保证零输入零输出。数学top-k稀疏不等这个教学实现实际跳过无关计算。num_local_experts直接等所有experts，用TP切中间维，不是此文件实现EP all-to-all。capacity_factor仅用于auto_scale_F时hidden_dim除(capacity+1)；forward没根据它丢token或实现expert-choice容量分配。不能照注释G=a*capacity/E便说当前是expert choice路由。

routed_in.detach()切断专家分支向input/router梯度；小CPU实际router.grad=None、input仅shared支路梯度0.25，但expert权重仍有梯度。因此只能拿该文件解释其推理函数，训练路由方式依正式公开描述；禁止把detach照搬到本书训练代码然后称已复现Llama4训练。

hidden_dim依ffn_exp、2/3、multiplier、capacity+1和multiple_of取整；这些默认不是完整发布超参。共享专家同hidden，router参数D×E。只按激活17B算全部权重驻留内存是不对的，但精确分解需要每模型配置。

## 视觉接入是early fusion

**datatypes.py 1—58、vision/embedding.py 1—210、vision/encoder.py 1—428全文：** LLMInput经图像编码产生MaskedEmbedding，投影到语言dim后替换文本序列里的指定位置，随后同一语言层处理；不同于3.2的独立cross attention支路。

encoder用Unfold raw patch→线性→末尾CLS、可学习绝对位置加二维RoPE（X/Y分别占一部分，CLS旋转关闭）、双向attention/GELU，再去CLS。这里位置X/Y从+1开始；不是语言NoPE每隔若干层，也不应把二者串在一条公式。每tile独立展开batch；cache默认max32、1024是参考编码器固定上限，参数大小来自VisionArgs，未读取权重或大分辨率运行。

embedding先在**编码后的patch表示**上pixel_shuffle：空间维按ratio减小、通道扩大，之后两层GELU MLP（第二投影后也有GELU），再语言投影。它不是Gemma4 raw patch合并，也不是Gemma3空间均值池化。方形patch网格和可整除ratio是view所需合同，函数本身没全面校验。scatter按样本tile数拆分，允许只填前n_tokens_to_fill；未跑完整图像prompt管线不声称特殊标记位置对齐通过。

**tokenizer.py 1—272全文：** O200K_PATTERN和2048保留特殊词，新header/eom/eot/python/fim/vision分隔符体系，不可沿3.0模板。源码注释基础200000、词表实际len(ranks)+2048；reasoning_thinking_start/end的注册存在不证明所有发布权重有对应推理训练能力。没有读取tokenizer.model字节表及chat_format，不能凭字段名补具体训练/FIM配方。

## 资源与完整复现缺口

没有新增“完整Llama4报告”，没有全量预训练数据/所有训练配方/生产稀疏kernel/实际训练路由全流程、未独立测长10M精度与显存。两份发布card/blog已读范围在旧台账，blog抓取日期不能代表2025-04-05逐字原版。models/sku_list.py相关L4注册82—126只有空arch_args，不能充当配置来源。后续写具体Scout/Maverick层数/维度前还应锁官方小config；本轮不绕过受限权重申请、不下载权重。

## 实际小规模检查

运行 `.venv/Scripts/python.exe -X utf8 research/reading/llama-family-code-evidence.py --output <新文件.json>`；输出默认x模式拒绝覆盖。Python3.12/Torch2.8CPU、float64路由及SDPA算术；完整保存为同名前缀json，记录脚本/源SHA。检查只覆盖选择函数与构造数据，未真实模型实例化，不是GPU速度/模型生成日志。

### 官方小配置访问结果

2026-09-20查询公开HF元数据，Scout Instruct固定 `92f3b1597a195b523d8d9e5700e57e4fbb8f20d3`、Maverick Instruct固定 `73d14711bcc77c16df3470856949c3764056b617`，两者gated=manual。未认证请求各自固定config.json返回401。公开api元数据已缓存，但没将未取得config算已读、没申请额外权限或换第三方配置充当官方。候选实验采用明确原创小维度和条件参数；正式专题若需这些未核字段，先补获官方小文件或保留未知。完整记录llama-family-hf-config-acquisition.json。

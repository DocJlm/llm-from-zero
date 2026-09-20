# Llama 3.0—3.3：固定卡与实现阅读

固定 meta-llama/llama-models `0e0b8c519242d5833d8c11bffc1232b77ad7f301`，2026-09-20。模型卡全文通过保留文本/表格的HTMLParser导出读取（原Markdown仍保留），3.2长输出截断处已补读plain119—140和vision1—10。源码只静态读，未加载权重或启动分布式。所有外链只是入口，不计通读。

## 五张完整模型卡

**3.0 models/llama3/MODEL_CARD.md（512行/全文plain216行）：** 2024-04-18，8B/70B文本输入输出，8K，全部GQA，15T+，知识截止分别2023-03/12；128K词表是概括，special额外数需源码核。人标10M+与3.1合成25M+不是同一种数据计数。7.7M H100小时是全系列，不是单卡墙钟。完整基线/指令表、许可/安全/社区/贡献名单已读；日期和英语意图不能用3.1报告回填。表中Llama2 Chat的MMLU是这份评测协议，不和旧报告直比。

**3.1 models/llama3_1/MODEL_CARD.md（977行/plain420行）：** 2024-07-23，8/70/405B，128K，八种支持语明确不含中文，但训练见过更广语言。GPU1.46M/7M/30.84M合39.3M。25M合成例与~15T预训分清；SFT/RLHF总称的具体方法依92页报告RM/RS/DPO。卡内基线部分3.0重测值与原3.0卡不同（例MMLU66.7/66.6），写版本/协议。GPQA30.4与后续3.2卡3.1列32.8有差别，不能当同协议的固定常数。3.1许可支持输出蒸馏的描述只引官方卡，不代替全面法律分析。

**3.2文字 models/llama3_2/MODEL_CARD.md（216行/plain140行）：** 当前卡包含2024-10-24量化更新，不能据此说整个3.2最早10月发布。1B实际1.23B/3B3.21B，tied embedding，BF16 128K而量化8K，up to9T。预训用3.1 8/70B logits token-level targets，剪枝后蒸馏恢复；没有给完整剪枝比例/损失系数。后训多轮SFT/RS/DPO。量化具体是block线性4bit group32权重+8bit per-token动态激活，分类/embedding8bit per-channel；QAT完整额外SFT→freeze backbone训练BF16 LoRA→最后backbone及LoRA一起DPO，不能缩写成通用NF4+一直冻底座QLoRA。SpinQuant100次/800样本，GPTQ128样本，长2048WikiText2。Vanilla PTQ只比较未发布。NIH基线96.8、1、1混合刻度可疑，保留不修。表Total833k+logits86k约919k，与正文916k不完全一致；370+460+86=916k但未含量化2.9k，故资源不自动合并。OnePlus12/ExecuTorch/ARM测TTFT64token是特定实测；脚注说prefill=1/TTFT却单位tokens/s，实际应明确prompt_token_count/预填充时间，不能照抄量纲错误。量化文件PTE大小、RSS、仅权重bytes不同。

**3.2 vision models/llama3_2/MODEL_CARD_VISION.md（160行/plain98行）：** 2024-09-25，11B实际10.6B/90B88.8B，3.1文本底座+独立视觉adapter交叉注意力，6B图文对/3M+合成指令。纯文本八语，图文英语。报告研究3-V 8/70/405按底座命名，而正式卡按总参数11/90命名，不能认为有正式405Vision。本卡无视频/语音发布声明。分阶段147k+98k+896+224、885k+885k+3072+2048 GPU小时，不能视为从零训底座全成本。表PT/IT、val/test、CoT/ANLS/relaxed acc全部读；实际vision结果与报告研究数不同，不混成一列。

**3.3 models/llama3_3/MODEL_CARD.md（145行/plain85行）：** 明确发布2024-12-06 70B Instruct；开头“pretrained and instruction tuned”描述过程，不能凭此断言单独PT权重发布。128K/八语/GQA/15T+，改进表现不等于新增公开完整训练配方。MATH指标这里sympy_intersection_score，旧卡final_em，BFCL v2也不同列。卡资源段39.3M/11390吨延续全3.1，单行却7M小时/12.9吨；数字口径矛盾，不能用12.9吨反推资源效率。安全/限制/社区正文全部读，重复通用说明记录但不冒称新实验细节。

## 3系列当前共享实现：已读两文件

**models/llama3/model.py 1—309全文：** apply_scaling（45—62）theta所产生频率按波长插值：小于2048不改，大于8192除8，中间线性混合；端点连续。此文件位置虽叫llama3，use_scaled_rope允许3.1后的行为，不全归4月3.0。旋转相邻成对复数；RMSNorm FP32求平方均值、回输入dtype后乘权。GQA每卡localKV缓存max_batch×max_seq，repeat仅临时扩头；缓存创建CPU，forward迁到xq。303行对已缓存前缀加零矩阵，修复旧L2/Code非零start_pos块mask的形状边界。训练forward使用inference_mode，没有SFT/DPO损失实现。FFN 2/3·4d再multiplier和multiple_of上取整，不能仅写8d/3。attention全float softmax后转回，输出head float32。

**models/llama3/tokenizer.py 1—209全文：** tiktoken/BPE文件经load_bpe_file另读；256个特殊词追加基础词表，本轮未下载大模型权重。reserved中已有image、eom/eot/python/step，与3.0旧源码版本需区分。regex数字每1—3位，英文缩写/Unicode字母分组不等中文单字表。默认special字面当普通文本，allowed_special显式改变协议；EOS/eom/eot分别可停止不等于全都结束整个对话。400k字及25k连续空白/非空白分片是分词器调用限制，不是context128K；极长分片可改变跨界BPE合并。encode空串/BOS/EOS处理已读；二进制词表/具体中文拆分尚未执行。

## 3系列 args / BPE / 旧3.0代码补读

当前 args.py 1—78完整：从kwargs只接受已有字段，未知字段被忽略，默认max_seq_len2048不等模型能力。3.2量化/LoRA字段存在不等当前普通Transformer已经实现对应算子；n_kv/n_heads/dim整除明确校验。tokenizer_utils.py 1—40完整：逐行base64 bytes+rank，出错只warning跳行，重复bytes覆盖；数据损坏可能改变基础词表长度，因此严格教程宜先检查完整性。

旧 meta-llama/llama3 固定 `a0940f9cf7065d45bb6675660f80d305c041a754`：README 164行正文/命令全部读（外链/头图未另读），明确已deprecated转中央仓库，推理而非训练；8B MP1/70B MP8是该checkpoint分片要求，不是所有推理引擎的硬件下限。MODEL_CARD与已读中央3.0卡做完整diff，除了尾空白只有feedback链接行不同；作为duplicate映射，不重复计独立文章。

旧 llama/model.py 1—302全文：theta500000、没有分段缩放参数、CUDA预分配、prefix hstack mask已经存在；所以3.0的prefix处理比旧L2/Code快照更完整，不把旧bug延至整个家族。旧 llama/tokenizer.py 1—229全文：256special中没有eom/image/python具体符号，仅eot/headers等；ChatFormat把body.strip后编码，每消息eot、全对话BOS、末尾assistant header；这是推理串格式，不指定训练mask。旧 llama/generation.py 1—365全文：build显式8192界、NCCL/CUDA、真实checkpoint分片、BF16否则FP16；当前生成token先写到tokens，再算logprob（192—199），修复旧L2/Code的PAD顺序问题。min_prompt_len==total_len分支仍把同位tokens作target，没有next-token偏移，不能拿该分支作PPL评测器。top-p累计减当前>p意味着保留跨阈值词，EOS/eot截断，多轮完整stop条件不等所有样本停止后不再计算。无训练代码。未实际加载模型运行；局部边界源码足够，没把静态观察写实测。

## 3.2视觉核心 models/llama3/multimodal/model.py 1—1429全文

1—370：读所有imports、collective封装、LayerNorm、patch Unfold+列投影、图像GELU FFN、SDPA、tanh门控transformer及VisionEncoder构造。图像attention并行>16有qkvo复制并输出除复制数，不能仅用头数/MP推算。图像FFN有bias，语言SwiGLU没bias；两者勿混。314—317的中间表征在该层运算**之前**抓取。

371—750：loadhook位置插值、class token前置、tile/patch位置融合、padding到8、初始32层及额外global8层、五个中间表征与最终表示拼接。模型实际把所有tile展开一条序列，mask逻辑另核；不能只因名local/global称前32层各tile独立。语言自注意力有全长max_seq缓存，并对全部已分配位置SDPA，靠二维mask缓存遮未来；不是paged/cache按实际长度分配。position_ids支持选择位置而不是一个start_pos。FFN和pre-norm残差完整读。

751—1110：TilePositionEmbedding按二维tile位置加tanh权；交叉注意力Q来自文本，KV来自图像投影，Q/K按每head RMSNorm，无RoPE。889—907在**缓存前repeat_interleave**，实际图像KV缓存是query头数，不能按原始GQA KV头数直接核算。全行无可见图像时attention/FFN输出门明确归零。交叉block本身有attention+FFN两条独立tanh门，初始零时不扰动底座。Vision输出维1280×(5+1)=7680，再投到语言dim；中间索引字符串3,7,15,23,30但上述循环取层前状态，不能只按索引加1就断言等价报告“4/8/16/24/31层输出”。

1111—1429：fusion_schedule倒序等距取层再反转，如32文本层8交叉得3,7,...31；forward是先交叉block后该text self-attention，而非插入后者内部。独立learnable8个embedding经mask混合原词表；常量INFERENCE_IMAGE_TOKEN_ID128010和当前tokenizer `<|image|>`基础+11不同，常量本文件未用，不能随意教读者输入128010充当图像。max_seq×max_seq bool因果mask常驻，128K时该项自身就是16GiB（128*1024按二进制解释）；这不代表其他引擎一定分配该项。图像batch裁块、aspect_ratio、padding、按文本范围授予图像可见性；_pad_masks会原地改mask_elem的end值，调用方若复用应知道。tokenizer特殊image到新embedding映射的调用链尚未全文读，不假造已验证整个输入管线。

## 视觉helper三文件完整阅读

encoder_utils.py 1—174：局部/全局二维双线性插值独立保留CLS；build_encoder_attention_mask计算paddingindicator外积，因此仅padding-query到padding-key被设负极值，**真实query到padding-key仍可见**，不能照docstring说所有padding被忽略。expand函数8-(T%8)在T已经8倍数仍添8，条件分支num_pad==0实际不可达；通常patch+CLS577本来要添7，但普遍输入边界应说明。utils.py 1—20：所谓negative_inf其实finfo.min，非IEEE负无穷，因此全行mask乘0不会自动产生inf×0的NaN。image_transform.py 1—405全文：枚举不超过max_chunks的矩形画布，按缩放率/面积选、等比例resize、黑色pad、标准化再切块；宽高参数有docstring与实现命名对调风险、示例max5列的是max4集合；用实际函数而非照抄例图。黑色pad经均值方差标准化后不是0向量，与后加token pad再经embedding/attention行为又不同。没有下载图片或运行真实视觉权重。

上述padding与8倍数边界已用只抽已读函数的CPU测试实算，见llama-family-code-evidence.py/json；padding可见性是这份源码事实，未证明真实权重质量影响。

## 尚未阅读全文的关联文件

后续补读了当前chat_format/generation（下一节）；量化loader、checkpoint重分片与tool_utils依赖未通读，完整量化/工具解析仍是后续范围；当前小模型卡讲tied embedding但普通shared Transformer为独立head，不能拿当前普通类自动声称已跑3.2 tied模型。sku_list.py只读1—128、608—637、769—792（完整相关函数），声明partial。3.3仅Instruct被注册，1B/3B架构参数与3.0共享词表128256明确；L4 arch_args为空，不能由这个注册器推出未填配置值。

## 当前中央输入/生成协议补齐

models/llama3/generation.py 1—370全文：build支持CUDA/XPU/其他Gloo，checkpoint可重新分片；普通类与vision类按vision_chunk_size分流，量化loader为外部未读边界。没有在本文件发现给3.2普通模型head做权重共享的语句，具体checkpoint加载/转换仍需另核。max_gen_len为0会改成max_seq-1，而非不生成；prompt>=max直接return。echo在前向前就yield初始化的logprobs0，不能把它当prompt似然。生成token先写后NLL，target是tokens切片view；视觉target置0会改底层token数组，且即使logprobs=False也做，未检查完整多模态权重上的影响。

models/llama3/chat_format.py 1—273全文：工具role映成ipython，python_tag、assistant stop_reason选择eom/eot；RAG context被拼到user末尾。图像打开为RGB，模型输入把tokenizer的image符号明确映到**128256**，对应视觉类的独立learnable embedding；128010旧未用常量无需成为教学ID。create_vision_mask单图用[start,-1]，多图用到下图位置、最后到len(tokens)，相邻图反向扩展范围。因多图末end是prompt长度，和“all subsequent text”注释在继续生成场景是否完全一致需实际完整路径验证；本轮只作静态疑点，不声称所有多图任务失败。ToolUtils具体解析未读，不拓展成完整Agent框架调查。

本轮所有source/局部观测与训练概念应分别引用；这些参考生成器不提供监督训练loss_mask，不用函数名替代论文训练方法。

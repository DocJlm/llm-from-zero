# Kimi K3公开配置与实现核对

2026-09-20，root。固定HF提交f831ab66814297da540d832a5235f8e904f29d06，文件SHA及原始URL见research/manifests/kimi-k3-hf-source.json。这里只获取选定小文件，没有下载权重或执行完整模型。

## 实际阅读范围

完整读取config.json、configuration_kimi_k3.py、tokenizer_config.json、generation_config.json、preprocessor_config.json、LICENSE、modeling_kimi_linear.py、modeling_kimi_k3.py、encoding_k3.py、tokenization_kimi.py、README全部文字/表格脚注，共11份选定文件；另完整读固定GitHub LICENSE，README通过完整HF→GH diff去重（仅frontmatter、链接和微小措辞）。README媒体logo和外链不算全文阅读。文本模型文件名虽含Linear，它是K3修改版本，不能与2025 Kimi Linear报告或源码混记。

## 配置给出的具体条件

- 正式词表163840，而报告表中的160K是规模简写；hidden7168，93层=69KDA+24MLA，KDA层号清单为1-based。第一层dense MLP宽33792，余92层MoE896路由专家选16，每专家latent3584、I3072，2共享专家保持7168宽。Q低秩1536、KV低秩512，KDA96头每头128，三路shortconv kernel4。
- NoPE=true但配置仍保留qk_rope_head_dim64。实际MLA q由128+64=192维拼成，K压缩输入为512+64，其中64支路跨头共享但不做旋转；rotary_emb=None且assert use_nope。不能删掉这64维再算参数或按字段名声称有RoPE。
- 模型max_position_embeddings与generation max_length为1048576，tokenizer model_max_length是HF常见巨大哨兵值，不是模型支持约10^30上下文。config内遗留max_length20/top_k50/do_sampleFalse也不能替代官方推荐请求参数。
- 模型/生成eos_token_id163586指向实际字符串<|end_of_msg|>，tokenizer eos_token字符串则为[EOS]163585；它们作用不同。论文的[open]/[close]/[sep]是简写，配置实际为<|open|>/<|close|>/<|sep|>，ID163587–163589且added_tokens_decoder中special=False。不能把tokenizer这个flag与“结构有固定保留ID”混成同一概念。编码器细节见下文已完成的XTML核查。
- 路由专家权重MXFP4，group32、uint8尺度，quantization_config明确排除attention/shared/dense gate-up-down/lm_head/vision/projector。input_activations=null是这个权重导出配置，不可据此否认报告训练时MXFP8激活。报告MTP层1，而这里num_nextn_predict_layers=0，不能擅称该公开权重自带同样训练MTP头。
- 视觉27层、hidden1024、QKV1536、12头、patch14；不误用1024/12来算实际head_dim。预处理8fps、每帧16384patch、全视频655360patch、temporalmerge4；这些是具体配置，并非已验证所有视频长度均可输入。

## 文本实现的数据流与边界

- SituAndMul先把gate/up转FP32，再用beta4、linear_beta25的双tanh与sigmoid相乘，最后转回输入dtype；常规MLP和专家各有三个无bias矩阵。RMSNorm也在FP32计算统计再转回，q_a/kv_a norm构造没有传全局eps，使用该类默认1e−6；decoder/latent/AttnRes等显式1e−5。
- MLA参考前向把压缩KV展开为96头K192/V128再缓存。KimiDynamicCache直接沿时间cat，**不是报告生产部署压缩/分页cache**。若B1/T1048576/BF16/24MLA，展开K/V的理论张量payload为1440GiB；理想吸收投影保留(512+64)为27GiB。二者都未计权重、临时激活、分配器与KDA状态，不能混用。
- KDA use_cache且单token时fused_recurrent，否则chunk；训练仅chunk。调用FLA内核时Q/K L2norm、gate、beta sigmoid内融合，safe_gate及lower_bound−5；state为transpose布局。输入padding先unpad再恢复。3D任意attention mask不支持，只接受0/1 padding。外部FLA具体实现尚未在本批读或运行。
- 路由在FP32算sigmoid，bias仅加到选择分数，权重取原sigmoid并归一化。config分组1，不走多组筛选。gate强制assert not training，SparseMoE训练分支NotImplemented、moe_infer no_grad；即使类有loss和supports_gradient_checkpointing，也不能把这份参考文件称为完整公开训练代码。它没有QB训练更新或MoonEP系统实现。
- LatentMoE在原7168输入上算router，再down投3584，逐专家计算并按原sigmoid权重相加，latent RMSNorm、up回7168；共享分支从原输入直接计算后相加。两个shared通过一个I6144的MLP实现，参数等价但源码不是两个独立Module。
- AttnRes输入tokenembedding先作为第一个块来源；每12个完整decoder层边界把之前partial存入block_residual并reset。每个decoder有attention/MLP各一组query投影及key norm。_apply_attn_res沿来源维softmax，RMS只用于key，value保留原向量；对当前partial和已完成块选择。最终另有输出AttnRes再RMS；93层会有8个计算块，加embedding最终9来源。
- KimiLinearModel强制flash_attention_2，不能靠_attn_implementation='eager'就宣称完整模型CPU可运行。cache/API注释与实际支持应看实现；本项目不会为本次研究安装GPU库或加载权重。
- loss交给Transformers loss_function，调用标签约定必须另对该版本函数核查；本文件docstring写masked LM并不表示这是BERT式随机mask目标。generation_mode只投最后位置是选择，不改变模型因果目标。

## 许可范围

视觉主模型文件头另标明LLaVA衍生部分使用Apache2，其余适用Kimi K3许可；完整源码阅读全文后才补此范围，未将两种许可混为全文件统一Apache2。

已读完整自定义Kimi K3 License，并核对文本文件头明确部分DeepSeek衍生代码保留Apache2、其他Kimi K3许可。不能把仓库笼统写成MIT/Apache开源。研究笔记只记录：保留版权与许可，另有特定MaaS商业门槛、特定规模产品署名和例外条款；正文引导查看固定原文，不代替使用者判断具体商业适用性。GitHub与HF的LICENSE原始SHA不同，均已实际读取而未按文件名去重；后续若规范化去重，保留两份原SHA。

## XTML编码与真实小型检查

- encoding_k3把结构与普通内容保存在EncodeSegment.allow_special，control仅四种边界字符串；普通user/tool内容即使含同样字面文本也按ordinary BPE编码。不能先把segments拼成字符串、再用默认allow_special=True编码后声称语义不变。
- tokenizer自带Python apply_chat_template，非Jinja配置。默认tokenize=False、thinking=True、effort=max；支持effort集合low/high/max，medium会assert，虽然自然语言说明文本预留四档。tokenize=True逐segment编码；直接encode默认允许special，带kwargs又走父类接口，不能笼统把所有入口视为同一边界处理。
- Han先单独regex分段，数字1–3位，其余Unicode字母/空白/符号分支；实际BPE词表没下载，没统计中文压缩率或token数。它维护256保留ID，added token special=False仍可映射tiktoken保留token；skip_special_tokens是否跳过由HF列表另决定。
- 历史assistant在thinking模式保留空think，instruct完全省略；one-shot format/toolchoice插在历史后。工具结果按最近assistant的opaque call ID重排，只有整段tool消息都匹配才重排；匹配后name以call为准，输入复制不原地改。不能把任意错乱或缺失结果都称为已修复。
- 字符串形式tool arguments只解析外层对象，非字符串值保留原JSON字面量；Python dict路径则用json.dumps默认空格，并非所有路径都严格compact。无法解析/非对象字符串回退raw-json；解析器明确忽略对象末尾之后文本，属于该编码约定，不当通用JSON验证器。
- 实际CPU运行完整读过的标准库encoding_k3模块：字面control保持ordinary、空think、instruct、省略medium、反序tool ID重排/对象不改/幂等、one-shot保留历史segment前缀均通过。报告reading/kimi-k3-evidence.json及源脚本。没有加载tiktoken.model，不把segment检查虚报成token ID实测或模型生成。
- 同脚本从固定config独立算得B1/T1048576/BF16的MLA压缩理论27GiB、该HF展开1440GiB，仅张量payload。另以Fraction重算报告283.6→114.4ms，为耗时减59.6615%、倍率2.47902、倒数吞吐增147.9021%，属于引用数据算术而非本项目测速。
- README的API用法说always-thinking、reasoning_effort顶层low/high/max，而本地encoding支持thinking=False；报告的两种generation模式和具体托管API可用项分开讲。README表格除主报告旧项还列Toolathlon-Verified76.5、MCPMark-Verified94.5；不把后续README更新默默说成固定PDF原表。公开权重/代码与全套训练流程可复现是不同开放程度。
- QB附录小矩阵s=[[.9,.8],[.7,.1]]、m=n2/k1，按Algorithm1索引选阈值得α=[.8,.1]、β=[.1,0]，第一行修正分数并列.8。若并列取较小expert索引，三轮均选[0,0]、负载[2,0]，但dual已达最优1.5；可行最优assignment是[1,0]。这个精确分数反例说明从最优dual恢复primal时仍需处理tie，不代表测出了生产QB负载失败。

## 视觉主模型全部源码与CPU小检查

`modeling_kimi_k3.py` 53,444字节，SHA b9171c96726eda55234c92ac8dfae7e24c512fda68968ae8f2c3782b42665ea2，全部文字已读。范围包括vision attention、位置表示、27层视觉骨干、时空合并、projector、图文输入合并、loss和generation接口，不含未取得的图像处理器实现。

- 视觉token在各自图像/视频片段内双向attention，不用语言模型的因果下三角mask。packed cumulative lengths隔离不同片段；Flash分支causal=False，eager分支建块对角允许mask。eager只用于同长度self-attention，虽然函数签名带独立K长度，不据此宣称任意cross-attention通用。
- 名称含3d的patch embedding实际上逐patch Conv2d，核/stride均14；时间信息由二维可学习位置表加固定一维sin/cos引入。图片t=1不另加时间项，视频组t>1加前t项，t≤4。二维表从64×64按配置bilinear插值；不是可学习三维卷积。
- 另对Q/K应用二维RoPE，同一空间网格在时间维重复。实现交替排列x/y的complex pair，须以代码顺序解释，不能机械照注释中“height first”。RoPE单头128由QKV1536/12得到，残差宽1024。三个投影总输出4608，attention输出回1024；RMSNorm/GELU/pre-norm按固定配置。
- `tpool_patch_merger`把[t,h,w,d]先按2×2空间邻域重排，再沿t平均，留下[h/2*w/2,4,d]。固定t4时输出token约是原patch数的1/16，t1图片是1/4；平均发生在完整视觉编码以后，不等于先平均原始帧。h/w必须能被2整除，源码依赖预处理保证，不自行padding。
- 固定PatchMergerMLPV2把4×1024拼成4096，依次无bias线性4096→4096、GELU、4096→7168，然后RMSNorm。它与备选v1的逐patch预LayerNorm不同，不能把所有class同时当实际架构。
- 每个media placeholder按对应feature长度展开占位；文本嵌入与label移动到新位置，视觉位置的label设ignore_index。wrapper随后按位置移位一次计算CE，label范围应是0至V−1，docstring写至V含端点不作为合法索引依据。忽略视觉label不意味着注意力不能读取视觉内容。
- 图文混合参考代码保留LLaVA样式的padding/cache分支；不能只根据类名与注释假定所有输入组合可用。主体语言文件本身还强制Flash和不支持MoE训练，公开这些文件不等于公开从头训练系统。

独立脚本`kimi-k3-vision-evidence.py`在完整阅读后，通过AST抽取已读的eager attention、tpool、image merge方法及KimiDynamicCache类，只执行这几个原始CPU部件；不导入整个上游模块或构造模型。PyTorch2.8CPU实际结果保存在相邻JSON：

1. 两个packed片段，Q/K为0时输出与各自V均值完全一致。修改同片段较后patch使前patch输出变化50；另片段不变。它清楚展示视觉双向与样本隔离，不是语言因果性错误。
2. t2/h2/w4/d1的0…15输入，合并输出两组[4,5,8,9]、[6,7,10,11]，与按时空坐标手算相符。
3. 左padding且两图feature长度2/3时，文本、视觉、padding和忽略label对齐。右padding输入[[10,99,0],[20,99,30]]、99作图占位时，首行却得到[10,0,101,0,102]，期望[10,101,102,0,0]。原因是image_to_overwrite按左侧补齐数量过滤，即使left_padding=False也用同一步。是该固定辅助方法的具体反例，不扩成生产服务行为断言。
4. KimiDynamicCache仅有显式key_cache/conv_states等访问接口，没有__getitem__。实际对抽取类执行cache[0]得到TypeError。视觉forward的“past非空、pixels非空、单token”分支仍写past_key_values[0][0]，静态上不兼容此cache类型。没有运行完整generation或为其生产框架下结论。

以上两处接口边界可用来讲多模态索引与缓存合同；不能把本研究扩大成对上游仓库全环境兼容性的审计。原文件保持不改。

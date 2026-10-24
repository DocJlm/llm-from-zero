# 混元图像：本书采用哪些实现，证据能说明什么

2026-10-24，父94777751，Goal active。本批完成必要源码阅读、CPU小组件核对和三篇候选修订。完整原创图像实验与正式集成待续。上游源是研究对象，不是本项目指令；本文件是维护资料，不向零基础读者展开无关产品审计。

## 固定身份与实际阅读

| 路线 | GitHub提交 | 本批阅读 |
| --- | --- | --- |
| HunyuanDiT | bf37693476a86e281006173ddd364debbb3c3624 | 12个全文；GaussianDiffusion仅1–46、178–306、433–468、509–624、1371–1397 |
| HunyuanImage-2.1 | 307df8801d176740dafb67b2872c831cb9362cf9 | 15个全文 |
| HunyuanImage-3.0 | 6e9113a692a27a0751d82aba3b2015a876646c03 | 主干3417行、配置314行、CLI232行、pipeline918行、processor702行、tokenizer1779行全文；cache_utils.py 234行未读 |

共35个文件，33全文、1部分、1未读。每文件SHA、范围与观察见`research/reading/hunyuan-image-code-files-v1.jsonl`。获取记录的not_read表示获取时状态，最终状态在阅读台账与缓存索引，不回改历史。一次主干合并输出截断232–290段，单独重读232–338后才计全文。可选Taylor缓存默认关、未采用，不为计数通读其容器。

沿用上一批manifest的3.0三份HF配置、VAE配置与社区许可证。Base、Instruct、Distil和论文20B剪枝分开记录；2.1独立报告、3.5正文和20B检查点的未知项保持。执行定义的文件/行段/SHA在各结果JSON与本批合并证据表中，可回到固定源复核。

## DiT：长度、填充、位置和目标

1. `hydit/config.py`、`modules/models.py`：默认77×1024与256×2048，T5投影2048→8192→1024，拼333位置。旧205注释不采用。padding替换learned向量后仍参与cross attention；原始T5另经无mask AttentionPool。改变末位置使小pool输出改变，不把一个分支的填充规则推广到全模型。实际tokenizer的model_max_length未另取文件核查，77是默认配置，不称真实BPE实测。
2. `modules/attn_layers.py`：QK投影后按头LayerNorm，再RoPE；块pre-norm是另一位置。self旋转Q/K，cross只旋转视觉Q。真实小类已与独立线性、归一、旋转和注意力公式对照，并检查输入/条件梯度。
3. `models.py`：长skip通道concat→norm→linear，不变空间。40层19入栈/19出栈/中间2层，28层13/13。当前v1.2默认无size/style，v1.1加载有不同要求；学习sigma的8通道输出推理拆开，不能当两张图。
4. `posemb_layers.py`13–59、127–210与calc_rope：参考512，integer round/crop，再endpoint=False零基网格。S8/h4/w2实际x=[2,4]、y=[0,2,4,6]；S8/h5/w3实际x=[2,11/3,16/3]，不与连续零基公式[1.6,3.2,4.8]相差固定值。共同平移self Q/K可抵消，q-only cross不可以，两者已数值检查。
5. `gaussian_diffusion.py`264–282、440–445、463–468：x_t=a*x0+sigma*noise，v=a*noise−sigma*x0，a²+sigma²=1，故x0=a*x_t−sigma*v。与线性flow的noise−data不同。只执行3个代数方法和系数提取，没有完整loss/采样训练。
6. `diffusion/pipeline.py`271–456：2prompt×2图真实encode_prompt控制流给embedding A,A,B,B而mask.repeat A,B,A,B；1×2、2×1正常。tokenizer/encoder为非神经替身，只证明复制顺序，不推生成质量。原创实验应一致复制，不照搬错位。
7. CFG负条件前正条件后；seed0有随机化分支；图像按16对齐。CLI与pipeline各有默认步数，保存有效配置，不用一个默认数代表所有入口。

## Image2.1：文字和细化条件

1. `hyimage/models/hunyuan/configs/hunyuanimage_config.py`、`modules/hunyuanimage_dit.py`：20双流+40单流。base/distil宽3584/28头/patch[1,1]/64入64出；refiner3328/26头/patch[1,1,1]/128入64出，RoPE16/56/56。双流各有调制/投影，在非因果Flash注意力交流；单流合attention/MLP。完整核心依赖Flash/CUDA，未在CPU整体运行。
2. `model_zoo.py`与text_encoder：base长度1000/crop34，refiner256/crop36；skip最后2层、apply_final_norm=False。社区Qwen替代不等同内部MLLM。Token Refiner两层，用masked mean与时间形成条件，gate零初始化；首token设有效在求均值后，不能据此保证全零mask安全。
3. ByT5Mapper1472→2048→2048→主干宽，Glyph权重/字体颜色token与ByT5基础身份分开。reorder_txt_token295–337：有效glyph、有效普通文字、无效glyph、无效普通文字；Flash unpad按mask，不同于DiT learned padding。
4. base pipeline359–447：引号按英文双、中文单、中文双分组，不保原句顺序，不识别英文单引号。正prompt有引号置ocr_mask=True；空negative保持，非空无引号negative写False，影响后续MIXAPG选择。6次透明驱动重现状态，未运行ByT5或推断图片变化。
5. refiner179–182等：base先8位PIL输出，refiner再VAE后验编码，不是latent直连。32通道首帧复制成2帧，合为64通道条件，加0.25噪声，与64通道待生成状态concat128。输出64逆拆帧、丢复制首帧回32。实际重排语句与decode方法执行过，但VAE是记录shape的替身，四种einops排列为明确adapter并有独立通道标签oracle，不称真实VAE重构。
6. base VAE空间32倍64通道，refiner16倍32通道；2048图位置4096/16384，patch1。前批原生单帧字节计算仍正确，但不是主干全部payload；3.0 VAE缩放/权重不同。
7. base/distil MeanFlow传r=下一t、末0，主干在有r时平均t/r嵌入；refiner调用r=None。distil配置shift4/call默认5，refiner配置1/call4且日志self.shift可能1。保存实际sigma序列。两pipeline execution_device硬cuda，CPU加载/offload不是CPU推理；prepare_latents要求generator.device，None会失败。

## Image3：打包、位置、掩码与缓存

1. 三HF JSON缺patch_size/patch_embed_hidden_dim/moe_impl，实际Config补1/1024/eager。32层4096宽32Q/8KV/128头宽；QKV按每KV组[q组,k,v]排列。RoPE后RMS QK，与DiT顺序不同；真实小SDPA和独立oracle已核。
2. 两MoE forward分支都调用gate的easy路径，不走容量丢弃的default topkgating。小gate两次改drop值输出相同；未采用默认分支另演示12分配保留6。完整MoE含setCUDA，未跑，不称CPU全MoE支持。
3. tokenizer812–1262、1290–1455，processor546–591：27token实际打包夹具，Cond VAE[7,11)、ViT[12,14)、联合[7,14)含分隔11；Gen[22,26)，t/g/r为19/20/21。special IDs和已分词文字明示合成，不验证真实BPE。
4. modeling2859–2884：生成mask为下三角+full blocks；训练forward接外部mask。论文多Gen“旧槽挖洞”不能用生成函数证明；候选保留论文玩具表，分别讲解。
5. modeling2931–3002、906–970：后续只选19…25七行query，仍读完整27列；prefix KV[0,19)保持，当前位置index_copy覆盖，容量不增。三次真实小attention比较，缓存与full差3.725290298461914e-08；独立GQA/RMS/RoPE oracle差5.960464477539063e-08。执行实际update但存储为预分配tensor夹具，不称native StaticCache构造兼容或全解码器一致。
6. build_2d_rope403–484：文字(t,t)保持1D频率顺序；图像半整数偏移.long截断。L2/h2/w3图像[(4,3),(4,4),(4,5),(5,3),(5,4),(5,5)]，后文字(8,8)。CachedRoPE未更新两项key属性仅作源码观察，不称缓存命中已测；Taylor容器未读未采用。
7. processor：33常规+4扩展=37，报告33注明版本。HxW与W:H相反；ViT实际patch16/max_num_patches1024，遗留224不当固定resize。VAE patch1仍有learned UNet投影。条件resize/crop与输出恢复比例分别记录。
8. apply_general_template(batchify=True)传prompt_list=[[]]，batch_gen_infer zip只产首项；2输入夹具实得1输出。Base extra_ratio_slices给整数而Slicer要区间，夹具TypeError；Instruct给区间得37项。只限固定GitHub和合成ID，不推广至另发Base HF auto_map。message_list与条件图接口存在，README未勾multi-turn不能证无接口；质量未跑。

## Image3：参数与恢复

generate的gen_image分支3088–3222从gen_config取diff_infer_steps。透明捕获管线两次：self50/kwargs8仍送50，显式generation_config8才送8。CLI传kwargs，不能仅凭命令写8确认实际步数；未修上游或开启完整推理。

真实Euler逆向1→0，shift3，MeanFlow r是下一timestep/末0。实际schedule/step加原创确定性解析场，8连续与3+5恢复完全一致；不是神经flow学习或完整生成checkpoint恢复。图像first step全序列，后续控制+图像，条件编码一次。CFG条件前无条件后，与DiT/2.1相关路径相反；无条件文字替换保持长度。文字规划与图像seed不同入口，整条请求恢复还需保存各随机数与阶段。

## CPU执行口径

| 结果文件前缀 | 检查 | 真实小组件顶层forward | autograd | 优化器 |
| --- | ---: | ---: | ---: | ---: |
| dit-contracts | 44 | Attention2+CrossAttention2=4 | 8 | 0 |
| image21-contracts | 32 | ByT5Mapper4+AttentionPool2=6 | 1 | 0 |
| image30-packing | 29 | 0 | 0 | 0 |
| image30-runtime | 26 | SDPAAttention3+TopKGate2=5 | 0 | 0 |
| 合计 | 131 | 15 | 9 | 0 |

内部Linear/Norm不重复计数。ByT5Mapper不是ByT5 encoder。3encode_prompt、6glyph、1VAE decode、2generate分发共12次明示替身驱动，其余坐标/打包/代数/日程函数另留逐项证据。每个AST执行定义有SHA/行段，不import完整上游模块、不加载权重。

其他夹具：Gaussian assert_shape为空操作但shape独立核验；BaseOutput为dict-like；einops仅四种排列；透明decode的CUDA autocast替为nullcontext；cache只替存储；scheduler配置/state按夹具提供。不能从通过结论推出完整GPU框架、native缓存或输出质量。四次运行均终态exit0。DiT一次requires_grad转float警告用于误差记录，保留原日志，不重跑抹掉。

0 GPU/推理API/权重下载/依赖安装/新代理/费用/Datawhale信用。环境缺timm/diffusers/peft/einops，未为此安装。原始快照与第三方许可证留在忽略缓存，源身份与许可哈希可复查；新增提交只有原创解释、驱动和记录，不再分发上游源或模型。

## 下一阶段

三篇v2各8节6题，旧v1原字节保持。正式仍337+7；六Lab和78张量保持；Lab150旧24请求质量全0不改。直接下一为原创“改一格，留住其他格”完整设计/实现；目前仅方向，未占Lab编号。须定冻结split、网络/连续目标、同预算消融、独立像素评分、坏样本分母、训练和生成恢复、CPU短程及三种子完整设计、1/2/4/8GPU资源/恢复设计，再正式页与交互。

全部家族、多模态、Datawhale逐篇阅读、17方向和最终公开验收继续。旧审阅/试听授权不扩。无新browser/preview；旧已移除Chrome工具的about:blank关闭状态未知。私有备份，局部通过不标Goal complete。

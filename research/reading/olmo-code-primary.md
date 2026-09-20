# OLMo 1/2 固定源码与配置核对

2026-09-20，root。固定 `allenai/OLMo@090253dac6688f2532509daa7aa2eb5fae50e956`；这不是每个历史训练任务的运行提交。下载清单在 `research/manifests/olmo-code*.json`，实际阅读范围逐文件见 `olmo-code-reading.jsonl`。没有执行上游训练、安装其依赖、读取私有记录、下载模型权重或使用示例凭据。配置正文的大量数据路径/评测列表尚未逐行阅读，不能把解析 YAML 计作全文。

## 模型不是一张架构表

README全文说明原仓库已不再活跃维护，32B及以后转向 OLMo-core。OLMo2 1B实际发布说明列三条50B退火分支，最终选seed42；论文所写单次50B路径与所有试验消耗应分别记。7B阶段1 step928646约3896B tokens；13B596057约5001B；1B1907359约4001B。README旧量化API不作为今天安装教程。LICENSE全文为Apache2.0，若复用代码须保留来源与所需声明；目前仅阅读，未复制实现到原创Lab。

`model.py`1878行与`config.py`1365行全文：OLMo1的non-affine LayerNorm与OLMo2 RMSNorm不同；RMSNorm先升FP32计算平方均值/rsqrt，回输入dtype后乘gain，reset时gain=1、bias=0。初始化函数的normal/truncated-normal只适用相应权重，不能说所有参数均随机正态初始化。

**Q/K归一化先于拆头**：对Q整段投影维度、K整段KV投影维度做RMSNorm，再reshape为各头。7B MHA两者都是4096维。不能直接改画为每个128维头分别归一化。`norm_after`将Attention输出归一化再残差相加，接着对更新后的x做MLP、归一化、相加；支持报告页15而非页5式2中MLP旧x的写法。SwiGLU用一段合并投影切为两半，实际`F.silu(gate)*x`；配置22016是两支合计，单支11008。

该版本`present=(k,v)`记录在QKnorm之后、RoPE之前。续写时拼接尚未旋转的历史K，再按全部位置旋转；不能把它错判成重复旋转已旋转K。Lab43使用旋转后缓存，契约不同，均可正确。外层forward构造含过去位置的因果mask，block取最后query行，避免缓存时非方阵SDPA的对齐歧义。dropout只在training启用。布尔bias的允许位置加1、屏蔽位置使用dtype最小有限值；允许项的共同平移不改变softmax，但全屏蔽行不能当概率全零。

旧`OLMoLlamaBlock`只是历史实现：只有MQA开关相关单独投影路径，不能替代现代Llama GQA源码。发布配置用sequential。block_group下hidden_states可能是组边界，非每层。输出词表维度是embedding_size（如50304/100352），不一定等于tokenizer词表。`num_fwd_flops`排除embedding参数的算法，在tied head仍需全词表dense投影时会少算；它是日志估计，不是精确资源公式。加载checkpoint的兼容代码含norm拆分/clone及block分组键映射，不能以`strict=False`代替模型/优化器状态转换。

## 数据顺序与分词器也是模型的一部分

`tokenizer.py`全文：backend禁用自身truncation，包装器截断时为EOS留位、没有EOS才追加。词表数量检查无法发现预分词、merge顺序或同数目ID映射变化。`add_special_tokens=False`仅跳过包装器补EOS，调用backend时没有同名显式参数，不能泛化为任何后处理器均被关闭。固定dolma2 JSON当前post_processor为null。

固定 `allenai_dolma2.json`只读完整配置与22个added_tokens、模型控制字段，**未逐项读100278词表与100000 merges**。预分词为Sequence：先Split（完整regex包含大小写不敏感英文缩写、字母、1–3位数字、标点与空白），再ByteLevel(add_prefix_space=false,use_regex=false)；normalizer/post_processor均null。decoder的use_regex=true不代表encoder也true。EOS100257、PAD100277。它补齐报告图17被截断的基座regex；尚未获取Preview错误版本，不能声称完整新旧字节对照已完成。

`iterable_dataset.py`全文：PCG64(seed+epoch)生成全局顺序，drop_last截断/否则补前缀至world_size整除；先max_examples、再global start_index、最后rank stride。worker按完整device batch分配，保持轮转顺序。global_indices.npy实际是raw memmap，不能仅看后缀就np.load。数据文件顺序、长度、dtype、batch/rank等同样影响重放；只存随机种子不够。注释的start_index batch对齐没有相应运行时assert，不能写已有保证。

`memmap_dataset.py`全文：每个文件单独按chunk_size取整并丢尾，不是先拼所有文件再切；读取时不补EOS。异步获取大小后仍按原路径顺序建offsets。label mask文件只检查完整chunk数相同，非逐字节长度全相等。metadata深拷贝，序列filter产生instance_mask；`__add__`不保留所有label/filter/doc配置，不能当通用无损拼接。`data/__init__.py`全文：datasets标签排序、每个标签内文件列表顺序保留，paths和datasets互斥；构造loader不等于恢复游标。

`data/util.py`130行、collator174行全文：周期检测考察period1–13的重复结构（阈值32次在配置），不是“重复32-gram去重”；周期函数补PAD行并检查遮挡。doc_lens以EOS和首尾哨兵推长度，当前实现有非空/CPU假定。collator按字段存在情况收集，不能混用部分样本有mask、部分无mask却假定全批自动补齐；left/right pad、false label mask、0 doc length各自语义不同。

## 训练循环：日志中的loss到底是什么

`olmo/train.py`1396行、`scripts/train.py`436行、`olmo/optim.py`1040行均全文。标签先按label/attention/instance mask写−100，再去首位置；logits去末位置。训练用loss sum除整批输入token数BT，**不是除有效标签数，也不是B(T−1)**。因此屏蔽更多样本会改变有效梯度权重；训练日志不能直接解释成通常的有效目标均值困惑度。eval未归约loss再逐序列mean，仍需要理解屏蔽项的分母。

当前固定Trainer到loss_fn的调用未传`auxiliary_loss_multiplier`；默认loss函数参数为1e−4。配置虽写1e−5，本调用链没有绑定它。scripts/train没有另外注入loss_fn。**这里只能证明该提交的代码路径，不能反推所有已发布权重实际用了哪个λ**；报告表与正文差异仍需运行提交记录。

为理解返回值额外全文读FlashAttention v2.5.9.post1固定318行（commit e2e4333c…）。该API第一返回值已含z-loss，第二返回值仅供日志、不可微；OLMo包装器再次相加会重复计入显示值，但不会使其梯度翻倍。即使compute_z_loss=false，传入的非零scale仍影响第一值。这是固定代码静态结论；没有运行Triton/GPU，也不据此解释论文全部稳定性差异。

普通CE实现的z-loss：mean分支乘有效mask后除总行数，与CE mean除有效行数不同；none分支没有屏蔽z-loss。实际训练sum分支已屏蔽，但拓展例子必须明确这些分支区别。

Trainer恢复保存Python/NumPy/Torch/CUDA/MPS RNG、global token/step、epoch和当轮样本游标；world_size不同则不恢复RNG，不能承诺位级重放。restore_dataloader=false同时重置epoch/step/tokens，不仅换游标；显式新epoch只重置当轮游标。fast_forward计游标不计已训练tokens。恢复时LR/decay按新config更新；stage2保留优化器状态与重置计步是可独立选择的。`try_load_latest_save`会纠正reset开关，真实生效配置须以日志/调用路径核对。

训练先递增step与token计数再更新，因此首步LR是warmup第一个非零点。clip发生在更新本步阈值之前，第一步用初始化阈值、之后用上步所设值。所有rank同固定batch/seq_len有assert，tokens计数包括屏蔽样本；吞吐监视排除checkpoint/eval时间，所以不能直接推出端到端完成时长。`stop_at`缺省max_steps+10，循环按max_epochs/loader与stop_at停，边界应实查而非把ceil(D/BT)当精确最终步。早停比较global_step与可能按tokens配置的t_warmup，也不能忽略单位。

优化器通过分片进程组归约平方范数后开根，HYBRID不能跨重复副本把同一梯度再算一次。自适应裁剪跟踪的是裁剪后梯度的范数EMA，非梯度向量EMA。AdamW通常走PyTorch，记录update/选择更新时走手写支路；零当前梯度时保留或衰减动量、是否weight decay取决于selective_updates，不能混为“零梯度必不变”。参数分组按名称排序保证各rank一致；norm/bias/embedding decay由配置明确选择。默认warmup起点是峰值10%，发布配置显式0才从0开始；cosine/linear/InvSqrt/constant及BoltOn的时间单位由调用侧统一，恢复时step/token混用风险须另核。

## 论文值、发布配置、启动覆盖、运行配置分开

本批只读各发布YAML的模型/训练前缀；其余数据路径和评测清单仍未读。OLMo1的0724 1B配置warmup2000且cosine，7B warmup5000且linear；0424/0724 7B两个文件SHA完全相同，记录去重映射，不重复宣称全文。0424 warmup10485760000 tokens / (1024×4096)=2500步，是另一期配方。

OLMo2 7B发布配置LR3e−4，warmup8388608000/(1024×4096)=2000步。13B发布配置LR3e−4、相同warmup tokens但batch2048，换算1000步；报告写9e−4与2000步。已全文读highlr与Augusta两份启动脚本，均覆盖LR为9e−4；Google配置前110行明确max_duration=5e12T，s3/weka选定字段仍1ep。Augusta脚本还设置epoch1。这解释部分来源差异，**未获得完整13B命名检查点config，不能拼成已证实的最终命令**。13B URL返回404已记入获取清单。

1B发布及命名检查点config的warmup为8388608000/(512×4096)=4000步，报告表通用2000尚未对齐。1B是untied head，与OLMo1 1B不同。命名检查点1B flash/fused=false，FSDP _HYBRID_SHARD_ZERO2；7B flash/fused=true、HYBRID_SHARD。这是所获取配置的字段，不证明所有早期训练时段也如此。检查点tokenizer identifier可能是HF名称而非当前本地JSON，仍须锁其revision后对照。

7B stage2 seed42 LR0.000061499、50B目标；13B100B/300B分支LR9e−5；1B50B LR0.000074487。恢复入口对应命名stage1 step，但restore_dataloader=false重新计本分支tokens。论文累计分支消耗与单条谱系消耗分开，不能把三分支平均称只训练一份数据。

## 后续

当前固定旧仓库不是OLMo-core/OLMo3实现。OLMo3报告由另一代理独立通读中；待其报告完成后再定家族文章与原创Lab。候选小实验是full-projection QKnorm、z-loss解析梯度、参数soup及置换失败、分支预算；已有Lab16/37/39覆盖重放/packing/稳定性基础，尽量复用其入口。其余论文、错误Preview分词器和模型卡没有因本批源码阅读计入已读。

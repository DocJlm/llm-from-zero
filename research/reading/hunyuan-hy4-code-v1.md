# Hy4采用实现：缓存、iHC、词表与CPU合同

2026-10-24，父eb1be8596f6d3b7345120ee8ec024a612e69228b，Goal active。上一批primary已私有push且本批开始干净，属于progress。本批固定HF50e35cc0采用实现，修订两候选及Lab149设计v3；正式330内容+7导航不变，没有修改docs/labs或实施Lab149。

## 真实阅读范围

configuration/modeling/modular/init、模型使用页、模型专用tests共6文件全文已读，长文件按连续分段无截断。动态缓存、loss、Hy4的12条名称映射、旧层名迁移按逐文件台账范围读，未宣称全框架。源LICENSE只读前15行及代码许可头，slow-tokenizer转换器仅缓存未读。词表结构、12个选定附加项与权重索引采用名称已看；120000基础词/119744合并/832附加项不是逐项通读。

20缓存含16新取得源与4同字节旧配置/模板副本，逐文件20记录保留未读/局部/重复身份。BF16与FP8真实词表同字节。IndexCache和primary阅读沿用，0新增论文/Datawhale/图片阅读。官方iHC文章403与HY2缺口不因代码采用而补成文章全文。

## 源码明确的计算

配置post_init把KV头改为Q头、head_dim指向旋转部分；父配置将旧deepseek_sparse_attention迁为indexed_attention。默认类34层/H2816/16索引头与发布78/H6144/32不同。MLA先缓存压缩latent512及旋转键64，再展开整个历史K/V。eager完整算分数矩阵再掩码，不能从索引稀疏推内核加速。sink进入分母但无值，读出后乘元素sigmoid门。

索引键LayerNorm、尾部RoPE，点积ReLU后乘有符号头权重及缩放；不是softplus。forward为no_grad，未自动有KL训练。topk按总缓存长取，可能含masked占位；主注意力再次屏蔽。返回int32位置与旧类注释的additive mask不同，并列无稳定序声明。

iHC先线性混合乘整体逆RMS，再独立sigmoid加epsilon产生pre/post；pre无softmax/和归一化，post有magnitude2。读入加权和，子层输出经post加回恒等四流，最终另有动态门汇合。门与残差FP32；scale .01/pre base−log3/post base0。源文档Independent与官方identity、IndexShare与论文IndexCache名称差异保留。原生HF不执行MTP，忽略其权重。专家gate只上限、up双侧clamp，共享Dense不限幅；源码并未按文档说法在limit<=0禁用。

## 实际检查与边界

66核心检查通过，6次autograd、8个有限差分目标、8次原创三层F/S/F驱动；真实动态缓存层体参与分块/恢复。另18机制检查含逐元素独立索引评分、iHC门与dtype、meta形状核算；5个旧层名迁移检查。这里只移除框架分派装饰器/类型注解、保留torch.no_grad，使用原创配置、受控初始化、eager注册器及外层缓存驱动，不是完整HF5.x原生执行。

float掩码路径因果、未来扰动与批隔离、压缩KV及索引缓存恢复通过；手工传bool mask给eager却会漏屏蔽，此结论限定手工调用，不宣称正常框架float路径受影响。S层缺donor时在cache追加后才抛错；教学实现应先验再写或丢弃失败状态。全ignore交叉熵均值NaN，不能假装有有效监督。零clamp使路由专家输出零，非禁用；这些实际反例与通过合同一起保留。

meta只建立形状，得到主可训练参数769907389085，独立公式同值；另19712路由bias缓冲，MTP不计。12规则按顺序重命名后1979BF16主状态名完全匹配，FP8含同1979基础名及820额外量化名，无碰撞；这是名称/形状，不是读取发布张量或执行量化加载。权重索引分别2006/2838条、131/130分片，MTP27/39条。

真实词表24协议边界、16往返、32模板输入（16成功16预期拒绝）及12附加边界通过。重复助手ID导致重复/遗漏回复、BF16/FP8重试EOS差异在兼容封装复现。现有Transformers4.57.3/Tokenizers0.22.1显式PreTrainedTokenizerFast加载，TokenizersBackend类型警告原样保留，不冒称5.x原生加载。附加标记special=false与结构EOS=true分开；服务解析/ID验证/完整生成仍未跑。

## 修订与保持

两候选各8节6题，设计8节；13展示公式及本地链接通过。设计v3使用signed索引分数、sink/读后门、iHC式sigmoid读写和动态末端汇合，替换v2 softmax/人为流偏移/平均；原primary版本仍保留。稳定有效top-k、可微KL训练分支属于原创明确选择，不冒称上游行为。四选六编号避免永远缺P4捷径，主KL0.1和0消融分开，六层Dense实验不复刻全Hy4 MoE/MTP。

mechanisms-v1误从配置顶层读rope_theta而失败；原脚本/日志留存，v2读已有nested rope_parameters后通过。v1失败前的1索引/1旋转/2HC/2逆RMS调用按到达行推导，未冒称捕获记录；与实际core/v2计数分别存execution-accounting。两次文本patch因末尾半段上下文不匹配原子失败，检查文件未改后按完整段重试；configuration_utils宽rg截断后采用范围重读。没有原结果覆盖。

2532旧缓存、65历史源、四Lab72/99/105/137文件、16候选锁、140最新正式源与32本地张量核SHA不变。0优化更新/GPU/大模型权重/生成API/依赖安装/新代理/费用，无browser/preview。原B听核和1503–1514审阅授权不扩用。

下一直接按adoption-next.md实现Lab149核心与完整CPU流程，继而三正式页/交互/本地验收，再相关混元多模态、其他家族、Datawhale真实阅读与整书验收公开。没有将未采用训练/服务框架全面审计作为原创Lab前置。持续私有commit/push，家族及Goal均未complete。

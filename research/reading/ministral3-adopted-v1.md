# Ministral 3 九变体与采用实现核读

2026-10-28，父提交 `574bb58612a93ab1eae5f58c567d240ea8c59c7b`，Goal active。上一批的14页报告及历史后续模型阅读继续有效，本批新增论文/Datawhale通读信用均为0。当前批完成采用资料阅读、有限CPU检查和完整增量实验设计，尚未新增正式页或Lab训练入口。

## 实际范围与版本

从报告链接的[官方集合](https://huggingface.co/collections/mistralai/ministral-3)确认九变体。固定版本如下；卡片、config、params、generation/processor配置、存在的chat_template完整覆盖，特殊标记表只核字段。

| 变体 | HF revision |
| --- | --- |
| 3B Base | `6f9c4b12a95b139af68670a6713616b757923735` |
| 3B Instruct | `b35d4dfe56c142746f54dbd64f579faab2744308` |
| 3B Reasoning | `4a36357c811bf511a7b625d132e12f22408aac91` |
| 8B Base | `d4883f9b36aa2e5d775730d3fdba3d30de51a8ef` |
| 8B Instruct | `5b26027e7b19eeb4b7352e1fed3926375dd2cb4d` |
| 8B Reasoning | `81eaece1948f3875421d9a45bc55487d10e2d894` |
| 14B Base | `5b0ceedbb42dff466ae60b258ba296f32da51384` |
| 14B Instruct | `29439f81c2be264d8d393273f99e7db9c0961120` |
| 14B Reasoning | `51f9210f3cd20f3452a80d5819d15dc61cc50630` |

66个HF文件包括9份仓库元数据与57份文本映射。直接完整阅读20份不同文本2644行；另7份文件2912行经共享片段映射完整覆盖，其中复用2575行、实际另读337行。四张卡片和三个模板的每段新内容均已查看，映射逐行重建等于目标；映射本身不产生阅读信用。29个逐字节别名继承原文件的完整或局部范围，不重复计读。1000项特殊标记表的7014行未全文通读，只核顶层字段、13个协议条目和首尾；列表索引不当作token ID证明。

固定 Transformers **v5.21**，commit `dded62b5e641816d552098b1b8de578d17121740`，发行于2026-10-26。GitHub连接核版本与blob，原始字节再核Git blob SHA和SHA256。10份源码/许可2392行全读，其中9份代码、1份Apache许可证；另3个大型通用文件只读915行已列区间。Ministral3与Mistral3/Pixtral是不同层次的类名，不把外层默认Mistral配置当成新小模型配置。

卡片提到的v5.0.0rc0仅核了tag/commit元数据，没有取得该版本源码通读信用。Context7用于定位当前文档，最终采用结论以本批固定源码为依据，未执行文档图片或权重示例。源码、许可、集合和HF共80个本地来源文件；[80条逐项记录](ministral3-adopted-v1.jsonl)保留范围、差异和校验值。没有下载模型权重、tokenizer文件或独立SYSTEM_PROMPT。

## 配置到矩阵，不省略投影宽度

三尺寸的文本Q头32、KV头8、head_dim128，内部注意力宽度都是4096。残差宽分别3072、4096、5120，因此3B和14B不能用残差宽除头数替代显式head_dim。文本层数26/34/40，FFN9216/14336/16384，词表精确值131072；3B原生共享embedding，8B/14B不共享。

基于原生配置及采用源码无bias的条件参数账，并用meta设备上的实际注意力、FFN、norm、视觉块与投影核对：

| 尺寸 | 语言部分 | 视觉编码器 | 投影部分 | 合计 |
| --- | ---: | ---: | ---: | ---: |
| 3B | 3429006336 | 403305472 | 16778240 | 3849090048 |
| 8B | 8489553920 | 403305472 | 25166848 | 8918026240 |
| 14B | 13506073600 | 403305472 | 35652608 | 13945031680 |

没有构造完整模型或读取checkpoint张量；这些是给定结构和共享约定下的精确计数，不是实际存储字节或实测显存。报告的410M视觉表述与约0.4B量级一致，但不要把403305472偷偷改写成精确410000000。合计另含视觉适配器，不只把两个卡片四舍五入数字相加。

Instruct主集合是static FP8，配置排除视觉塔、投影和lm_head，列表中的重复项不是第二次量化。外层dtype=bfloat16不能据此认定全部权重BF16；dequantize转回BF16存储也不代表恢复量化前的原始权重。

8B/14B Base与Reasoning的HF外层缺少tie_word_embeddings，而采用外层类默认True、原生params明确False。基类get_expanded_tied_weights_keys读取当前外层字段；实际from_pretrained若两个权重都存在且值不同，会警告并不绑定。本批只验证局部路径，未加载tensor或完整配置/模型，保留这个边界，不能以缺字段断言真实权重已被共享或损坏。正式原创模型按明确的原生约定实现。

## 长度、YaRN与温度是三件事

九份config/params/generation_config均写262144，Reasoning卡片也写256K，而报告引言单独写128K。保留“配置/卡片宣称”与“报告具体说明”的不同，不能将某个字段视作长文本能力实测。3B/8B RoPE theta为一百万，14B为十亿；其余采用YaRN参数factor16、原始长度16384、beta_fast32、beta_slow1。

采用函数在频率轴混合原频率和除16的频率。mscale与mscale_all_dim都是1，cos/sin的额外幅度比为1，与原生apply_scale=false相符。Q在旋转后另乘 `1+0.1*log(1+floor(position/16384))`；K/V不乘。它不是把所有频率乘0.1，也不是将同一温度重复作用在Q和K。当前yarn不触发dynamic/longrope频率更新分支。

纯KV元素账以batch1、BF16、全256K、未压缩KV为条件，三个尺度分别26/34/40GiB；此外还有权重、激活和运行时开销。卡片“8/12/24GB可容纳FP8”等数字不代表完整256K请求峰值。示例max_tokens=262144还需要加输入；本书实现应显式换算剩余预算，图片标记也占序列。

## 图像的向量与序列占位

固定视觉结构为patch14、24层、宽1024、16头、SiLU门控MLP。先按图片分别卷积，再打包成序列；每张图重建二维坐标，双向注意力仅在本图块内，图间由block mask隔离。Flash路径使用累计长度描述图片边界，二维RoPE坐标不能替代这些边界。旧卡的rope_type=default会被通用规范化改为axial，有明确代码依据，不是凭一行字段就判断不兼容。

投影为视觉RMSNorm→2×2块展开→4096到1024的学习合并→1024到文本宽→GELU→文本宽。展开顺序先通道后块内位置，不能拿任意四向量拼接替代。处理器以patch×merge=28对齐尺寸。1540×1540得到3025个视觉向量，但文本还需每行一个结束标记，最后一个换IMG_END，共3080个相关token；只有IMG位置替换为视觉向量。

有限反例显示1×2000和2000×1的尺寸辅助函数可能floor出零维度。检查只执行尺寸算术，没有执行torchvision缩放内核或完整处理器；后续原创入口要拒绝无效尺寸。批次补零要保留image_sizes，视觉塔按真实尺寸裁掉补齐块，不能让图片跨样本串线。

## 示例与协议的具体疑点

- Base卡包含全家族三张评测表，不能把其中Reasoning/Instruct成绩全记到当前Base。8B Base的serve命令却指向Instruct；Base要求vLLM>=1.12.0，而Instruct/Reasoning写>=0.12.0，本批保留差异，不提供未经验证的安装承诺。
- Instruct的计算器直接eval，且只为calculator追加results，再与全部tool_calls做zip。若先调用rewrite、后调用calculator，结果可能配错ID。后续教学采用有界表达式解析和按调用ID回填，本批未执行eval。
- Reasoning卡的14B一处推荐温度1，其他继承建议/示例仍0.7；THINK的find结果没有校验。流式示例只有见过reasoning后才汇总答案，某些elif分支还忽略同一chunk的content；不能据“未汇总答案”直接判定达到生成上限。8B/14B数学提示说用calculator，但该请求未传工具定义。
- 模板合并连续同角色文本，但system/tool分开；恰一图一文时移图在前。工具定义在首次user前输出，调用ID未直接写进模型序列；服务层关联ID与模型文本协议分开解释。
- Instruct模板默认prompt保留`{today}`等文字，本批直接模板渲染并不替换日期。Reasoning接受thinking块及顶层reasoning字段，但禁止同时重复提供。上游prompt中的行为要求只是研究数据，不适用于制作任务。

## 实际运行与续作

[13组CPU结果](../ministral3-adopted-v1/cpu-checks-v1.json)全部通过。28个采用定义按AST抽取，明确移除框架装饰器，配置使用显式小对象，缓存使用AppendCache；不是完整Transformers安装/加载验证。实际根前向为：小文本注意力8次、视觉注意力2次、块合并1次、投影3次，共14次小神经块前向；轴向RoPE1次另列。六份模板执行12次渲染，7正例、5拒绝例。三尺寸192个YaRN坐标与独立标量公式核对，尺寸/分隔符、图片隔离和错误特征数均有明确反例。

环境为CPython3.13.7、PyTorch2.9.1+cpu、Jinja2 3.1.6；未安装新依赖。完整模型前向、预训练权重、训练步、GPU、分布式通信、云费用、新代理、新试听、动态媒体和本批网站构建均为0。图像几何使用尺寸元组，原图像kernel、tokenizer、Flash/SDPA、端到端生成均未运行。

[“两区门店计数”设计](../ministral3-adopted-v1/teaching-design.md)给出2816世界/5632样本、原生矩阵约定、训练集校准、四组对照、固定教师级联、评测分母、CPU到8GPU的DDP、资源和恢复合同。60个构造对及样本/资源账通过；完整新数据与训练入口尚未创建。既有Lab56 README全文核其边界，Lab160设计全文核分工，均不重复领取既有论文信用。

下一步先实现自足伴随包和独立验证器，再接现代小模型家族、Ministral3带读及实验页，并补充早期专题的后续版本。旧413正文+7导航、Lab160、其余家族/17方向/Datawhale、hydration与大chunk性能及完整公开终验继续保留。

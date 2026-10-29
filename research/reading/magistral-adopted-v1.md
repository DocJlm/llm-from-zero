# Magistral 具体版本与采用边界核查

2026-10-29，父提交 `d39ff14f5a5fda3022fd74165332e4b34a26544a`。本批完成版本资料和有限实现核查；完整原创实验、正式页面仍待。Goal active。

实际阅读为54条逐项记录：28份去重新全文、3384行，其中4份源码572行；另有新源码局部487行。六张模型卡的文字、折叠代码和注释均已分段读，2509的三个远程示例原图未看。六月论文、旧Small3.1/3.2与Pixtral实现只复用原记录，新增论文和Datawhale通读均为0。详同名JSONL，不能把下载的64个文件都称为通读。

## 三次发布分别改变了什么

| 发布 | Small基座与结构 | 实际配置长度 | 推理标记 | 当前文档中的接口状态 |
| --- | --- | ---: | --- | --- |
| 2506 / 1.0 | Small3.1；纯文本Mistral语言主干 | 40960 | v11，普通`<think>`文字 | Small/Medium均Retired，日期2025-11-30 |
| 2507 / 1.1 | 仍为Small3.1；语言几何不变 | 40960 | v13，专用token 34/35 | Small/Medium均Retired，日期2025-11-30 |
| 2509 / 1.2 | Small3.2；语言主干加Pixtral与投影 | 131072 | v13，专用token 34/35 | 详情仍Deprecated；总表退役日为2026-07-31 |

依据已固定的[2506卡](https://huggingface.co/mistralai/Magistral-Small-2506/blob/ad2fce5b4113139e1877dcadfd826c9262ad8e8c/README.md)、[2507卡](https://huggingface.co/mistralai/Magistral-Small-2507/blob/b3583a426ca23186681c4297926dfe9219be6161/README.md)、[2509卡](https://huggingface.co/mistralai/Magistral-Small-2509/blob/a31cc96ab10cf19bc42c628fedf1e359e0853c49/README.md)及各自config/params。前两卡称理论128k并建议40k；不能删掉建议，也不能把40960配置写成已验证128k。2509改为建议保留128k，仍提示40k后可能下降。

六个HF仓库均固定40位revision，主仓库与GGUF仓库分别记录。六仓库的卡片声明Apache2.0，本批没有单独LICENSE文件，也未把该声明套给Medium。Medium的三个官方详情页标Premier，未提供可供本批核验的层数、权重结构和公开训练器；这些保持未知。不是从Small的24B推一个Medium参数量。

[更新日志](https://docs.mistral.ai/resources/changelogs)给1.2的日期为2025-09-17，[Small1.2详情](https://docs.mistral.ai/models/magistral-small-1-2-25-09)与[Medium1.2详情](https://docs.mistral.ai/models/magistral-medium-1-2-25-09)为09-18。总表和详情的生命周期字段也不同。本批保存两者，并未调用收费API确认可用性；HF下载的存续与serverless接口退役分开叙述。

## 模型、分发文件、tokenizer不能混为一件事

2506 tokenizer资产残留`multimodal`配置和图像标记，但语言config、params及权重索引都不含视觉主干。2507去掉了该图像配置。2509才有实际视觉模型参数。仅看tokenizer出现`[IMG]`不足以判定模型能看图。

[官方2509 GGUF卡](https://huggingface.co/mistralai/Magistral-Small-2509-GGUF/blob/429b90d8a8f0037241db6fab46a20b0f90859b03/README.md)明确未随包提供视觉编码器或官方字符串chat template，推荐服务路径不支持vision。卡内其他段落谈的是主模型能力。2506 GGUF另明确不支持function calling，该分发限制也不能反推所有原生模型。GGUF包同时有BF16和量化文件，格式与精度应分开说。

三份tekken资产各含150000普通词条，配置默认词表131072，其中1000为特殊槽，实际普通词条上限130072。只读配置、图像字段和指定special记录，普通词条未逐个阅读。2507/2509的`[THINK]`/`[/THINK]`为34/35；`is_control:false`不等于它们没有专用ID。普通text字符串仍走普通BPE，结构化thinking chunk才显式插入专用ID。

这部分复用固定common v1.13.0的V13与版本工厂，新增阅读tekken的382–528行。用原始AST方法加明确的UTF-8编码替身验证插入和offset规则，未运行完整BPE、normalizer或chat tokenizer。

## 参数账和上下文预算

| Small版本 | 语言参数，含两份IO矩阵 | 视觉参数 | 投影参数 | 总参数 | B=1、BF16 KV按配置长度 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2506/2507 | 23572403200 | 0 | 0 | 23572403200 | 6.25 GiB |
| 2509 | 23572403200 | 403305472 | 35652608 | 24011361280 | 20 GiB |

语言几何为40层、H=5120、Q=32、KV=8、head_dim=128、FFN=32768；32×128不等于5120。按矩阵形状重算，与三个checkpoint索引的字节元数据相合，2507/2509还直接提供total_parameters。2509两个子配置与已读Small3.2相同，故复用相应实现。

2509外层未显式写tie_word_embeddings，而当前HF配置默认True。索引却存有两份IO矩阵。这里只给存储和结构核算，不声称实际加载后的共享或权重相等已验证。

表中KV账未包含权重、激活、量化元数据、工作区或并发。2509名义4bit权重本体约11.18 GiB，再加满配置长度的20 GiB BF16 KV，已经说明“量化后能放进某块卡”不能自动推广到满上下文。它不是实测显存。`max_new_tokens=131072`也不能与任意非空输入同时塞进131072的总窗口；先计算包含图像的实际输入token，再给输出留预算。

## 例子与解析实现的有限检查

2507卡片输出称数字5、10、2、7、3不能组成133；`7 × (10 + 3 × (5 − 2)) = 133`逐个使用这些数字，已做确切算术核验。推理文字很长并不保证结论正确。2509图像示例没有新视看验证，地理例的URL名与输出地点不一致只记疑点，不当已核真值。

对2507、2509卡片实际接收循环做了6个合成delta案例。2507在`reasoning_content`属性存在但值为None时，会忽略同块content；2509增加非None判断修了这一例。两版的elif仍会忽略同块同时非空的content；没有先出现推理的纯答案会打印，但answer列表为空，末尾可能误报无答案。合成对象不是SDK或HTTP流实测，正式示例应分别收集两字段，并用结束原因判断截断。

当前固定vLLM v0.32.0的Magistral入口只是6行适配器重导出。已读注册表和adapter，追到`mistral_config`的special/text/none三分支；没有把通用`BaseThinkingReasoningParser`误当当前Magistral实现。专用终结符与文本终结符、重复开始、孤立结束、工具调用隐式结束的配置经有限AST检查。generic parser engine、工具流后半段与完整服务没有通读或运行，不能宣传“流式解析已端到端通过”。

后续基准表24格按Decimal重算。1.0→1.1的Small四项差值为−0.16、−0.73、−2.40、+3.33个百分点；Medium为−1.56、−3.96、+0.63、−0.01。1.2列值更高也只属于作者发布表；后续卡片未给完整评测细节，不能默认为六月报告的全部采样与选模协议。

## 本批结果与接续

11组有限检查通过，保留源文件SHA和实际运行记录。0权重下载、0完整模型、0训练、0GPU、0依赖安装、0新代理、0云费用。新原始/派生快照64份加旧685份为749份，全部留在忽略目录。正式33文件、426篇MD索引和67218条Lab索引保全；本批没有网站构建或新增正式页。

下一步把已读报告的奖励完整值、组token归一、序列advantage归一、零advantage筛组、正负优势裁剪、异步旧策略与旧KV转成原创Lab163完整A/B/C/D设计和独立可核的CPU部分。需要展示完整流解析时，再补generic engine的必要范围；不因此扩张成全框架审计。家族、17方向、Datawhale、旧hydration/性能与最终公开验收继续。

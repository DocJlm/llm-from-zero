# 1603：固定检查点与Transformers图文编码合同

2026-10-13，真实开放编码器实验设计与小随机模型合同检查记录。数学Lab99已e53c49f7作者验收并私有备份。当前未下载预训练权重、未执行预训练模型；另外实际执行了两个随机小模型的43项CPU检查，不把下载或源码定位算成通读。

## 检查点身份和实际元数据阅读

| 项目 | CLIP | SigLIP |
|---|---|---|
| 官方组织下的仓库 | openai/clip-vit-base-patch32 | google/siglip-base-patch16-224 |
| revision | 3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268 | 7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed |
| 拟采用权重 | pytorch_model.bin | model.safetensors |
| 远端字节数 | 605247071 | 812672320 |
| 远端SHA256 | a63082132ba4f97a80bea76823f544493bffa8082296d62d71581a4feff1576f | 2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8 |

acquire-alignment-checkpoints-v1.py只取API元数据与两模型各5份README/config/preprocessor/tokenizer_config/special_tokens_map；采集6b2f39→session77879→bd3b38完成。10份文本全部实际读（82cc3e、67b8b4），README外链图像未另加载，本次不声称读过所有链接。元数据清单`research/manifests/multimodal-alignment-checkpoints-v1.json`；服务器权重SHA不是本地下载校验。当前revision的CLIP没有safetensors，不能捏造文件名；未来若读PyTorch bin用本地固定哈希、weights_only加载，不临时生成/依赖未固定转换PR。

CLIP config包含旧bos0/eos2/pad1，但tokenizer配置的SOT/EOT与pad相同另有合同，必须结合兼容分支解释，不能直接用config里2定位实际EOS。SigLIP config省略大量字段，实际默认从4.57.3配置类获得。SigLIP卡片由HF团队写，称无作者模型卡、16 TPUv4三天；原文v4已有附录F、发布模型与小资源实验又不同，不能把卡片的训练成本直接绑定这份公开权重。CLIP卡片是上游卡片改编；保留用途/英语范围等历史边界，非自行验证效果。

## 本轮源码身份与实际范围

`.venv-dense`只读元数据cb31f4核torch2.9.1+cpu/transformers4.57.3/numpy2.3.5/hub0.36.0/safetensors0.7.0。沿此前ViT已解析的4.57.3发布提交`47b0e478f324b54f177ea7998a0791870fdd0324`抓12份源，当前安装版/固定上游逐字节相同（2ca340）。清单`research/manifests/multimodal-alignment-transformers-v1.json`，不把12份采集都标成全文已读。

| 文件（models下相对目录） | 实际阅读范围 | 工具 |
|---|---|---|
| clip/configuration_clip.py | 全1–411 | f3f4a4初次中段被输出预算截断，2e70d8补读250–323后补齐 |
| siglip/configuration_siglip.py | 全1–257 | f3f4a4（该文件未截断） |
| clip/processing_clip.py | 全1–73 | 2e70d8 |
| siglip/processing_siglip.py | 全1–44 | 2e70d8 |
| clip/image_processing_clip.py | 全1–351 | c4cb80 |
| siglip/image_processing_siglip.py | 全1–245 | 5c5256 |
| clip/tokenization_clip.py | 全1–519 | 17de7e（1–280）、7b099c（281–519） |
| siglip/tokenization_siglip.py | 全1–380 | 4d10a2（1–205）、81b3b3（206–380） |
| clip/modeling_clip.py | 1–1025，至CLIPModel完整结束；1026–1240未读 | 3ed3e0、232983、8b2e97 |
| siglip/modeling_siglip.py | 1–996，至SiglipModel完整结束；997–1095未读 | 6618df、8012b3、6d8ba2 |

上述8文件全文、2文件限定范围共4301个不同源行。模型结构AST索引0c4bb8仅用于定位，不代替上述正文。随后实际补读如下；与10份模型文件分开计，不声称整个框架通读。

| 公共辅助文件 | 实际采用阅读段 | 工具与观察 |
|---|---|---|
| modeling_attn_mask_utils.py | 1–198、419–487；另见412–418片段但不计采用范围 | bfb4b1与dae578；上三角用dtype最小有限值，padding展开key轴，不清零query表示 |
| integrations/sdpa_attention.py | 全1–108 | dae578；输出不含attention权重，mask截到key长度 |
| image_transforms.py | 256–391、455–536 | 9796f7；长边int取整，中心裁剪取整，小图有补零路径 |
| image_processing_utils.py | 125–162、218–259 | 9796f7；center_crop包装和size字典合同 |
| tokenization_utils.py | 621–738、984–1006 | 75b2c8；小写处理非特殊token，查added vocab后查普通词表，prepare默认原样传回 |

后三份采集清单`multimodal-alignment-transformers-helpers-v1.json`，cd0af4核安装/固定上游相同。与此前ViT的同提交image_transforms.py/image_processing_utils.py逐字节相同，因此复用原ledger中的rescale/normalize等限定段阅读，不重复记新增全文；当前包的image_utils.py也按旧ledger身份复核。框架通用tokenizer完整调用链、未采用classifier/wrapper、全部分布式实现仍未通读。

## 预处理与tokenizer

- CLIP慢处理器把短边缩为224（保持比例），中心裁剪224²，再1/255和CLIP逐通道mean/std；旧size整数由get_size_dict(default_to_square=False)转换，不能把它当直接方形拉伸。RGB转换在resize前，先转numpy再几何/数值处理。clip.py历史上RGB转换在resize后，HF与历史代码不能不核输入模式就宣称逐位相同。
- SigLIP直接bicubic缩到height/width224²、rescale1/255、mean/std.5，无center crop。docstring写do_convert_rgb默认True，但函数默认None，checkpoint也没设置，因此协议显式处理RGB，不靠文档默认猜测。
- 两处理器都用第一张图推输入格式，协议给每幅canonical RGB HWC并显式input_data_format/data_format，避免CHW/HWC混批。读取URL功能存在，不属于本地固定实验输入。
- CLIP慢tokenizer有ftfy时用fix_text+合并空白+小写，无ftfy则走BasicTokenizer分支（本文件已读）；不能不记录依赖而认为一定同token IDs。byte BPE数字regex逐数字，SOT/EOT/pad构造和最大77位置分开。pair拼接代码包含额外EOS，文档“without a separator”不宜直接照抄；协议只用单段caption。
- SigLIP慢tokenizer需要SentencePiece和protobuf，会修改内存中的normalizer.add_dummy_prefix=False，以unk前缀处理边界。canonicalize_text删的是ASCII string.punctuation、合并空白，不能概括所有Unicode标点；特殊token单独保留。最后追加EOS，pad也EOS；基类621–699已确认非特殊token小写。后续79507e取得并核了spiece/vocab/merges文件身份，但没有逐词阅读或执行tokenizer，故不编造例句token ID。
- 两processor只是ProcessorMixin薄包装、tokenizer_class=AutoTokenizer；当前设计将显式选定慢处理器与tokenizer，或另明确固定fast后端，不能默认两者逐位相同。

## 模型入口、汇总与mask

- CLIP视觉：无bias patch卷积、class token、位置、pre-LN、encoder，取第0位置再post-LN作pooler。返回vision last_hidden_state还是encoder输出，未对全序列做post-LN；不能拿`last_hidden_state[:,0]`直接替pooler。224/32为7×7+CLS=50位置，768维再无bias投影到512。
- CLIP文本：12层、512宽、8头、77位置，最终LN后取EOS；本checkpoint的eos_token_id=2触发兼容argmax-token-ID分支，依赖EOT是序列中最高ID。更新编号分支改为找第一个EOS。不能随意新增更高token ID而忽略池化规则，也不擅自修改原config。
- CLIP显式创建因果加性mask，并可叠padding mask；视觉未传因果mask。eager在float32做softmax后转回query dtype。CLIPModel明确不支持flash attention入口，协议基线eager，SDPA另组，不任意推荐FA2。
- SigLIP视觉：有bias patch卷积，无CLS，224/16共196位置；encoder后对所有位置做post-LN，再用可学习probe的多头注意力池化和残差MLP，768维。pool并非取第0patch或简单均值。这个pooling head直接调用torch.nn.MultiheadAttention，encoder的attn_implementation不会自动规定pooling内部的全部后端行为。
- SigLIP文本：无因果mask，最后LN后取**序列最后位置**（可能padding），再有bias线性head。固定checkpoint以64位置工作；动态padding长度可能改变同句表示及同pair分数，不能把变化误归因sigmoid候选归一化。baseline应固定64，按checkpoint默认不传attention_mask；主动屏蔽EOS补齐是另一个输入条件。eager/SDPA可接受mask，但此版flash分支会置None，不把各后端默认混为同一种实验。
- SigLIP配置默认bos/eos为49406/49407且vocab32000，是继承字段不一致；实际汇总不用它们查EOS，tokenizer配置标EOS/pad1。不能用这些配置字段自行构造输入token；这也是必须固定tokenizer的原因。
- 两个get_*_features返回的都是未归一化投影/池化向量；forward才L2归一化。CLIP用显式平方求和sqrt、SigLIP用norm，均未加epsilon。与big_vision的norm+1e−8、Lab99严格稳定归一化不同，真实协议分别记录。
- CLIP forward用exp(logit_scale)，SigLIP再加logit_bias，均未自动clamp。配置里init不是已训练值，必须加载后保存真实参数。SigLIP随机构造的HF默认scale1/bias0，不等于论文训练的scale10/bias−10。
- 两个forward都可返回M×N检索矩阵；内置return_loss只按当前对角单正方阵。SigLIP用N×N eye，矩形可能报广播错，CLIP也不支持一般关系；多正/忽略/重排必须用自己明确的loss，不能自动对齐pair ID。
- SiglipTextModel“without any head”类简介与实际text_model.head并存；应按实际pooler/head操作理解。源码示例里预存31.9%不当新测结果或已校准事实置信度。

## 三份分词资产与依赖元数据

`research/acquire-alignment-token-assets-v1.py`实际79507e完成：CLIP merges524657B/SHAf5263931、vocab862328B/SHA5047b556，分别先对远端Git blob SHA1再存SHA256；SigLIP spiece798330B/SHA1e5036be按LFS SHA256核过。原件只在.references，不把字节校验标为阅读词表或模型执行。portable清单将这些SHA与10份已读配置/卡片及两个远端权重声明合并。

PyPI版本元数据同批保存：ftfy6.3.1、sentencepiece0.2.1、protobuf6.33.2的版本、requires_python、requires_dist、候选wheel文件名/哈希字段已查；无wheel下载/安装/源码通读。候选中SentencePiece cp313t只适合free-threaded解释器，普通CPython3.13要cp313-cp313，不能从文件名含cp313就断言任一wheel兼容。协议让包管理器按解释器选择，另保存实际锁定环境。网页turn672view0/1/2和本地79507e字段互证，未将PyPI README链接都记已读。

## 实际小随机CPU检查

`research/check-alignment-transformers-contract-v1.py`执行ed2020→session37362；7e6ab1、5e8281等候无输出，最终f6060b收回exit0，没有重启重复跑。报告全文471043、脚本全文75e853已读。两层/两头/宽8、8×8图/patch4、vocab40/max8，CLIP3393参数、SigLIP3906参数，float32/eager、单线程、seed1603、无训练。手工token ID与linspace像素不对应真实词表或几何图片。加载后作者给探针设置scale3、SigLIP bias−1；初始值另存，不冒充训练参数。

43项通过，包含raw features到forward单位化、倍率/偏置/logit/转置、方阵内置loss、注意力行和、CLIP因果零/选EOS/CLS后LN、SigLIP双向/末位置head/probe池化、2×3候选重复控制、矩形loss拒绝、位置插值、超长拒绝。候选重复时旧logit最大差1.19209e−7，CLIP softmax最大变化0.35456，SigLIP旧sigmoid差0。SigLIP长度改变pool差1.92933，增加padding mask差0.99374，均只属此随机配置；不能当预训练效应大小。

CLIP显式EOS/旧argmax分支的高ID控制已实跑，差2.77717；新分支查真实EOS，旧分支选更高添加ID。9×8不插值时CLIP拒绝，SigLIP忽略额外一行后输出完全相同。attention行和最大差1.19209e−7，按预设atol/rtol1e−5判定。所有输入、配置、完整tensor、两个小随机safetensors及源码副本共8产物在`research/alignment-transformers-contract-v1/`，不属于下载的预训练权重。

## 原创图文材料和完整资源协议

`build-alignment-real-inputs-v1.py`首轮ea745d在读取stat.st_size时错加调用括号，已生成图片/文字但未成manifest；整目录原样移到`research/alignment-real-inputs-development-v1/`保留，原生成器副本仍带错误。修正属性访问后重新生成4f04a7，12幅RGB几何图、6句英文/中文阅读译文、每类3模板、12正对、固定候选控制和联系图；15文件+manifest共16。两轮图片和dataset字节应保持相同，生成器只有属性修复差异，验收再核。

contact sheet原尺寸656×1632，7a9dd2前的view_image实际查看全部12幅：左列居中方图、右列偏左横图，三色×两形；无模型预测写入。view_image工具输出不带chunk ID，以同次exec的7a9dd2辅助定位。CLIP中心裁横图与SigLIP整图缩放是预先设计的输入差异，不能当损失函数单变量对照。

`labs/99-image-text-alignment/REAL_MODEL_PROTOCOL.md`固定模型/词表/处理器，提供下载校验、离线输入与CPU分数重组代码、五组控制、CPU/单GPU三种计时边界、独立多卡分片/尾分片、联合训练全局分母与远端梯度合同、微调/探针/从零对照以及报告字段。代码块只做静态检查，不把它们说成预训练推理成功。特别写清DDP平均梯度的p倍率条件，梯度累积样本数不等于同一负样本集合，mask/动态padding是输入改变。

没有预训练推理、processor/tokenizer执行、训练、GPU或性能/任务质量实测；Datawhale唯一全文新增0。下一步1603八节六题文字候选、交互与正式接入验收，独立审阅16编扩展授权仍待。网站227+7不变，完整Goal active，继续私有备份，未公开。

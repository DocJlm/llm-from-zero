# 1613：网络、条件编码与训练状态依赖

日期2026-10-18。父fd3d5a8507ebaee3dcedde9124cf51d939e34999，e011c8核对洁净、HEAD=origin/main；上轮第三节为progress。当前目标是继续第四节条件与交叉注意力，保留全书完整范围。

## 新增实际阅读范围

LDM固定提交仍为a506df5756472e2ebaf9078affdde2c4f1502cd4。前两份文件使用已有implementation-v1缓存；后三份根据同一Git树里已确认的路径补取，33fdac取得并核Git blob SHA1/SHA256，清单`../manifests/multimodal-latent-image-condition-deps-v1.json`。取得不等于已读，下面逐项登记实际阅读；没有重新获取论文、模型权重或图集。

| 缓存相对路径 | 完整行范围 | 具体观察和采用边界 |
| --- | --- | --- |
| implementation-v1/ldm/ldm/modules/diffusionmodules/model.py | 1—835 | Encoder/Decoder采用GroupNorm、残差、下/上采样，空attn_resolutions仍保留mid attention；Encoder与Decoder之间没有U-Net长跳连。double_z决定末层2倍通道，后续再由已读autoencoder量化投影/后验接口解释。Decoder默认tanh_out=False。辅助Model类的context是通道拼接，不等于实际去噪UNet的crossattn接口。 |
| implementation-v1/ldm/ldm/modules/diffusionmodules/openaimodel.py | 1—961 | TimestepEmbedSequential给ResBlock传时间emb、给SpatialTransformer传context；UNet的输入/中间/输出多分辨率层可含条件模块，skip保存并拼接图像特征。attention_resolutions指下采样倍率，与AE的实际分辨率列表不同。num_classes加到时间embedding的路线与外部ClassEmbedder经crossattn不同。 |
| condition-deps-v1/ldm/modules/x_transformer.py | 1—641 | BERTEmbedder采用的Encoder非因果，默认绝对位置embedding、LayerNorm、自注意力/FFN成对重复；TransformerWrapper按return_embeddings返回各位置表征。文本encoder默认8头/每头64，即内部attention宽512，不必等于1280维残差宽。padding mask接口虽存在，已读BERT入口没有传入。 |
| condition-deps-v1/ldm/modules/ema.py | 1—76 | 只收初始化时requires_grad参数，buffer名删除点号，后续更新要求冻结集合不变。默认num_updates使初期decay取min(decay,(1+n)/(10+n))。store/copy_to/restore与真正训练参数分开；只包ddpm.self.model时不包含独立conditioner。 |
| condition-deps-v1/ldm/lr_scheduler.py | 1—98 | Cosine两类与Linear的参数语义分开；多周期边界使用n<=累计长度。Linear衰减分母使用整个cycle_length而非扣除warmup，f_min≠f_max时warmup边界可能有跳变；原Churches f_min=f_max=1不会因此产生这项差异。不能把scheduler调用次数自动等同于成功更新步数。 |

共5文件2611行，全部实际读完。工具对应：689460（model1—280）、33fdac（281—560）、5572df（561—835及openaimodel1—220）、45c10e（openaimodel221—480）、71e789（481—735）、462685（736—961及x_transformer1—230）、7f99a1（x_transformer231—460）、bf0550（461—641和EMA/调度全文）。原attention261行、encoders202行和ddpm/ddim等本轮只沿用已读结论，不重复计信用。

## 架构细节如何进入正文

1. 第一阶段的图像Encoder/Decoder与扩散UNet分开画。AE的GroupNorm依赖一组通道及其空间统计，mid attention还连接所有潜位置；因此分块编码/解码即使重叠，也不自动等于整图结果。源码Encoder保留hs列表不代表Decoder拿到了这些跳连。
2. 去噪UNet的时间信息和任务条件是不同入口。类别可以直接加到时间embedding，也可以先变成一个context token；必须按配置讲解。已读cin256-v2走后者，M=1的交叉注意力权重必为1，但不表示整个去噪网络忽略图像。
3. 文本输入先分词、加词嵌入与位置嵌入，再经双向Transformer；crossattn看到的是已包含上下文和位置的向量。把已编码的K/V配对重排，不等于把原句词序重排后重新编码。空文字也不能简化成全零条件数组。
4. CrossAttention核心无因果掩码；文本编码器本版本也非因果。遮罩用于限制可看的条件位置，与语言模型“不能看未来”的训练约束不是同一件事。原实现全False行会产生均匀softmax，不能把它当定义良好的空条件。
5. 空间Transformer最后1×1投影零初始化，初始化时整个残差模块可等于恒等映射。初始输出暂不随条件变化，不足以推出条件路径没有接上；需要检查参数与梯度路径。具体小组件验证另行记录，不能算整UNet运行。

## 留给实现和实验设计的限制

- openaimodel.py的convert_module_to_f16/f32实际是pass；不能凭方法名声称完成半精度转换。其AttentionBlock.forward把自定义checkpoint参数硬编码True，未照存下的use_checkpoint开关。训练精度/重算合同要以真实路径为准。
- 普通图像AttnBlock与QKVAttentionLegacy/QKVAttention头维重排不同；后两者使用float32 softmax再转回，cross-attention没有同一段显式转换。比较实现要同时固定重排和数值路径。
- x_transformer的TransformerWrapper创建to_logits词表头，即使本路径return_embeddings=True不用它，参数仍可存在于模块/优化器集合。不能把所有声明参数都当作每次前向活跃参数；实际DDP的unused参数处理要结合训练入口核查。
- EMA的type_as若创建新张量，只更新局部shadow_params字典而不是重新register_buffer；不据静态阅读承诺跨dtype路径正确。EMA调用在已读ddpm的batch_end钩子中，累积/跳步时钟仍待框架与入口核对。
- 模块文件保留原始作者来源链接；取得的LDM软件许可证已在前轮全文读过，原始快照不提交。未分发上游源码，不把软件许可当数据/权重授权。

## 首次小组件检查与第四节候选

dbb8d3首次运行`../check-latent-image-conditioning-v1.py`，7项全部通过，结果`../latent-image-conditioning-check-v1.json`。仍使用先前隔离的einops0.3.0轮子；没有重装环境或下载权重。只执行已读AST定义中的指定小组件/方法，加载一个类不等于每个分支执行。

1. 原CrossAttention设query_dim2、context_dim4、单头宽2，使用手工投影。两个查询对三个条件位置的权重为(.4,.2,.4)/(.2,.4,.4)，输出(0,.8)/(-.2,1.2)，匹配独立手算。
2. 已编码条件行按[2,0,1]配对重排，输出保持；不是把原句改序后重新编码。
3. 原AbsolutePositionalEmbedding使用手工位置表，先改变token顺序再加固定位置，与直接重排已编码键值不同，输出确实改变。没有运行完整文本Transformer。
4. 只保留前两条件位置时，输出(2/3,2/3)/(1/3,4/3)；全False遮罩实际给两处都返回(0,1)，作为已知边界记录。后续Lab应拒绝空可用键集合，不把均匀结果当空条件。
5. 原ClassEmbedder给一个条件位置，原CrossAttention输出处处相同类别值；查询/键梯度为0，值和类别embedding梯度非零。该结论只针对这个attention分支，不否认残差/卷积/自注意力中的图像信息。
6. 一个32通道、两空间位置、单头宽2、depth1的原SpatialTransformer小组件，随机初始化后输出严格等于输入；原自定义checkpoint反向已走通，condition与内部参数梯度为0，末投影梯度非零，输入梯度等于残差恒等路径。没有优化器步或完整UNet。
7. 原DiffusionWrapper.forward接形状记录器：concat把2+3通道变5，crossattn保持图像2通道并给3×4条件序列，hybrid同时使用两条入口。记录器不冒充去噪网络。

第四节候选17小节完成，解释类别/文字/空间条件、Q/K/V独立宽度、逐项权重和值、残差/多头/多分辨率入口、M=1、位置与排列、遮罩/空条件、条件缓存、零初始化及显式分数数组成本。图像与条件数值全部手工，不冒称真实词向量/生成结果；注意力图不当语义标注。

6e8420首次严格静态通过：候选前4节68小节、409公式/91显示式/4表/17来源零warning，前三节正文保持。输出投影公式按本章行向量约定写成F(X,C)W_out。候选86046B/SHA911daa035a943e084dd30fcef359210e4c169a9e25161e1301d50c445d8c82c1。尚非全章或网页验收。

原获取批次现在累计30/34文件已读，剩README362、setup13、main741及taming/models/vqgan404仍未读；补取3/3依赖已读。真实数据预处理、训练入口、CFG空条件训练来源和完整环境门槛仍须继续核。第5—8节、六答案、Lab109完整设计、交互和正式1613待完成；没有新增Datawhale全文信用，整书与公开范围保持，Goal active。

# 本批续作定位与历史中间笔记

## 最新状态（以下历史条目已被此段取代）

必要阅读已完成：35文件中33全文、GaussianDiffusion1部分、Taylor cache_utils1未读。Image3原先待读的必要5文件已经读完。四组CPU运行均终态exit0，共131检查、15真实小组件顶层前向、9autograd、0优化器；12次编码/解码/分发驱动含明确非模型替身。

三篇候选已修订v2，各8节6题，旧v1保持。保持检查终态exit0：2885旧缓存、65历史、25候选锁、六Lab、240当前正式源、78本地张量。正式337+7不变。完整结论及实际边界见adoption-contract.md与本批阅读台账。

直接下一是原创条件编辑实验完整设计/实现/恢复，再正式页与交互；当前仅方向，未占Lab编号，未完成设计。无新GPU/API/权重/依赖/代理/费用/Datawhale信用。私有提交/推送以实际Git与最终备份记录为准；Goal active，所有全书范围保留。

## 历史中间快照（当时状态，不是当前待办）

父94777751。前一轮progress；Goal active。35个固定版本源码已获取，正文全计数以reading/hunyuan-image-code-files-v1.jsonl为准：28完整、GaussianDiffusion1部分。Image3主modeling3417行已完整阅读，曾一条合并输出截断232–290段，后独立重读232–338，未以截断冒称全文。

已完成CPU证据：

- dit-contracts-v1：44检查，真实Attention2+CrossAttention2前向，8次autograd，0更新。3次encode_prompt为透明非神经tokenizer/encoder驱动。结果含一次requires_grad转float的提示，结果通过；不重跑/不把警告叫失败。
- image21-contracts-v1：32检查，真实小ByT5Mapper4+AttentionPool2前向，1次autograd，0更新。6次glyph、1次VAE decode是透明替身驱动；4种einops排列以明确小adapter实现，仅核形状不称完整pipeline。总到此真实顶层组件10次、autograd9、更新0，无完整模型/生成质量。

候选需修订的具体结论：

1. DiT文本77+256=333，旧205注释不采用；T5投影2048→8192→1024，padding替换学习向量，不是cross mask删除。另一路原始T5 AttentionPool无mask，padding效应不能跨分支泛化。
2. DiTQK是投影后per-head LN，RoPE前；Image3则RoPE后RMS。两轴整比例CIP可有共同平移，但cross只旋转q时不能说共同平移总不影响scores。非整数缩放经round后与论文连续公式不是恒定偏移。
3. DiT两prompt×两图的emb顺序A,A,B,B，mask.repeat为A,B,A,B，实证错位；单prompt正常。不要修上游全框架，原创实验正确复制并保留边界。
4. Image2.1实际20双流40单流，base宽3584/28头patch[1,1]；refiner宽3328/26头patch[1,1,1]，128入64出。先8bit PIL再VAE重编码；32潜通道复制首帧并两帧并通道为64，再与64噪声concat128。反向reorg丢首帧保留32通道。VAE原生shape统计仍正确，但不是全部主干输入payload。
5. glyph按ASCII双、中文单、中文双分组，非原句顺序；ASCII单引号不识别。非空无引号negative会覆盖正prompt的ocr_mask=False；默认空negative保留True。只据控制流，不造质量影响。
6. Image2.1use_meanflow base传r=下一时刻、末0，主干平均t/r嵌入；refiner调用r=None，不能凭flag称两条相同。call默认shift5覆盖distil配置4，refinercall4/config1/logself.shift1；显式参数要保存。两pipeline执行设备硬cuda，不能把卸载device=cpu叫全CPU支持。
7. Image3当前两MoE分支都调用easy_topk，ignore default topkgating的drop/capacity等分配；不要从README override true推实际丢token。完整MoE.forward硬setCUDA，不能称CPU全模型。
8. Image3生成mask只causal+full blocks；训练多Gen洞是报告规则，training forward要求外部mask，当前推理函数不提供那种洞。实际message_list接口存在，不能据未勾checkbox说无接口。
9. Image3首次Gen前向全序列，后续保持prefix KV，只重算t/guidance/r+image slots，原位index_copy；需下步CPU缓存/掩码对照。RoPE坐标有.long截断，文字退1D频率交错；CachedRoPE没有更新key属性，不能凭名称声称缓存命中。Taylor分支已看调用，但cache_utils容器未读，默认不采用。

还未读的6缓存文件（不是已读）：

- image30/hunyuan_image_3/hunyuan_image_3_pipeline.py 918行：必须读采样/MeanFlow/first-step与缓存。
- image30/hunyuan_image_3/image_processor.py 702行：必须读实际VAE/ViT尺寸、全注意力片段。
- image30/hunyuan_image_3/tokenization_hunyuan_image_3.py 1779行：追踪采用的ImageInfo、Gen/Cond序列、mask/slices、batch与模板。可限定范围，不必为全文计数读不采用功能。
- image30/hunyuan_image_3/configuration_hunyuan_image_3.py 314行与run_image_gen.py 232行：核实际覆盖与入口。
- image30/hunyuan_image_3/cache_utils.py 234行：Taylor可选近似缓存，不属当前采用前提，允许保留未读。

后续完成这些必要路径、Image3 CPU小合同，再更新三候选/详细采用说明与完整原创实验设计。之前只写实验方向，尚未占Lab编号/未实现，不能把方向说成完整设计。不要遗漏来源/许可/缓存索引/保持/维护/局部验收和私有push。所有全书范围、337+7正式页、旧Lab150质量全0保留。

当前无活跃进程：acquisition/followups/dit-contracts/image21-contracts均终态exit0。无权重/依赖/GPU/推理API/新代理/费用。bootstrap保留4份维护before，尚未修改维护或正式源；未做本批preservation/finalize/stage/commit。

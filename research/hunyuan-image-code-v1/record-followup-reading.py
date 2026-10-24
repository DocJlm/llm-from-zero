from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1'
notes={
'dit/hydit/modules/poolers.py':'AttentionPool从原始T5全序列均值加class位置、加学习位置、以首位置query做多头汇聚；未接mask。CPU实际两次小组件前向确认最后位置变化影响输出，不能把cross分支的padding替换推广为整模型padding不敏感。',
'dit/hydit/modules/norm_layers.py':'RMSNorm先float统计再还原dtype，仿射可选；GroupNorm32名称不意味着显式全程float转换。默认DiT采用LayerNorm，此替代norm不扩大运行信用。',
'image21/hyimage/common/format_prompt.py':'典型glyph styles均None时格式为Text加双引号和句点；收集顺序继承上游regex分组。颜色/字体词表来自Glyph依赖，未把未执行色名库算安装或核验。',
'image21/hyimage/models/hunyuan/modules/embed_layers.py':'base Conv2d、refiner Conv3d；实际patch1，空间位置数就是进入主干的图像token数。flatten行主序。时间/文本MLP独立，docstring dropout描述不代表该TextProjection实际有dropout。',
'image21/hyimage/models/hunyuan/modules/flash_attn_no_pad.py':'实际路径unpad_input按mask取有效qkv→packed非因果Flash→pad_input还原。get_cu_seqlens另构两段长度但当前block core使用自己的mask unpadding；未运行GPU kernel。',
'image21/hyimage/models/model_zoo.py':'base text_len1000+crop34，refiner text_len256+crop36，两者skip最后2层、不做final norm。base与refinerVAE/DiT路径单列；默认reprompt32b不自动视为训练内部MLLM。无任何权重加载。',
'image30/hunyuan_image_3/modeling_hunyuan_image_3.py':'全文3417行已读，含嵌套stage/slice logits processor和导出列表。Gen/Cond连续/ViT特征scatter到各自占位；推理首次全序列、后续仅t/guidance/r/当前图像query并按position原地更新KV。生成mask为causal加full图块，不是论文多Gen训练洞，训练forward接外部mask。QKV按KV组交错切分，RoPE后RMS QK norm，与DiT顺序不同。两种MoE.forward均easy_topk，不走drop_tokens容量分配；主MoE硬设CUDA，本批不做CPU兼容声称。2D坐标先算半格后.long截断，文字相位退回1D；CachedRoPE当前未更新缓存key属性，不能凭名断言命中。UNetDown/Up学习投影、cond t0、VAE scale、生成头与文字ln_f分开。generate_image有message_list入口，README checkbox不能据此说没有接口；支持范围仍须tokenizer/pipeline实核。think阶段未把图像seed转成文字采样专用generator，不把seed当整个规划确定性保证；Taylor默认关闭，其容器未通读。'}
p=R/'research/reading/hunyuan-image-code-files-v1.jsonl';old=[json.loads(x) for x in p.read_bytes().splitlines()];assert len(old)==22
with p.open('ab') as f:
    for name,note in notes.items():
        file=C/name;data=file.read_bytes();row={'path':file.relative_to(R).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'status':'full_text_read','ranges':[[1,len(data.decode('utf8').splitlines())]],'note':note,'execution_scope':'See dit-contracts-v1.json and image21-contracts-v1.json; Image3 not yet executed.'}
        f.write((json.dumps(row,ensure_ascii=False)+'\n').encode('utf8'))
print({'full_files':28,'partial_files':1,'unread_cached_files':6,'Image3_model_full_read':True})

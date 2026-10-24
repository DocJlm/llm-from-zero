from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];C=R/'.references/hunyuan-video-code-v1';L=R/'research/reading/hunyuan-video-code-files-v1.jsonl'
rows=[json.loads(s) for s in L.read_bytes().splitlines()];assert len(rows)==24
def add(name,ranges,notes):
    p=C/name;n=len(p.read_text(encoding='utf8').splitlines());key=p.relative_to(R).as_posix();old=next((r for r in rows if r['path']==key),None)
    if old:
        old['read_ranges']=ranges or [[1,n]];old['status']='full_text_read' if ranges is None else 'partial_text_read';old['notes']+=notes
    else:rows.append({'path':key,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lines':n,'status':'full_text_read' if ranges is None else 'partial_text_read','read_ranges':ranges or [[1,n]],'notes':notes})
add('video15/hyvideo/pipelines/hunyuan_video_pipeline.py',None,['后续补齐194–679、883–1129、1322–1334、1548–1623，现1623行全文。构造sampler每次reverse true；普通配置默认50步、少步从commons12、SR6/8。','完整调用强制num_videos_per_prompt=1；仅识别英文双引号与中文双引号中的字形文本，去重，ByT5路径对空引号结果给全零特征/mask。','get_latent_size会对不满足4n+1的帧数向下取整，调用未显式拒绝；教学实验必须单独验证协议，不能把floor称严格校验。','重写异常回退原prompt，不把未调用外部重写器当行为验证；私有CPU Generator播种不播全局SR噪声源。'])
add('video15/hyvideo/models/transformers/hunyuanvideo_1_5_transformer.py',None,['补齐1–315、496–619、796–969，现全文969行。54双流默认来自HF配置，单流实现仍保留但当前深度0。','Q/K按head归一再RoPE；win_type fixed不触发hybrid每n层全注意力；type embedding三项零初始化，权重训练后不假定仍0。','set_attn_mode同时改所有块；output_features只收single层，在0single配置不假定可用；并行collective未运行。'])
add('i2v/train_image2video_lora.py',[[1,61],[278,339],[390,420],[495,528],[565,640]],['补读导入与实际调用：load_denoiser来自hyvideo.diffusion主__init__而不是flow/__init__；显式flow_reverse传到路径构造，另已读取源文件。','训练入口根据token_replace vs latent_concat选择16 vs33通道与image_embed_interleave；嵌入CFG与模型类型仍需匹配检查点，不假装整个LoRA训练已验证。'])
add('video15/train.py',[[124,275],[347,416],[641,803],[1047,1141]],['补读dummy数据器整个函数：输出随机像素和不相干随机latents，只是占位，绝不能算真实视频训练。文档一处说潜时间仍4n+1，但自己的例子是31；应区分原始帧121与潜帧31。'])
for name,ranges,notes in [
('i2v/hyvideo/diffusion/__init__.py',None,['88行全文；训练实际load_denoiser显式将args.flow_reverse传Transport.reverse，闭合脚本→工厂→路径→target的时间方向。']),
('i2v/hyvideo/modules/modulate_layers.py',None,['104行全文；首帧token区间与未来区间分开scale/shift/gate，第一段长度th*tw；shared调制线性层零初始化。']),
('video15/hyvideo/models/transformers/modules/attention.py',None,['298行全文；稀疏分支在latent F<=31时topk减半，配置64实际5秒路径32；图像F1另换tile，查询头维128硬限制。','Sage分支未传text_mask；torch路径使用编译flex_attention，不能因名字torch就宣称CPU全框架已兼容。CUDA/collective/内核均未执行。']),
('i2v/hyvideo/hyvae_extract/dataset.py',None,['255行全文；videoid从路径basename第一个点前截取，目录不同或多点名可撞ID；缓存仅检查.npy存在，不核版本/尺寸/原视频。','高fps取stride2，短片先调整采样原帧长度，再range取样，保4n+1采样结果；所有异常返回validfalse，不能默默当成功样本。']),
('i2v/hyvideo/hyvae_extract/run.py',None,['152行全文；VAE mode输出存未乘scale的latent，下游必须按协议缩放。默认单样本包了videoid/valid/prompt却未包video_path，后续[k]会索引字符串；多bucket collate也未带完整metadata，静态问题未执行提取验证。','np.save早于metadata写出；失败后仅.npy可能使下次跳过，原创实验不能照搬此恢复策略。']),
('i2v/hyvideo/dataset/video_loader.py',None,['184行全文；缓存路径直接np.load再截前n潜帧，长度不足报错但getitem最多随机换100样本；原创评分不得这样替换失败样本。','metadata无校验和/采样帧身份，sample_stride未在读取缓存这段实现重新抽帧；先分世界再缓存。']),
('video15/hyvideo/utils/data_utils.py',None,['73行全文；size bucket按长宽比最近选择并LANCZOS中心裁切，缓存必须记录实际bucket而非只写720p。']),
('video15/hyvideo/models/vision_encoder/__init__.py',None,['235行全文；Siglip读取image_encoder与feature_extractor子目录，默认取last_hidden_state而非pooler；输入ndarray再processor，已处理张量字典另路。','encode_latents先按scale反变换/VAE解码首潜帧，再转uint8图后视觉编码；实际1.5主pipeline已走原始裁切图encode_images，不混用这条备用路径。']),
('video15/hyvideo/models/transformers/modules/upsample.py',None,['169行全文；720p residual3D块有3个因果卷积，空间插值在pipeline前做；不是块内部自动上采样。','1080p配置num_res_blocks2实际每level循环+1，两个levels共6个ResnetBlock；conv_in还加输入repeat_interleave，is_residual字段当前未控制forward分支。依赖VAE内部块未运行。']),
('i2v/hyvideo/inference.py',[[519,919]],['完整Sampler类后半实读，Inference基类未读。129等4n+1先拒绝非法帧，semantic图与VAE裁切图两路，mode编码乘scale；SP实际改尺寸后旧out_dict.size可能仍先前目标，要记录最终bucket。','>192帧另有RIFLEx分支，此批只读调用，未读/验证其实现，不把长视频能力从该开关推断。']),
('video/hyvideo/inference.py',[[373,677]],['完整Sampler类实读；每请求新scheduler沿args.reverse，4n+1校验在predict，随后latents尺寸按VAE和patch。编码/解码与完整模型均未跑。'])]:add(name,ranges,notes)
L.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8');print({'records':len(rows)})

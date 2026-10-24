from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];C=R/'.references/hunyuan-video-code-v1';L=R/'research/reading/hunyuan-video-code-files-v1.jsonl'
rows=[json.loads(s) for s in L.read_bytes().splitlines()];assert len(rows)==4
items=[
('video15/hyvideo/pipelines/hunyuan_video_sr_pipeline.py',None,['全文469行；98=32噪声+(32图像+1mask)+(32低清+1mask)。低清先空间双线性插值再学习型upsampler，加.7噪声，t<700时清低清32通道及其mask但保留首帧条件。','add_noise_to_lq用全局randn_like无generator参数；seed用于局部Generator不覆盖此随机源，待CPU检查恢复全局状态，不先宣称整个程序不可复现。','MeanFlow把下一模型时间或末尾0作为timestep_r；输出速度仍走Euler；配置/权重与训练目标分开。']),
('video15/hyvideo/pipelines/hunyuan_video_pipeline.py',[[1,193],[680,882],[1130,1321],[1335,1547]],['只读列出区间：构造/调度、视觉与首帧条件、后段采样/SR、优化与权重构造，未读全部1623行。','基础条件为33通道，I2V仅第一潜帧内容与mask1，T2V全零；主循环拼32得65；并非直接替换待生成的首潜帧。','模型先载HF scheduler又在调用中创建reverse true新scheduler；需追踪调用前半参数覆盖。Sage设置attn_mode替换原模式，CLI另有双开拒绝。','模型版本字符串可构造未发布目录，缺本地目录会回退远程下载；本次没有执行构造或下载权重。']),
('video15/hyvideo/models/transformers/hunyuanvideo_1_5_transformer.py',[[316,495],[620,795]],['仅构造前段、文本重排与forward前段；config默认20/40不是HF有效54/0，不能读默认签名当权重架构。','PatchEmbed接concat标志；字形/通用/视觉type0/1/2，valid文本移前padding移后；t2v全零视觉mask无效，但后加类型嵌入仍应由mask隔离。']),
('i2v/hyvideo/diffusion/flow/transport.py',[[1,288]],['完整Transport类及枚举/函数，Sampler后半未读。reverse会改变ICPlan数据/噪声系数导数，velocity训练target随之反号；训练时间重命名reverse_time_schedule另一个独立开关。','token_replace训练仅未来潜帧计算速度损失；latent_concat是另一输入路径。']),
('i2v/hyvideo/diffusion/flow/path.py',[[1,147]],['完整ICPlan与expand_t函数；VPC/GVP类未读。reverse true时alpha=1-t、sigma=t，目标noise-data；score/drift变换非当前采用验证范围。']),
('i2v/hyvideo/diffusion/pipelines/pipeline_hunyuan_video.py',[[566,618],[818,1168]],['部分：prepare_latents与调用后半到EOF。稳定初始化=.999noise+.001图像；动态默认纯noise。稳定会覆盖传入latents，不能当原位续采样接口。','token_replace每步前置干净首帧，只对未来调用scheduler.step并重新拼首帧；潜层保持不等于像素完美保持。','latent_concat最后剪前4帧，output_type latent也被/2+.5与clamp，不能用该输出做原始潜变量恢复证据。']),
('i2v/hyvideo/modules/models.py',[[625,874]],['部分：配置尾、forward/unpatchify；首帧token时间0的调制另算并送各块，最终层仍普通vec；后续需读块内modulate实际分配。']),
('i2v/hyvideo/config.py',[[29,45],[304,345],[502,538]],['仅训练流默认/推理流/I2V三个完整函数；velocity默认，flow_reverse为store_true非自动True，默认condition token_replace；stability旗标必须显式。']),
('i2v/sample_image2video.py',None,['65行全文；采样参数沿predict传，输出24fps；脚本默认TODO batch未验，不扩大多样本保证。']),
('video/sample_video.py',None,['58行全文；采样器加载/参数传递、save24fps；主权重与编码器没有执行。']),
('video15/hyvideo/models/transformers/modules/embed_layers.py',None,['213行全文；PatchEmbed实际Conv3d，concat把C→2C+1，reshape分支C+C//2+1，SR concatfalse直接98。额外条件权重零初始化但可获梯度；to_2tuple会保留三元列表。','VisionProjection实际LN/Linear/GELU/Linear/LN，不是因名字linear便只有单矩阵；TimestepEmbedder自带正弦编码。']),
('video15/generate.py',[[1,272]],['前272行实读，包括generate_video全函数；顶层初始化CUDA不能直接CPU导入。','CLI sparse+Sage直接ValueError，并非自动禁用；step_distill+cache也拒绝；SR关闭cache但沿用其他优化。保存配置异常被捕获，不把文件不存在当日志必全。']),
('video15/hyvideo/utils/multitask_utils.py',None,['56行全文；merge_tensor_by_mask选非零索引，支持dim0/1/2，其他dim没有显式报错；有效调用dim2首帧mask。numpy_to_pil没有clamp，采用时遵守[0,1]前置条件。']),
('video15/hyvideo/commons/__init__.py',None,['255行全文；_ntuple保留长度大于1的可迭代对象，三元patch能通过to_2tuple；配置覆盖普通/CFG/step/SR步数。','flex检查只接受设备名含nvidia h并有内核；flash可退torch，flex不可静默退；offload是移回CPU，不等于清空全部系统内存。']),
('i2v/hyvideo/diffusion/flow/__init__.py',None,['73行全文；create_transport默认不接reverse，训练实际导入load_denoiser，不能用此工厂推断实际方向；下一追实际caller。']),
('i2v/scripts/run_train_image2video_lora.sh',None,['86行全文；训练明确flow-reverse/shift7/HYVideo-T/2/llm-i2v；默认deepspeed单卡，未执行。']),
('i2v/scripts/run_sample_image2video_dynamic.sh',None,['全文；50步/shift17，无stability，与稳定脚本配对比较；视频未播放。']),
('i2v/scripts/run_sample_image2video_stability.sh',None,['全文；50步/shift7加stability，不是只减shift；视频未播放。']),
('video15/train.py',[[124,275],[347,416],[641,803]],['部分：config/线性日程/时间采样、初始化前段、条件与训练步前段。noise-data目标与t1000噪声、t0数据一致；没有任何训练执行。','默认sp_size8在world1会先ValueError；显式sp1之后还有CUDA设备初始化，所以CPU教学不会照搬这个runner。','data_type=image走t2v，video按i2v_prob；不是直接复现论文三任务1:6:3。batch混合任务/分辨率协议需自建明确数据器。']),
('i2v/train_image2video_lora.py',[[495,528]],['仅数据器尾与统计区间实读；rg定位到load_denoiser和training_losses不算其完整代码已读。后续要读对应caller。'])]
for name,ranges,notes in items:
    p=C/name;n=len(p.read_text(encoding='utf8').splitlines());row={'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lines':n,'status':'full_text_read' if ranges is None else 'partial_text_read','read_ranges':ranges or [[1,n]],'notes':notes};assert row['path'] not in {r['path'] for r in rows};rows.append(row)
L.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8');print({'records':len(rows),'new_records':len(items)})

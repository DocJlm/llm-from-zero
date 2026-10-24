"""Record the specific text inspected in tool outputs; not a reading automation."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-video-primary-v1'
ledger=R/'research/reading/hunyuan-video-primary-files-v1.jsonl'
old=[json.loads(s) for s in ledger.read_text(encoding='utf8').splitlines()];assert len(old)==3
def row(name,note,status='full_text_read',mapping=None):
    p=C/name;r={'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lines':len(p.read_text(encoding='utf8').splitlines()),'status':status,'scope':'Entire text, commands or configuration fields; no command execution, linked-source credit, video or audio playback','notes':note}
    if mapping:r['dedup_mapping']=mapping
    old.append(r)
direct={
'video/LICENSE.txt':['固定2024-12-03社区许可含地域、再分发/改动标识与其他模型训练限制；不能把公开权重简称为无限制Apache模型。这里只记录版本文本，不裁定特定使用的法律结果。'],
'video/Notice':['逐项读Apache/BSD/MIT及第三方清单；CLIP/LLaVA有独立依赖来源，主许可不能覆盖所有组件。'],
'video/ckpts/README.md':['HunyuanMLLM未发布，社区替代LLaVA-Llama3仅抽语言部分；还需CLIP，不能以主权重仓库齐全声称研究系统齐全。'],
'i2v/ckpts/README.md':['I2V明确要求完整LLaVA图文模型而非原版抽取后的语言部分；LoRA与主权重分目录。'],
'i2v/hyvideo/hyvae_extract/README.md':['输入示例只有video_path/raw_caption却另要求video_id唯一，实际ID生成待代码核；>=50fps取stride2只是采样策略，不是统一输出fps。','自动跳过已产物不等于验证缓存来源；记录潜变量shape、视频身份、采样帧和描述，避免跨split复用。'],
'video15/NOTICE':['完整160行单独复读，纠正首次差异输出截断；Apache组件Glyph-ByT5/flex与旧Hunyuan代码许可分列。','内嵌旧许可只列EU，根LICENSE另列EU/UK/Korea；保留各原文身份，不用notice节选覆盖根协议。'],
'video15/checkpoints-download.md':['社区Qwen2.5-VL-7B替代未公开最新HunyuanMLLM；ByT5基础与Glyph权重均需；SigLip通过需申请的FLUX Redux仓库分发。命令未运行，不处理token。'],
'video15/assets/step_distillation_comparison.md':['文字29行全文；480pI2V50→8/12，4步质量折中与RTX4090至75秒均作者说法；远程比较视频未播放，不能登记质量实看。']}
for k,v in direct.items():row(k,v)
for k,v in {
'i2v/LICENSE.txt':['与原版逐行映射并读全部差异；发布日期/项目名/版权年变为I2V2025，保留原地域与使用限制。'],
'video15/LICENSE':['映射并读所有差异；新增3e服务提供者与无背书披露、权利主体定义更新；地域条款仍不同于内嵌旧NOTICE。'],
'i2v/Notice':['与原版Notice映射并读所有差异；第三方组件清单显著变化，不能因为同家族而沿用原版清单。']}.items():row(k,v,'full_text_read_via_exact_line_mapping_and_all_differences',str((D/'license-notice-line-mapping.json').relative_to(R)))
for key,note in {
'video':['HF467行对GitHub506行逐行去重，100目标差异行实读；不同标题/新闻/命令依赖版本仍独立固定，远程图不算查看。'],
'i2v':['HF443行对GitHub462行，63差异行实读；HF保留xdit-adaptive-size而当前GitHub使用ALLOW_RESIZE_FOR_SP，两个版本不能混用参数。'],
'video15':['HF634行对GitHub619行，21差异行实读；720pT2V CFG与sparse CFG仍写coming soon，当前HF文件列表也无这两个权重目录。','模型卡1.87x称端到端，而报告表7相应数是每步1.868倍；表8工程50步合计约1.657倍，正文按表格口径讲。']}.items():row(key+'/hf/README.md',note,'full_text_read_via_exact_line_mapping_and_all_differences',str((D/'hf-readme-line-mapping.json').relative_to(R)))
comparisons=[]
for key in ['video','i2v','video15']:
    for name in ['LICENSE','NOTICE' if key=='video15' else 'Notice']:
        source=key+'/'+('LICENSE.txt' if key in ['video','i2v'] and name=='LICENSE' else name);target=key+'/hf/'+name
        a=(C/source).read_bytes();b=(C/target).read_bytes();normalized=(a.decode().splitlines()==b.decode().splitlines());assert normalized
        comparisons.append({'source':source,'target':target,'source_sha256':hashlib.sha256(a).hexdigest(),'target_sha256':hashlib.sha256(b).hexdigest(),'bytes_equal':a==b,'splitlines_equal':True})
        row(target,['与本批已读仓库协议逐行相同；原版LICENSE仅字节换行身份不同，未丢弃原始文件。'],'full_text_read_via_exact_line_mapping_and_all_differences',str((D/'hf-license-mapping.json').relative_to(R)))
(D/'hf-license-mapping.json').write_text(json.dumps(comparisons,indent=2)+'\n',encoding='utf8')
notes={
'video/hf/config.json':'根展示Name含尾逗号，严格JSON解析拒绝；不是生成器架构配置。',
'i2v/hf/config.json':'根展示Name含尾逗号，严格JSON解析拒绝；不能拿它当可执行管线配置。',
'video/hf/hunyuan-video-t2v-720p/vae/config.json':'16潜通道、时间因子4、scale0.476986，四级通道128/256/512/512；shape之外仍需实际encode/decode边界。',
'i2v/hf/hunyuan-video-i2v-720p/vae/config.json':'与原文生VAE配置逐字段相同；相同配置不证明权重字节相同，权重未下载。',
'video15/hf/config.json':'729视觉语义位置/宽1152，文本特征路径和ByT5长度256；flow_shift7是配置默认，命令有版本覆盖。',
'video15/hf/scheduler/scheduler_config.json':'reverse true、Euler、1000训练时间、shift7、use_flux_shift false；未读实现，不能把未启用的flux字段说成生效。',
'video15/hf/vae/config.json':'空间16时间4、32潜通道、scale1.03682；与旧VAE的16通道/scale不同，禁止潜变量直接交换。',
'video15/hf/upsampler/720p_sr_distilled/config.json':'SRTo720p，32入出、128隐藏、16块、global_residual false；不是简单像素双线性放大。',
'video15/hf/upsampler/1080p_sr_distilled/config.json':'SRTo1080p两res块、256/512通道、is_residual false；不能用720p配置替代。',
}
for name,note in {
'480p_i2v':'concat_condition true而in_channels32；实际构造/拼接待追踪，不能断言只接32通道。',
'480p_i2v_distilled':'与普通480pI2V架构字段同，use_meanflow false；不同权重训练目标不能从shape识别。',
'480p_i2v_step_distilled':'与CFG路径区别之一use_meanflow true；字段不够证明完整MeanFlow训练公式已实现。',
'480p_t2v':'ideal_task t2v但concat_condition仍true；需读无图条件分支，不把true等同必须提供首帧。',
'480p_t2v_distilled':'CFG蒸馏架构仍54双流/0单流；不能说蒸馏=主干层数减半。',
'720p_i2v':'同宽深、ideal_resolution720p；分辨率专用权重不等于万能共享同一checkpoint。',
'720p_i2v_distilled':'use_meanflow false，attn flash；与sparse配置单独比较。',
'720p_i2v_distilled_sparse':'flex-block-attn、ssta、topk64、lambda.7、tile6/8/8、window3/3/3；Sage覆盖和AND/OR仍须源码核。',
'720p_t2v':'固定HF有普通720pT2V；文件清单无该分辨率T2V distilled/sparse对应目录，仅对本次固定快照作结论。',
'720p_sr_distilled':'in_channels98/out32、concat_condition false、use_meanflow true；98分量来源未由论文两路概览解释，保留待核。',
'1080p_sr_distilled':'SR同98入32出但分辨率专用；配独立1080p学习型upsampler。'
}.items():notes['video15/hf/transformer/'+name+'/config.json']=note
parse=[]
for name,note in notes.items():
    row(name,[note]);p=C/name
    try:json.loads(p.read_bytes());parse.append({'path':name,'valid_strict_JSON':True})
    except json.JSONDecodeError as e:parse.append({'path':name,'valid_strict_JSON':False,'error':str(e),'action':'preserved unmodified; identity label only, never executed'})
assert len(notes)==20 and len(old)==43
ledger.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in old),encoding='utf8')
(D/'config-parse-observations.json').write_text(json.dumps(parse,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
counts={'total_file_records':len(old),'full_text_direct':sum(r['status']=='full_text_read' for r in old),'full_text_dedup_plus_differences':sum(r['status'].startswith('full_text_read_via') for r in old),'paper_extracted_text_pages':49,'paper_visual_pages':34,'remote_media_played':0,'runtime_source_files_read':0,'Datawhale_credit':0}
(D/'reading-counts.json').write_text(json.dumps(counts,indent=2)+'\n',encoding='utf8');print(counts)

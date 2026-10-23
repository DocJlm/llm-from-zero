from pathlib import Path
import hashlib,json,re,urllib.parse,html
from collections import Counter
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-h3-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):assert not p.exists();p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
urls={}
for p in list(D.glob('*acquisition.json'))+[D/'implementation-intake.json']:
    for x in json.loads(p.read_bytes()):
        if x.get('status')==200:urls[x['path']]=x['url']
full={
 'h3/release-body.txt':'从Hailuo02架构取舍转向通用条件；Contextual Omni Representation与再生成是系统环节。100K推理到4K描述、吞吐提升等属于作者发布声明，无同口径原始结果复跑。',
 'speech28/release-body.txt':'自然声音标签、10秒样本克隆、清晰度和跨语言属于发布/演示声明；42行正文含演示文本已读，音频没有听辨，未据宣传得出自然度或克隆保真结论。',
 'hailuo02/release-body.txt':'NCR共享模型跨短/长序列；发布片由多个6–10秒生成片段及人工编辑合成，不能称单次完整生成。参数/数据/效率倍数和竞技场排名属当时作者报告。',
 'hailuo23/release-body.txt':'正文区分2.3模型、Fast和Media Agent工作流；成片与工具组合不等于单一模型输出。动态/风格/微表情宣传未由GIF或音视频实测验证。',
 'h3/hf/README.md':'完整424行含三组内嵌上下文JSON、命令/表格/出处。开放Base与托管IR/2K分开；两task-family检查点、双视觉路径、50层隐藏态、独立声道和CFG蒸馏。没有执行示例或观看链接视频。',
 'h3/hf/LICENSE':'84行含定义、授权、再分发、商业/使用限制和附录全读；权重社区许可与实现代码Apache不同。区域条款按正文excluded定义，不能把FAQ首问limited-to字样读成只准在这些区域用。非法律适用结论。',
 'h3/hf/docs/QA-about-License.md':'65行全文；官方解释托管/API与开放权重的部署路径不同。首问limited to措辞与正文excluded结构不一致，采用许可正文定义，不据FAQ臆测全球无条件授权。',
 'h3/hf/transformer/config.json':'50层、隐藏5376、56头×128=7168与FFN14336；QKV投影宽度可不同于残差宽度。24视频/32音频输入通道、patch(1,2,2)。',
 'h3/hf/transformer_ref/config.json':'与transformer/config.json字节相同；形状相同不代表Ref2VA和FL2VA权重相同。',
 'h3/hf/FL2VA/transformer/config.json':'旧类MiniMaxH3DiTModel；额外显式AdaLN输出96768/10752及同样主干形状；不能把旧格式类名混用到根ModularPipeline。',
 'h3/hf/Ref2VA/transformer/config.json':'与FL2VA配置字节相同，任务/权重身份仍独立。',
 'h3/hf/text_encoder/config.json':'Qwen3VL完整64层，隐藏5120，8KV/64Q；视觉patch16与空间merge2。中间第50状态不等最后归一化状态。',
 'h3/hf/vae/config.json':'空间因子积16、时间积4，但clip17/token_drop3决定具体分块；24维均值/标准差逐项读取，不把近似压缩率当合法帧数公式。',
 'h3/hf/audio_vae/config.json':'32kHz、encoder步长积800→40Hz；32维潜在归一化。单声道VAE按双batch处理左右音轨。',
 'h3/hf/scheduler/scheduler_config.json':'视频shift12；类MiniMaxH3Scheduler不是通用FlowMatchEuler配置替换。',
 'h3/hf/audio_scheduler/scheduler_config.json':'音频shift3，同一次主干调用下两份调度网格。',
 'h3/hf/model_index.json':'根入口MiniMaxH3ModularPipeline，九组件带subfolder；revision=null不会自动锁住组件上游版本，复现须记录实际解析commit。',
 'h3/hf/modular_model_index.json':'与根model_index语义等价但字节不相同；再次读配置不额外称独立模型。',
 'h3/hf/FL2VA/model_index.json':'旧MiniMaxH3Pipeline含t2va/fl2va任务与video12/audio3移位配置；scheduler字段null不是无调度算法。',
 'h3/hf/Ref2VA/model_index.json':'任务ref2va和独立分区；不把一个分区的运行验证转移到另一分区。',
 'h3/hf/FL2VA/video_vae/config.json':'standalone包装器、clip17、drop3、tile256/overlap64；读取全部24均值标准差及source路径。',
 'h3/hf/FL2VA/video_vae/source/config.json':'causal_encoder=true而causal_decoder=false，use_vit_decoder=true；不能把VAE时间因果性泛化到生成主干。',
 'h3/hf/FL2VA/audio_vae/config.json':'旧包装器sample_rate32000/output_channel2；音频归一化32项，与根格式有不同键名。',
 'h3/hf/processor/preprocessor_config.json':'语义图像mean/std=.5，与VAE ImageNet归一化不同；边界按路径核对。',
 'h3/hf/processor/video_preprocessor_config.json':'视频处理器Qwen3VLVideoProcessor的尺寸预算、patch16/temporal2/merge2，不能代替生成画布参数。',
 'diffusers/src/diffusers/modular_pipelines/minimax_h3/modular_pipeline.py':'完整模块：画布按32对齐，F=17n+5→latent5n+2；最小时长5秒；Qwen hidden[50]、anchor seed42/noise_aug.999；单请求packed序列，modular-only与CFG蒸馏每步单前向。',
 'diffusers/src/diffusers/schedulers/scheduling_minimax_h3.py':'完整283行：t=1干净、速度正号、网格包含终点/去重；float32双来源sigma精度、非重注噪声、显式网格检查及整数step拒绝。隔离类运行不验证框架配置序列化。',
}
for p in (C/'h3/hf/scripts/readme').glob('*.sh'):
    full[p.relative_to(C).as_posix()]='完整shell/JSON只读，未执行：'+('本地t2va/fl2va/ref2va请求的角色/条件URI、任务ID、状态与内容下载；只查询一次，注释要求完成后下载，但脚本没有等待循环。' if p.name.startswith('reproducible') else '托管IR、本地Base、托管2K与整条API是不同阶段；当前示例只做一次GET，未实现完整轮询/终态检查，不能当生产适配器直接使用。')
partial={
 'music3/release-body.txt':([(1,17),(352,371),(463,470),(600,608),(721,732)],'只读列明66行，包含所取范围内少量示例末尾；8层RVQ、全局/局部LM和连续隐藏态融合是后续核查线索。其余歌词/案例、音频和架构图未读，不能称全文或听评。'),
 'h3/hf/docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md':([(1,90)],'T2VA/首尾帧/末帧指令、三字段与切镜时间格式；余下示例未读。上游写作命令只是参考资料，不是本项目执行指令。'),
 'h3/hf/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md':([(1,102)],'六字段结构、Subject/Picture/Video/Audio标签语义和稳定ID；声轨与可见主体不同。余下参考细则未读。'),
 'diffusers/src/diffusers/modular_pipelines/minimax_h3/before_denoise.py':([(1,133),(210,451)],'选读patchify、空间/时间坐标与T2VA/FL2VA布局/输入检查。音频channel-major、目标与条件索引分开；未读Ref2VA布局/准备潜在值/逐行调度计划全部实现。'),
 'diffusers/src/diffusers/models/transformers/transformer_minimax_h3.py':([(103,247)],'选读AdaLN、完整非因果self-attention和5376→7168→5376投影；未读整个Transformer堆栈/完整forward。'),
 'diffusers/src/diffusers/modular_pipelines/minimax_h3/denoise.py':([(74,131),(141,237)],'选读每步一次Transformer同时返回两模态预测，随后只更新目标行；参考行保留。其他装配/循环包装未全文读。'),
 'diffusers/src/diffusers/modular_pipelines/minimax_h3/encoders.py':([(1,138),(184,208)],'Qwen hidden[50]、禁止恰好50层截断、视觉后验seed42/float16舍入/归一化，T2VA入口单字符串；Ref2VA及完整前端未读，未调用真实编码器。'),
 'diffusers/src/diffusers/modular_pipelines/minimax_h3/decoders.py':([(29,127),(199,252)],'读去掉条件行后解patch/左右声道batch化及音频反归一化decode；没有在该段看到对齐到视频时长的裁切，不以40Hz量化长度冒充输出音画严格等长。视频decode段未读。')
}
images={'h3/hf/assets/overview.png':'三阶段边界及原上下文回流2K再生成完整图读。','h3/hf/assets/full-arch.png':'双视觉路径、左右音频、packed条件/目标、50层单流主干及解码箭头完整读。','hailuo02/image-1.jpeg':'NCR原图：短/长视频表示、早期压缩、上采样与重加噪声、共享模型、噪声轴；不是精确伪代码或速度实测。','hailuo02/image-2.jpeg':'2025发布时I2V竞技场截屏，ELO/置信区间/出场数完整读；不是当前榜或独立复现。','hailuo02/image-3.png':'2025发布价格图按分辨率组及1000美元生成秒数；历史营销比较，不作当前成本或质量等价估算。'}
ledger=[]
for p in sorted(C.rglob('*')):
    if not p.is_file():continue
    rel=p.relative_to(C).as_posix();rp=p.relative_to(R).as_posix()
    state='acquired_not_read';scope=[];note='仅取得并校验缓存；本条不提供正文通读信用。'
    if rel in full:state='full_text_read';scope=[(1,len(p.read_text(encoding='utf8').splitlines()))];note=full[rel]
    elif rel in partial:state='partial_text_read';scope,note=partial[rel]
    elif rel in images:state='image_fully_viewed';note=images[rel]
    elif p.suffix=='.html' and (p.parent/'release-body.txt').exists():
        body=(p.parent/'release-body.txt').relative_to(C).as_posix()
        state='html_article_body_read' if body in full else 'html_body_partial_read' if body in partial else 'extracted_not_read';note='正文阅读范围见同目录release-body.txt；网页脚本/导航不计已读，媒体另列。'
    elif rel.endswith(('hf-meta.json','github-head.json','github-v040.json','tree.json','hf-search.json')):state='metadata_parsed_only';note='只解析版本/文件路径或特定搜索结果，不能等同正文、源码或权重已读。'
    ledger.append({'source_path':rp,'bytes':p.stat().st_size,'sha256':sha(p),'url':urls.get(rp),'state':state,'line_ranges':scope,'observation':note,'new_Datawhale_credit':False})
save(D/'cache-file-index.json',[{'path':x['source_path'],'bytes':x['bytes'],'sha256':x['sha256']} for x in ledger])
save(D/'source-reading.json',ledger)
q=R/'research/reading/minimax-h3-files-v1.jsonl';assert not q.exists();q.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in ledger),encoding='utf8')
media=[]
for p in C.glob('*/release.html'):
    raw=html.unescape(p.read_text(encoding='utf8')).replace('\\/','/').replace('\\u0026','&')
    found=sorted(set(re.findall(r'https://[^\s<>"\\]+?\.(?:mp4|webm|mp3|wav|m4a|gif)(?:\?[^\s<>"\\]*)?',raw)))
    media.append({'source':p.relative_to(R).as_posix(),'media_urls_discovered':found,'state':'not_downloaded_or_watched_or_listened','note':'HTML metadata discovery is not complete media viewing; JS-loaded URLs may be omitted.'})
save(D/'unread-media.json',media)
duplicates=[]
for a,b in [('h3/hf/transformer/config.json','h3/hf/transformer_ref/config.json'),('h3/hf/FL2VA/transformer/config.json','h3/hf/Ref2VA/transformer/config.json'),('h3/hf/model_index.json','h3/hf/modular_model_index.json')]:
    duplicates.append({'a':a,'b':b,'byte_equal':(C/a).read_bytes()==(C/b).read_bytes(),'json_equal':json.loads((C/a).read_bytes())==json.loads((C/b).read_bytes()),'different_weights_not_assessed':True})
save(D/'duplicate-mapping.json',duplicates)
save(D/'previous-reading-reconciliation.json',{'scope':'Targeted local reading-ledger lookup; not a full new corpus audit','records':[{'path':'research/reading/multimodal-speech-generation-intake-design-v1.md','relationship':'Adjacent codec/TTS/dialogue theory already covered; not prior MiniMax Speech2.8 or H3 original-source reading.'},{'path':'research/reading/systems-batch143-multi-role-workflow-and-schema-evidence.jsonl','relationship':'Prior workflow JSON includes MiniMax tool schemas; not original model architecture or media validation.'},{'path':'research/reading/minimax-m3-formal-v1.md','relationship':'M3/MSA/Lab140 language/multimodal-understanding branch completed; H3 generation is separate.'}],'new_Datawhale_credit':0,'no_memory_hits':True})
print(json.dumps({'cache_files':len(ledger),'states':dict(Counter(x['state'] for x in ledger)),'images_viewed':len(images),'unread_release_media_urls':sum(len(x['media_urls_discovered']) for x in media)}))

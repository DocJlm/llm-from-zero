from pathlib import Path
import ast,hashlib,json,re,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent==read(D/'start.json')['parent_commit']=='00b34bcd5d68007d8d3029dcdd619d9b0b35982d'
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','tests'],cwd=R).strip()
contracts=read(D/'contract-checks.json');assert contracts['passed'] and contracts['check_count']==253 and contracts['render_count']==23
source=read(D/'source-reading.json');cache=read(D/'cache-file-index.json');acq=read(D/'acquisition-summary.json')
assert len(source)==80 and len(cache)==205 and acq['credential_query_alerts']==[]
for x in source+cache:assert sha(R/x['path'])==x['sha256']
pages=[json.loads(x) for x in (R/'research/reading/minimax-m3-pages-v1.jsonl').read_text(encoding='utf8').splitlines()]
assert len(pages)==30 and all(x['text_read'] and x['observation'] for x in pages) and sum(x['image_viewed'] for x in pages)==21
old_cache=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1','minimax-m2-followups-v1']:
    rows=read(R/'research'/batch/'cache-file-index.json')
    for row in rows:assert sha(R/row['path'])==row['sha256']
    old_cache.append({'batch':batch,'unchanged_files':len(rows)})
assert sum(x['unchanged_files'] for x in old_cache)==739
lab=read(R/'research/minimax-followups-formal-v1/lab139-before.json')
for x in lab:assert sha(R/x['path'])==x['sha256']
assert len(lab)==57
drafts=[]
for name in ['model-candidate.md','paper-candidate.md','experiment-design.md']:
    p=D/name;s=p.read_text(encoding='utf8');headings=re.findall(r'^## .+$',s,re.M)
    assert len(headings)==8
    answers=s.count('<details>')
    assert answers==(0 if name=='experiment-design.md' else 6)
    links=[]
    for target in re.findall(r'\]\(([^)]+)\)',s):
        if not target.startswith(('https://','http://','#')):
            q=(p.parent/target.split('#')[0]).resolve();assert q.is_file(),str(q);links.append(target)
    drafts.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'sections':8,'answers':answers,'local_links_checked':links,'display_formulas':s.count('\n$$\n')//2})
python_sources=[R/'research/prepare-minimax-m3-primary-v1.py']+list(D.glob('*.py'))
for p in python_sources:ast.parse(p.read_text(encoding='utf8'))
before=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in before:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','scope':'Fixed M3/M3.1/MSA primary reading and bounded CPU contracts;formal integration and full edition pending',
 'formal_content':305,'navigation':7,'successful_remote_sources':80,'cache_files':205,'initial_size_cap_failures':2,'bounded_retries_successful':2,'temporary_signed_redirect_queries_removed':2,
 'paper':{'version':'2606.13392v2','text_pages_read':30,'rendered_pages':30,'actually_viewed_pages':[x['page'] for x in pages if x['image_viewed']],'figures':14,'tables':6,'numbered_formulas':19,'algorithm':1,'unmapped_surrogate_codepoints_in_text':34,'math_checked_against_original_PNG':True},
 'media':{'static_technical_images_fully_read':12,'tall_image_crops_viewed':13,'animated_images':2,'frames_total':[297,380],'frames_viewed':[[0,74,148,222,296],[0,95,190,285,379]],'full_animation_reading':False},
 'CPU_contracts':{'exit_code':0,'checks':253,'successful_template_renders':23,'KL_finite_differences':2,'full_processor_import':False,'tokenizer_or_weights_loaded':False,'scope':contracts['scope']},
 'drafts':drafts,'python_AST_files':len(python_sources),'no_model_forward_backward_updates':True,'GPU_runs':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_Datawhale_reading_credit':0,'historical_records_mapped_not_reread':17,
 'old_cache':old_cache,'old_Lab139_files_unchanged':57,'docs_labs_tests_unchanged':True,'new_build_browser_preview':False,'all_started_commands_terminal':True,
 'M31_current_availability':'public nongated official HF revision9e7ebacac350497ad4a1272a2e817639bf11561c;48 rootshards plus1DSpark;no weightdownload',
 'unresolved':['Adapter page_table/cu_seqlens_k versusCuTeREADME requires actualinterface reading','M3OSWorld75.2overview/HF versus70.06detail source discrepancy','Partial GIFviewing only;not allcitedsources/thirdpartydeployments read','Originaldataset/CSR/tinytraining/Lab140 notyetimplemented;GPU remains design'],
 'next':['Targeted adopted interface contract check','PortableoriginalLab140 andM3/MSA formalpages/interactions/downloads','RemainingMiniMax/multimodal/otherfamilies/Datawhale andfullfirsteditionacceptance thenpublicrepo/Pages'],
 'public_release':False,'full_edition_acceptance':False}
writes={R/'research/minimax-m3-primary-acceptance-v1.json':pack(accept)}
note='''

> **最新续作定位（M3/M3.1与MSA一手研究）**：2026-10-23，Goal active，父00b34bcd。80远程源/205缓存固定SHA；发布正文107/34行、模型卡/配置差异/三处理器/模板/DSpark、MSA采用README/adapter/许可已读。MSA v2全文30页，原页实看21（1–12、22–30），14图6表19式。12静态图完整、两GIF各抽5帧，不计完整动画。正式仍305内容+7导航。详research/reading/minimax-m3-primary-v1.md与minimax-m3-primary-acceptance-v1.json。
>
> **新证据**：M3.1官方HF固定9e7ebaca已公开非gated、48根分片+1DSpark，仅取索引不取权重；不得再用10/19“稍后开放”描述当前。全稀疏注意力仍前三层dense FFN、混合MXFP8/NVFP4、模板adaptive/effort且旧thinking_mode无效。M3OSWorld75.2/70.06来源冲突保留；MSA索引二次项、KL逐头条件化、LSE加权合并与128K质量/1M效率分开。
>
> **检查/候选**：253有界CPU算术/模板/resize检查退出0，23成功渲染；0模型前反向更新/GPU/费用/新依赖/新代理。模型/带读候选各8节6答案，完整实验设计8节含CPU至8GPU，数据/小训练尚为设计。17旧阅读只映射，无新增Datawhale信用。用户B音频完整试听确认沿用。
>
> **直接下一步**：定点核adapter与实际interface合同，再原创Lab140便携实现、M3/MSA正式内容/交互/下载与网页验收；继续其他MiniMax/多模态/家族/Datawhale及全书验收公开。昂贵训练不新增强制实跑门槛。不要把当前GPU文档静读称完整内核审计或把抽帧称完整视频。
>
> **保护/收尾**：739旧缓存和57Lab139文件SHA保持，docs/labs/tests未改，所有命令终态，无新浏览器/预览。两个采集上限失败及重试保留，临时签名重定向查询串已移除。首LF/12558B尾/日志前缀/非MiniMax对象按字节保护；持续私有commit/push，不提前公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md'
log='''

## 2026-10-23 M3/M3.1与MSA固定一手研究

父00b34bcd；80成功源/205缓存，两个8MiB失败有界重取保留。MSAv2文字30页、21原页、14图6表19式；12静态图全看、两GIF各5帧，不称完整观看。M3/M3.1正文107/34行、采用卡片配置/代码/模板/DSpark/MSA文档adapter与许可逐范围记录，同字节去重。M31公开HF新状态已核，不取权重。OSWorld冲突、eval元数据猜映射、adapter文档合同疑点均保留。

253CPU检查一次退出0，23成功模板渲染；数学/纯resize而非模型运行。两8节6答案候选和8节CPU至8GPU完整设计落盘。0模型前反向/更新/GPU/费用/新依赖/新代理/新Datawhale信用。739旧缓存/57Lab139保持、docs/labs/tests不改，正式305+7。下一定点interface核查、Lab140便携实现与正式集成，再全部后续家族/多模态/Datawhale与整书验收公开。Goal active，B音频确认沿用，所有命令终态，持续私有备份。
'''
writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1
t='\r\n> 2026-10-23续更：M3/M3.1/MSAv2一手研究80源、30文本页/21原页、12静态图/两动画各5帧，253CPU检查及两候选/8节设计完成本批；正式305+7。M31公开权重索引已核。下一定点接口合同、Lab140便携实现与M3/MSA正式集成，再其余MiniMax/多模态/家族/Datawhale和全书验收公开。训练/GPU仍设计不新增强制实跑。详reading/minimax-m3-primary-v1.md。\r\n'
writes[p]=old[:i]+t.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n
for name in ['MiniMax-M3','MiniMax-M3.1 Flash']:
    e=next(x for x in o['entries'] if x['name']==name);e['prior_state_before_primary']=e['state'];e['state']='fixed_primary_reading_and_bounded_CPU_contracts_done_formal_Lab140_pending'
    e['primary_research']={'reading':'reading/minimax-m3-primary-v1.md','manifest':'manifests/minimax-m3-primary-v1.json','acceptance':'minimax-m3-primary-acceptance-v1.json','source_states':'minimax-m3-primary-v1/source-reading.json','paper':'2606.13392v2','model_candidate':'minimax-m3-primary-v1/model-candidate.md','paper_candidate':'minimax-m3-primary-v1/paper-candidate.md','design':'minimax-m3-primary-v1/experiment-design.md','execution':'253CPUchecks23renders;no model/weights/GPU','full_animation_reading':False}
    if name.endswith('Flash'):e['current_availability']={'checked':'2026-10-23','official_HF':'MiniMaxAI/MiniMax-M3.1-Flash','revision':'9e7ebacac350497ad4a1272a2e817639bf11561c','private':False,'gated':False,'root_weight_shards':48,'dspark_weight_files':1,'weights_downloaded':False,'first_public_date':'not inferred from createdAt'}
o['state']='MiniMax01_M1_M2_followups_formal_local_done_M3_M31_primary_done_formal_multimodal_remainingfamily_pending'
o['next']='定点核采用MSA接口合同，再原创Lab140与M3/MSA正式集成；继续其他MiniMax/多模态/家族/Datawhale及全书验收公开。'
o['reading_records'].extend(['reading/minimax-m3-primary-v1.md','reading/minimax-m3-pages-v1.jsonl','reading/minimax-m3-files-v1.jsonl']);o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+x for x in lines[1:]);new=s[:a]+rep+s[b:]
assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_cache_files':739,'old_lab139_files':57})
for p,data in writes.items():
    assert not p.exists() or p.relative_to(R).as_posix() in before
    p.write_bytes(data)
print(json.dumps({'passed':True,'sources':80,'cache':205,'drafts':len(drafts),'python_AST_files':len(python_sources),'goal':'active'}))

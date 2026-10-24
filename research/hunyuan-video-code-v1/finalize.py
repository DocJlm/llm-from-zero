from pathlib import Path
import ast,copy,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-video-code-v1'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for stage in ['acquire','components','callers','cpu-source','training-boundaries','preservation','candidates','formulas']:assert read(D/(stage+'-v1.status.json'))['exit_code']==0,stage
pres=read(D/'preservation-check.json');assert pres['passed'] and pres['old_cache_files']==3074
ledger=R/'research/reading/hunyuan-video-code-files-v1.jsonl';rows=[json.loads(s) for s in ledger.read_bytes().splitlines()];assert len(rows)==len({r['path'] for r in rows})==36
by_path={r['path']:r for r in rows}
for row in rows:
    assert rec(R/row['path'])['sha256']==row['sha256']
    for a,b in row['read_ranges']:assert 1<=a<=b<=row['lines']
one=read(D/'cpu-source-checks-v1.json');two=read(D/'cpu-training-boundaries-v1.json');assert one['passed'] and two['passed'] and one['checks']+two['checks']==78
for source in one['source_definitions']+two['source_definitions']:
    row=by_path[source['path']];assert row['sha256']==source['sha256'];coverage={n for a,b in row['read_ranges'] for n in range(a,b+1)}
    for definition in source['definitions']:
        a,b=definition['lines'];assert set(range(a,b+1))<=coverage,(source['path'],definition)
cache=[]
for p in sorted(C.rglob('*')):
    if not p.is_file():continue
    row=rec(p);state=by_path.get(row['path']);row['reading_status']=state['status'] if state else 'downloaded_not_read'
    if state:row['read_ranges']=state['read_ranges']
    if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'))
    cache.append(row)
assert len(cache)==50
counts={'cache_files':50,'actually_read_files':36,'full_text_direct':23,'full_text_exact_dedup_or_plus_differences':2,'partial_text_files':11,'downloaded_unread':14,'Datawhale_credit':0,'new_paper_reading_credit':0,'media_played_or_heard':0}
assert sum(r['status']=='full_text_read' for r in rows)==23 and sum(r['status']=='partial_text_read' for r in rows)==11
put(D/'reading-counts.json',counts);put(D/'cache-file-index.json',cache)
acquisitions=[]
for p in sorted(D.glob('acquisition*.json')):
    obj=read(p);rr=obj if isinstance(obj,list) else obj['sources']
    for r in rr:assert 'error' not in r and rec(R/r['path'])['sha256']==r['sha256']
    acquisitions.append(rec(p))
checks=[]
for p in sorted((D/'candidates').glob('*.md')):
    s=p.read_text(encoding='utf8');assert len(re.findall(r'^## \d+\.',s,re.M))==8 and s.count('<details>')==s.count('</details>')==6 and '候选v2'in s
    for target in re.findall(r'\]\(([^)\s]+)\)',s):
        if target.startswith(('http://','https://','#')):continue
        assert target.startswith('/zh-cn/'),target;assert (R/'docs'/target.removeprefix('/')).with_suffix('.md').is_file(),target
    checks.append({**rec(p),'sections':8,'answers':6,'version':2,'formal':False})
assert len(checks)==3 and read(D/'formula-check.json')['formulas']==43
put(D/'candidate-static-check.json',{'passed':True,'candidates':checks,'formula_syntax':rec(D/'formula-check.json'),'all_executed_source_definitions_within_read_ranges':True,'whole_site_or_full_model_acceptance':False})
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for n in maintenance:assert (R/n).read_bytes()==(D/'before'/n).read_bytes(),n
note=f'''
> **最新续作定位（混元视频必要源码批次完成）**：2026-10-24，Goal active，父{parent[:8]}。50固定源，23直接全文/2去重全文/11部分，14未读；78CPU检查，真实小PatchEmbed6入口/5完成、1autograd、0更新，另2解析回调。三候选v2各8节6题。详reading/hunyuan-video-code-v1.md与hunyuan-video-code-acceptance-v1.json。
>
> **直接下一**：按hunyuan-video-code-v1/adoption-contract.md完成“纸船按序转弯”原创完整设计/实现/恢复/文件评分，再三正文、实验和交互。已闭合时间方向/Q+1、首潜帧替换、基础65/SR98、SSTA代码并集与论文交集、5秒topk32、SR条件撤除/随机源；正式341+7不变。没有完整生成器/GPU/媒体质量证据。
>
> **保持与边界**：3074旧缓存/65历史/29候选锁/旧Lab与5223当前Lab151/324正式源/303张量保持。新增50缓存仅本地，无新权重/安装/API/代理/费用/Datawhale信用；diffusers/einops未安装，以明示AST/环境适配限定检查。旧试听审阅不扩，无新browser/preview，旧Chrome空白页关闭未知。所有家族/17方向/阅读/公开验收继续，私有备份，未complete。
>

'''
changes={}
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md']:
    p=R/name;before=p.read_bytes();nl='\r\n' if b'\r\n'in before else '\n';addition=('\n\n## 2026-10-24 混元视频源码采用与候选v2\n'+note) if name.endswith('implementation-log.md') else note
    if name.endswith('implementation-log.md'):addition=addition.rstrip('\n')+'\n'
    data=addition.replace('\n',nl).encode();pos=len(before) if name.endswith('implementation-log.md') else before.index(b'\n')+1;p.write_bytes(before[:pos]+data+before[pos:]);assert p.read_bytes()[:pos]+p.read_bytes()[pos+len(data):]==before
    changes[name]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'insertion_offset':pos,'insertion_bytes':len(data),'original_bytes_unchanged':True}
p=R/'research/model-source-inbox.json';raw=p.read_bytes().decode();before_all=json.loads(raw);expected=copy.deepcopy(before_all);family=next(f for f in expected['families'] if f['family']=='混元 Hunyuan');old=copy.deepcopy(family);entry=next(e for e in family['entries'] if e['name']=='视频与声音')
for item in entry['sources']:
    if item['name'] in ['HunyuanVideo','HunyuanVideo-1.5','HunyuanVideo-I2V']:item['reading']='necessary_runtime_ranges_read_and_bounded_CPU_source_checks_done; exact_partial_unread_scope_in_ledger; full_model_media_unrun'
entry.update(state='video_adopted_source_scope_and_candidates_v2_done_original_experiment_pending_audio_unread',next='按hunyuan-video-code-v1/adoption-contract.md完成原创完整视频实验，再正式页面交互；声音与全部既定范围继续。',primary_reading='reading/hunyuan-video-primary-v1.md',reading='reading/hunyuan-video-code-v1.md',primary_acceptance='hunyuan-video-primary-acceptance-v1.json',acceptance='hunyuan-video-code-acceptance-v1.json',manifest='manifests/hunyuan-video-code-v1.json',candidates=[r['path'].removeprefix('research/') for r in checks],runtime_source_adoption_complete=True,runtime_source_adoption_scope='Only adopted time/condition/mask/SR paths listed in adoption-contract; not full repositories or external frameworks',source_reading=counts,CPU_checks=78,new_neural_calls=6,new_neural_call_scope='Tiny fresh PatchEmbed forward entries: 5 complete and 1 channel rejection; no pretrained/full model',new_autograd_calls=1,new_optimizer_updates=0,analytic_training_callback_entries=2,full_framework_compatibility_verified=False)
family['state']='language_OCR_image_formal_done_video_adopted_source_done_original_experiment_pending';family['next']='按hunyuan-video-code-v1/adoption-contract.md完成原创视频实验与正式集成，再声音/其他多模态/专用、所有家族、Datawhale、17方向和公开验收。';family['reading_records'].append('reading/hunyuan-video-code-v1.md')
decoder=json.JSONDecoder();nl='\r\n' if '\r\n'in raw else '\n';marker=raw.index('"name": "视频与声音"');start=raw.rfind('{',0,marker);prior,n=decoder.raw_decode(raw[start:]);assert prior==next(e for e in old['entries'] if e['name']=='视频与声音');indent=' '*max(0,len(raw[raw.rfind('\n',0,marker)+1:marker])-2);replacement=json.dumps(entry,ensure_ascii=False,indent=2).replace('\n',nl+indent);raw=raw[:start]+replacement+raw[start+n:]
for key in ['state','next']:
    a=json.dumps(old[key],ensure_ascii=False);b=json.dumps(family[key],ensure_ascii=False);assert raw.count(a)==1;raw=raw.replace(a,b,1)
fm=raw.index('"family": "混元 Hunyuan"');kp=raw.index('"reading_records":',fm);pos=raw.index('[',kp);prior,n=decoder.raw_decode(raw[pos:]);assert prior==old['reading_records'];indent=' '*len(raw[raw.rfind('\n',0,kp)+1:kp]);replacement=json.dumps(family['reading_records'],ensure_ascii=False,indent=2).replace('\n',nl+indent);raw=raw[:pos]+replacement+raw[pos+n:];assert json.loads(raw)==expected;p.write_bytes(raw.encode())
changes[p.relative_to(R).as_posix()]={'before_sha256':rec(D/'before/research/model-source-inbox.json')['sha256'],'after_sha256':rec(p)['sha256'],'only_entry':'视频与声音','other_family_fields_changed':['state','next','reading_records'],'outside_target_ranges_bytes_unchanged':True,'deep_equality_verified':True}
put(D/'maintenance-preservation.json',{'passed':True,'changes':changes})
sources=sorted(D.glob('*.py'))+sorted(D.glob('*.mjs'))+sorted((D/'candidates').glob('*.md'))+sorted((D/'fixtures').glob('*.json'))+[D/'adoption-contract.md',R/'research/reading/hunyuan-video-code-v1.md',ledger]
put(D/'final-draft-source-lock.json',[rec(p) for p in sources])
manifest={'date':'2026-10-24','parent_commit':parent,'github':read(D/'acquisition-source.json')['identities'],'primary_material_manifest':'research/manifests/hunyuan-video-primary-v1.json','acquisition_records':acquisitions,'reading_counts':counts,'reading_ledger':rec(ledger),'cache_index':rec(D/'cache-file-index.json'),'scheduler_dedup_map':rec(D/'scheduler-dedup-map.json'),'CPU_evidence':[rec(D/'cpu-source-checks-v1.json'),rec(D/'cpu-training-boundaries-v1.json')],'candidates':checks,'source_lock':rec(D/'final-draft-source-lock.json'),'scope':'Bounded necessary source paths; body-preserving AST loading with declared external adapters; full model/framework/GPU unverified','raw_upstream_committed':False,'license_scope':'Unmodified source headers and pinned community/Apache licenses remain in ignored cache; committed programs inspect source definitions by hash and contain original harnesses, not upstream snapshots. See primary license identity records.'}
put(R/'research/manifests/hunyuan-video-code-v1.json',manifest)
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_source_adoption_stage':True,'formal_content':341,'navigation':7,'new_formal_pages':0,'reading':counts,'cache_files':50,'cache_bytes':sum(r['bytes'] for r in cache),'CPU_checks':78,'candidate_pages':3,'candidate_sections_each':8,'candidate_questions_each':6,'formula_syntax_checks':43,'display_formulas':7,'source_files_locked':len(sources),'experiment_full_design_complete':False,'experiment_implemented':False,'upstream_full_runtime':False,'framework_compatibility_verified':False,'new_neural_accounting':one['new_neural_accounting'],'analytic_training_callback_entries':2,'GPU':0,'inference_APIs':0,'downloaded_weights':0,'dependencies_installed':0,'new_agents':0,'fees':0,'Datawhale_credit':0,'media_played':0,'new_browser_preview':False,'old_Chrome_blank_page_closure':'unknown; no new closure claim','public_release':False,'whole_book_complete':False,'family_complete':False,'preservation':rec(D/'preservation-check.json'),'maintenance':rec(D/'maintenance-preservation.json'),'evidence':{n:rec(D/n) for n in ['reading-counts.json','cpu-source-checks-v1.json','cpu-training-boundaries-v1.json','candidate-adoption-changes.json','candidate-static-check.json','formula-check.json','final-draft-source-lock.json']},'next':'adoption-contract.md: original complete conditional-video experiment, recovery and file scoring, then formal pages and widgets; retain all approved book scope'}
put(R/'research/hunyuan-video-code-acceptance-v1.json',accept);print({'bounded_stage_complete':True,'read_files':36,'cache_files':50,'cache_bytes':accept['cache_bytes'],'CPU_checks':78,'source_files_locked':len(sources),'formal_content':341,'goal':'active'})

from pathlib import Path
import json,hashlib,re,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-video-primary-v1'
def read(p):return json.loads(p.read_bytes())
def rows(p):return [json.loads(s) for s in p.read_bytes().splitlines()]
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for stage in ['intake','extraction','render','supplements','configs','arithmetic','formulas','preservation']:assert read(D/(stage+'-v1.status.json'))['exit_code']==0,stage
pres=read(D/'preservation-check.json');assert pres['passed']
maths=read(D/'teaching-arithmetic-v1.json');assert maths['all_passed'] and maths['check_count']==58
formulas=read(D/'formula-check.json');assert formulas['passed'] and formulas['formulas']==43
ledger=R/'research/reading/hunyuan-video-primary-files-v1.jsonl';files=rows(ledger);assert len(files)==len({r['path'] for r in files})==43
for row in files:assert rec(R/row['path'])['sha256']==row['sha256']
page_records=[]
for name,n in [('hunyuan-video-v6-pages-v1.jsonl',35),('hunyuan-video15-v2-pages-v1.jsonl',14)]:
    rr=rows(R/'research/reading'/name);assert len(rr)==n
    for row in rr:assert rec(R/row['text_path'])['sha256']==row['sha256']
    page_records+=rr
visual=rows(D/'visual-reading.jsonl');assert len(visual)==len({(r['paper'],r['page']) for r in visual})==34
for row in visual:assert rec(R/row['path'])['sha256']==row['sha256']
by_path={r['path']:r['status'] for r in files+visual};by_path.update({r['text_path']:r['status'] for r in page_records})
cache=[]
for p in sorted(C.rglob('*')):
    if not p.is_file():continue
    row=rec(p)
    if row['path'] in by_path:row['reading_status']=by_path[row['path']]
    elif p.suffix=='.pdf':row['reading_status']='all_extracted_text_read_selected_page_images_only'
    elif p.name in ['head.json','tree.json','hf-api.json'] or p.suffix=='.html':row['reading_status']='identity_and_file_inventory_or_version_fields_only'
    elif 'dedup-differences' in p.parts:row['reading_status']='all_difference_text_read_no_extra_credit'
    elif '.layout' in p.name:row['reading_status']='derived_extraction_no_extra_credit_see_page_ledger'
    else:row['reading_status']='downloaded_not_read'
    cache.append(row)
put(D/'cache-file-index.json',cache)
acqs=[]
for p in sorted(D.glob('acquisition*.json')):
    obj=read(p);rr=obj if isinstance(obj,list) else obj.get('sources',[])
    for row in rr:
        assert 'error' not in row,row
        assert rec(R/row['path'])['sha256']==row['sha256']
    acqs.append(rec(p))
candidates=[];links=[]
for p in sorted((D/'candidates').glob('*.md')):
    text=p.read_text(encoding='utf8');assert len(re.findall(r'^## \d+\.',text,re.M))==8
    assert text.count('<details>')==text.count('</details>')==6
    assert text.count('<summary>')==text.count('</summary>')==6
    assert '维护状态' in text and '候选v1' in text
    for target in re.findall(r'\]\(([^)\s]+)\)',text):
        if target.startswith(('https://','http://','#')):continue
        dest=R/'docs'/target.removeprefix('/') if target.startswith('/zh-cn/') else p.parent/target
        if not dest.suffix:dest=dest.with_suffix('.md')
        assert dest.is_file(),(p,target);links.append({'from':p.relative_to(R).as_posix(),'target':dest.relative_to(R).as_posix()})
    candidates.append({**rec(p),'sections':8,'questions':6,'formal':False})
assert len(candidates)==3
put(D/'candidate-static-check.json',{'passed':True,'candidates':candidates,'existing_local_links':links,'formula_check':rec(D/'formula-check.json'),'not_formal_site_acceptance':True})
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note=f'''
> **最新续作定位（混元视频原文批次完成）**：2026-10-24，Goal active，父{parent[:8]}。原版v6与1.5v2共49页文字/34页原页图，43文件（31直接全文/12去重全文），三候选各8节6题；9组58算术与43公式语法通过。详reading/hunyuan-video-primary-v1.md和hunyuan-video-primary-acceptance-v1.json。
>
> **直接下一与边界**：按hunyuan-video-primary-v1/adoption-next.md核时间方向/首帧条件/SSTA掩码与SR98通道等采用源码，再原创“纸船按序转弯”完整实验及正式页交互。正式341+7不变；Foley/AuK仅身份发现、README未读，新音视频均未播放/听核，0神经/GPU/API/权重/安装/代理/费用/Datawhale信用。旧试听审阅不扩。
>
> **保持**：2923旧缓存/65历史/28候选锁/旧Lab与5223当前Lab151/324当前正式源/303张量通过；新{len(cache)}缓存仅本地。时间记法、SSTA N/B与AND、计时口径、根JSON尾逗号、许可文本差异保留。无新browser/preview，旧Chrome空白页关闭未知。全部家族/17方向/多模态/阅读/公开验收继续，私有备份，未complete。
>

'''
changes={}
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md']:
    p=R/name;before=p.read_bytes();nl='\r\n' if b'\r\n' in before else '\n'
    addition=(('\n\n## 2026-10-24 混元视频原文、候选与算术\n' if name.endswith('implementation-log.md') else '')+note).replace('\n',nl).encode()
    pos=len(before) if name.endswith('implementation-log.md') else before.index(b'\n')+1
    p.write_bytes(before[:pos]+addition+before[pos:]);assert p.read_bytes()[:pos]+p.read_bytes()[pos+len(addition):]==before
    changes[name]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'insertion_offset':pos,'insertion_bytes':len(addition),'original_bytes_unchanged':True}
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();before_all=json.loads(s);expected=copy.deepcopy(before_all);family=next(f for f in expected['families'] if f['family']=='混元 Hunyuan');old_family=copy.deepcopy(family)
entry=next(e for e in family['entries'] if e['name']=='视频与声音');identities=read(D/'acquisition-intake.json')['identities'];hf=read(D/'acquisition-hf-cards.json')['identities']
keymap={'HunyuanVideo':'video','HunyuanVideo-1.5':'video15','HunyuanVideo-I2V':'i2v','HunyuanVideo-Foley':'foley','AuK':'auk'}
for source in entry['sources']:
    key=keymap[source['name']];source['pinned_commit']=identities[key]['sha'];source['reading']='identity_and_tree_fields_only; README_downloaded_not_read' if key in ['foley','auk'] else 'README_and_scoped_primary_texts_configs_read; runtime_source_and_media_pending'
entry.update(state='video_primary_reading_candidates_and_arithmetic_done_runtime_adoption_pending_audio_unread',next='按hunyuan-video-primary-v1/adoption-next.md核视频采用源码，完成原创实验与正式集成；声音另读报告/材料。',reading='reading/hunyuan-video-primary-v1.md',acceptance='hunyuan-video-primary-acceptance-v1.json',manifest='manifests/hunyuan-video-primary-v1.json',paper_text_pages=49,paper_visual_pages=34,full_text_files_direct=31,full_text_files_dedup=12,candidates=[r['path'].removeprefix('research/') for r in candidates],arithmetic_checks=58,formula_syntax_checks=43,runtime_source_adoption_complete=False,formal_integration=False,experiment_full_design_complete=False,experiment_implemented=False,new_neural_calls=0,remote_media_played_or_heard=0)
family['state']='language_OCR_image_formal_done_video_primary_read_remaining_full_book_pending';family['next']='按hunyuan-video-primary-v1/adoption-next.md继续视频源码/原创实验/正式集成，再声音/其他多模态/专用、全部家族、Datawhale、17方向与公开验收。';family['reading_records'].append('reading/hunyuan-video-primary-v1.md')
decoder=json.JSONDecoder();nl='\r\n' if '\r\n' in s else '\n'
marker=s.index('"name": "视频与声音"');start=s.rfind('{',0,marker);prior,length=decoder.raw_decode(s[start:]);assert prior==next(e for e in old_family['entries'] if e['name']=='视频与声音')
indent=' '*max(0,len(s[s.rfind('\n',0,marker)+1:marker])-2);replacement=json.dumps(entry,ensure_ascii=False,indent=2).replace('\n',nl+indent);s=s[:start]+replacement+s[start+length:]
for key in ['state','next']:
    old=json.dumps(old_family[key],ensure_ascii=False);new=json.dumps(family[key],ensure_ascii=False);assert s.count(old)==1;s=s.replace(old,new,1)
familypos=s.index('"family": "混元 Hunyuan"');keypos=s.index('"reading_records":',familypos);pos=s.index('[',keypos);prior,length=decoder.raw_decode(s[pos:]);assert prior==old_family['reading_records'];indent=' '*len(s[s.rfind('\n',0,keypos)+1:keypos]);replacement=json.dumps(family['reading_records'],ensure_ascii=False,indent=2).replace('\n',nl+indent);s=s[:pos]+replacement+s[pos+length:]
assert json.loads(s)==expected;p.write_bytes(s.encode());changes[p.relative_to(R).as_posix()]={'before_sha256':rec(D/'before/research/model-source-inbox.json')['sha256'],'after_sha256':rec(p)['sha256'],'only_entry':'视频与声音','other_family_fields_changed':['state','next','reading_records'],'outside_target_ranges_bytes_unchanged':True,'deep_equality_verified':True}
put(D/'maintenance-preservation.json',{'passed':True,'changes':changes})
sources=sorted(D.glob('*.py'))+sorted(D.glob('*.mjs'))+sorted((D/'candidates').glob('*.md'))+[D/'adoption-next.md',D/'visual-reading.jsonl',R/'research/reading/hunyuan-video-primary-v1.md',ledger,R/'research/reading/hunyuan-video-v6-pages-v1.jsonl',R/'research/reading/hunyuan-video15-v2-pages-v1.jsonl']
put(D/'final-draft-source-lock.json',[rec(p) for p in sources])
counts=read(D/'reading-counts.json')
manifest={'date':'2026-10-24','parent_commit':parent,'scope':'Primary text and selected static figures, pinned cards/configs, original candidates and scalar arithmetic; no runtime-source adoption or neural execution','github':identities,'huggingface':hf,'papers':[{'arxiv':'2412.03603v6','pages':35,**rec(C/'papers/video-v6.pdf')},{'arxiv':'2511.18870v2','pages':14,**rec(C/'papers/video15-v2.pdf')}],'acquisition_records':acqs,'cache_index':rec(D/'cache-file-index.json'),'reading_counts':counts,'reading_ledgers':[rec(ledger),rec(R/'research/reading/hunyuan-video-v6-pages-v1.jsonl'),rec(R/'research/reading/hunyuan-video15-v2-pages-v1.jsonl'),rec(D/'visual-reading.jsonl')],'dedup_maps':[rec(D/n) for n in ['hf-readme-line-mapping.json','license-notice-line-mapping.json','hf-license-mapping.json']],'config_observations':rec(D/'config-parse-observations.json'),'candidates':candidates,'source_lock':rec(D/'final-draft-source-lock.json'),'upstream_snapshots_committed':False,'temporary_signed_redirect_queries_committed':False,'license_scope':'Pinned custom community licenses and notices retained in ignored cache; only original prose, scalar checks, metadata and reading records committed. Further code adoption must preserve applicable origins/licenses.'}
put(R/'research/manifests/hunyuan-video-primary-v1.json',manifest)
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_primary_reading_stage':True,'formal_content':341,'navigation':7,'new_formal_pages':0,'reading':counts,'cache_files':len(cache),'cache_bytes':sum(r['bytes'] for r in cache),'candidate_pages':3,'candidate_sections_each':8,'candidate_questions_each':6,'arithmetic_groups':9,'arithmetic_checks':58,'formula_syntax_checks':43,'display_formulas':7,'experiment_full_design_complete':False,'experiment_implemented':False,'upstream_runtime_source_adoption_complete':False,'new_neural_forward_backward_optimizer_calls':0,'GPU':0,'inference_APIs':0,'weights':0,'dependencies':0,'new_agents':0,'fees':0,'new_Datawhale_credit':0,'remote_media_played':0,'public_release':False,'whole_book_complete':False,'family_complete':False,'new_browser_preview':False,'old_Chrome_blank_page_closure':'unknown after previous tool removal; no new closure claim','preservation':rec(D/'preservation-check.json'),'maintenance':rec(D/'maintenance-preservation.json'),'evidence':{n:rec(D/n) for n in ['reading-counts.json','visual-reading.jsonl','config-parse-observations.json','teaching-arithmetic-v1.json','formula-check.json','candidate-static-check.json','final-draft-source-lock.json']},'next':'adoption-next.md: necessary runtime sources -> original complete video experiment -> formal pages/widgets; then audio and all approved remaining book work'}
put(R/'research/hunyuan-video-primary-acceptance-v1.json',accept)
print({'stage_complete':True,'cache_files':len(cache),'cache_bytes':accept['cache_bytes'],'reading_files':43,'paper_text_pages':49,'page_images_viewed':34,'source_lock_files':len(sources),'formal_content':341,'goal':'active'})

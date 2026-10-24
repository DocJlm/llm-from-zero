from pathlib import Path
import json,hashlib,subprocess,re,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent==read(D/'start.json')['parent_commit']
stages=['intake','extraction','render','render-image30','supplements','hf','configs','final-figures','lfs','reading-supplement','arithmetic','preservation']
for stage in stages:assert read(D/(stage+'-v1.status.json'))['exit_code']==0,stage
preservation=read(D/'preservation-check.json');assert preservation['passed']
numbers=read(D/'teaching-arithmetic-v1.json');assert numbers['passed'] and numbers['check_count']==54
ledger=R/'research/reading/hunyuan-image-primary-files-v1.jsonl';rows=[json.loads(x) for x in ledger.read_bytes().splitlines()]
assert len(rows)==97 and len({x['path'] for x in rows})==97
for row in rows:assert rec(R/row['path'])['sha256']==row['sha256']
counts=read(D/'reading-counts.json');assert counts['total_records']==97
visual=read(D/'visual-reading-v1.json');assert len(visual['rows'])==28
for row in visual['rows']:assert rec(R/row['path'])['sha256']==row['sha256']
reading_by_path={r['path']:r for r in rows}
cache=[]
for p in sorted(C.rglob('*')):
    if not p.is_file():continue
    row=rec(p);state=reading_by_path.get(row['path'])
    if state:row.update(reading_status=state['status'],reading_scope=state['scope'])
    elif p.suffix=='.pdf':row.update(reading_status='extracted_text_all_pages_read_selected_visuals_only',reading_scope='See page-level ledger and visual-reading-v1.json; not every gallery image inspected.')
    elif p.name in ['head.json','tree.json','metadata.json','tencent-image-list.json']:row.update(reading_status='metadata_fields_inspected_only',reading_scope='Identity, revision and file inventory; not runtime-source reading.')
    elif p.suffix=='.png' and p.read_bytes().startswith(b'version https://git-lfs.github.com/spec/v1'):
        row.update(reading_status='LFS_pointer_metadata_inspected_not_image',reading_scope='OID/size linked to separately fetched media.')
    else:row.update(reading_status='not_full_read_or_not_viewed',reading_scope='Downloaded or derived only unless another exact path/range is credited in ledger.')
    cache.append(row)
assert len(cache)==125 and sum(x['bytes'] for x in cache)==88463167
save(D/'cache-file-index.json',cache)
acquisitions=[]
for p in sorted(D.glob('acquisition*.json')):
    obj=read(p);records=obj if isinstance(obj,list) else obj.get('sources',[])
    for row in records:
        assert 'error' not in row,row.get('path')
        assert rec(R/row['path'])['sha256']==row['sha256']
    acquisitions.append(rec(p))
candidate_rows=[]
for p in sorted((D/'candidates').glob('*.md')):
    s=p.read_text(encoding='utf8');sections=re.findall(r'^## \d+\.',s,re.M);questions=re.findall(r'^[1-6]\. ',s,re.M)
    assert len(sections)==8 and len(questions)==6,p
    assert '候选' in s and '源码' in s and '维护状态' in s,p
    candidate_rows.append({**rec(p),'sections':8,'questions':6,'formal':False})
assert len(candidate_rows)==3
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
sources=sorted(D.glob('*.py'))+sorted((D/'candidates').glob('*.md'))+[D/'adoption-next.md',R/'research/reading/hunyuan-image-primary-v1.md',ledger]
assert len(sources)==len(set(sources))
save(D/'final-draft-source-lock.json',[rec(p) for p in sources])
identities=read(D/'acquisition-intake.json')['identities'];hf=read(D/'acquisition-hf-cards.json')['identities']
manifest={'date':'2026-10-24','parent_commit':parent,'scope':'Primary-source reading, config inspection and original mathematical fixtures; runtime adoption pending','github':identities,'huggingface':hf,'additional_HF_DiT12_revision':'9f341259956a54419e407b93c3282756c14b9930','papers':[{'arxiv':'2405.08748v1','pages':25,**rec(C/'papers/dit-v1.pdf')},{'arxiv':'2509.23951v3','pages':17,**rec(C/'papers/image30-v3.pdf')}],'acquisitions':acquisitions,'cache_index':rec(D/'cache-file-index.json'),'reading_ledger':rec(ledger),'reading_counts':counts,'visual_record':rec(D/'visual-reading-v1.json'),'card_dedup_map':rec(D/'card-duplicate-map.json'),'card_reading_completion':rec(D/'card-reading-completion.json'),'license_dedup_map':rec(D/'license-duplicate-map.json'),'original_teaching_checks':rec(D/'teaching-arithmetic-v1.json'),'candidates':candidate_rows,'draft_lock':rec(D/'final-draft-source-lock.json'),'license_scope':'Original prose and arithmetic only are committed; source snapshots, images, weights and dependencies stay outside Git. Preserve pinned custom community-license identities for any later adoption.','temporary_signed_redirect_queries_committed':False,'new_weights_or_upstream_runtime_execution':False}
save(R/'research/manifests/hunyuan-image-primary-v1.json',manifest)
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_primary_reading_stage':True,'formal_content':337,'navigation':7,'new_formal_pages':0,'reading':counts,'cache_files':125,'cache_bytes':88463167,'arithmetic_groups':10,'arithmetic_checks':54,'candidate_pages':3,'candidate_sections_each':8,'candidate_questions_each':6,'experiment_full_design_complete':False,'experiment_implemented':False,'upstream_runtime_source_adoption_complete':False,'new_neural_forward_backward_optimizer_calls':0,'GPU':0,'inference_APIs':0,'weights':0,'dependencies':0,'new_agents':0,'fees':0,'new_Datawhale_credit':0,'public_release':False,'whole_book_complete':False,'family_complete':False,'new_browser_preview':False,'old_Chrome_blank_page_closure':'unknown after prior tool removal; not silently closed','preservation':rec(D/'preservation-check.json'),'maintenance':{'before_scope':maintenance,'method':'Additive reversible Markdown inserts; exact JSON-entry and root-field substitutions with deep-equality checks.'},'evidence':{p.name:rec(p) for p in [D/'reading-counts.json',D/'visual-reading-v1.json',D/'card-reading-completion.json',D/'teaching-arithmetic-v1.json',D/'final-draft-source-lock.json']},'next':'adoption-next.md: adopted source paths -> complete original experiment design/implementation/recovery -> formal pages/widgets; continue all approved families, Datawhale and final public acceptance.'}
save(R/'research/hunyuan-image-primary-acceptance-v1.json',accept)
note=f'''
> **最新续作定位（混元图像生成原文批次完成）**：2026-10-24，Goal active，父{parent[:8]}。DiT v1与Image3 v3共42页文字/22页图表，20直接全文+5去重全文+2部分，另6图；97逐项阅读记录。三候选各8节6题，10组54算术检查通过。详reading/hunyuan-image-primary-v1.md与hunyuan-image-primary-acceptance-v1.json。
>
> **边界与直接下一**：正式337+7不变；采用源码、原创图像实验完整设计/实现、正式页交互待续，按hunyuan-image-primary-v1/adoption-next.md。2.1独立报告未取得、3.5官网仅JS壳、20B与80B少步身份分开。0神经/GPU/推理API/权重/依赖/新代理/费用/Datawhale信用；旧试听审阅不扩。
>
> **保持**：2760旧缓存/65历史/六Lab/24候选锁/{preservation['current_formal_unique_files']}当前正式源/78张量通过；新125缓存88463167B仅本地。Git LFS指针已取实际图并核OID；临时重定向签名不提交。无新browser/preview，旧Chrome空白页关闭未知。私有备份，全部既定范围继续，未公开/complete。
>

'''
changes={}
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：混元图像生成原文42页文字/22页图表、20直接+5去重全文/2部分、6图，三候选各8节6题与54算术检查完成；正式337+7不变。按hunyuan-image-primary-v1/adoption-next.md继续必要采用源码、原创实验完整设计/实现与正式集成，再所有既定多模态/家族/Datawhale/整书公开。Goal active，持续私有备份。\n\n')]:
    p=R/name;before=p.read_bytes();i=before.index(b'\n')+1;addition=addition.encode('utf8')
    p.write_bytes(before[:i]+addition+before[i:]);assert p.read_bytes().replace(addition,b'',1)==before
    changes[name]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'reversible_addition':True}
p=R/'research/implementation-log.md';before=p.read_bytes();addition=('\n\n## 2026-10-24 混元图像生成原文与候选\n'+note).encode('utf8');p.write_bytes(before+addition);assert p.read_bytes()[:-len(addition)]==before
changes[p.relative_to(R).as_posix()]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'append_only':True}
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode('utf8');decoder=json.JSONDecoder()
start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));family,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];expected=copy.deepcopy(family)
a=part.rfind('{',0,part.index('"name": "图像生成"'));entry,z=decoder.raw_decode(part[a:]);b=a+z
new=copy.deepcopy(entry)
for source,key in zip(new['sources'],['dit','image21','image30']):
    source.update(pinned_commit=identities[key]['sha'],reading='README_full_text_and_selected_primary_materials_read; runtime_source_pending')
new.update(state='primary_reports_cards_configs_read_candidates_and_arithmetic_done_source_adoption_pending',next='按hunyuan-image-primary-v1/adoption-next.md核采用源码，再完整原创实验与正式集成；2.1独立报告/3.5正文未取得，未知保持。',reading='reading/hunyuan-image-primary-v1.md',acceptance='hunyuan-image-primary-acceptance-v1.json',manifest='manifests/hunyuan-image-primary-v1.json',paper_text_pages=42,paper_visual_pages=22,full_text_files_direct=20,full_text_files_dedup=5,partial_text_files=2,standalone_images_viewed=6,candidates=[x['path'].removeprefix('research/') for x in candidate_rows],arithmetic_checks=54,runtime_source_adoption_complete=False,formal_integration=False,experiment_full_design_complete=False,experiment_implemented=False,new_neural_calls=0)
part=part[:a]+json.dumps(new,ensure_ascii=False,indent=2).replace('\n','\n        ')+part[b:]
expected['entries']=[new if x.get('name')=='图像生成' else x for x in expected['entries']]
updates={'state':'language_and_OCR_formal_done_image_primary_reading_done_runtime_and_remaining_multimodal_pending','next':'按hunyuan-image-primary-v1/adoption-next.md完成图像采用源码、原创实验与正式集成，继续视频声音等多模态、其余家族、Datawhale真实阅读与整书验收公开。','last_checked':'2026-10-24','reading_records':family['reading_records']+['reading/hunyuan-image-primary-v1.md']}
for key,value in updates.items():
    match=re.search(r'(?m)^      "'+re.escape(key)+r'": ',part);assert match,key
    pos=match.end();_,length=decoder.raw_decode(part[pos:])
    part=part[:pos]+json.dumps(value,ensure_ascii=False,indent=2).replace('\n','\n      ')+part[pos+length:];expected[key]=value
assert json.loads(part)==expected
new_s=s[:start]+part+s[end:];old_all=json.loads(s);expected_all=copy.deepcopy(old_all)
expected_all['families']=[expected if x['family']=='混元 Hunyuan' else x for x in expected_all['families']]
assert json.loads(new_s)==expected_all
assert new_s[:start]==s[:start] and new_s[start+len(part):]==s[end:]
inbox.write_bytes(new_s.encode('utf8'))
changes['research/model-source-inbox.json']={'before_sha256':hashlib.sha256(s.encode('utf8')).hexdigest(),'after_sha256':rec(inbox)['sha256'],'outside_family_bytes_unchanged':True,'other_entries_semantically_unchanged':True}
save(D/'maintenance-preservation.json',{'passed':True,'changes':changes})
print(json.dumps({'bounded_stage_complete':True,'formal_content':337,'navigation':7,'reading_records':97,'cache_files':125,'checks':54,'candidate_pages':3,'draft_source_files':len(sources),'formal_preserved':preservation['current_formal_unique_files'],'goal':'active'},ensure_ascii=False))

from pathlib import Path
import json,hashlib,subprocess,re,copy,collections
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent==read(D/'start.json')['parent_commit']
for stage in ['acquisition','followups','dit-contracts','image21-contracts','image30-packing','image30-runtime','preservation']:
    assert read(D/(stage+'-v1.status.json'))['exit_code']==0,stage
pres=read(D/'preservation-check.json');assert pres['passed']
ledger=R/'research/reading/hunyuan-image-code-files-v1.jsonl'
rows=[json.loads(x) for x in ledger.read_bytes().splitlines()];by_path={r['path']:r for r in rows}
assert len(rows)==len(by_path)==34
assert collections.Counter(r['status'] for r in rows)=={'full_text_read':33,'partial_text_read':1}
acq=[]
for name in ['acquisition-v1.json','acquisition-followups.json']:acq+=read(D/name)['sources']
sources={r['path']:r for r in acq};assert len(sources)==35
for row in acq:
    assert rec(R/row['path'])['sha256']==row['sha256']
    assert len((R/row['path']).read_text(encoding='utf8').splitlines())==row['lines']
for row in rows:
    assert row['sha256']==sources[row['path']]['sha256']
    assert all(1<=a<=b<=sources[row['path']]['lines'] for a,b in row['ranges'])
    if row['status']=='full_text_read':assert row['ranges']==[[1,sources[row['path']]['lines']]]
cache=[]
for p in sorted(C.rglob('*')):
    if not p.is_file():continue
    row=rec(p);state=by_path.get(row['path']);source=sources[row['path']]
    row.update(repository=source['repository'],revision=source['revision'],repository_path=source['repository_path'],url=source['url'],lines=source['lines'],reading_status=state['status'] if state else 'downloaded_not_read',read_ranges=state['ranges'] if state else [])
    cache.append(row)
assert len(cache)==35
assert [r['repository_path'] for r in cache if r['reading_status']=='downloaded_not_read']==['hunyuan_image_3/cache_utils.py']
save(D/'cache-file-index.json',cache)
runtime=[];exec_rows=[]
for name in ['dit-contracts','image21-contracts','image30-packing','image30-runtime']:
    obj=read(D/(name+'-v1.json'));assert obj['passed'] and len(obj['checks'])==obj['check_count']
    assert len(set(obj['checks']))==len(obj['checks'])
    executed=obj.get('executed_source_definitions',obj.get('executed_source',[]))
    for item in executed:
        assert item['sha256']==sources[item['path']]['sha256']
        a,b=item['lines'];assert any(x<=a and b<=y for x,y in by_path[item['path']]['ranges']),item
        exec_rows.append({'run':name,**item})
    runtime.append({'name':name,'checks':obj['check_count'],'result':rec(D/(name+'-v1.json')),'status':rec(D/(name+'-v1.status.json')),'calls':obj.get('calls',{'neural_forwards':0,'autograd_calls':0,'optimizer_steps':0})})
assert sum(x['checks'] for x in runtime)==131
save(D/'executed-source-map.json',{'scope':'Only listed definitions/statements, not whole modules or model runs','records':exec_rows})
counts={'source_files':35,'full_text_files':33,'partial_files':1,'unread_files':1,'reading_records':34,'CPU_checks':131,'genuine_small_component_top_level_forwards':15,'autograd_calls':9,'optimizer_steps':0,'transparent_model_replacement_drivers':12,'full_model_runs':0}
save(D/'reading-and-runtime-counts.json',counts)
candidate_rows=[];known={(r['repository'],r['revision'],r['repository_path']) for r in acq}
for item in read(D/'candidate-before-map.json'):
    assert rec(R/item['source'])['sha256']==item['source_sha256']
    p=R/item['target'];s=p.read_text(encoding='utf8')
    assert len(re.findall(r'^## \d+\.',s,re.M))==8
    assert len(re.findall(r'^[1-6]\. ',s,re.M))==6
    assert '源码核对候选' in s and 'v2' in s
    assert rec(p)['sha256']!=item['source_sha256']
    for url in re.findall(r'https://github.com/([^/]+/[^/]+)/blob/([^/]+)/([^\s)#]+)',s):assert url in known,url
    candidate_rows.append({**rec(p),'sections':8,'questions':6,'formal':False,'revision':'v2'})
assert len(candidate_rows)==3
prior_index=read(R/'research/hunyuan-image-primary-v1/cache-file-index.json')
prereqs=[r for r in prior_index if Path(r['path']).name in ['LICENSE','LICENSE.txt','config.json']]
for row in prereqs:assert rec(R/row['path'])['sha256']==row['sha256']
save(D/'prior-config-license-links.json',{'prior_manifest':rec(R/'research/manifests/hunyuan-image-primary-v1.json'),'files':prereqs,'scope':'Inherited read/config/license identities; no new reading credit.'})
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
locked=sorted(D.glob('*.py'))+sorted((D/'candidates').glob('*.md'))+[D/'adoption-contract.md',D/'WORKING-NOTES.md',ledger,R/'research/reading/hunyuan-image-code-v1.md']
save(D/'final-draft-source-lock.json',[rec(p) for p in locked])
identities=read(D/'acquisition-v1.json')['identities']
manifest={'date':'2026-10-24','parent_commit':parent,'scope':'Adopted source paths and small CPU components; not full framework execution','github':identities,'cache_index':rec(D/'cache-file-index.json'),'reading_ledger':rec(ledger),'counts':counts,'execution_map':rec(D/'executed-source-map.json'),'runtime':runtime,'candidates':candidate_rows,'draft_lock':rec(D/'final-draft-source-lock.json'),'inherited_configs_and_licenses':rec(D/'prior-config-license-links.json'),'license_scope':'Pinned custom community licenses remain in ignored upstream cache. No upstream source snapshots, weights or media are redistributed by this batch. Authored harnesses extract explicitly recorded definitions locally; adaptations and boundaries are in adoption-contract.md.','new_weights_dependencies_GPU_inference_API_agents_fees':False}
save(R/'research/manifests/hunyuan-image-code-v1.json',manifest)
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_adopted_source_stage':True,'counts':counts,'necessary_source_reading_complete':True,'all_downloaded_source_read':False,'full_model_execution':False,'full_environment_compatibility_claim':False,'training_or_image_quality_claim':False,'formal_content':337,'navigation':7,'new_formal_pages':0,'candidates':3,'sections_each':8,'questions_each':6,'experiment_full_design_complete':False,'experiment_implemented':False,'whole_book_complete':False,'family_complete':False,'public_release':False,'new_GPU':0,'new_inference_APIs':0,'new_weights':0,'new_dependencies':0,'new_agents':0,'fees':0,'new_Datawhale_credit':0,'new_browser_preview':False,'old_Chrome_blank_page_closure':'unknown after tool removal','preservation':rec(D/'preservation-check.json'),'evidence':{p.name:rec(p) for p in [D/'reading-and-runtime-counts.json',D/'executed-source-map.json',D/'final-draft-source-lock.json',D/'adoption-contract.md']},'warnings':'One preserved DiT requires_grad-to-float warning; checks passed. No rerun to remove it.','next':'Complete original condition-editing experiment design/implementation/recovery, then formal pages/widgets. Continue every approved family, Datawhale reading and whole-book public acceptance.'}
save(R/'research/hunyuan-image-code-acceptance-v1.json',accept)
note=f'''
> **最新续作定位（混元图像采用源码批次完成）**：2026-10-24，Goal active，父{parent[:8]}。固定源码35文件：33全文/1部分/1可选Taylor容器未读；四组CPU共131检查，15真实小组件顶层前向、9autograd、0优化器，12次明示非模型替身驱动。三候选v2各8节6题；详reading/hunyuan-image-code-v1.md、hunyuan-image-code-v1/adoption-contract.md及hunyuan-image-code-acceptance-v1.json。
>
> **直接下一**：原创“改一格，留住其他格”的完整设计、实现、训练/采样恢复，再正式模型页、两带读、Lab和交互。当前仅实验方向，未占Lab编号、未完成设计。正式337+7不变；完整生成模型未跑，不能将缓存小对照或解析场Euler恢复称模型复现。
>
> **保持**：2885旧缓存/65历史/25候选锁/六Lab/240当前正式源/78张量通过；旧Lab150质量全0保持。无新GPU/推理API/权重/依赖/代理/费用/Datawhale信用，无新browser/preview，旧Chrome空白页关闭未知。旧审阅/试听授权不扩，全部家族、多模态、17方向、Datawhale和公开验收继续，私有备份，未complete。
>

'''
changes={}
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：混元图像必要源码33全文/1部分，另1可选容器未读；131检查、15真实组件前向、9autograd，三候选v2各8节6题完成。正式337+7不变。直接按hunyuan-image-code-v1/adoption-contract.md完成原创条件编辑实验完整设计/实现/恢复及正式集成；其他家族、多模态、Datawhale与整书验收公开全部继续。Goal active、私有备份。\n\n')]:
    p=R/name;before=p.read_bytes();i=before.index(b'\n')+1;addition=addition.encode('utf8')
    p.write_bytes(before[:i]+addition+before[i:]);assert p.read_bytes().replace(addition,b'',1)==before
    changes[name]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'reversible_addition':True}
p=R/'research/implementation-log.md';before=p.read_bytes();addition=('\n\n## 2026-10-24 混元图像采用源码与CPU小组件\n'+note).encode('utf8').rstrip(b'\r\n')+b'\n';p.write_bytes(before+addition)
assert p.read_bytes()[:-len(addition)]==before
changes[p.relative_to(R).as_posix()]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'append_only':True}
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode('utf8');decoder=json.JSONDecoder()
start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));family,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];expected=copy.deepcopy(family)
a=part.rfind('{',0,part.index('"name": "图像生成"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;new=copy.deepcopy(entry)
for source,key in zip(new['sources'],['dit','image21','image30']):source.update(pinned_commit=identities[key]['sha'],reading='primary_materials_and_necessary_adopted_runtime_paths_read; see exact ledger for partial and unread files')
new.update(state='necessary_runtime_paths_read_CPU_components_checked_candidates_v2_done_original_experiment_pending',next='按hunyuan-image-code-v1/adoption-contract.md完成原创条件编辑实验完整设计/实现/恢复，再正式页与交互；保持所有家族/多模态/整书范围。',reading='reading/hunyuan-image-code-v1.md',acceptance='hunyuan-image-code-acceptance-v1.json',manifest='manifests/hunyuan-image-code-v1.json',source_reading_counts={'full':33,'partial':1,'unread':1},candidates=[x['path'].removeprefix('research/') for x in candidate_rows],runtime_source_adoption_complete=True,full_runtime_execution=False,CPU_checks=131,genuine_small_component_forwards=15,autograd_calls=9,optimizer_steps=0,transparent_model_replacement_drivers=12,new_neural_calls=15,formal_integration=False,experiment_full_design_complete=False,experiment_implemented=False)
part=part[:a]+json.dumps(new,ensure_ascii=False,indent=2).replace('\n','\n        ')+part[b:]
expected['entries']=[new if x.get('name')=='图像生成' else x for x in expected['entries']]
updates={'state':'language_and_OCR_formal_done_image_adopted_code_done_experiment_and_remaining_multimodal_pending','next':'完成图像原创实验完整设计/实现/恢复与正式集成，继续视频声音等多模态、其余家族、Datawhale真实阅读与整书验收公开。','last_checked':'2026-10-24','reading_records':family['reading_records']+['reading/hunyuan-image-code-v1.md']}
for key,value in updates.items():
    m=re.search(r'(?m)^      "'+re.escape(key)+r'": ',part);assert m,key
    pos=m.end();_,length=decoder.raw_decode(part[pos:]);part=part[:pos]+json.dumps(value,ensure_ascii=False,indent=2).replace('\n','\n      ')+part[pos+length:];expected[key]=value
assert json.loads(part)==expected
new_s=s[:start]+part+s[end:];expected_all=copy.deepcopy(json.loads(s));expected_all['families']=[expected if x['family']=='混元 Hunyuan' else x for x in expected_all['families']]
assert json.loads(new_s)==expected_all
assert new_s[:start]==s[:start] and new_s[start+len(part):]==s[end:]
inbox.write_bytes(new_s.encode('utf8'))
changes['research/model-source-inbox.json']={'before_sha256':hashlib.sha256(s.encode('utf8')).hexdigest(),'after_sha256':rec(inbox)['sha256'],'outside_family_bytes_unchanged':True,'other_entries_semantically_unchanged':True}
save(D/'maintenance-preservation.json',{'passed':True,'changes':changes})
print({'bounded_stage_complete':True,**counts,'candidate_pages':3,'draft_source_files':len(locked),'formal_content':337,'navigation':7,'goal':'active'})

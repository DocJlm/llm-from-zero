from pathlib import Path
import collections,copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs','package.json','package-lock.json','research/hunyuan-world-primary-v1'],cwd=R)
for label in ['acquire-extra-v2','components-v1','scene-v1','design-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
comp=read(D/'component-results.json');scene=read(D/'scene-contract-results.json');design=read(D/'design-check.json');candidates=read(D/'candidate-check.json')
assert comp['passed'] and scene['passed'] and design['passed'] and candidates['passed']
assert sum(c['formulas'] for c in candidates['candidates'])==8
notes=read(D/'reading-notes.json');credit={}
for key,status in [('full_files','full_text_read'),('partial_files','partial_text_read')]:
    for row in notes[key]:credit[row['path']]={**row,'status':status}
files=[];web=[]
for row in read(D/'acquisition-v1.json')+read(D/'acquisition-extra-v1.json'):
    if row['path'] is None:web.append(row);continue
    p=R/row['path'];assert lock(p)=={k:row[k] for k in ['path','bytes','sha256']}
    raw=p.read_bytes();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
    rel=p.relative_to(R/'.references/hunyuan-world-geometry-v1/HY-World-2.0').as_posix()
    note=copy.deepcopy(credit[rel]);lines=row['line_count']
    if note['status']=='full_text_read':note['ranges']=[[1,lines]]
    assert all(1<=a<=b<=lines for a,b in note['ranges']),rel
    files.append({**row,'reading':note})
counts=collections.Counter(r['reading']['status'] for r in files);assert counts=={'full_text_read':6,'partial_text_read':7} and len(web)==1
oldmanifest=read(R/'research/manifests/hunyuan-world-primary-v1.json')
oldlocks=read(R/'research/manifests/hunyuan-3d-formal-v1.json')['source_locks']+oldmanifest['files']
for row in oldlocks:assert lock(R/row['path'])=={k:row[k] for k in ['path','bytes','sha256']},row['path']
assert len(oldlocks)==145
for row in comp['source_extractions']:
    p=R/row['path'];assert lock(p)['sha256']==row['sha256']
    if 'hunyuan-world-primary-v1' in row['path']:continue
    scope=next(x for x in files if x['path']==row['path'])['reading']['ranges']
    covered=set(i for a,b in scope for i in range(a,b+1));assert set(range(row['lines'][0],row['lines'][1]+1))<=covered,row['name']
for row in comp['fixtures']+scene['fixtures']:assert lock(R/row['path'])==row
manifest={'version':'hunyuan-world-geometry-v1','parent_commit':parent,'repository':read(D/'repository-pin.json'),'files':files,'web_readings':web,
 'reading_counts':dict(counts),'web_selected_sections':1,'reused_norm_rope':lock(R/notes['reused_source']['path']),
 'new_paper_full_credit':0,'new_Datawhale_credit':0,'old_source_locks_verified':145,
 'candidate_files':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],
 'design_files':[lock(D/name) for name in ['experiment-design.md','experiment-contract.json']],
 'execution_scope':{'random_Attention_forwards':1,'RoPE_forwards':6,'autograd':0,'optimizer_updates':0,'pretrained_runs':0},
 'actual_component_extractions':comp['source_extractions'],'fixture_locks':comp['fixtures']+scene['fixtures']}
save(R/'research/manifests/hunyuan-world-geometry-v1.json',manifest)
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（世界几何采用与原创实验设计）**：2026-10-25，Goal active，父9e271deb。13源码锁中6全文/7部分，另1官方相机文档选段；旧145源锁保持。21CPU组件组通过：1次288参数随机Attention前向、6次RoPE，0反传/更新/预训练运行。详reading/hunyuan-world-geometry-v1.md与对应acceptance。

> **写作与实验**：两候选v2各8节6答案/共8公式5本地链接；修正RoPE调用偏移、先验编码、孔洞mask与PNG/NPY。原创门后书架11节完整协议/合同完成，尚无学习实现或新Lab。40对/80世界/160解析视图与5120碰撞查询通过，入口两真值相同，侧视最小可见24.21875%；4碰撞哨兵、8图8数值夹具保留。

> **直接下一与边界**：按hunyuan-world-geometry-v1/adoption-next.md补World1/1.5/WorldMirror必要历史原文，并落实原创数据/独立资产评分/CPU诊断恢复，再世界正式集成；翻译/专用、其余家族/17方向/Datawhale/全书公开验收继续。正式355+7与旧docs/labs/依赖保持；未读/未运行不补写。0上游权重下载/安装/GPU/模型API/新代理/云费，无browser/preview。官网直接缓存403已记录未绕过；私有备份，未公开/complete。

'''
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode('utf8')+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：世界几何源码采用与完整遮挡实验设计\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
p=R/rels[3];raw=p.read_bytes().decode('utf8');original=json.loads(raw);obj=copy.deepcopy(original)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan');old_state,old_next=family['state'],family['next']
entry=next(e for e in family['entries'] if e['name']=='三维与世界表示')
entry.update(state='Hunyuan3D_formal_done_World_geometry_adopted_complete_experiment_design_pending_implementation',
 reading='reading/hunyuan-world-geometry-v1.md',manifest='manifests/hunyuan-world-geometry-v1.json',acceptance='hunyuan-world-geometry-acceptance-v1.json',
 next='按hunyuan-world-geometry-v1/adoption-next.md补必要历史原文，并落实原创遮挡实验数据/资产评分/CPU诊断与恢复，再世界正式集成及全部既定范围。')
entry['world_geometry']={'source_files':13,'source_full':6,'source_partial':7,'official_document_selected_sections':1,'reused_full_credit':0,
 'component_groups':21,'random_attention_forwards':1,'RoPE_forwards':6,'new_autograd_calls':0,'new_optimizer_updates':0,'pretrained_runs':0,
 'complete_experiment_design':True,'learning_implemented':False,'lab_number':None,
 'design':'hunyuan-world-geometry-v1/experiment-design.md','contract':'hunyuan-world-geometry-v1/experiment-contract.json',
 'analytic_layout_pairs':40,'analytic_worlds':80,'analytic_renders':160,'collision_queries':5120,'sphere_box_sentinels':4,
 'candidates':['hunyuan-world-geometry-v1/candidates/model-hunyuan-world.md','hunyuan-world-geometry-v1/candidates/paper-hunyuan-world2.md'],
 'formal_integration':False,'new_Datawhale_credit':0,'historical_papers_pending':True}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_3D_formal_done_World_design_ready_remaining_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-world-geometry-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(original['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
p.write_bytes(newraw.encode('utf8'))
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'docs_labs_dependencies_unchanged':True,'old_candidate_bytes_unchanged':True,
 'old_source_locks_verified':145,'other_families_and_Hunyuan_entries_unchanged':True,'old_markdown_bytes_retained':True,'before_files':[lock(D/'before'/rel) for rel in rels]})
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],'scope':'3D-world entry routing/world_geometry and Hunyuan family routing/reading_records'})
save(R/'research/hunyuan-world-geometry-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,
 'goal':'active','passed_geometry_adoption_batch':True,'new_source_files':13,'source_full':6,'source_partial':7,'web_partial_document':1,'web_cache_denied_403':True,
 'new_paper_full_readings':0,'new_Datawhale_credit':0,'source_component_groups':21,'new_random_attention_forwards':1,'new_RoPE_forwards':6,
 'new_autograd_calls':0,'new_optimizer_updates':0,'pretrained_model_runs':0,'new_weights_download_dependencies_GPU_API_agents_fees':0,
 'original_experiment_full_design':True,'learning_model_implemented':False,'lab_number':None,'analytic_layout_pairs':40,'analytic_worlds':80,'analytic_renders':160,
 'collision_queries':5120,'sphere_box_sentinels':4,'scene_fixture_PNG':8,'scene_fixture_NPZ':8,'scene_original_images_viewed':4,
 'candidate_chapters':2,'candidate_sections':16,'candidate_answers':12,'strict_formulas':8,'local_links':5,
 'formal_content':355,'navigation':7,'new_formal_pages':0,'docs_labs_unchanged':True,'old_source_locks_preserved':145,
 'browser_preview_started':False,'family_complete':False,'whole_book_complete':False,'public_release':False,
 'evidence':[lock(R/'research/manifests/hunyuan-world-geometry-v1.json'),lock(R/'research/reading/hunyuan-world-geometry-v1.md')]+[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'source_files':13,'web_selected_document':1,'old_source_locks':145,'CPU_component_groups':21,'complete_design':True,'goal':'active'}))

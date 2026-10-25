from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert read(D/'evidence-v1.status.json')['exit_code']==0
manifest=read(R/'research/manifests/doorway-world-core-v1.json')
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（Lab155原创门后书架核心）**：2026-10-25，Goal active，父b0c75f9d。labs/155-doorway-world已实现数据/M/S/V/CPU训练恢复/参数与像素推理。CPU264对528世界、诊断4对8世界，入口完全一致；诊断43文件重建同字节。详reading/doorway-world-core-v1.md及对应acceptance。

> **实际验证**：38核心+10坏checkpoint拒绝通过。三配置12步与5+7恢复全状态同，M/S85张量叶、V91；共72重复诊断更新、最长12。M/S选step0，V选12，未冒充完整学习。25成员包外34输出逐字节同，改名输入一致；13encoder/336像素decoder。2878提交候选Lab文件/172016147B，12原创小权重，完整checkpoint本地忽略；旧173源锁保持。

> **直接下一与边界**：按doorway-world-core-v1/adoption-next.md接参数解码PLY/碰撞盒、独立BVH与全分母评分正负对照、测试/OOD队列/多seed/多卡约定，再世界五候选正式集成。当前无mesh/资产评分，完整CPU/GPU未跑、DDP/BF16仍设计；正式355+7不变。全部家族/17方向/Datawhale/公开验收继续。无上游权重/安装/GPU/API/代理/云费/新听核；私有备份，未公开/complete。

'''
p=R/rels[3];raw=p.read_bytes().decode('utf8');original=json.loads(raw);obj=copy.deepcopy(original)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan');old_state,old_next=family['state'],family['next']
entry=next(e for e in family['entries'] if e['name']=='三维与世界表示')
entry.update(state='Hunyuan3D_formal_done_World_Lab155_core_done_assets_scoring_and_formal_pending',
             reading='reading/doorway-world-core-v1.md',manifest='manifests/doorway-world-core-v1.json',
             acceptance='doorway-world-core-acceptance-v1.json',
             next='按doorway-world-core-v1/adoption-next.md接Lab155三维资产解码/独立回读评分/全队列，再世界五候选正式集成与全部既定范围。')
entry['world_lab_core']={'lab_number':155,'path':'../labs/155-doorway-world','CPU_pairs':264,'CPU_worlds':528,
    'diagnostic_pairs':4,'diagnostic_worlds':8,'model_parameters':{'M':409991,'S':409991,'V':430597},
    'core_checks':38,'checkpoint_rejections':10,'recovery_tensor_leaves':{'M':85,'S':85,'V':91},
    'actual_repeated_diagnostic_updates':72,'longest_training_updates':12,'selected_steps':{'M':0,'S':0,'V':12},
    'CPU_full_budget_run':False,'GPU_run':False,'DDP_implemented':False,'mesh_and_independent_scoring_done':False,
    'package_members':25,'outside_output_files_identical':34,'diagnostic_rebuild_files_identical':43,
    'formal_integration':False,'new_Datawhale_credit':0}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_3D_formal_done_World_Lab155_core_ready_remaining_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/doorway-world-core-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
assert {k:v for k,v in original.items() if k!='families'}=={k:v for k,v in updated.items() if k!='families'}
for a,b in zip(original['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
        for key in a.keys()-{'state','next','entries','reading_records'}:assert a[key]==b[key]
        oldentry=next(e for e in a['entries'] if e['name']=='三维与世界表示');newentry=next(e for e in b['entries'] if e['name']=='三维与世界表示')
        for key in oldentry.keys()-{'state','reading','manifest','acceptance','next'}:assert oldentry[key]==newentry[key]
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode('utf8')+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab155原创世界学习核心\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
(R/rels[3]).write_bytes(newraw.encode('utf8'))
for rel in rels[:2]:
    head,tail=(D/'before'/rel).read_bytes().split(b'\n',1);assert (R/rel).read_bytes()==head+b'\n'+summary.encode('utf8')+tail
assert (R/rels[2]).read_bytes().startswith((D/'before'/rels[2]).read_bytes())
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],'before_files':[lock(D/'before'/rel) for rel in rels],
    'other_families_entries_and_previous_world_objects_preserved':True,'old_markdown_bytes_retained':True,
    'scope':'3D-world routing/world_lab_core and Hunyuan family routing/reading_records'})
save(R/'research/doorway-world-core-acceptance-v1.json',{
    'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active',
    'passed_core_batch':True,'lab_number':155,'lab_files':manifest['file_count'],'lab_bytes':manifest['bytes'],
    'CPU_worlds':528,'diagnostic_worlds':8,'core_checks':38,'checkpoint_rejections':10,'recovery_passed':True,
    'selected_steps':{'M':0,'S':0,'V':12},'package_members':25,'outside_identical_output_files':34,'diagnostic_identical_rebuild_files':43,
    'execution':read(D/'execution-summary.json'),'old_source_locks_verified':173,'new_full_reading_credit':0,'new_Datawhale_credit':0,
    'formal_content':355,'navigation':7,'new_formal_pages':0,'mesh_or_independent_asset_scoring_done':False,
    'complete_CPU_training_run':False,'distributed_implemented':False,'family_complete':False,'whole_book_complete':False,'public_release':False,
    'browser_preview_started':False,'new_agents_fees_or_listening':False,
    'evidence':[lock(R/'research/manifests/doorway-world-core-v1.json'),lock(R/'research/reading/doorway-world-core-v1.md')]+[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'lab_number':155,'maintenance_files':4,'formal_pages_added':0,'goal':'active'}))

from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert read(D/'evidence-v1.status.json')['exit_code']==0
manifest=read(R/'research/manifests/doorway-world-run-v1.json')
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（Lab155全对象工作流与成对汇总）**：2026-10-25，Goal active，父555ae85c。新增doorway_run/run_cli：固定验证选点、按权重/输入hash复用推理、稳定分支/资产/回读评分、失败分母、布局bootstrap/三seed汇总和多卡执行合同。详reading/doorway-world-run-v1.md、RUN_GUIDE/AMENDMENTS_03与对应acceptance。

> **实际验证**：58协议/算术/进程检查通过；五配置共10诊断世界+sample0两世界，7encoder/252query/80三角渲染，M双图仍0/2。五完成队列复开0新推理，游标回退复用阶段；真实exit9夹具保留两失败行，篡改拒绝。另16公共样本只导出、不冒称已评分。本批0更新、64标量autograd（含失败首轮），0神经反传。原3663 Lab文件与176源锁保持，README路由改。

> **直接下一与边界**：按doorway-world-run-v1/adoption-next.md将世界五候选与Lab155正式整合，补观测/不确定性/回访交互、资源、搜索导航/公式/进度/书签/移动验收。当前1诊断布局对，CPU test/OOD仅全清单规划，完整训练/GPU未跑，DDP/BF16运行时未实现。正式355+7保持，全家族/17方向/Datawhale/公开验收继续。首轮Windows启动器与工作进程锁检查失败已修；官方缓存403未重试。0新权重/安装/API/代理/费用/听核；私有备份，未公开/complete。

'''
p=R/rels[3];raw=p.read_bytes().decode('utf8');original=json.loads(raw);obj=copy.deepcopy(original)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan');old_state,old_next=family['state'],family['next']
entry=next(e for e in family['entries'] if e['name']=='三维与世界表示')
entry.update(state='Hunyuan3D_formal_done_World_Lab155_workflow_ready_formal_pending',
    reading='reading/doorway-world-run-v1.md',manifest='manifests/doorway-world-run-v1.json',acceptance='doorway-world-run-acceptance-v1.json',
    next='按doorway-world-run-v1/adoption-next.md整合世界五候选与Lab155正式页、交互/资源/站点验收，再继续全部既定范围。')
entry['world_lab_run']={'lab_number':155,'protocol_checks':58,'diagnostic_layout_pairs':1,'actual_configurations':5,'main_world_rows':10,
    'extra_sample_world_rows':2,'neural_encoder_calls':7,'neural_pixel_query_calls':252,'triangle_renders':80,
    'optimizer_updates':0,'scalar_autograd_calls_including_first_attempt':64,'neural_autograd_calls':0,
    'M_dual_joint_success':{'passed':0,'worlds':2},'completed_model_queues_reopened_without_work':5,
    'verified_terminal_stage_receipts':35,'explicit_failure_world_rows':2,'sample_exports_without_render':16,
    'all_object_queue_implemented':True,'CPU_test_OOD_full_plans_checked':True,'full_CPU_test_OOD_evaluated':False,
    'multi_GPU_execution_contract':True,'DDP_BF16_runtime_implemented':False,'formal_integration':False,
    'guide':'../labs/155-doorway-world/RUN_GUIDE.md','new_Datawhale_credit':0}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_3D_formal_done_World_Lab155_workflow_ready_remaining_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/doorway-world-run-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
assert {k:v for k,v in original.items() if k!='families'}=={k:v for k,v in updated.items() if k!='families'}
for a,b in zip(original['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
        for k in a.keys()-{'state','next','entries','reading_records'}:assert a[k]==b[k]
        oldentry=next(e for e in a['entries'] if e['name']=='三维与世界表示');newentry=next(e for e in b['entries'] if e['name']=='三维与世界表示')
        for k in oldentry.keys()-{'state','reading','manifest','acceptance','next'}:assert oldentry[k]==newentry[k]
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode('utf8')+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab155运行层、成对分母与执行合同\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
(R/rels[3]).write_bytes(newraw.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],'before_files':[lock(D/'before'/rel) for rel in rels],
    'other_families_entries_and_previous_world_objects_preserved':True,'scope':'3D-world routing/world_lab_run and Hunyuan family routing/reading_records'})
save(R/'research/doorway-world-run-acceptance-v1.json',{
    'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active',
    'passed_workflow_batch':True,'lab_number':155,'new_lab_files':manifest['new_file_count'],'new_bytes':manifest['new_bytes'],
    'protocol_checks':58,'verified_queues':7,'terminal_stage_receipts':35,'actual_execution_scope':read(D/'execution-summary.json'),
    'M_dual_joint_success':{'passed':0,'worlds':2},'completed_model_queues_reopened_without_work':5,
    'CPU_test_OOD_planning':{'test_pairs':40,'test_worlds':80,'OOD_pairs':64,'OOD_worlds':128},
    'old_lab_files_preserved_except_README':3663,'old_source_locks_verified':176,'new_cached_sources':0,
    'new_full_reading_credit':0,'new_Datawhale_credit':0,'all_object_queue_implemented':True,
    'DDP_BF16_runtime_implemented':False,'complete_training_run':False,'formal_content':355,'navigation':7,'new_formal_pages':0,
    'family_complete':False,'whole_book_complete':False,'public_release':False,'browser_preview_started':False,
    'new_agents_fees_or_listening':False,
    'evidence':[lock(R/'research/manifests/doorway-world-run-v1.json'),lock(R/'research/reading/doorway-world-run-v1.md')]+[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'maintenance_files':4,'workflow_batch':'bounded verification complete','goal':'active'}))

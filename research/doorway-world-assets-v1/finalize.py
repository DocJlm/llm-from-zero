from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert read(D/'evidence-v1.status.json')['exit_code']==0
manifest=read(R/'research/manifests/doorway-world-assets-v1.json')
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（Lab155持久资产与独立评分）**：2026-10-25，Goal active，父93f420f8。新增doorway_assets/asset_cli：预测参数导出PLY/碰撞盒，独立三角形渲染、目标物几何、两路连续碰撞与固定真值分母评分。详reading/doorway-world-assets-v1.md、ASSET_GUIDE/AMENDMENTS_02及对应acceptance。

> **实际验证**：23机制+12评分边界通过，2解析正对照/6负对照符合预期；16PLY经临时外部读取器核对。真实诊断M双图0/2联合成功，单图与V缺项分开。最终80成员包外116文件同字节，入口infer/export另4文件一致；本批1次已选M前向、0更新，56解析/362三角形渲染。共面外表面双删错误已修且保留失败；旧2877 Lab文件保持，仅README路由改。3新缓存来源+旧173锁通过。

> **直接下一与边界**：按doorway-world-assets-v1/adoption-next.md接全对象测试/OOD可恢复队列、选点hash去重、完整失败分母、布局bootstrap/三seed汇总及多卡执行约定，再世界五候选与Lab155正式集成。当前仅1诊断布局对；完整训练/GPU/多卡未跑，正式355+7不变。完整家族/17方向/Datawhale/公开验收继续。0依赖安装/上游权重/GPU/API/代理/云费/新听核；私有备份，未公开/complete。

'''
p=R/rels[3];raw=p.read_bytes().decode('utf8');original=json.loads(raw);obj=copy.deepcopy(original)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan');old_state,old_next=family['state'],family['next']
entry=next(e for e in family['entries'] if e['name']=='三维与世界表示')
entry.update(state='Hunyuan3D_formal_done_World_Lab155_assets_scoring_done_full_workflow_and_formal_pending',
             reading='reading/doorway-world-assets-v1.md',manifest='manifests/doorway-world-assets-v1.json',
             acceptance='doorway-world-assets-acceptance-v1.json',
             next='按doorway-world-assets-v1/adoption-next.md接Lab155全队列/选点去重/失败分母/布局bootstrap和多卡约定，再世界正式集成与全部既定范围。')
entry['world_lab_assets']={'lab_number':155,'mechanics_checks':23,'scoring_checks':12,'positive_controls':2,'negative_controls':6,
    'external_PLY_parses':16,'diagnostic_layout_pairs':1,'M_dual_joint_success':{'passed':0,'worlds':2},
    'target_geometry_F1_M_dual':[0.33558556328237427,0.6702020996226639],
    'package_members':80,'outside_output_files_identical':116,'portable_entrypoint_files_identical':4,
    'new_neural_forwards':1,'optimizer_updates':0,'analytic_renders':56,'triangle_renders':362,
    'mesh_and_independent_scoring_done':True,'all_object_queue_done':False,'multi_GPU_run':False,'formal_integration':False,
    'new_Datawhale_credit':0,'guide':'../labs/155-doorway-world/ASSET_GUIDE.md','package':'../labs/155-doorway-world/results/asset-package-v2/doorway-assets-v1.zip'}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_3D_formal_done_World_Lab155_assets_ready_remaining_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/doorway-world-assets-v1.md"'+m[1]+m[2]+']',frag)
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
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab155持久资产与独立评分\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
(R/rels[3]).write_bytes(newraw.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],
    'before_files':[lock(D/'before'/rel) for rel in rels],'other_families_entries_and_previous_world_objects_preserved':True,
    'scope':'3D-world routing/world_lab_assets and Hunyuan family routing/reading_records'})
save(R/'research/doorway-world-assets-acceptance-v1.json',{
    'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active',
    'passed_asset_batch':True,'lab_number':155,'new_lab_files':manifest['new_file_count'],'new_bytes':manifest['new_bytes'],
    'mechanics_checks':23,'scoring_checks':12,'positive_controls':2,'negative_controls':6,'PLY_files_independently_parsed':16,
    'diagnostic_layout_pairs':1,'M_dual_joint_success_worlds':0,'M_dual_worlds':2,'final_package_members':80,
    'outside_identical_output_files':116,'portable_entrypoint_identical_files':4,'execution':read(D/'execution-summary.json'),
    'old_source_locks_verified':173,'new_cached_files':3,'new_full_reading_credit':0,'new_Datawhale_credit':0,
    'old_lab_files_preserved_except_README':2877,'formal_content':355,'navigation':7,'new_formal_pages':0,
    'mesh_and_independent_asset_scoring_done':True,'all_object_workflow_done':False,'multi_GPU_run':False,
    'complete_CPU_training_run':False,'family_complete':False,'whole_book_complete':False,'public_release':False,
    'browser_preview_started':False,'new_agents_fees_or_listening':False,
    'evidence':[lock(R/'research/manifests/doorway-world-assets-v1.json'),lock(R/'research/reading/doorway-world-assets-v1.md')]+[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'maintenance_files':4,'Lab155_assets_and_scoring':'bounded verification complete','goal':'active'}))

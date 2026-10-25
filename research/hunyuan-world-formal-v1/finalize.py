from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert read(D/'finish-v2.status.json')['exit_code']==0 and read(D/'finish-v1.status.json')['exit_code']==1
assert read(D/'closure.json')['passed'] and read(D/'preservation-check.json')['passed']
content=read(D/'content-check-v1.json');manifest=read(R/'research/manifests/hunyuan-world-formal-v1.json')
assert content['counts']=={'navigation':7,'resource':1,'model':48,'paper':66,'lab':66,'course':180}
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（混元世界/Lab155六正式页完成）**：2026-10-25，Goal active，父9ca118c9。models/hunyuan-world、papers/hunyuan-world1/worldmirror/worldplay/hunyuan-world2、labs/doorway-world与两交互/186资源本地验收完成；正式361正文+7导航（180课程/48模型/66带读/66实验/1资源）。详reading/hunyuan-world-formal-v1.md与hunyuan-world-formal-acceptance-v1.json。

> **实际检查**：397测试、1生产构建，14观测视角/126资产视角/5算例/16固定取点、48种22px明暗布局、36答案/17公式/83本地链接、7搜索、6收藏进度/6互链/3复制/2下载通过。185资源HTTP摘要+SHA清单、96成员评估包与原80成员资产包下载一致；项目外4encoder/84query/48三角渲染/六世界评分同原结果，0训练/反传/更新。M双图仍0/2，完整训练/GPU/三seed未跑，DDP/BF16运行时未实现。

> **直接下一与边界**：按hunyuan-world-formal-v1/adoption-next.md进入尚registered_not_read的混元翻译与专用模型一手调查/实际阅读，再其余家族/17方向/Datawhale逐篇与整书公开验收。原Lab4263文件、5候选、6旧正文及176源锁保持；0新全文信用/依赖/上游权重/API/GPU/代理/云费/听核。维护收尾编码名笔误已修并留失败记录；故障重试与下载中断单列。浏览器与4215预览已关闭且终态，包外目录/下载保留。私有备份，未公开/complete。

'''
raw=(R/rels[3]).read_bytes().decode('utf8');original=json.loads(raw);obj=copy.deepcopy(original)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan');old_state,old_next=family['state'],family['next']
entry=next(e for e in family['entries'] if e['name']=='三维与世界表示')
entry['world_runtime_acceptance']=entry['acceptance']
entry.update(state='Hunyuan3D_and_World_formal_local_acceptance_done',reading='reading/hunyuan-world-formal-v1.md',
    manifest='manifests/hunyuan-world-formal-v1.json',acceptance='hunyuan-world-formal-acceptance-v1.json',
    next='按hunyuan-world-formal-v1/adoption-next.md进入混元翻译/专用的一手调查与实际阅读，再继续全部既定范围。')
entry['world_formal']={'pages':[r['path'] for r in content['new_pages']],'widgets':2,'static_assets':186,'content_count':361,'navigation':7,
    'local_browser_verified':True,'unit_tests':397,'production_builds':1,'view_states':{'observations':14,'assets':126,'probability':5,'draws':16},
    'layout_combinations':48,'answers':36,'formulas':17,'local_links':83,'searches':7,'downloads':[96,80],
    'outside_encoder_calls':4,'outside_query_calls':84,'outside_triangle_renders':48,'outside_worlds':6,'new_training_updates':0,
    'M_dual_joint_success':{'passed':0,'worlds':2},'DDP_BF16_runtime_implemented':False,'public_release':False,'whole_book_complete':False}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_3D_World_formal_done_translation_specialized_remaining_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-world-formal-v1.md"'+m[1]+m[2]+']',frag)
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
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元世界六正式页与Lab155交互\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
(R/rels[3]).write_bytes(newraw.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],'before_files':[lock(D/'before'/rel) for rel in rels],
    'other_families_entries_and_previous_world_objects_preserved':True,'scope':'3D-world routing/world_formal and Hunyuan family routing/reading_records'})
save(R/'research/hunyuan-world-formal-acceptance-v1.json',{
    'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active',
    'passed_formal_local_acceptance':True,'formal_content':361,'navigation':7,'counts':content['counts'],'new_pages':6,'widgets':2,
    'unit_tests':397,'successful_builds':1,'observation_states':14,'asset_camera_states':126,'probability_states':5,'draw_states':16,
    'layout_combinations':48,'large_font_px':22,'answers':36,'strict_formulas':17,'local_links':83,'search_matches':7,
    'favorites_and_progress_pages':6,'code_blocks_copied':3,'crosslinks_followed':6,'resource_error_recovery_cases':2,
    'static_assets':186,'locked_assets_HTTP_verified':185,'SHA256SUMS_verified':True,'download_members':[96,80],
    'package_outside_worlds':6,'actual_execution_scope':read(D/'execution-summary.json'),
    'old_Lab_files_unchanged':4263,'source_locks':176,'candidate_files_unchanged':5,'old_prose_unchanged':6,
    'new_full_reading_credit':0,'new_Datawhale_credit':0,'unexpected_browser_errors':0,
    'DDP_BF16_runtime_implemented':False,'complete_training_run':False,'existing_M_dual_joint_success':{'passed':0,'worlds':2},
    'family_complete':False,'whole_book_complete':False,'public_release':False,'browser_closed':True,'preview_stopped':True,
    'new_agents_fees_or_listening':False,
    'evidence':[lock(R/'research/manifests/hunyuan-world-formal-v1.json'),lock(R/'research/reading/hunyuan-world-formal-v1.md'),lock(D/'adoption-next.md')]+[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'maintenance_files':4,'formal_content':361,'new_pages':6,'goal':'active'}))

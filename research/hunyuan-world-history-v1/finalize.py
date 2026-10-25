from pathlib import Path
import copy, datetime, hashlib, json, re, subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')

parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert read(D/'evidence-v1.status.json')['exit_code']==0
manifest=read(R/'research/manifests/hunyuan-world-history-v1.json')
for row in manifest['candidate_files']+[manifest['page_ledger'],manifest['visual_ledger'],manifest['support_reading']]:
    assert lock(R/row['path'])==row
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes()
    assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old

summary='''
> **最新续作定位（世界历史三原文与五候选）**：2026-10-25，Goal active，父0ecdbd94。World1 v2、WorldMirror v1、WorldPlay v1实际全文61文字页/40原图页；三README部分，五摘要只核身份；Mirror/Play后修订与另列World1.5技术报告共三PDF正文未读。14源+6元数据锁、旧158源锁通过。详reading/hunyuan-world-history-v1.md及对应acceptance。

> **写作与核查**：新增三历史带读，更新世界专题，World2候选保持；五候选40节30答案/13公式19本地链接通过。18原创算术/反例组，0神经前向/反传/更新；区分分层资产、重建、动作视频与World2组合流程，保留长程自生成回访和短程真值、法线正反不分、表格百分比/来源差异。

> **直接下一与边界**：按hunyuan-world-history-v1/adoption-next.md核两后修订与并列技术报告的采用范围，再落实既定原创门后书架数据/模型/独立资产评分/CPU诊断恢复并正式集成；完整家族/17方向/Datawhale/公开验收继续。正式355+7和旧docs/labs/依赖保持；无新Lab、权重/安装/GPU/API/代理/云费/新试听。私有备份，未公开/complete。

'''

# Prepare the narrowly scoped JSON edit before any maintenance mutation.
p=R/rels[3];raw=p.read_bytes().decode('utf8');original=json.loads(raw);obj=copy.deepcopy(original)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan')
old_state,old_next=family['state'],family['next']
entry=next(e for e in family['entries'] if e['name']=='三维与世界表示')
entry.update(state='Hunyuan3D_formal_done_World_original_history_read_design_ready_revisions_and_implementation_pending',
             reading='reading/hunyuan-world-history-v1.md',manifest='manifests/hunyuan-world-history-v1.json',
             acceptance='hunyuan-world-history-acceptance-v1.json',
             next='按hunyuan-world-history-v1/adoption-next.md核后修订及并列技术报告采用范围，再落实原创遮挡实验与世界正式集成，继续全部既定范围。')
entry['world_history']={'original_reports_full':3,'text_pages':61,'visual_pages':40,'README_partial':3,
                       'abstract_identity_only':5,'later_or_parallel_reports_body_unread':3,'source_locks':14,'metadata_locks':6,
                       'arithmetic_groups':18,'neural_forwards':0,'autograd':0,'optimizer_updates':0,
                       'candidate_chapters':5,'candidate_sections':40,'candidate_answers':30,
                       'strict_formulas':13,'local_links':19,
                       'candidates':[x['path'].removeprefix('research/') for x in manifest['candidate_files']],
                       'new_Datawhale_credit':0,'new_formal_pages':0,'learning_implemented':False,
                       'formal_integration':False,'latest_revision_adoption_pending':True}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'))
_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_3D_formal_done_World_history_read_remaining_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False)
pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-world-history-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
assert {k:v for k,v in original.items() if k!='families'}=={k:v for k,v in updated.items() if k!='families'}
for a,b in zip(original['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
        for key in a.keys()-{'state','next','entries','reading_records'}:assert a[key]==b[key]
        old_entry=next(e for e in a['entries'] if e['name']=='三维与世界表示')
        new_entry=next(e for e in b['entries'] if e['name']=='三维与世界表示')
        for key in old_entry.keys()-{'state','reading','manifest','acceptance','next'}:assert old_entry[key]==new_entry[key]

for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1)
    p.write_bytes(head+b'\n'+summary.encode('utf8')+tail)
p=R/rels[2]
p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：世界历史三报告全文与五候选\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
(R/rels[3]).write_bytes(newraw.encode('utf8'))
for rel in rels[:2]:
    old=(D/'before'/rel).read_bytes();head,tail=old.split(b'\n',1)
    assert (R/rel).read_bytes()==head+b'\n'+summary.encode('utf8')+tail
assert (R/rels[2]).read_bytes().startswith((D/'before'/rels[2]).read_bytes())
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],
     'before_files':[lock(D/'before'/rel) for rel in rels],
     'other_families_entries_and_previous_world_objects_preserved':True,
     'old_markdown_bytes_retained':True,'scope':'3D-world routing/world_history and Hunyuan family routing/reading_records'})
save(R/'research/hunyuan-world-history-acceptance-v1.json',{
    'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,
    'goal':'active','passed_history_reading_and_candidate_batch':True,
    'source_files':14,'repository_identity_locks':6,'original_reports_full':3,'text_pages_read':61,'visual_pages_read':40,
    'README_partial':3,'abstract_identity_only':5,'later_or_parallel_reports_body_unread':3,
    'old_source_locks_verified':158,'new_Datawhale_credit':0,'arithmetic_groups':18,
    'neural_forwards':0,'autograd_calls':0,'optimizer_updates':0,'pretrained_runs':0,
    'new_weights_download_dependencies_GPU_API_agents_fees':0,'new_audio_listening':False,
    'candidate_chapters':5,'candidate_sections':40,'candidate_answers':30,'strict_formulas':13,'local_links':19,
    'formal_content':355,'navigation':7,'new_formal_pages':0,'docs_labs_dependencies_unchanged':True,
    'new_lab_number':None,'learning_implementation_added':False,'full_experiment_training_completed':False,
    'browser_preview_started':False,'family_complete':False,'whole_book_complete':False,'public_release':False,
    'evidence':[lock(R/'research/manifests/hunyuan-world-history-v1.json'),lock(R/'research/reading/hunyuan-world-history-v1.md')]
               +[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'maintenance_files':4,'original_reports_full':3,'candidate_chapters':5,'goal':'active'}))

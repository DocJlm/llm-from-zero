from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert read(D/'evidence-v2.status.json')['exit_code']==0
manifest=read(R/'research/manifests/hunyuan-world-revisions-v1.json')
for row in manifest['candidate_files']+[manifest['page_ledger'],manifest['visual_ledger'],manifest['known_failures_preserved']]:
    assert lock(R/row['path'])==row
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（世界后修订与系统报告采用）**：2026-10-25，Goal active，父9db347d6。Mirror v2读15页/12原图、Play v2读12页/10原图均部分；World1.5技术报告20页全文/13原图。共47文字35原图；三PDF复用、WorldCompass摘要身份新增1HTML，旧172源锁通过。详reading/hunyuan-world-revisions-v1.md及对应acceptance。

> **写作与核查**：世界/Mirror/Play三候选修订，World1/2保持；五候选40节30答案/13公式19链接通过。12纯算术组，0神经/反传/更新；补错误先验、任务容量与计时、动作尺度归一、MEt3R/WorldScore/FPS和WorldCompass有界概要；纠正双向老师称呼。Unicode成对代理、手填小数、笔记字符门槛三次失败均留证后修复。

> **直接下一与边界**：按hunyuan-world-revisions-v1/adoption-next.md直接实施既定原创门后书架的数据/模型/独立资产评分/CPU诊断恢复，再世界正式集成；完整家族/17方向/Datawhale/公开验收继续。两修订余19页及WorldCompass独立正文未读；不为未采用内容扩大审计。正式355+7和旧docs/labs/依赖保持，无新Lab/权重/安装/GPU/API/代理/费用/试听。私有备份，未公开/complete。

'''
p=R/rels[3];raw=p.read_bytes().decode('utf8');original=json.loads(raw);obj=copy.deepcopy(original)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan');old_state,old_next=family['state'],family['next']
entry=next(e for e in family['entries'] if e['name']=='三维与世界表示')
entry.update(state='Hunyuan3D_formal_done_World_revision_adoption_done_original_experiment_implementation_pending',
             reading='reading/hunyuan-world-revisions-v1.md',manifest='manifests/hunyuan-world-revisions-v1.json',
             acceptance='hunyuan-world-revisions-acceptance-v1.json',
             next='按hunyuan-world-revisions-v1/adoption-next.md直接实施原创门后书架数据/模型/独立资产评分/CPU诊断恢复，再世界正式集成并继续全部既定范围。')
entry['world_revision_adoption']={'reports_reused':3,'new_HTML_identity':1,'system_report_full':1,
    'revision_reports_partial':2,'revision_unread_pages':19,'text_pages_read':47,'visual_pages_read':35,
    'arithmetic_groups':12,'neural_forwards':0,'autograd':0,'optimizer_updates':0,
    'candidate_chapters':5,'candidate_sections':40,'candidate_answers':30,'strict_formulas':13,'local_links':19,
    'candidates':[x['path'].removeprefix('research/') for x in manifest['candidate_files']],
    'new_Datawhale_credit':0,'new_formal_pages':0,'learning_implemented':False,'formal_integration':False,
    'WorldCompass_independent_paper_read':False,'adopted_revision_scope_checked':True}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_3D_formal_done_World_revisions_adopted_remaining_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]'
assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-world-revisions-v1.md"'+m[1]+m[2]+']',frag)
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
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：世界后修订与系统技术报告采用\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
(R/rels[3]).write_bytes(newraw.encode('utf8'))
for rel in rels[:2]:
    head,tail=(D/'before'/rel).read_bytes().split(b'\n',1)
    assert (R/rel).read_bytes()==head+b'\n'+summary.encode('utf8')+tail
assert (R/rels[2]).read_bytes().startswith((D/'before'/rels[2]).read_bytes())
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],'before_files':[lock(D/'before'/rel) for rel in rels],
     'other_families_entries_and_previous_world_objects_preserved':True,'old_markdown_bytes_retained':True,
     'scope':'3D-world routing/world_revision_adoption and Hunyuan family routing/reading_records'})
save(R/'research/hunyuan-world-revisions-acceptance-v1.json',{
    'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active',
    'passed_revision_adoption_batch':True,'reused_PDF_sources':3,'new_HTML_identity':1,'system_report_full':1,'revised_reports_partial':2,
    'text_pages_read':47,'visual_pages_read':35,'old_source_locks_verified':172,'new_Datawhale_credit':0,
    'arithmetic_groups':12,'neural_forwards':0,'autograd_calls':0,'optimizer_updates':0,'pretrained_runs':0,
    'new_weights_dependencies_GPU_API_agents_fees':0,'new_audio_listening':False,'candidate_chapters':5,
    'candidate_sections':40,'candidate_answers':30,'strict_formulas':13,'local_links':19,
    'failed_steps_preserved_and_repaired':3,'formal_content':355,'navigation':7,'new_formal_pages':0,
    'docs_labs_dependencies_unchanged':True,'learning_implementation_added':False,'new_lab_number':None,
    'browser_preview_started':False,'family_complete':False,'whole_book_complete':False,'public_release':False,
    'evidence':[lock(R/'research/manifests/hunyuan-world-revisions-v1.json'),lock(R/'research/reading/hunyuan-world-revisions-v1.md')]
               +[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'maintenance_files':4,'technical_report_full':1,'revision_partial':2,'candidate_chapters':5,'goal':'active'}))

from pathlib import Path
import json,hashlib,subprocess,datetime,re,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs','package.json','package-lock.json'],cwd=R)
for label in ['acquire-v1','acquire-code-v1','extract-v1','render-v1','render-math-v1','arithmetic-v1','reading-v2']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
arithmetic=read(D/'arithmetic-results.json');candidate=read(D/'candidate-check.json')
assert arithmetic['passed'] and arithmetic['groups']==26 and candidate['passed']
assert len(candidate['candidates'])==2
manifest=read(R/'research/manifests/hunyuan-world-primary-v1.json')
for row in manifest['files']+manifest['metadata_locks']+manifest['candidate_files']:
    assert lock(R/row['path'])=={k:row[k] for k in ['path','bytes','sha256']},row['path']
oldlocks=read(R/'research/manifests/hunyuan-3d-formal-v1.json')['source_locks']
for row in oldlocks:assert lock(R/row['path'])=={k:row[k] for k in ['path','bytes','sha256']},row['path']
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes()
    assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（World2原文与首批采用完成）**：2026-10-25，Goal active，父57dfa23a。World2 v1实际读44文字页/33原图页，4英文文档全文；3源码全文/3部分。12源锁与旧133源锁核验通过。详reading/hunyuan-world-primary-v1.md和hunyuan-world-primary-acceptance-v1.json。

> **写作与核查**：世界专题/World2带读两候选各8节6答案，共7公式5本地链接；26组原创算术通过。倒数深度、异常检测绝对值/变动锚点、1−SSIM与门控均值平方已核源码；表5两行F1、低分辨率差异仍留疑。0模型前向/反传/更新，非完整模型复现。

> **直接下一与边界**：按hunyuan-world-primary-v1/adoption-next.md补采用坐标/先验链与必要历史原文，具体化原创遮挡场景实验，再正式集成；然后翻译/专用、其余家族/17方向/Datawhale逐篇/整书公开验收。正式355+7、旧docs/labs/依赖不变；无新Lab或完整世界实验设计。0权重/安装/GPU/模型API/代理/云费/新Datawhale信用，无browser/preview。旧审阅试听不扩；私有备份，未公开/complete。

'''
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode('utf8')+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：World2逐页阅读、采用源码与候选\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
p=R/rels[3];raw=p.read_bytes().decode('utf8');original=json.loads(raw);obj=copy.deepcopy(original)
family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan')
old_state,old_next=family['state'],family['next']
entry=next(e for e in family['entries'] if e['name']=='三维与世界表示')
source=next(s for s in entry['sources'] if s['name']=='HY-World-2.0')
source.update(reading='World2v1_all44_text_pages_33_visual_pages;4_English_documents_full;3_source_full_3_partial;exact_scope_in_world_primary_manifest',report='https://arxiv.org/abs/2604.14268v1')
entry.update(state='Hunyuan3D_formal_done_World2_primary_selected_code_read_candidates_pending',
             next='按hunyuan-world-primary-v1/adoption-next.md补采用坐标/先验链与必要历史原文、原创遮挡场景完整实验，再世界正式集成及全书既定范围。',
             reading='reading/hunyuan-world-primary-v1.md',manifest='manifests/hunyuan-world-primary-v1.json',acceptance='hunyuan-world-primary-acceptance-v1.json')
entry['world_primary']={'report':'2604.14268v1','paper_text_pages':44,'paper_visual_pages':33,'English_documents_full':4,
    'source_files_full':3,'source_files_partial':3,'source_records':12,'arithmetic_groups':26,
    'candidates':['hunyuan-world-primary-v1/candidates/model-hunyuan-world.md','hunyuan-world-primary-v1/candidates/paper-hunyuan-world2.md'],
    'formal_integration':False,'full_experiment_design':False,'new_lab_number':None,'new_neural_calls':0,'new_autograd_calls':0,'new_optimizer_updates':0,
    'unresolved':['Table5 common-cohort F1 bound for2rows','low-resolution evaluation preprocessing','full camera/prior adoption chain'],
    'new_Datawhale_credit':0}
# Replace only the selected entry and family-level routing, preserving other serialized bytes.
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_3D_formal_done_World2_primary_read_remaining_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False)
pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-world-primary-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(original['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
p.write_bytes(newraw.encode('utf8'))
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'docs_labs_dependencies_unchanged':True,'old_source_locks_verified':len(oldlocks),
    'other_families_and_Hunyuan_entries_unchanged':True,'old_markdown_bytes_retained':True,'prior_backup_files':[lock(D/'before'/rel) for rel in rels]})
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],'inbox_scope':'World source, selected3D-world entry routing and world_primary; Hunyuan state/next/reading_records only'})
save(R/'research/hunyuan-world-primary-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,
    'goal':'active','passed_primary_reading_batch':True,'full_reports':1,'paper_text_pages':44,'original_visual_pages':33,'English_documents_full':4,'source_full':3,'source_partial':3,
    'source_records':12,'old_source_locks_preserved':133,'candidate_chapters':2,'candidate_sections':16,'candidate_answers':12,'strict_formulas':7,'local_links':5,'arithmetic_groups':26,
    'formal_content':355,'navigation':7,'new_formal_pages':0,'new_Datawhale_credit':0,'new_neural_calls':0,'new_autograd_calls':0,'new_optimizer_updates':0,
    'full_model_runs':0,'full_world_experiment_design':False,'new_lab_number':None,'browser_preview_started':False,'new_weights_dependencies_GPU_API_agents_fees':0,
    'docs_labs_unchanged':True,'family_complete':False,'whole_book_complete':False,'public_release':False,
    'reading_record_repair':'hunyuan-world-primary-v1/reading-repair.json',
    'evidence':[lock(R/'research/manifests/hunyuan-world-primary-v1.json'),lock(R/'research/reading/hunyuan-world-pages-v1.jsonl'),lock(R/'research/reading/hunyuan-world-primary-v1.md')]+[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'new_sources':12,'old_sources_verified':len(oldlocks),'candidates':2,'arithmetic_groups':26,'goal':'active'}))

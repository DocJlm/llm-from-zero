from pathlib import Path
import json,hashlib,subprocess,re,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    assert not p.exists(),p
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs'],cwd=R)
for label in ['acquisition-v1','extraction-v1','render1-v1','render2-v1','render2b-v1','render21-v1','render25-v1','arithmetic-v1','candidates-v1','reading-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
manifest=read(R/'research/manifests/hunyuan-3d-primary-v1.json')
for item in manifest['files']:assert lock(R/item['path'])['sha256']==item['sha256'],item['path']
# Correct observation pointers to concrete note files; no reading scope changes.
v=read(D/'visual-reading.json')
for row in v:
    name=row['paper'].split('-')[0];row['observations_in']=[f'notes-{name}.json'] if name!='3d2' else ['notes-3d2-part1.json','notes-3d2-part2.json']
    assert all((D/n).exists() for n in row['observations_in'])
(D/'visual-reading.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8');manifest['visual_pages']=v
manifest['candidate_files']=[lock(p) for p in sorted((D/'candidates').glob('*.md'))]
(R/'research/manifests/hunyuan-3d-primary-v1.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'];pres=[]
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old,rel
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old,rel
    pres.append(lock(D/'before'/rel))
summary='''
> **最新续作定位（混元三维四报告首批已读）**：2026-10-25，Goal active，父42599c1e。1.0v5/2.0v5/2.1v1/2.5v1共67文字页、34原页图表及3英文README全文完成；4旧Datawhale记录映射不增信用。详reading/hunyuan-3d-primary-v1.md与hunyuan-3d-primary-acceptance-v1.json。

> **产物与下一**：家族专题/2.0带读两候选各8节6答案，3公式/3本地链接与14组原创算术通过；正式349+7不变。按hunyuan-3d-primary-v1/adoption-contract.md核必要源码与采样/归一化/SDF/Flow/PBR/RoPE疑点，补1.0/2.1/2.5独立带读、完整原创实验，再世界表示。当前无新Lab编号或完整实验设计，不把笔记/算术当模型运行。

> **边界与保持**：World2固定仓库/摘要身份，正文未读；2.5架构未知不从2.1补写；下载的许可/翻译/世界文档未读。docs/labs不变，0神经/训练/GPU/API/权重/依赖/代理/费用，无browser/preview。旧试听/审阅不扩。其余家族/17方向/Datawhale/整书公开验收继续，私有备份，未公开/complete。

'''
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元三维报告逐页核读与候选\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
p=R/rels[3];raw=p.read_bytes().decode('utf8');obj=json.loads(raw);f=next(x for x in obj['families'] if x['family']=='混元 Hunyuan');old_state=f['state'];old_next=f['next'];e=next(x for x in f['entries'] if x['name']=='三维与世界表示')
pins={x['repo']:x['commit'] for x in read(D/'repository-pins.json')}
for s in e['sources']:
    s['pinned_commit']=pins[s['name']];s['reading']='version_identity_only;README_DOCUMENTATION_downloaded_unread;paper_body_not_read' if s['name']=='HY-World-2.0' else 'fixed_report_full_text_selected_visual_pages_and_English_README_read;code_unread'
e['sources'].append({'name':'Hunyuan3D-2.5 report','url':'https://arxiv.org/abs/2506.16504v1','reading':'all14_text_pages;8_visual_pages;no_complete_architecture_or_code_claim'})
e.update(state='four_3D_reports_read_necessary_code_full_experiment_and_formal_pending',reading='reading/hunyuan-3d-primary-v1.md',manifest='manifests/hunyuan-3d-primary-v1.json',acceptance='hunyuan-3d-primary-acceptance-v1.json',next='按hunyuan-3d-primary-v1/adoption-contract.md核必要源码、补其余带读与完整原创实验，再世界表示。',paper_text_pages=67,paper_visual_pages=34,README_full_text_files=3,code_full_read=False,formal_integration=False,experiment_full_design_complete=False,experiment_implemented=False,new_neural_calls=0,new_Datawhale_credit=0,candidates=['hunyuan-3d-primary-v1/candidates/model-hunyuan-3d.md','hunyuan-3d-primary-v1/candidates/paper-hunyuan3d2.md'])
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:]);frag=frag[:es]+json.dumps(e,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_formal_done_3D_primary_read_implementation_pending'),(old_next,e['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert frag.count(token)>=1
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(f['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d-primary-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(json.loads(raw)['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
p.write_bytes(newraw.encode('utf8'))
save(D/'preservation-check.json',{'passed':True,'docs_labs_unchanged':True,'parent_commit':parent,'before_files_match_parent':pres,'old_Datawhale_rows_unchanged':4,'other_families_unchanged':True,'new_cache_only':'.references/hunyuan-3d-primary-v1'})
save(D/'maintenance-update.json',{'files':[lock(R/p) for p in rels],'existing_markdown_bytes_retained':True,'inbox_scope':'3D entry and Hunyuan family state/next/reading_records only'})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/'research/reading/hunyuan-3d-pages-v1.jsonl'),lock(R/'research/manifests/hunyuan-3d-primary-v1.json')]
save(R/'research/hunyuan-3d-primary-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active','passed_primary_reading_batch':True,'reports_full_text':4,'text_pages':67,'original_visual_pages':34,'rendered_pages':36,'README_full':3,'prior_Datawhale_records_mapped':4,'new_Datawhale_credit':0,'new_code_full_read_credit':0,'candidate_chapters':2,'candidate_sections':16,'candidate_answers':12,'strict_formulas':3,'arithmetic_groups':14,'formal_content':349,'navigation':7,'new_formal_pages':0,'world2_full_paper_read':False,'remaining_independent_paper_candidates':['1.0','2.1','2.5'],'full_experiment_design':False,'new_lab_number':None,'new_neural_calls_GPU_API_weights_dependencies_agents_fees':0,'browser_preview_started':False,'docs_labs_unchanged':True,'family_complete':False,'whole_book_complete':False,'public_release':False,'evidence':evidence})
print(json.dumps({'passed':True,'text_pages':67,'visual_pages':34,'README_full':3,'candidates':2,'goal':'active'}))

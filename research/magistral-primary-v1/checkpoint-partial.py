from pathlib import Path
import copy,datetime,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
def read(p):return json.loads(p.read_bytes())
def save(p,o):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(o,f,ensure_ascii=False,indent=2);f.write('\n')
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
parent=git('rev-parse','HEAD').decode().strip();assert parent=='e2f94c4977494a78864d88ba3ec21a909ad4e1de'
assert not git('diff','HEAD','--name-only').strip() and not git('diff','--cached','--name-only').strip()
journal_path=R/'research/reading/magistral-primary-v1.jsonl';rows=[json.loads(x) for x in journal_path.read_text('utf8').splitlines()]
assert len(rows)==26 and len({x['id'] for x in rows})==26
assert [x['page'] for x in rows if x['id'].startswith('magistral-v1-page-')]==list(range(1,24))
assert [x['page'] for x in rows if x['id'].startswith('magistral-v1-visual-')]==[2,3,4]
for row in rows:
 assert all(rec(R/row['path'])[k]==row[k] for k in ['path','bytes','sha256'])
 assert row.get('new_full_report_credit',row.get('full_report_credit'))==0
sources=[json.loads(x) for x in (D/'acquired.jsonl').read_text('utf8').splitlines()];assert len(sources)==3
for x in sources:assert all(rec(R/x['path'])[k]==x[k] for k in ['path','bytes','sha256'])
assert read(D/'acquisition-summary.json')['PDF_pages']==23 and read(D/'reading-progress-all-text.json')['page_texts_remaining']==[]
assert len(list((S/'pages').glob('*.png')))==23
source_paths={x['path'] for x in sources};derived=[rec(p) for p in sorted(S.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in source_paths]
assert len(derived)==48,len(derived)
manifest={'date':'2026-10-29','report':'arXiv:2506.10910v1','primary_sources':sources,'derived_and_connector_files':derived,'new_snapshot_files':len(sources)+len(derived),'journal':rec(journal_path),'text_pages_read':23,'original_pages_pixels_viewed':[2,3,4],'whole_report_read_credit':0,'remaining_visual_pages':[5,6,7,8,9,10,11,12,13,14,15,16,21,22,23],'figure1_small_details_pending':True,'blog_static_image_pending':True,'embedded_videos_viewed':0,'upstream_snapshots_submitted':False}
save(R/'research/manifests/magistral-primary-v1-partial.json',manifest)
summary={'date':'2026-10-29','recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal_status':'active','scope':'partial_primary_reading_checkpoint_not_formal_adoption','report_pages':23,'text_pages_read':23,'original_page_pixels_viewed':3,'journal_rows':26,'new_snapshot_files':51,'new_full_report_credit':0,'Datawhale_read_credit':0,'new_code_read_credit':0,'model_forwards':0,'training_steps':0,'GPU_calls':0,'dependency_installs':0,'new_agents':0,'formal_pages_changed':0,'family_complete':False,'whole_goal_complete':False,'public_release':False,'parallel_build_session':2498,'parallel_build_source_commit':parent}
save(D/'partial-summary.json',summary)
next_step='Magistral23页文字已读，先补5–16/21–23原页、图1细字与博客静态图；再核1.1/1.2版本和必要采用实现，不重计已读文字。通用三页build-v3仍须独立完成最终验收。'
paragraphs=[
 '**并行原文续作（Magistral局部阅读）**：2026-10-29，父e2f94c49，23页文字已读、3原页（2/3/4）实际看图，26条具体记录、51份新快照/派生文件有SHA；其余图像/图1细字/博客原图未完，完整报告信用仍0，三个视频未看。',
 '**接续位置**：'+next_step+' 本批0模型/训练/GPU/安装/新代理/Datawhale；raw快照不提交。见reading/magistral-primary-v1-partial.md与manifests/magistral-primary-v1-partial.json。Goal active，公开首版尚未验收。',
]
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'];records=[]
for rel in maintenance:
 old=(R/rel).read_bytes();p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(old)
 if rel.endswith('.md'):
  if rel.endswith('implementation-log.md'):new=old+('\n\n## 2026-10-29：Magistral文字阅读及原页核查断点\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode();assert new.startswith(old)
  else:
   at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode();new=old[:at]+addition+old[at:];assert new[:at]+new[at+len(addition):]==old
 else:
  text=old.decode();obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
  entry=next(x for x in family['entries'] if x['name']=='Magistral推理');entry['state']='report_v1_all_text_read_three_original_pages_viewed_visual_and_adoption_pending';entry['next']=next_step
  family['reading_records']+=['reading/magistral-primary-v1-partial.md','reading/magistral-primary-v1.jsonl'];key='magistral_primary_partial_checkpoint';assert key not in family
  family[key]={'manifest':'manifests/magistral-primary-v1-partial.json','summary':'magistral-primary-v1/partial-summary.json','text_pages_read':23,'original_pages_viewed':3,'full_report_credit':0,'formal_integration':False,'family_complete':False}
  pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
  block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a];lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);out=text[:a]+replacement+text[a+length:];assert json.loads(out)==obj
  restore=copy.deepcopy(family);restore['reading_records']=before['reading_records'];del restore[key]
  for e in restore['entries']:
   if e['name']==entry['name']:
    previous=next(x for x in before['entries'] if x['name']==e['name'])
    for k in ['state','next']:e[k]=previous[k]
  assert restore==before and out[:a]==text[:a] and out[a+len(replacement):]==text[a+length:];new=out.encode()
 (R/rel).write_bytes(new);records.append(rec(R/rel))
save(D/'maintenance-partial-check.json',{'passed':True,'files':records,'general_formal_state_and_other_entries_preserved':True})
assert not git('diff','HEAD','--name-only','--','docs','labs').strip() and not git('ls-files','--','.references').strip()
files=[p for p in sorted(D.rglob('*')) if p.is_file()]+[journal_path,R/'research/reading/magistral-primary-v1-partial.md',R/'research/manifests/magistral-primary-v1-partial.json']
save(D/'partial-lock.json',{'files':[rec(p) for p in files]+records,'source_files':[{k:x[k] for k in ['path','bytes','sha256']} for x in sources]+derived,'full_report_credit':0,'formal_adoption':False})
print(json.dumps({'passed':True,'text_pages_read':23,'original_pages_viewed':3,'journal_rows':26,'source_snapshots':51,'full_report_credit':0}))

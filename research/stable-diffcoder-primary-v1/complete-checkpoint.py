"""Seal explicit reading scope and preserve existing maintenance bytes."""
from pathlib import Path
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='ef1c398778e3f0ea7f9a1d35c6fdecbe29e547bc'
def read(rel):return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(b)==x['bytes']
    return len(rows)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
assert len(journal)==39 and all(x['observation'].strip() for x in journal)
assert journal[-2]['status']=='correction_after_review'
primary=[]
for name in ['acquisition.json','config-acquisition.json','library-acquisition.json']:primary+=read(f'research/{N}/{name}')['files']
derived=read(f'research/{N}/paper-preparation.json')['files']+[record(R/f'.references/{N}/extracted/paper-version-diff.txt')]
records=primary+derived
assert len({x['path'] for x in records})==len(records)
assert {p.relative_to(R).as_posix() for p in (R/'.references'/N).rglob('*') if p.is_file()}=={x['path'] for x in records}
check(records)
for name,sha in read(f'research/{N}/reference-v1/checksums.json').items():assert hashlib.sha256((D/'reference-v1'/name).read_bytes()).hexdigest()==sha
assert read(f'research/{N}/mechanisms-v1.status.json')['exit_code']==0
mechanisms=read(f'research/{N}/reference-v1/summary.json')
assert mechanisms['normal_generation_traces']==27 and mechanisms['negative_cases']==9
preservation={}
for label,path in [('Lab159','research/belief-query-data-v1/lab-source-lock.json'),('Lab158','research/two-counter-run-v1/lab-source-lock.json'),('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json'),('SeedCodeCompanion','research/seed-code-companion-v1/lab-source-lock.json')]:
    preservation[label]={'lock':path,'files_checked':check(read(path)['files'])}
for path in ['research/manifests/seed-2x-primary-v1.json','research/manifests/seed-21-primary-v1.json','research/manifests/seed-code-primary-v1.json']:
    old=read(path);preservation[path]=check(old['primary_sources']+old['derived_files'])
assert len(list((R/'docs/zh-cn').rglob('*.md')))==387
summary={'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,'stage_state':'one_paper_and_adopted_source_read_finite_checks_and_experiment_design_complete_formal_pending','journal_records':39,'papers':{'stable-v2':{'text_pages':list(range(1,23)),'original_pages':list(range(1,16)),'figures':4,'tables':9,'unique_full_paper_credit':1},'stable-repo':{'scope':'22 extracted pages compared, differences read; no separate original-page review','unique_full_paper_credit':0},'cola-v1':{'pages_prepared':99,'text_pages_read':[],'original_pages_read':[],'unique_full_paper_credit':0}},'unique_full_research_papers_added':1,'new_Datawhale_credit':0,'primary_records':len(primary),'derived_records':len(derived),'formal_content':380,'navigation':7,'new_formal_pages':0,'model_calls':0,'training_runs':0,'weight_downloads':0,'dependency_installs':0,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,'public_release':False,'whole_goal_complete':False,'limits':['Actual upstream generation methods tested only with fixed logits and trace-cache doubles','No full Transformer/8B inference or speed benchmark','Complete trainer, objective normalization and warmup/clipping composition undisclosed','Cola99pages cached and extracted only','Templates tested without tokenizer encoding','Page13 language-best count corrected by final journal entry; earlier observation retained']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/{N}/preservation-check.json',preservation)
save(f'research/{N}/probe-source-lock.json',{'script':record(D/'mechanism-checks.py'),'upstream_code':[x for x in primary if x['path'].endswith('.py') and '/hf/' in x['path']],'results':[record(p) for p in sorted((D/'reference-v1').glob('*.json'))]})
save(f'research/manifests/{N}.json',{'date':'2026-10-26','parent_commit':BASE,'primary_sources':primary,'derived_files':derived,'reading':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
p=R/f'research/reading/{N}.jsonl';assert not p.exists();p.write_bytes((D/'reading-progress.jsonl').read_bytes())
save('research/stable-diffcoder-primary-acceptance-v1.json',{'status':'reading_and_control_flow_checked_experiment_design_complete_formal_pending','parent_commit':BASE,'reading':summary,'source_and_derived_hashes':len(records),'preservation':preservation,'mechanisms':f'{N}/reference-v1/summary.json','experiment_design':f'{N}/adoption-next.md','site_rebuild':False,'formal_integration':False,'whole_goal_complete':False,'public_release':False,'next':f'{N}/adoption-next.md'})
paragraphs=[
'**最新续作定位（Stable-DiffCoder原文与公开推理）**：2026-10-26，Goal active，父ef1c3987。报告v2全22页文本、15页原图/4图9表已读，仓库PDF去重；两代HF实现/配置与必要库路径已核。39条观察、1篇去重全文，正式380正文+7导航不变。详reading/stable-diffcoder-primary-v1.md与stable-diffcoder-primary-acceptance-v1.json。',
f'**实际检查**：{len(records)}源/派生摘要；10有限分布/5积分/121可见格、27普通+3阈值+1EOS流程与9边界，均为固定logits/缓存替身的CPU检查，0神经模型。四格clip后仍有81/640空块、兜底后才为0；评测退步项、旧代码缺陷、新代码边界与p13最高语言数更正保留。旧三Lab643/伴随26文件及320/163/207源记录保持。',
'**直接下一与边界**：按stable-diffcoder-primary-v1/adoption-next.md的八节/六答案/CPU至多GPU完整设计做教学增量与伴随包，再读已缓存但未读的Cola99页；其后继续Seed其余分支/全家族17方向/Datawhale逐篇及最终公开验收。完整训练不强制；0权重/安装/GPU/代理/新听核/云费。无预览，私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    block=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8');(R/rel).write_bytes(old[:at]+block+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-26：Stable-DiffCoder非空监督与公开分块推理\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');previous=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_StableDiffCoder_read_and_cpu_control_flow_checked_formal_pending_other_branches_pending'
seed['next']='按stable-diffcoder-primary-v1/adoption-next.md制作Stable教学增量/伴随包与正式整合，再读已缓存未读的Cola99页；其余Seed/全家族17方向/Datawhale及最终公开验收继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散')
entry['state']='Coder_and_Diffusion_formal_local_checked_Stable22pages_read_Cola99pages_prepared_unread'
entry['next']=seed['next']
entry['discovery_sources']+=['https://arxiv.org/abs/2601.15892v2','https://github.com/ByteDance-Seed/Stable-DiffCoder/tree/ece1ffb526ee44fb6c9f212a8ef118d204cb9145']
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['stable_diffcoder_reading_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','acceptance':'stable-diffcoder-primary-acceptance-v1.json','text_pages':22,'original_pages':15,'journal_records':39,'new_full_paper_credit':1,'new_Datawhale_credit':0,'normal_control_flow_traces':31,'negative_cases':9,'model_calls':0,'Cola_text_read':False,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==previous
oldblock=text[start:start+length];nl='\r\n' if '\r\n' in oldblock else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:start]+replacement+text[start+length:]).encode('utf-8'))
assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'sealed','records':len(records),'primary':len(primary),'derived':len(derived),'journal':39,'new_full_papers':1,'formal_content':380,'public_release':False},ensure_ascii=False))

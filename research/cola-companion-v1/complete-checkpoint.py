"""Seal this writing/companion stage, preserving all prior unrelated bytes."""
from pathlib import Path
import ast, copy, datetime, hashlib, json, subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name

def read(rel):return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def check(rows):
    for row in rows:
        raw=(R/row['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
        if 'bytes' in row:assert len(raw)==row['bytes']
    return len(rows)
def record(p):
    raw=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
start=read(f'research/{N}/start.json');base=start['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==base
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==388
preservation={'formal_and_old_Lab52':check(read(f'research/{N}/before-lock.json')['files'])}
locks=[('Lab159','research/belief-query-data-v1/lab-source-lock.json'),
       ('Lab158','research/two-counter-run-v1/lab-source-lock.json'),
       ('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json'),
       ('SeedCode','research/seed-code-companion-v1/lab-source-lock.json'),
       ('Old52','research/stable-diffcoder-formal-v1/old-lab-lock.json'),
       ('Stable','research/stable-diffcoder-formal-v1/new-companion-lock.json')]
preservation['older_lab_locks']={name:{'lock':path,'checked':check(read(path)['files'])} for name,path in locks}
manifest=read('research/manifests/cola-code-v1.json')
preservation['source_records']=check(manifest['primary_sources']+manifest['derived_files'])
tests=read(f'research/{N}/tests-first-v1.json');package=read(f'research/{N}/package-check.json');content=read(f'research/{N}/content-check.json')
assert tests['passed'] and package['passed'] and content['passed']
assert len(content['pages'])==2 and content['strict_formulas']==18
for row in content['pages']:
    raw=(R/row['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
P=R/'labs/52-diffusion-language/cola-companion-v1'
for p in [*P.glob('*.py'),*D.glob('*.py')]:ast.parse(p.read_text('utf-8'),filename=str(p))
new_files=sorted(p for p in P.rglob('*') if p.is_file());assert len(new_files)==12
save(f'research/{N}/lab-source-lock.json',{'files':[record(p) for p in new_files]})
save(f'research/{N}/preservation-check.json',preservation)
summary={'date':'2026-10-26','sealed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':base,
 'status':'two_complete_candidates_and_independent_companion_checked_formal_pending',
 'candidate_pages':2,'candidate_sections':16,'complete_answers':12,'strict_formulas':18,
 'test_methods':7,'probability_conditions':625,'trajectory_conditions':1800,'visibility_conditions':125,
 'visibility_cells':20000,'invalid_parameters':19,'scoring_conditions':8,'analytic_groups_reused':11,'analytic_numeric_checks_reused':49,
 'source_package_members':12,'external_output_files_byte_identical':6,'variant_runs_verified':5,
 'custom_CRLF_input_run_verified':True,'rehashed_semantic_tampering_rejected':10,'invalid_CLI_rejected':4,
 'formal_content':381,'navigation':7,'new_formal_pages':0,'new_full_papers':0,'new_Datawhale_credit':0,
 'neural_calls':0,'training_steps':0,'new_weights':0,'new_dependency_installs':0,'new_agents':0,
 'new_audio_listening':0,'GPU_runs':0,'paid_cloud_usage':0,'site_rebuild':False,'browser_verification':False,
 'public_release':False,'whole_goal_complete':False,'next':f'research/{N}/adoption-next.md'}
save(f'research/{N}/production-summary.json',summary)
save('research/cola-companion-acceptance-v1.json',{'status':summary['status'],'summary':summary,
 'candidates':content['pages'],'package':package,'preservation':preservation,
 'source_reading_reused':['reading/cola-primary-v1.md','reading/cola-code-v1.md'],
 'source_manifest_reused':'manifests/cola-code-v1.json','production_record':f'reading/{N}.md',
 'review':'Main agent self-review, not a new independent agent review','formal_integration':False,'public_release':False,'goal_complete':False})
paragraphs=[
 '**最新续作定位（Cola两候选与独立包）**：2026-10-26，Goal active，父ac6a4525。一模型/一原文完整候选16节12答案与Lab52标准库伴随包局部检查完成。正式381正文+7导航不变，不新增阅读信用。详reading/cola-companion-v1.md与cola-companion-acceptance-v1.json。',
 '**实际检查**：7测试方法、625概率组合、1800预算/EOS/patch轨迹、125mask/20000格、19坏参数/8评分条件通过；复用11组49解析核对。18严格公式/4正文互链；12成员包项目外6产物同字节，5变体及中文CRLF输入通过，10种重算摘要后的语义篡改拒绝。旧718实验文件、388正式页及293来源保持，0神经调用。',
 '**直接下一与边界**：按cola-companion-v1/adoption-next.md接两个交互、两正式页、独立包下载与站点局部验收；不重复原文/源码阅读、不混同解析与模型成绩。其余Seed/全家族17方向/Datawhale及最终公开验收继续。0权重/安装/GPU/新代理/听核/云费，无新预览；私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8')
    (R/rel).write_bytes(old[:at]+addition+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-26：Cola完整候选与独立标准库实验包\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');old_seed=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_Cola_candidates_and_companion_checked_formal_pending_other_branches_pending'
seed['next']='按cola-companion-v1/adoption-next.md接Cola两正式页、两交互、Lab52下载和站点验收；之后其余Seed/全家族17方向/Datawhale及最终公开验收。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散')
entry['state']='Coder_Diffusion_Stable_formal_local_checked_Cola_candidates_companion_checked_formal_pending';entry['next']=seed['next']
seed['reading_records'].append(f'reading/{N}.md')
seed['cola_companion_checkpoint']={'record':f'reading/{N}.md','acceptance':'cola-companion-acceptance-v1.json',
 'candidate_pages':2,'answers':12,'package_members':12,'test_methods':7,'trajectory_conditions':1800,
 'new_reading_credit':0,'neural_calls':0,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');begin=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[begin:]);assert decoded==old_seed
oldblock=text[begin:begin+length];nl='\r\n' if '\r\n' in oldblock else '\n';prefix=text[text.rfind('\n',0,begin)+1:begin]
assert not prefix.strip();lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines()
replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:begin]+replacement+text[begin+length:]).encode('utf-8'));assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'sealed':True,'candidates':2,'package_members':12,'preserved_old_labs':sum(x['checked'] for x in preservation['older_lab_locks'].values()),'goal':'active'}))

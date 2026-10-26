"""Seal companion/candidates and preserve all prior production state."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
L=R/'labs/63-answer-verifiers/proof-search-v1';BASE='10d52aad1a0c3ece2b3a2e2b788f21e79b20d25b'
def read(rel):return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    raw=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def check(rows):
    for x in rows:
        raw=(R/x['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(raw)==x['bytes'],x['path']
    return len(rows)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
protected=read(f'research/{N}/protected-files.json');assert check(protected)==459
inherited=[];old_count=0
for name in ['seed-prover-primary-v1','seed-prover-search-v1']:
    m=read(f'research/manifests/{name}.json');count=check(m['primary_sources']+m['derived_files']);old_count+=count
    inherited.append({'manifest':f'research/manifests/{name}.json','records_rehashed':count,'new_reading_credit':0})
assert old_count==349
content=read(f'research/{N}/content-check.json');assert content['passed'] and len(content['pages'])==3
assert sum(p['sections'] for p in content['pages'])==34 and content['strict_formulas']==5
for p in content['pages']:
    actual=record(R/p['file']);assert actual['bytes']==p['bytes'] and actual['sha256']==p['sha256']
package=read(f'research/{N}/package-v2/package-qa.json');assert package['status']=='passed' and package['members']==37
archive=R/package['canonical_package'];assert record(archive)['sha256']==package['sha256']
report=read('labs/63-answer-verifiers/proof-search-v1/outputs/cpu-v1/report.json')
assert report['result_count']==2048 and report['world_counts']=={'train':640,'validation':128,'test':256}
assert all([x['proof'],x['countermodel'],x['unknown']]==[256,256,0] for x in report['strategies'].values())
assert read(f'research/{N}/budget-sweep-v1.json')['results']==8192
assert read(f'research/{N}/replay-v1.json')['assignments_examined']==524288
assert read(f'research/{N}/teaching-evidence-v1.json')['status']=='passed'
for label in ['tests-v1','cpu-v1','replay-v1','sweep-v1','package-qa-v1','package-v2','teaching-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code']==0,label
assert 'Ran 12 tests' in (D/'tests-v1.log').read_text('utf-8') and '\nOK' in (D/'tests-v1.log').read_text('utf-8')
lab_files=[record(p) for p in sorted(L.rglob('*')) if p.is_file()]
assert len(lab_files)==36
for p in [*D.glob('*.py'),*L.glob('*.py')]:ast.parse(p.read_text('utf-8'),filename=str(p))
save(f'research/{N}/lab-lock.json',{'files':lab_files,'runtime_source_files':12,'root_files_with_license':13,'configs':4,'output_members':19})
summary={
 'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,
 'stage_state':'three_teaching_candidates_and_finite_companion_checked_formal_interactions_pending',
 'candidate_pages':3,'candidate_sections':34,'answers':18,'strict_formulas':5,'candidate_local_links':9,
 'candidate_routes':[p['route'] for p in content['pages']],
 'lab':'labs/63-answer-verifiers/proof-search-v1','lab_files':36,'runtime_source_files':12,
 'worlds':1024,'generation_attempts':1900,'world_splits':report['world_counts'],
 'tasks':2048,'test_tasks':512,'reference_assignments':524288,'strategies':4,'baseline_results':2048,
 'budget_variants':4,'budget_variant_results':8192,'unit_test_methods':12,'small_world_strategy_comparisons':5376,
 'renaming_trials':60,'baseline_candidate_counts':{k:v['costs_all']['candidates'] for k,v in report['strategies'].items()},
 'baseline_verified_per_strategy':{'proof':256,'countermodel':256,'unknown':0},
 'canonical_package':package['canonical_package'],'canonical_package_qa':f'research/{N}/package-v2/package-qa.json',
 'package_members':37,'package_bytes':package['package_bytes'],'package_sha256':package['sha256'],
 'superseded_package':f'research/{N}/proof-search-v1.zip','v1_package_issue':'missing_standalone_original_content_license',
 'external_full_run_identical_files':6,'external_resume_identical_files':6,'resume_prefix_replayed':3,
 'prior_files_rehashed':459,'prior_source_records_rehashed':349,
 'new_unique_paper_credit':0,'new_Datawhale_credit':0,'upstream_code_executed':False,
 'Lean_compilations':0,'model_calls':0,'training_runs':0,'GPU_runs':0,'dependency_installs':0,
 'weight_downloads':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,
 'formal_content':383,'navigation':7,'new_formal_pages':0,'formal_integration':False,
 'site_rebuild':False,'public_release':False,'whole_goal_complete':False,
 'limits':['Finite positive-Horn logic and deterministic proposers, not neural or Lean performance.',
           'Truth-table checks are independent of proof construction; saved search replay uses the same trusted implementation.',
           'Resume works at complete task-result boundaries, not within a search tree or optimizer.',
           'Concurrency, Lean, neural training, and GPU measurements remain designs.',
           'Three candidate routes and two interactions still need formal site integration and browser acceptance.']}
save(f'research/{N}/production-summary.json',summary)
save(f'research/manifests/{N}.json',{'date':'2026-10-26','parent_commit':BASE,
 'inherited_source_manifests':inherited,'lab_files':lab_files,
 'candidates':[record(R/p['file']) for p in content['pages']],
 'canonical_package':record(archive),'reading_credit_added':0,'source_snapshots_committed':False})
save('research/seed-prover-companion-acceptance-v1.json',{'status':'local_companion_and_candidate_checkpoint_checked',
 'summary':summary,'content_check':f'{N}/content-check.json','package_qa':f'{N}/package-v2/package-qa.json',
 'site_build':False,'browser_acceptance':False,'public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Seed形式数学三候选与独立实验）**：2026-10-26，Goal active，父10d52aad。模型路线与1.0/1.5两带读候选共34节18答案、5公式9本地互链；Lab63/proof-search-v1已实现有限证明/反模型/缓存/根预算与保存续作。正式383正文+7导航保持，无新增论文或Datawhale信用。详reading/seed-prover-companion-v1.md与seed-prover-companion-acceptance-v1.json。',
 '**实际检查**：1024不同构世界640/128/256，2048目标×256赋值参照；默认512测试目标×4策略全核通过，4收紧预算8192结果；12测试含5376小域对照。项目外全跑及3项后故障续作各6文件同字节。正式包package-v2/proof-search-v1.zip为37成员533350字节，首包缺独立许可已被替代；459旧文件/349源摘要保持，0Lean/神经/训练。',
 '**直接下一与边界**：按seed-prover-companion-v1/adoption-next.md做证明依赖与根预算两交互、三页正式集成/下载/站点局部验收；候选目前不计正式，异步并发/Lean/GPU训练仍为完整设计。继续其余Seed/全家族17方向/Datawhale与终验，0安装/权重/GPU/云费/新代理/试听/预览，持续私有备份，未complete。']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before;at=before.index(b'\n')+1
    (R/rel).write_bytes(before[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode('utf-8')+before[at:])
rel='research/implementation-log.md';before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before
(R/rel).write_bytes(before+('\n\n## 2026-10-26：Seed形式数学教学候选与有限证明伴随包\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');old=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_Prover_three_candidates_and_finite_companion_checked_formal_pending'
seed['next']='按seed-prover-companion-v1/adoption-next.md做两原创交互/三页正式集成与局部站点验收；采用37成员许可补全v2包；其余Seed、全家族17方向、Datawhale及终验继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Prover与形式化数学')
entry['state']='five_reports_read_three_candidates_and_Horn_companion_checked_no_Lean_or_neural_execution'
entry['next']=seed['next']
seed['reading_records'].append(f'reading/{N}.md')
seed['seed_prover_companion_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
 'acceptance':'seed-prover-companion-acceptance-v1.json','candidates':3,'answers':18,'worlds':1024,
 'test_tasks':512,'baseline_results':2048,'budget_variant_results':8192,'unit_tests':12,
 'package_members':37,'new_full_paper_credit':0,'new_Datawhale_credit':0,
 'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos)
decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==old
oldblock=text[start:start+length];nl='\r\n' if '\r\n' in oldblock else '\n'
prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:start]+replacement+text[start+length:]).encode('utf-8'))
assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'sealed','candidates':3,'lab_files':36,'protected':459,'prior_sources':349,'package_members':37,'formal_content':383,'public_release':False}))

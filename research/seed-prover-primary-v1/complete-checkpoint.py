"""Seal truthful reading coverage and append a private-production checkpoint."""
from pathlib import Path
import ast, copy, datetime, hashlib, json, subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
C=R/'.references'/N;BASE='253561ffca29a1194246a0aa60e5c4e809c6c9d7'
def read(path):return json.loads((R/path).read_bytes())
def save(path,obj):
    p=R/path
    with p.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    raw=p.read_bytes()
    return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def check(rows):
    for x in rows:
        raw=(R/x['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(raw)==x['bytes'],x['path']
    return len(rows)

assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches=[]
for p in sorted(D.glob('reading-batch-*.json')):batches+=json.loads(p.read_bytes())
assert journal==batches and len(journal)==61
assert len({x['id'] for x in journal})==61 and all(x['observation'].strip() for x in journal)
assert {x.get('page') for x in journal if x.get('source')=='seed-prover-v2.pdf'}==set(range(1,13))
assert {x.get('page') for x in journal if x.get('source')=='seed-prover15-v1.pdf'}==set(range(1,22))
assert read(f'research/{N}/mechanisms-v1.json')['status']=='passed'
assert len(list((R/'docs/zh-cn').rglob('*.md')))==390
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))

acquired=[]
for name in ['acquisition','semantics-acquisition','followups-acquisition']:
    acquired+=read(f'research/{N}/{name}.json')['files']
check(acquired)
check(read(f'research/{N}/paper-preparation.json')['derived_files'])
check(read(f'research/{N}/followups-preparation.json')['extracted_members'])
assert len({x['path'] for x in acquired})==len(acquired)
primary=[x for x in acquired if not x.get('kind','').startswith('derived_')]
primary_paths={x['path'] for x in primary}
derived=[record(p) for p in sorted(C.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in primary_paths]
records=primary+derived;assert len({x['path'] for x in records})==len(records)
check(records)
old=read('research/manifests/cola-code-v1.json')
old_count=check(old['primary_sources']+old['derived_files'])
assert old_count==293

summary={'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':BASE,'stage_state':'two_core_reports_read_adopted_validation_sources_checked_historical_reports_and_teaching_pending',
 'papers':[
  {'id':'2507.23726v2','pages':12,'text_pages':list(range(1,13)),
   'original_pages':[1,4,5,6,7,8,9,12],'figures':4,'tables':3},
  {'id':'2512.17260v1','pages':21,'text_pages':list(range(1,21)),
   'page21':'full60-line_code_image_read; extraction_only_caption',
   'original_pages':[1,3,4,5,6,7,8,9,14,15,16,17,18,19,20,21],'figures':7,'tables':4}],
 'unique_full_research_papers_added':2,'core_report_pages':33,'core_original_pages_viewed':24,
 'repository_variant_original_pages_viewed':[9],'all_original_page_views':25,
 'journal_records':61,'new_Datawhale_credit':0,'repository_commit':'38c59cebaf969ac259196eb091757518d5b54c67',
 'lean_commit':'ba2cbbf09d4978f416e0ebd1fceeebc2c4138c05',
 'mathlib_commit':'79e94a093aff4a60fb1b1f92d9681e407124c2ca',
 'published_proof_valid_members':20,'published_proof_entry_config_statement_files_read':8,
 'complete_published_proof_files_read':['Putnam2025/putnam_2025_a2.lean'],
 'A2_proof_lines':490,'A2_lemma_theorem_declarations':18,'other_solution_files_not_read':10,
 'BFS_report_read':False,'Delta_report_read':False,'step_prover_followup_report_read':False,
 'Lean_compilations':0,'upstream_proof_execution':False,'model_calls':0,'training_runs':0,
 'weight_downloads':0,'dependency_installs':0,'GPU_runs':0,'paid_cloud_usage':0,
 'new_agents':0,'new_audio_listening':0,'formal_content':383,'navigation':7,'new_formal_pages':0,
 'mechanism_groups':11,'source_table_rows_crosschecked':84,
 'primary_records':len(primary),'derived_records':len(derived),
 'public_release':False,'whole_goal_complete':False,
 'limits':['Full-paper reading is not verification of all reported empirical claims.',
           'One complete public proof was read, not compiled; other ten solutions inventoried only.',
           'Selected Lean/Mathlib ranges do not constitute whole-library audit.',
           'Repository and arXiv report variants differ; no extra full-paper credit.',
           'Original finite checks do not reproduce Seed-Prover or Lean performance.',
           'Complete CPU-to-multiGPU experiment design is not implementation or training evidence.']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/manifests/{N}.json',{'date':'2026-10-26','parent_commit':BASE,
 'primary_sources':primary,'derived_files':derived,'reading':summary,
 'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
dest=R/f'research/reading/{N}.jsonl';assert not dest.exists();dest.write_bytes((D/'reading-progress.jsonl').read_bytes())
save(f'research/{N}/mechanism-lock.json',{'script':record(D/'mechanism-checks.py'),
 'results':[record(D/'mechanisms-v1.json')],'neural_runs':0,'Lean_compilations':0})
save(f'research/{N}/preservation-check.json',{
 'baseline':BASE,'tracked_files_changed_before_maintenance':[],
 'existing_docs_and_labs_unchanged_from_git_baseline':True,
 'prior_Cola_source_records_rehashed':old_count,
 'upstream_source_snapshots_not_tracked':not bool(subprocess.check_output(['git','ls-files','.references'],cwd=R).strip())})
save('research/seed-prover-primary-acceptance-v1.json',{
 'status':'local_core_reading_and_analytic_checkpoint_checked','parent_commit':BASE,'reading':summary,
 'source_and_derived_hashes':len(records),'mechanisms':f'{N}/mechanisms-v1.json',
 'design':f'{N}/experiment-design.md','next':f'{N}/adoption-next.md',
 'formal_integration':False,'site_rebuild':False,'public_release':False,'whole_goal_complete':False})

paragraphs=[
 '**最新续作定位（Seed-Prover两核心报告）**：2026-10-26，Goal active，父253561ff。1.0/1.5全12+21页已读，24原页/11图7表，另核仓库变体p9；公开验证入口与A2全490行静态核读，61条观察、2篇去重全文。正式383正文+7导航保持。详reading/seed-prover-primary-v1.md与seed-prover-primary-acceptance-v1.json。',
 f'**实际检查**：{len(records)}源/派生摘要，11组原创解析/静态核查通过，84表格行交叉核对；45合并/50子题界与29共同题各19、预算/分母/奖励/依赖边界记录。固定4.22核默认值与native信任；仓库PDF删Erdos330及误形式化措辞变化保留。旧docs/labs未改、Cola293源摘要保持；0Lean编译/模型调用。',
 '**直接下一与边界**：按seed-prover-primary-v1/adoption-next.md补BFS/Delta关键原文，再模型/两报告教学候选、Lab63/64独立伴随包和正式整合。CPU至多GPU完整设计已写，尚未实现/训练；其他10证明仅库存。PDF首次编码失败与v2修复保留。继续其余Seed/全家族17方向/Datawhale与终验公开；0安装/权重/GPU/云费/新代理/试听/预览，私有备份，未complete。']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before;at=before.index(b'\n')+1
    block=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8')
    (R/rel).write_bytes(before[:at]+block+before[at:])
rel='research/implementation-log.md';before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before
(R/rel).write_bytes(before+('\n\n## 2026-10-26：Seed-Prover原文、默认值与证明协议\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
txt=raw.decode('utf-8');obj=json.loads(txt);seed=next(x for x in obj['families'] if x['family']=='Seed');previous=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_Prover_two_core_reports_read_historical_and_teaching_pending'
seed['next']='按seed-prover-primary-v1/adoption-next.md补BFS/Delta关键原文，再形式数学专题/两报告带读与Lab63/64伴随包；其余Seed、全家族17方向、Datawhale与终验继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Prover与形式化数学')
entry['state']='Prover1_0_and1_5_core_reports_full_read_pinned_validation_sources_read_no_Lean_execution'
entry['next']=seed['next']
entry['discovery_sources']+=['https://arxiv.org/abs/2507.23726v2','https://arxiv.org/abs/2512.17260v1',
 'https://github.com/ByteDance-Seed/Seed-Prover/tree/38c59cebaf969ac259196eb091757518d5b54c67',
 'https://arxiv.org/abs/2502.03438','https://arxiv.org/abs/2507.15225']
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['seed_prover_reading_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
 'acceptance':'seed-prover-primary-acceptance-v1.json','core_report_pages':33,'core_original_pages':24,
 'variant_original_pages':1,'journal_records':61,'new_full_paper_credit':2,'new_Datawhale_credit':0,
 'mechanism_groups':11,'Lean_compilations':0,'model_calls':0,'formal_integration':False,
 'family_complete':False,'public_release':False}
pos=txt.index('"family": "Seed"');start=txt.rfind('{',0,pos)
decoded,length=json.JSONDecoder().raw_decode(txt[start:]);assert decoded==previous
oldblock=txt[start:start+length];nl='\r\n' if '\r\n' in oldblock else '\n'
prefix=txt[txt.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines()
replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((txt[:start]+replacement+txt[start+length:]).encode('utf-8'))
assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'sealed','records':len(records),'primary':len(primary),'derived':len(derived),
                 'journal':61,'new_full_papers':2,'formal_content':383,'public_release':False}))

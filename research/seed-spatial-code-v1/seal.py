"""Seal the actual adopted-source scope, finite diagnostics and byte preservation."""
from pathlib import Path
import ast, collections, copy, datetime, hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
BASE = 'cdd6763f72cdc13732f2250a5c38d42fec6fac5c'

def read(p):
    return json.loads(p.read_bytes())

def rec(p):
    b = p.read_bytes()
    return {'path': p.relative_to(R).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

def check(rows):
    for row in rows:
        now = rec(R / row['path'])
        assert now['bytes'] == row['bytes'] and now['sha256'] == row['sha256'], row['path']
    return len(rows)

def save(p, value):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')

def git(*args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], cwd=R)

assert git('rev-parse', 'HEAD').decode().strip() == BASE
assert not git('diff', 'HEAD', '--name-only').strip()
assert not git('ls-files', '--', '.references').strip()
start = read(D / 'start.json')
for rel in start['before_files']:
    assert (R / rel).read_bytes() == (D / 'before' / rel).read_bytes() == git('show', BASE + ':' + rel)
for label, root in [('docs','docs/zh-cn'),('lab154','labs/154-star-surface'),('lab155','labs/155-doorway-world')]:
    assert git('ls-files','-s','-z','--',root) == (D / (label+'-index.bin')).read_bytes()
assert len(list((R/'docs/zh-cn').rglob('*.md'))) == 412
assert check(read(R/'research/table-reader-font-v1/formal-lock.json')['files']) == 41
assert check(read(R/'research/seed-audio-formal-v1/formal-lock.json')['files']) == 40
old_manifest = read(R/'research/manifests/seed-spatial-primary-v1.json')
assert check(old_manifest['primary_sources'] + old_manifest['derived_files']) == 199
old_locked = [x for x in read(R/'research/seed-spatial-primary-v1/check-lock.json')['files'] if x['path'] not in start['before_files']]
assert check(old_locked) == 60

acquired = [json.loads(s) for s in (D/'acquired.jsonl').read_text('utf8').splitlines()]
ledger = [json.loads(s) for s in (R/f'research/reading/{N}.jsonl').read_text('utf8').splitlines()]
assert len(acquired) == len(ledger) == 34
assert {x['repository_path'] for x in acquired} == {x['source'] for x in ledger}
assert all(x['commit'] == start['upstream_commit'] for x in acquired + ledger)
assert check(acquired) == 34
for row in ledger:
    p = R/'.references'/N/'da3'/row['source']
    assert rec(p)['sha256'] == row['sha256']
    lines = p.read_text('utf8').splitlines()
    assert len(lines) == row['total_file_lines']
    covered = {i for a,b in row['ranges'] for i in range(a,b+1)}
    assert len(covered) == sum(b-a+1 for a,b in row['ranges'])
    assert min(covered) >= 1 and max(covered) <= len(lines)
    assert (covered == set(range(1,len(lines)+1))) == (row['state'] == 'full_file_read')
assert sum(x['state'] == 'full_file_read' for x in ledger) == 29
assert sum(b-a+1 for x in ledger for a,b in x['ranges']) == 9283
by_hash = collections.defaultdict(list)
for row in acquired:
    by_hash[row['sha256']].append(row['repository_path'])
aliases = [x for x in by_hash.values() if len(x)>1]
assert len(by_hash) == 33 and aliases == [[
    'src/depth_anything_3/configs/da3metric-large.yaml', 'src/depth_anything_3/configs/da3mono-large.yaml']]
alias_map = {'paths': aliases[0], 'identical_lines': 28, 'canonical': aliases[0][0], 'second_content_credit': False}
responses = [rec(p) for p in sorted((R/'.references'/N/'connector-responses').glob('*.json'))]
assert len(responses) == 5
assert {x['path'] for x in acquired+responses} == {p.relative_to(R).as_posix() for p in (R/'.references'/N).rglob('*') if p.is_file()}
for p in D.glob('*.py'):
    ast.parse(p.read_text('utf8'), filename=str(p))
for p in D.rglob('*.json'):
    read(p)
for label in ['reading-v1','finite-v1']:
    assert read(D/(label+'.status.json'))['exit_code'] == 0
finite = read(D/'finite-checks-v1.json')
assert finite['passed'] and finite['groups'] == 11 and all(x['passed'] for x in finite['checks'])
assert finite['execution_scope']['random_tiny_head_forward_calls'] == 2
assert finite['source_files_count'] == 13 and len(finite['loaded_definitions']) == 56
for row in finite['loaded_definitions']:
    path = 'src/depth_anything_3/' + row['source']
    source = next(x for x in ledger if x['source'] == path)
    assert row['file_sha256'] == source['sha256']
    covered = {i for a,b in source['ranges'] for i in range(a,b+1)}
    assert set(range(row['lines'][0],row['lines'][1]+1)) <= covered

next_step = '按seed-spatial-code-v1/adoption-next.md制作Seed空间家族、两代Seed3D与DA3四正式页、两个聚焦交互及独立CPU包，闭合Lab154/155增量设计；已读原文与采用源码不重复计信用。'
summary = {
    'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
    'status':'adopted_code_ranges_and_finite_diagnostics_complete_ready_for_formal_authoring',
    'repository':'ByteDance-Seed/Depth-Anything-3','upstream_commit':start['upstream_commit'],
    'acquired_source_files':34,'distinct_source_contents':33,'full_files_read':29,
    'distinct_full_file_contents_read':28,'partial_files_read':5,'physical_read_lines':9283,'deduplicated_read_lines':9255,
    'alias_mapping':alias_map,'ledger_records':34,'source_records':39,'connector_response_snapshots':5,
    'new_report_full_reading_credit':0,'new_Datawhale_credit':0,'prior_report_pages_reused':74,
    'finite_groups':11,'AST_source_files_loaded':13,'AST_definitions_loaded':56,
    'execution_scope':finite['execution_scope'],'environment':finite['environment'],
    'full_package_integration_tested':False,'real_benchmark_executed':False,'paper_scores_reproduced':False,
    'new_formal_pages':0,'formal_content':405,'navigation':7,'protected_doc_index_records':412,
    'protected_Lab_index_records':6381,'font_formal_files_rehashed':41,'audio_formal_files_rehashed':40,
    'old_primary_sources_rehashed':199,'old_primary_locked_files_rehashed':60,
    'formal_and_Lab_files_unchanged':True,'source_snapshots_committed':False,
    'new_agents':0,'paid_cloud_usage':0,'new_audio_listening':False,'new_dynamic_media_viewing':False,
    'new_site_build':False,'new_preview':False,'formal_integration':False,'incremental_training_design_complete':False,
    'prior_hydration_warning_open':True,'whole_book_performance_gate_complete':False,
    'family_complete':False,'public_release':False,'whole_goal_complete':False,'next':next_step,
    'preserved_differences':['Paper p7 attention schedule vs pinned YAML/loop','Paper-defined off-center rays vs pinned QL decomposition',
      'Half-resolution figure vs actual DualDPT auxiliary dimensions','Benchmark 24 HiRoom scenes vs report 29/30',
      'README 1.1 recommendation vs benchmark older checkpoint names'],
    'adoption_boundaries':['Keep full failure denominator instead of averaging only successful scenes.',
      'Reject nonfinite depths explicitly; multiplication by a zero mask does not clear NaN/Inf.',
      'Invalid mesh sampling must be a failure, not synthetic random geometry.',
      'AST eager function/tiny random-head diagnostics do not establish full-package, dataset, checkpoint or training behavior.',
      'Unknown trained ray-target conventions remain unknown; no blanket claim of upstream model failure.']}
save(D/'reading-summary.json',summary)
save(R/f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':BASE,
     'primary_sources':acquired,'connector_responses':responses,'alias_mapping':alias_map,
     'reading':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False,
     'note':'The acquired.jsonl executed/unread fields describe acquisition time only. Actual reading and AST execution scopes are recorded separately above.'})
save(D/'preservation-check.json',{'passed':True,'indexes':start['protected_indexes'],
     'all_docs_and_Labs_working_bytes_unchanged':True,'old_primary_sources_rehashed':199,
     'old_primary_evidence_files_rehashed':60,'font_formal_files_rehashed':41,'audio_formal_files_rehashed':40,
     'source_snapshots_tracked':False})
save(R/'research/seed-spatial-code-acceptance-v1.json',{'passed_bounded_source_adoption_acceptance':True,
     'summary':summary,'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
     'checks':[f'{N}/finite-checks-v1.json',f'{N}/preservation-check.json'],
     'formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False})

paragraphs = [
 '**最新续作定位（Seed空间采用源码）**：2026-10-27，Goal active，父cdd6763f。固定DA3的3d835ec1提交，29全文文件+5部分文件实际读9283行；metric/mono配置别名去重后33份内容/9255行，34观察。复用三报告74页，新增论文/Datawhale信用0。详reading/seed-spatial-code-v1.md与seed-spatial-code-acceptance-v1.json。',
 '**实际检查与保全**：11组CPU检查通过，13源文件56定义在限定AST环境核查，含2次随机微型DualDPT头前向。记录偏心主点QL差异、AUC整度分箱、NaN掩码反例和输出shape；未加载权重/主干/训练/GPU/真实数据集。39源/连接器记录校验，旧199源与60原核查、41字体/40声音正式文件及412MD/6381Lab索引保全，0安装/云费/代理/试听/预览。',
 '**直接下一步**：'+next_step+' 405正文+7导航不变。本批仅采用核查，不代表当前检查点或全包验收；其余家族/17方向/Datawhale、旧hydration/性能与公开终验继续，私有备份，未complete。']
maintenance = []
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1
    addition=('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()
    (R/rel).write_bytes(old[:at]+addition+old[at:])
    assert (R/rel).read_bytes()==old[:at]+addition+old[at:]
    maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seed空间必要源码与CPU有限核查\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old)
maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();text=raw.decode();obj=json.loads(text)
seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='spatial_primary_and_adopted_code_read_finite_checked_formal_authoring_next'
seed['last_checked']='2026-10-27';seed['next']=next_step
entry=next(x for x in seed['entries'] if x['name']=='Seed3D与空间重建')
entry['state']='Seed3D_reports_DA3_adopted_code_and_finite_diagnostics_complete_formal_pending';entry['next']=next_step
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
key='seed_spatial_code_checkpoint';assert key not in seed
seed[key]={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','acceptance':'seed-spatial-code-acceptance-v1.json',
           'full_files':29,'partial_files':5,'deduplicated_lines':9255,'finite_groups':11,
           'tiny_random_head_forward_calls':2,'full_DA3_forward_calls':0,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
newtext=text[:a]+replacement+text[a+length:];assert json.loads(newtext)==obj
assert newtext[:a]==text[:a] and newtext[a+len(replacement):]==text[a+length:]
restored=copy.deepcopy(seed)
for k in ['state','last_checked','next','reading_records']:restored[k]=before[k]
del restored[key]
old_entry=next(x for x in before['entries'] if x['name']==entry['name']);new_entry=next(x for x in restored['entries'] if x['name']==entry['name'])
for k in ['state','next']:new_entry[k]=old_entry[k]
assert restored==before
(R/rel).write_bytes(newtext.encode())
maintenance.append({'file':rec(R/rel),'bytes_outside_Seed_preserved':True,'previous_checkpoints_and_other_entries_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
assert set(git('diff','HEAD','--name-only').decode().splitlines())==set(start['before_files'])
excluded={'check-lock.json','seal-v1.log','seal-v1.status.json','staging-check.json','stage-v1.log','stage-v1.status.json'}
locked=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
locked += [R/rel for rel in start['before_files']]
locked += [R/f'research/reading/{N}.{ext}' for ext in ['md','jsonl']]
locked += [R/f'research/manifests/{N}.json',R/'research/seed-spatial-code-acceptance-v1.json']
save(D/'check-lock.json',{'parent_commit':BASE,'files':[rec(p) for p in locked],
     'note':'Seal and staging observations excluded; source snapshots are not committed.'})
print(json.dumps({'passed':True,'source_records':39,'full_files':29,'partial_files':5,'unique_read_lines':9255,
                  'finite_groups':11,'locked_files':len(locked),'formal_content':405,'whole_goal_complete':False}))

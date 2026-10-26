"""Validate a bounded reading checkpoint, not the still-unfinished book."""
from pathlib import Path
from urllib.parse import unquote
from fractions import Fraction as F
import ast, hashlib, json, re, subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='253561ffca29a1194246a0aa60e5c4e809c6c9d7'
def read(rel):return json.loads((R/rel).read_bytes())
def check(rows):
    for x in rows:
        raw=(R/x['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(raw)==x['bytes']
m=read(f'research/manifests/{N}.json');rows=m['primary_sources']+m['derived_files'];check(rows)
assert len(rows)==143 and len(m['primary_sources'])==39 and len(m['derived_files'])==104
assert len({x['path'] for x in rows})==143
cache=R/'.references'/N
assert {p.relative_to(R).as_posix() for p in cache.rglob('*') if p.is_file()}=={x['path'] for x in rows}
assert not (D/'repo-paper-text.diff').exists()
assert (cache/'repo-paper-text.diff').is_file()
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches=[]
for p in sorted(D.glob('reading-batch-*.json')):batches+=json.loads(p.read_bytes())
assert journal==batches and len(journal)==61
assert (D/'reading-progress.jsonl').read_bytes()==(R/f'research/reading/{N}.jsonl').read_bytes()
s=m['reading'];assert s['unique_full_research_papers_added']==2 and s['new_Datawhale_credit']==0
assert [x['pages'] for x in s['papers']]==[12,21]
assert [len(x['original_pages']) for x in s['papers']]==[8,16]
assert sum(x['figures'] for x in s['papers'])==11 and sum(x['tables'] for x in s['papers'])==7
assert s['all_original_page_views']==25 and s['Lean_compilations']==s['model_calls']==0
assert not s['BFS_report_read'] and not s['Delta_report_read'] and not s['whole_goal_complete']
lean=read(f'.references/{N}/semantics/lean4/commit.json')['sha']
mathlib=read(f'.references/{N}/semantics/mathlib4/commit.json')['sha']
assert s['lean_commit']==lean and s['mathlib_commit']==mathlib
assert all(lean in x['source'] for x in journal if x['id'] in ['lean422-sorry-print','lean422-native-trust'])
assert (cache/'published-putnam2025/lean-toolchain').read_text().strip()=='leanprover/lean4:v4.22.0'
assert read(f'.references/{N}/published-putnam2025/lake-manifest.json')['packages'][0]['rev']==mathlib

e=read(f'research/{N}/mechanisms-v1.json');assert e['status']=='passed' and e['groups']==11
v=e['results'];assert v['merged_geometry']['merged_solved']==[37,38]
assert v['merged_geometry']['SG_subproblem_bounds']==[42,43]
assert v['shortlist_missingness']['common_solved']==[19,19]
assert v['shortlist_missingness']['AG2_unreported']==10
assert [x['at_least_one'] for x in v['adaptive_trials_not_iid']['finite_populations']]==['1/2','3/4','1']
assert F(v['finite_testing_boundary']['counterexample_value'])>0
assert v['paper_variant']['removed_id']==330
assert v['runtime_units']['max_solved_wall_hours']==9 and v['runtime_units']['sum_solved_problem_wall_hours']==36
assert v['pinned_source_checks']['static_A2_declarations']==18
lock=read(f'research/{N}/mechanism-lock.json');check([lock['script']]+lock['results'])

allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines())
assert changed==allowed,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();new=(R/rel).read_bytes();at=old.index(b'\n')+1
    assert new.startswith(old[:at]) and new.endswith(old[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def split_seed(raw):
    txt=raw.decode('utf-8');pos=txt.index('"family": "Seed"');start=txt.rfind('{',0,pos)
    obj,length=json.JSONDecoder().raw_decode(txt[start:]);return txt[:start],obj,txt[start+length:]
oldpre,oldseed,oldsuf=split_seed((D/'before/research/model-source-inbox.json').read_bytes())
newpre,newseed,newsuf=split_seed((R/'research/model-source-inbox.json').read_bytes())
assert oldpre==newpre and oldsuf==newsuf
for oldentry in oldseed['entries']:
    if oldentry['name']!='Seed-Prover与形式化数学':
        assert next(x for x in newseed['entries'] if x['name']==oldentry['name'])==oldentry
assert newseed['seed_prover_reading_checkpoint']['new_full_paper_credit']==2
for key in oldseed:
    if key not in {'entries','state','next','reading_records'}:assert newseed[key]==oldseed[key],key
assert newseed['reading_records'][:-2]==oldseed['reading_records']
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==390
links=0
notes=[R/f'research/reading/{N}.md',D/'adoption-next.md',D/'experiment-design.md',D/'THIRD_PARTY_NOTICES.md']
for p in notes:
    txt=p.read_text('utf-8');assert '\ufffd' not in txt
    for target in re.findall(r'\]\(([^)]+)\)',txt):
        if target.startswith(('http:','https:','#')):continue
        assert (p.parent/unquote(target.split('#')[0])).is_file(),(p,target)
        links+=1
assert len(re.findall(r'^## ',(D/'experiment-design.md').read_text('utf-8'),re.M))==8
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
for label in ['acquire-v1','papers-v1','semantics-v1','followups-v1','followups-prepare-v2','mechanisms-v1','seal-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code']==0,label
assert read(f'research/{N}/followups-prepare-v1.status.json')['exit_code']==1
assert 'UnicodeDecodeError' in (D/'followups-prepare-v1.log').read_text('utf-8')
pres=read(f'research/{N}/preservation-check.json');assert pres['prior_Cola_source_records_rehashed']==293
out={'status':'passed','source_and_derived_hashes':143,'journal_records':61,'new_full_paper_credit':2,
 'core_report_pages':33,'core_original_pages_viewed':24,'variant_original_pages_viewed':1,
 'figures':11,'tables':7,'mechanism_groups':11,'source_table_rows':84,
 'formal_markdown_files':390,'formal_content':383,'navigation':7,'local_links':links,
 'experiment_design_sections':8,'prior_docs_and_labs_unchanged':True,
 'maintenance_history_bytes_preserved':True,'non_Seed_inbox_bytes_preserved':True,
 'old_Seed_entries_and_checkpoints_preserved_except_Prover_progress':True,
 'prior_source_records_rehashed_at_seal':293,'Lean_compilations':0,'model_calls':0,
 'site_rebuild':False,'public_release':False,'whole_goal_complete':False,
 'initial_PDF_encoding_failure_preserved':True,'expected_tracked_changes':sorted(changed)}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))

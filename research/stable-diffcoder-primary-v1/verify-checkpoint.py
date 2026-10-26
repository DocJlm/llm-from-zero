"""Read-only cross-check of this checkpoint; no rerun of old experiments."""
from pathlib import Path
from fractions import Fraction as Q
from urllib.parse import unquote
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;BASE='ef1c398778e3f0ea7f9a1d35c6fdecbe29e547bc'
def read(p):return json.loads((R/p).read_bytes())
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
        assert len(b)==x['bytes']
manifest=read(f'research/manifests/{N}.json');records=manifest['primary_sources']+manifest['derived_files']
check(records)
scope=manifest['reading'];assert scope['journal_records']==39 and scope['unique_full_research_papers_added']==1
assert scope['papers']['stable-v2']['text_pages']==list(range(1,23))
assert scope['papers']['stable-v2']['original_pages']==list(range(1,16))
assert not scope['papers']['cola-v1']['text_pages_read']
assert not scope['whole_goal_complete'] and not scope['public_release']
assert (D/'reading-progress.jsonl').read_bytes()==(R/f'research/reading/{N}.jsonl').read_bytes()
journal=[json.loads(s) for s in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
assert journal[-2]['status']=='correction_after_review' and '四列' in journal[-2]['observation']
lock=read(f'research/{N}/probe-source-lock.json');check([lock['script']]+lock['upstream_code']+lock['results'])
probs=read(f'research/{N}/reference-v1/mask-probability.json')
b4=next(x for x in probs['integrals'] if x['block']==4)
assert Q(b4['uniform_zero'])==Q(1,5) and Q(b4['clipped_zero'])==Q(81,640) and Q(b4['fallback_expected'])==Q(1441,640)
e=read(f'research/{N}/reference-v1/conditional-evidence.json');assert abs(e['H_X']-0.28639695711595625)<1e-12
assert e['H_X_given_Y1']==1 and e['H_X_given_Y_average']==.1
flow=read(f'research/{N}/reference-v1/control-flow.json');assert len(flow['passing_traces'])==31 and len(flow['negative_cases'])==9
example=next(x for x in flow['passing_traces'] if x['case']=='normal' and x['prompt_length']==5 and x['budget']==8)
assert example['reported_nfe']==11 and example['total_forward_calls']==12
tpl=read(f'research/{N}/reference-v1/config-template.json');assert len(tpl['successful_template_renders'])==5
assert sum('exception' in x for x in tpl['boundary_renders'])==2
assert 'None' in tpl['boundary_renders'][1]['rendered']
assert tpl['old_new_changed_keys']==['architectures','auto_map','transformers_version']
# An independently transcribed comparison against every ~8B row of Table6.
cols=['Python','Java','C++','C#','TS','JS','PHP','Go','Kotlin','Perl','Ruby','Scala','Swift']
stable=[85.7,75.3,77.8,71.2,73.0,76.9,73.8,98.7,72.5,70.5,77.1,71.4,54.2]
other_column_max=[85.2,73.4,79.1,74.2,74.1,78.8,76.4,96.0,73.4,72.5,78.0,70.3,62.0]
best=[cols[i] for i in range(13) if stable[i]>other_column_max[i]]
assert best==['Python','Java','Go','Scala']
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines());assert changed==allowed,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes();at=before.index(b'\n')+1
    assert after.startswith(before[:at]) and after.endswith(before[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
before=read(f'research/{N}/before/research/model-source-inbox.json');after=read('research/model-source-inbox.json')
for obj in [before,after]:obj['families']=[x for x in obj['families'] if x['family']!='Seed']
assert before==after
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
links=[]
for p in [R/f'research/reading/{N}.md',D/'adoption-next.md',D/'THIRD_PARTY_NOTICES.md']:
    txt=p.read_text('utf-8');assert '\ufffd' not in txt
    for target in re.findall(r'\]\(([^)]+)\)',txt):
        if target.startswith(('http:','https:','#')):continue
        assert (p.parent/unquote(target.split('#')[0])).is_file(),(p,target)
        links.append(target)
assert len(list((R/'docs/zh-cn').rglob('*.md')))==387
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
pres=read(f'research/{N}/preservation-check.json')
assert [pres[x]['files_checked'] for x in ['Lab159','Lab158','Lab157','SeedCodeCompanion']]==[128,287,228,26]
assert [pres[f'research/manifests/{x}.json'] for x in ['seed-2x-primary-v1','seed-21-primary-v1','seed-code-primary-v1']]==[320,163,207]
assert all(read(f'research/{N}/{label}.status.json')['exit_code']==0 for label in ['acquire-v1','configs-v1','prepare-v1','library-v1','mechanisms-v1','seal-v1'])
out={'status':'passed','source_and_derived_hashes':len(records),'journal_records':39,'text_pages':22,'original_pages':15,'new_full_papers':1,'normal_control_flow_traces':31,'negative_cases':9,'language_best_count_correction':best,'old_maintenance_bytes_preserved':True,'non_Seed_inbox_preserved':True,'formal_markdown_files':387,'tracked_changes_only':sorted(changed),'site_rebuild':False,'public_release':False,'new_agents':0,'neural_forward_calls':0}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))

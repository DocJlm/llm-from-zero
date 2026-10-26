"""Check provenance, evidence scope and preservation; no old experiment reruns."""
from pathlib import Path
from urllib.parse import unquote
import ast,copy,hashlib,json,math,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='5a8f19f489275c1c30d3cd6cb5f4f4e1886f1cc3'
def read(rel):return json.loads((R/rel).read_bytes())
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
m=read(f'research/manifests/{N}.json');records=m['primary_sources']+m['derived_files'];check(records)
assert len(records)==293 and len(m['primary_sources'])==48 and len(m['derived_files'])==245
s=m['reading'];assert s==read(f'research/{N}/reading-summary.json')
assert s==read('research/cola-code-acceptance-v1.json')['reading']
assert s['unique_full_research_papers_added']==s['new_Datawhale_credit']==0
assert s['pretrained_model_calls']==0 and s['neural_block_forwards']==20
assert not s['whole_goal_complete'] and not s['public_release']
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches=[]
for p in sorted(D.glob('reading-batch-*.json')):batches.extend(json.loads(p.read_bytes()))
assert journal==batches and len(journal)==39
assert (D/'reading-progress.jsonl').read_bytes()==(R/f'research/reading/{N}.jsonl').read_bytes()
fully_read={x['path'] for x in journal if x['source']=='Cola-code' and x['status'] in ['read_complete','read_complete_translation_mapped']}
assert fully_read==set(s['repository_files_read_complete']) and len(fully_read)==24
assert s['repository_files_cached_unread']==['cola_dlm/optim.py']
lock=read(f'research/{N}/probe-lock.json');check(lock['files'])
v=read(f'research/{N}/attention-vae-v2.json')
assert sum(x['cells'] for x in v['mask_cases'])==1596
assert sum(x['cells'] for x in v['two_L_cases'])==5040
assert v['flex_predicate_cells']==2520 and not v['flex_kernel_executed']
assert v['random_parameters']==9800 and v['neural_counts']['block_forwards']==20
for row in v['tiny_VAE_checks'][:-1]:assert row['max_abs_difference']<2e-6
assert v['tiny_VAE_checks'][-1]['max_abs_difference']>1e-6
c=read(f'research/{N}/control-score-v2/results.json');assert c['generation_cases']==27
by_name={x['name']:x for x in c['generation']}
assert by_name['normal-P3-N4']['lengths_returned']==[1]
assert by_name['normal-P4-N1']['lengths_returned']==[4]
assert by_name['zero_budget']['lengths_returned']==[4]
assert by_name['EOS_not_trimmed']['generated_ids']==[[5,1,6,7]]
assert by_name['finished_row_still_generated']['lengths_returned']==[8,8]
assert by_name['injected_failure_cache_left_enabled']['status']=='exception'
assert sum(x['valid_rows'] for x in c['scoring_fixtures'])==64
assert sum(x['original_invalid_rows'] for x in c['scoring_fixtures'])==8
assert {x['task']:x['shots'] for x in c['templates']}=={'lambada':0,'squad':1,'mmlu':2,'obqa':2,'hellaswag':2,'race':1,'siqa':2,'story_cloze':2}
old=read(f'research/{N}/control-score-v1/results.json');old=copy.deepcopy(old)
next(x for x in old['sampling'] if x['case']=='sanitize_nonfinite')['input_modified']=False
assert old==c
assert read(f'research/{N}/harness-correction.json')['all_generation_template_scoring_outputs_unchanged']
r=read(f'research/{N}/reference-rescore-v1.json')
expected={'lambada':(508,1000),'mmlu':(193,1000),'obqa':(115,500),'hellaswag':(107,1000),
          'race':(193,1000),'siqa':(284,1000),'squad':(309,1000),'story_cloze':(144,468)}
for row in r['rows']:
    correct,total=expected[row['task']];stats=row['current_public_scorer']
    assert stats['total']==total and stats['correct']==correct
    assert math.isclose(stats['accuracy'],100*correct/total)
    assert round(stats['accuracy'],2)==row['published_CSV_accuracy']
assert sum(n for _,n in expected.values())==r['total_saved_records']==6968
assert math.isclose(r['rescored_macro_accuracy'],sum(100*c/n for c,n in expected.values())/8)
assert r['raw_sources_unchanged'] and r['new_model_calls']==0
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines());assert changed==allowed,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes();at=before.index(b'\n')+1
    assert after.startswith(before[:at]) and after.endswith(before[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def split_seed(raw):
    txt=raw.decode('utf-8');pos=txt.index('"family": "Seed"');start=txt.rfind('{',0,pos)
    obj,length=json.JSONDecoder().raw_decode(txt[start:]);return txt[:start],obj,txt[start+length:]
oldprefix,oldseed,oldsuffix=split_seed((D/'before/research/model-source-inbox.json').read_bytes())
newprefix,newseed,newsuffix=split_seed((R/'research/model-source-inbox.json').read_bytes())
assert oldprefix==newprefix and oldsuffix==newsuffix
assert newseed['cola_code_checkpoint']['saved_responses_rescored']==6968
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==388
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
links=[]
for p in [R/f'research/reading/{N}.md',D/'adoption-next.md',D/'THIRD_PARTY_NOTICES.md']:
    txt=p.read_text('utf-8');assert '\ufffd' not in txt
    for target in re.findall(r'\]\(([^)]+)\)',txt):
        if target.startswith(('http:','https:','#')):continue
        assert (p.parent/unquote(target.split('#')[0])).is_file(),(p,target);links.append(target)
pres=read(f'research/{N}/preservation-check.json')
assert sum(pres[x]['files_checked'] for x in ['Lab159','Lab158','Lab157','SeedCodeCompanion','OldLab52','StableCompanion'])==718
assert [pres[f'research/manifests/{x}.json'] for x in ['seed-2x-primary-v1','seed-21-primary-v1','seed-code-primary-v1','stable-diffcoder-primary-v1','cola-primary-v1']]==[320,163,207,209,215]
for label in ['acquire-v1','hf-v2','einops-v1','attention-vae-v2','control-score-v1','control-score-v2','outputs-acquire-v1','rescore-v1','seal-v1','harness-fix-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code']==0
for label in ['hf-v1','attention-vae-v1']:assert read(f'research/{N}/{label}.status.json')['exit_code']==1
out={'status':'passed','source_and_derived_hashes':293,'journal_records':39,'repository_files_read':24,
    'NA_mask_cells':1596,'two_L_cells':5040,'flex_predicate_cells':2520,'generation_double_cases':27,
    'tiny_random_VAE_parameters':9800,'tiny_VAE_neural_block_forwards':20,'pretrained_model_calls':0,
    'saved_responses_rescored':6968,'macro_accuracy':r['rescored_macro_accuracy'],
    'NaN_metadata_harness_correction_verified':True,'old_lab_file_hashes_checked_at_seal':718,
    'maintenance_bytes_preserved':True,'non_Seed_inbox_bytes_preserved':True,'local_links':len(links),
    'formal_markdown_files':388,'site_rebuild':False,'formal_integration':False,'public_release':False,'whole_goal_complete':False}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))

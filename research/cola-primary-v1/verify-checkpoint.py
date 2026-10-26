"""Read-only evidence consistency checks; do not rerun prior experiments."""
from pathlib import Path
from urllib.parse import unquote
import ast
import hashlib
import json
import math
import re
import subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='aef01f14b7c8e918a89a3f41587b6e5431439d46'
def read(rel): return json.loads((R/rel).read_bytes())
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes()
        assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']

m=read(f'research/manifests/{N}.json');records=m['primary_sources']+m['derived_files'];check(records)
assert len(records)==215 and len(m['primary_sources'])==9 and len(m['derived_files'])==206
s=m['reading'];assert s['text_pages']==list(range(1,100)) and s['unique_full_research_papers_added']==1
assert len(s['original_pages'])==52 and len(s['detail_regions_viewed'])==6
assert s['figures']==31 and s['tables']==10 and not s['upstream_implementation_read']
assert not s['whole_goal_complete'] and not s['public_release']
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches=[]
for path in sorted(D.glob('reading-batch-*.json')): batches.extend(json.loads(path.read_bytes()))
assert journal==batches and len(journal)==113
assert (D/'reading-progress.jsonl').read_bytes()==(R/f'research/reading/{N}.jsonl').read_bytes()
assert set(range(5,100)) <= {x.get('page') for x in journal}
assert len([x for x in journal if x.get('source')=='Cola-repo'])==7
lock=read(f'research/{N}/mechanism-lock.json');check([lock['script']]+lock['results'])
e=read(f'research/{N}/mechanisms-v1.json');assert e['groups']==11 and e['numeric_identity_checks']==49
v=e['results'];gap=.98*math.log(99)
assert math.isclose(v['perfect_marginal_bad_elbo']['elbo'],-gap)
assert math.isclose(v['conditional_plugin_not_bound']['exp_plugin'],math.exp(gap)/4)
b=v['infimum_of_sum']
assert b['sum_of_separate_minima']==0
assert math.isclose(b['minimum_of_sum'],.5*math.log(2500/99))
assert 0 < b['comparison_exact_nll_excess'] < b['minimum_of_sum']
for row in v['unrestricted_logloss_rate_8_cases']: assert math.isclose(row['I']+row['D'],row['H'])
assert [x['optimal_shift'] for x in v['separable_heterogeneous_shift']]==['0','1/2','3/2','7/2']
for key in ['original_time_integral','logsnr_time_integral']:
    assert abs(v['nonlinear_time_reparameterization'][key]-13/3)<1e-8

allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md',
         'research/implementation-log.md','research/model-source-inbox.json'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines())
assert changed==allowed,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes();at=before.index(b'\n')+1
    assert after.startswith(before[:at]) and after.endswith(before[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
oldraw=(D/'before/research/model-source-inbox.json').read_bytes().decode('utf-8')
newraw=(R/'research/model-source-inbox.json').read_bytes().decode('utf-8')
def split_seed(txt):
    pos=txt.index('"family": "Seed"');start=txt.rfind('{',0,pos)
    obj,length=json.JSONDecoder().raw_decode(txt[start:])
    return txt[:start],obj,txt[start+length:]
oldprefix,oldseed,oldsuffix=split_seed(oldraw);newprefix,newseed,newsuffix=split_seed(newraw)
assert oldprefix==newprefix and oldsuffix==newsuffix
oldjson=json.loads(oldraw);newjson=json.loads(newraw)
for obj in [oldjson,newjson]: obj['families']=[x for x in obj['families'] if x['family']!='Seed']
assert oldjson==newjson
assert newseed['cola_reading_checkpoint']['text_pages']==99
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==388
for p in D.glob('*.py'): ast.parse(p.read_text('utf-8'),filename=str(p))
links=[]
for p in [R/f'research/reading/{N}.md',D/'adoption-next.md',D/'THIRD_PARTY_NOTICES.md']:
    txt=p.read_text('utf-8');assert '\ufffd' not in txt
    for target in re.findall(r'\]\(([^)]+)\)',txt):
        if target.startswith(('http:','https:','#')): continue
        assert (p.parent/unquote(target.split('#')[0])).is_file(),(p,target)
        links.append(target)
pres=read(f'research/{N}/preservation-check.json')
assert [pres[x]['files_checked'] for x in ['Lab159','Lab158','Lab157','SeedCodeCompanion','OldLab52','StableCompanion']]==[128,287,228,26,38,11]
assert [pres[f'research/manifests/{x}.json'] for x in ['seed-2x-primary-v1','seed-21-primary-v1','seed-code-primary-v1','stable-diffcoder-primary-v1']]==[320,163,207,209]
for label in ['prepare-v1','acquire-v1','detail-v2','mechanisms-v1','seal-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code']==0
failure=read(f'research/{N}/detail-v1-launch-error.json');assert not failure['child_started']
out={'status':'passed','source_and_derived_hashes':215,'journal_records':113,
     'text_pages':99,'original_pages':52,'detail_regions':6,'figures':31,'tables':10,
     'new_full_paper_credit':1,'mechanism_groups':11,'numeric_identity_checks':49,
     'old_lab_file_hashes_checked_at_seal':718,'old_source_record_checks_at_seal':[320,163,207,209],
     'maintenance_bytes_preserved':True,'non_Seed_inbox_bytes_preserved':True,
     'local_note_links':len(links),'formal_markdown_files':388,'site_rebuild':False,
     'upstream_implementation_read':False,'neural_forward_calls':0,'public_release':False,
     'whole_goal_complete':False,'tracked_changes_only':sorted(changed)}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))

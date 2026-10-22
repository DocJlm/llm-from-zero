"""One-shot batch check before finalize-maintenance.py; rerun the lab via its run.py.

The before-file assertions intentionally reject execution after maintenance updates.
"""
from pathlib import Path
import ast
import collections
import hashlib
import json
import re
import subprocess
import sys
import tempfile

R=Path(__file__).resolve().parents[2]
O=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v): p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())

# Amend only the just-written inaccurate line-count phrase, before first commit.
ledger=R/'research/reading/glmv-primary-files-v1.jsonl'
raw=ledger.read_bytes()
if '全部190余行'.encode() in raw:
    ledger.write_bytes(raw.replace('全部190余行'.encode(),'全部158行'.encode()))
rows=[json.loads(v) for v in ledger.read_text(encoding='utf-8').splitlines()]
assert len(rows)==47
for row in rows:
    p=R/row['path'];assert sha(p)==row['sha256']
    assert len(p.read_bytes().splitlines())==row['lines']
    if row['status']=='duplicate_bytes_mapped':
        assert p.read_bytes()==(R/'.references/glmv-primary-v1'/row['duplicate_or_diff_anchor']).read_bytes()
pages=[json.loads(v) for v in (R/'research/reading/glmv-v6-pages.jsonl').read_text(encoding='utf-8').splitlines()]
assert [v['page'] for v in pages]==list(range(1,43))
for p in pages:assert sha(R/f".references/glmv-primary-v1/paper-v6/page-{p['page']:02d}.txt")==p['text_sha256']
visual=json.loads((O/'visual-reading.json').read_bytes())
assert len(visual)==23 and all(v['actually_viewed'] for v in visual)
for v in visual:assert sha(R/v['path'])==v['sha256']
M=R/'research/manifests/glmv-primary-v1.json'
m=json.loads(M.read_bytes());assert len(m['sources'])==48
for s in m['sources']:assert sha(R/s['path'])==s['sha256'] and s['status']==200
inventory=[]
for p in sorted((R/'.references/glmv-primary-v1').rglob('*')):
    if p.is_file():inventory.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
ignored=subprocess.run(['git','check-ignore','--stdin'],input='\n'.join(v['path'] for v in inventory)+'\n',
                       cwd=R,text=True,encoding='utf-8',capture_output=True)
assert ignored.returncode==0 and len(ignored.stdout.splitlines())==len(inventory)
m['cache_inventory']=inventory
m['actual_reading_ledgers']=['research/reading/glmv-v6-pages.jsonl','research/reading/glmv-primary-files-v1.jsonl',
                             'research/glmv-primary-v1/visual-reading.json']
write(M,m)

hf=R/'.references/glmv-primary-v1/hf'
configs=[]
for name in ['GLM-4.1V-9B-Thinking','GLM-4.1V-9B-Base','GLM-4.5V','GLM-4.6V','GLM-4.6V-Flash']:
    c=json.loads((hf/name/'config.json').read_bytes());g=json.loads((hf/name/'generation_config.json').read_bytes())
    t=json.loads((hf/name/'tokenizer_config.json').read_bytes())
    tokens=t['added_tokens_decoder']
    configs.append({'model':name,'config_context':c['text_config']['max_position_embeddings'],
       'tokenizer_context':t['model_max_length'],'image_token_id':c['image_token_id'],
       'config_eos':c['text_config']['eos_token_id'],'generation_eos':g['eos_token_id'],
       'generation_eos_contents':{str(n):tokens[str(n)]['content'] for n in g['eos_token_id']},
       'labels':[{'id':i,**v} for i,v in tokens.items() if v['content'] in ['<think>','</think>','<answer>','</answer>','<|image|>','<|video|>']]})
assert configs[-1]['generation_eos_contents']['151348']=='<|code_middle|>'
invalid=[]
for p in [R/'.references/glmv-primary-v1/GLM-V/README.md',hf/'GLM-4.5V/README.md']:
    for i,block in enumerate(re.findall(r'```json\s*\n(.*?)```',p.read_text(encoding='utf-8'),re.S),1):
        try: json.loads(block)
        except json.JSONDecodeError as e:invalid.append({'file':p.relative_to(R).as_posix(),'block':i,'error':str(e)})
assert any(v['file'].endswith('GLM-4.5V/README.md') for v in invalid)
write(O/'static-release-checks.json',{'kind':'static JSON parsing and file comparison, no tokenizer/model/upstream execution',
                                    'models':configs,'invalid_json_examples':invalid})

lab=R/'labs/130-glmv-curriculum-sampling'
with tempfile.TemporaryDirectory(prefix='glmv-cpu-') as temp:
    args=[sys.executable,'-B','-X','utf8',str(lab/'run.py'),'--case',str(lab/'case-v1.json'),
          '--out',str(O/'cpu-repeat-v1.json')]
    proc=subprocess.run(args,cwd=temp,capture_output=True)
    (O/'cpu-repeat.stdout.log').write_bytes(proc.stdout)
    (O/'cpu-repeat.stderr.log').write_bytes(proc.stderr)
    assert proc.returncode==0,proc.stderr.decode('utf-8')
    command={'argv':args,'cwd_kind':'fresh external temporary directory, automatically cleaned',
             'exit_code':proc.returncode,'stdout_sha256':sha(O/'cpu-repeat.stdout.log'),
             'stderr_sha256':sha(O/'cpu-repeat.stderr.log')}
assert (O/'cpu-repeat-v1.json').read_bytes()==(lab/'results/reference-v1.json').read_bytes()
write(O/'cpu-command.json',command)
for p in [lab/'run.py',O/'check-paper-arithmetic.py',O/'record-companion-reading.py',O/'record-paper-reading.py',
          O/'check-primary.py',R/'research/acquire-glmv-primary-v1.py',R/'research/fetch-glmv-companions-v1.py']:
    ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
local_links=[]
for p in [O/'model-candidate.md',O/'paper-candidate.md',lab/'README.md',lab/'RESEARCH-DESIGN-V1.md',
          R/'research/reading/glmv-primary-v1.md']:
    content=p.read_text(encoding='utf-8')
    if p.name.endswith('candidate.md'):
        assert len(re.findall(r'^## ',content,re.M))==8
        assert content.count('<details>')==content.count('</details>')==6
    for target in re.findall(r'\]\(([^)]+)\)',content):
        if re.match(r'\w+://',target):continue
        resolved=(p.parent/target.split('#')[0]).resolve()
        if resolved==R/'research/glmv-primary-acceptance-v1.json':continue
        assert resolved.is_file(),(str(p),target)
        local_links.append({'source':p.relative_to(R).as_posix(),'target':target})
assert 110592*512==56623104 and (110592+6912+2304)*512==61341696
paper=json.loads((O/'paper-arithmetic-v1.json').read_bytes())
assert len(paper['table2'])==42 and sum(v['strict_win'] for v in paper['table2'])==28
before=O/'before'
handoff=R/'HANDOFF.md'
tail=handoff.read_bytes()[-12558:]
assert hashlib.sha256(tail).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
for rel in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    assert (R/rel).read_bytes()==(before/rel).read_bytes(),f'maintenance changed before finalizer: {rel}'
result={'date':'2026-10-22','parent_commit':'c9a96e7d76666bb5621fa288385264e53cc6fa2a',
 'scope':'primary reading, original CPU arithmetic, two candidate drafts; not formal-site acceptance',
 'paper':{'version':'2507.01006v6','pages_full_text':42,'viewed_pngs':23,'figures':20,'tables':3},
 'companion_files':dict(collections.Counter(v['status'] for v in rows)),
 'source_objects':48,'ignored_cache_files':len(inventory),'verified_local_links':len(local_links),
 'candidate_sections':16,'candidate_answers':12,'paper_formula_blocks':4,
 'cpu':{'runs':2,'outcomes_per_run':1390,'total_binary_outcomes':2780,'parameter_cases_per_run':20,
        'outside_workspace_cwd_repeat_byte_identical':True,'output_sha256':sha(lab/'results/reference-v1.json'),
        'exact_checks_passed':True,'random_sampling':False},
 'actual_execution':{'model_forwards':0,'backwards':0,'tokenizer_calls':0,'model_rollouts':0,'gpu_calls':0,
                     'upstream_code_executed':False,'dependency_installs':0,'new_agents':0,'cloud_spend':0},
 'design_only':{'models':9,'data_images':512,'training_sequences_max':110592,'dev_sequences':6912,
                'test_sequences':2304,'main_total_sequences_max':119808,'main_new_tokens_max':61341696},
 'catalogue':{'content':279,'navigation':7,'new_formal_pages':0},
 'warnings':['PDF page1 Symbol/ArialUnicode rendering warnings retained.',
             'Web PDF size limit avoided by ordinary local HTTP200 download, not source denial.',
             'No framework processor implementation, weights, source videos or underlying document originals read.',
             'Table2 strict-win count 28 versus prose29 remains unresolved; not a new benchmark.',
             'No site build/browser run this batch because no site changes; formal integration remains pending.'],
 'maintenance_before_sha256':{rel:sha(before/rel) for rel in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']},
 'checks_passed':True}
write(R/'research/glmv-primary-acceptance-v1.json',result)
print(json.dumps(result,ensure_ascii=False))

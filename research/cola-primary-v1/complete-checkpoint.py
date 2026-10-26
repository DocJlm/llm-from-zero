"""Seal a full-paper reading checkpoint while preserving prior maintenance bytes."""
from pathlib import Path
import ast
import copy
import datetime
import hashlib
import json
import subprocess

R=Path(__file__).resolve().parents[2]
D=Path(__file__).resolve().parent
N=D.name
BASE='aef01f14b7c8e918a89a3f41587b6e5431439d46'

def read(rel): return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2); f.write('\n')
def record(path):
    b=path.read_bytes()
    return {'path':path.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes()
        assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x: assert len(b)==x['bytes'],x['path']
    return len(rows)

assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
assert len(journal)==113 and all(x['observation'].strip() for x in journal)
assert set(range(5,100)) <= {x.get('page') for x in journal}
for p in D.glob('*.py'): ast.parse(p.read_text('utf-8'),filename=str(p))
reused=read(f'research/{N}/reused-sources.json')['files']
new=read(f'research/{N}/acquisition.json')['files']
images=read(f'research/{N}/image-preparation.json')['files']
details=read(f'research/{N}/detail-preparation.json')['files']
primary=[x for x in reused if x['path'].endswith('.pdf')]+new
derived=[x for x in reused if not x['path'].endswith('.pdf')]+images+details
records=primary+derived
assert len(records)==215 and len({x['path'] for x in records})==215
assert {p.relative_to(R).as_posix() for p in (R/'.references'/N).rglob('*') if p.is_file()}=={x['path'] for x in new+images+details}
check(records)
assert len(list((R/'docs/zh-cn').rglob('*.md')))==388
mechanisms=read(f'research/{N}/mechanisms-v1.json')
assert mechanisms['status']=='passed' and mechanisms['groups']==11 and mechanisms['numeric_identity_checks']==49
for label in ['prepare-v1','acquire-v1','detail-v2','mechanisms-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code']==0

preservation={}
locks=[('Lab159','research/belief-query-data-v1/lab-source-lock.json'),
       ('Lab158','research/two-counter-run-v1/lab-source-lock.json'),
       ('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json'),
       ('SeedCodeCompanion','research/seed-code-companion-v1/lab-source-lock.json'),
       ('OldLab52','research/stable-diffcoder-formal-v1/old-lab-lock.json'),
       ('StableCompanion','research/stable-diffcoder-formal-v1/new-companion-lock.json')]
for label,path in locks:
    preservation[label]={'lock':path,'files_checked':check(read(path)['files'])}
for old_name in ['seed-2x-primary-v1','seed-21-primary-v1','seed-code-primary-v1','stable-diffcoder-primary-v1']:
    path=f'research/manifests/{old_name}.json'; old=read(path)
    preservation[path]=check(old['primary_sources']+old['derived_files'])

original_pages=[4,5,6,7,8,9,11,12,13,14,15,16,17,18,19,20,22,23,24,25,26,27,
                42,46,52,53,55,62,65,66,71,72,75,76,77,78,79,80]+list(range(86,100))
assert len(original_pages)==52 and len(set(original_pages))==52
summary={'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit':BASE,'stage_state':'full_paper_read_theory_checks_complete_adopted_code_and_formal_pending',
    'paper':'2605.06548v1','journal_records':113,'prior_text_pages':[1,2,3,4],
    'new_text_pages':list(range(5,100)),'text_pages':list(range(1,100)),
    'original_pages':original_pages,'detail_regions_viewed':[x['path'] for x in details],
    'figures':31,'tables':10,'abstract_table_count':9,'unique_full_research_papers_added':1,
    'new_Datawhale_credit':0,'repository_commit':'7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c',
    'repository_files_read':['README.md','README_zh.md','LICENSE','NOTICE','pyproject.toml','requirements.txt'],
    'repository_inventory_only':'tree.json selected paths','upstream_implementation_read':False,
    'upstream_implementation_executed':False,'primary_records':len(primary),'derived_records':len(derived),
    'formal_content':381,'navigation':7,'new_formal_pages':0,'model_calls':0,'training_runs':0,
    'weight_downloads':0,'dependency_installs':0,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,
    'new_audio_listening':0,'public_release':False,'whole_goal_complete':False,
    'limits':['Full-paper reading is not endorsement of all theoretical claims',
              'Only 52 of 99 rendered original pages viewed, plus six detail regions',
              'No original claim that full training or published scores were reproduced',
              'Public model code, scoring rules and training cost accounting remain to inspect',
              'Plots have unquantified shading and some nonuniform axis spacing',
              'Paper internal and public HF evaluation architectures differ per README',
              'Multimodal output samples qualitative; public repository text-only per README']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/{N}/preservation-check.json',preservation)
save(f'research/{N}/mechanism-lock.json',{'script':record(D/'mechanism-checks.py'),
    'results':[record(D/'mechanisms-v1.json')],'neural_runs':0})
save(f'research/manifests/{N}.json',{'date':'2026-10-26','parent_commit':BASE,
    'primary_sources':primary,'derived_files':derived,'reading':summary,
    'journal':f'research/reading/{N}.jsonl','prior_journal':'research/reading/cola-initial-v1.jsonl',
    'source_snapshots_committed':False})
p=R/f'research/reading/{N}.jsonl';assert not p.exists();p.write_bytes((D/'reading-progress.jsonl').read_bytes())
save('research/cola-primary-acceptance-v1.json',{'status':'local_full_reading_and_theory_checkpoint_checked',
    'parent_commit':BASE,'reading':summary,'source_and_derived_hashes':215,'preservation':preservation,
    'mechanisms':f'{N}/mechanisms-v1.json','experiment_design':f'{N}/adoption-next.md',
    'site_rebuild':False,'formal_integration':False,'whole_goal_complete':False,'public_release':False,
    'next':f'{N}/adoption-next.md'})

paragraphs=[
'**最新续作定位（Cola全文与理论核读）**：2026-10-26，Goal active，父aef01f14。99页文本、52原页/31图10表、6局部图及仓库中英README/许可/包配置已读，113条观察，新增1篇去重全文。正式381正文+7导航不变。详reading/cola-primary-v1.md与cola-primary-acceptance-v1.json。',
'**实际检查**：215源/派生摘要，11组原创解析检查/49数值核对通过；覆盖CNF符号、ELBO/条件估计、联合最小值、logloss率失真、异质shift与时间换元。原文理论条件、评测模板/评分、图表与多模态描述错配已记录；旧三Lab643文件、Lab34伴随26、Lab52旧38与Stable11及四批源记录保持。0神经运行。',
'**直接下一与边界**：按cola-primary-v1/adoption-next.md核固定提交的架构/配置/评分/推理及必要训练入口，再教学候选、Lab52独立包和正式整合。公开实现尚未读，不能从目录记代码审查；CPU至多GPU设计齐，默认无云费用。继续其余Seed/全家族17方向/Datawhale及最终公开验收。无新代理/听核/预览；私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    block=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8')
    (R/rel).write_bytes(old[:at]+block+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-26：Cola全文、概率估计与理论条件\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
txt=raw.decode('utf-8');obj=json.loads(txt);seed=next(x for x in obj['families'] if x['family']=='Seed');previous=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_Cola_full_paper_read_code_and_formal_pending_other_branches_pending'
seed['next']='按cola-primary-v1/adoption-next.md核已固定公开采用路径，再Cola教学/独立包/正式整合；其余Seed、全家族17方向、Datawhale与最终公开验收继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散')
entry['state']='Coder_Diffusion_Stable_formal_local_checked_Cola99pages_read_code_pending'
entry['next']=seed['next']
entry['discovery_sources']+=['https://arxiv.org/abs/2605.06548v1',
    'https://github.com/ByteDance-Seed/Cola-DLM/tree/7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c']
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['cola_reading_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
    'acceptance':'cola-primary-acceptance-v1.json','text_pages':99,'original_pages':52,
    'detail_regions':6,'figures':31,'tables':10,'journal_records':113,'new_full_paper_credit':1,
    'new_Datawhale_credit':0,'mechanism_groups':11,'model_calls':0,'adopted_code_read':False,
    'formal_integration':False,'family_complete':False,'public_release':False}
pos=txt.index('"family": "Seed"');start=txt.rfind('{',0,pos)
decoded,length=json.JSONDecoder().raw_decode(txt[start:]);assert decoded==previous
oldblock=txt[start:start+length];nl='\r\n' if '\r\n' in oldblock else '\n'
prefix=txt[txt.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines()
replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((txt[:start]+replacement+txt[start+length:]).encode('utf-8'))
assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'sealed','records':215,'primary':len(primary),'derived':len(derived),
    'journal':113,'full_papers_added':1,'formal_content':381,'public_release':False},ensure_ascii=False))

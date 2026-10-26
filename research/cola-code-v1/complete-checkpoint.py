"""Seal adopted-code evidence; maintain prior files bytewise outside the Seed entry."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='5a8f19f489275c1c30d3cd6cb5f4f4e1886f1cc3'
def read(rel):return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(b)==x['bytes']
    return len(rows)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
assert len(journal)==39 and all(x['observation'].strip() for x in journal)
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
prior=read('research/manifests/cola-primary-v1.json')
new=[]
for rel in ['acquisition.json','hf-acquisition.json','einops-acquisition.json','reference-output-acquisition.json']:
    new+=read(f'research/{N}/{rel}')['files']
dependency=read(f'research/{N}/einops-acquisition.json')
rescore=read(f'research/{N}/reference-rescore-v1.json')
new_derived=dependency['derived_files']+rescore['derived_files']
primary=prior['primary_sources']+new;derived=prior['derived_files']+new_derived
assert len(new)==39 and len(new_derived)==39
assert {p.relative_to(R).as_posix() for p in (R/'.references'/N).rglob('*') if p.is_file()}=={x['path'] for x in new+new_derived}
records=primary+derived;assert len(records)==293 and len({x['path'] for x in records})==293;check(records)
attention=read(f'research/{N}/attention-vae-v2.json');control=read(f'research/{N}/control-score-v1/results.json')
assert attention['NA_conditions']==48 and attention['two_L_conditions']==24
assert attention['neural_counts']=={'encode_calls':6,'decode_calls':4,'block_forwards':20}
assert control['generation_cases']==27 and len(control['templates'])==8 and len(control['sampling'])==7
assert rescore['total_saved_records']==6968 and round(rescore['rescored_macro_accuracy'],2)==26.65
for row in rescore['rows']:
    assert round(row['current_public_scorer']['accuracy'],2)==row['published_CSV_accuracy']
    assert row['profile']['empty_generate']==row['profile']['empty_gold']==row['profile']['duplicate_id_occurrences']==0
for label in ['acquire-v1','hf-v2','einops-v1','attention-vae-v2','control-score-v1','outputs-acquire-v1','rescore-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code']==0
for label in ['hf-v1','attention-vae-v1']:assert read(f'research/{N}/{label}.status.json')['exit_code']==1

preservation={}
for label,path in [('Lab159','research/belief-query-data-v1/lab-source-lock.json'),
 ('Lab158','research/two-counter-run-v1/lab-source-lock.json'),('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json'),
 ('SeedCodeCompanion','research/seed-code-companion-v1/lab-source-lock.json'),
 ('OldLab52','research/stable-diffcoder-formal-v1/old-lab-lock.json'),('StableCompanion','research/stable-diffcoder-formal-v1/new-companion-lock.json')]:
    preservation[label]={'lock':path,'files_checked':check(read(path)['files'])}
for old_name in ['seed-2x-primary-v1','seed-21-primary-v1','seed-code-primary-v1','stable-diffcoder-primary-v1','cola-primary-v1']:
    path=f'research/manifests/{old_name}.json';old=read(path)
    preservation[path]=check(old['primary_sources']+old['derived_files'])
assert len(list((R/'docs/zh-cn').rglob('*.md')))==388
fully_read=[x['repository_path'] for x in read(f'research/{N}/acquisition.json')['files'] if x['repository_path']!='cola_dlm/optim.py']
summary={'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,
 'stage_state':'adopted_source_read_CPU_mechanisms_and_saved_output_rescore_checked_formal_pending',
 'journal_records':39,'repository_commit':'7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c',
 'HF_revision':'c1eafdd9cfd8064aeb917d569ef70a075b353eed','repository_files_read_complete':fully_read,
 'repository_files_cached_unread':['cola_dlm/optim.py'],'HF_config_files_read':3,'HF_metadata_scope':'identity and file inventory only',
 'prior_full_paper_reading':'research/reading/cola-primary-v1.md','unique_full_research_papers_added':0,'new_Datawhale_credit':0,
 'dependency':'einops0.8.1 official pure-Python wheel cache, selected source ranges read, no environment install',
 'primary_records':len(primary),'derived_records':len(derived),'new_primary_records':39,'new_derived_records':39,
 'NA_mask_conditions':48,'NA_mask_cells':1596,'two_L_conditions':24,'two_L_cells':5040,'flex_predicate_cells':2520,
 'flex_kernel_executed':False,'generation_double_cases':27,'template_tasks':8,'sampling_cases':7,
 'synthetic_scoring_valid_rows':64,'synthetic_scoring_invalid_rows':8,
 'tiny_random_VAE_parameters':9800,'tiny_VAE_configs':2,'tiny_VAE_encode_calls':6,'tiny_VAE_decode_calls':4,'neural_block_forwards':20,
 'pretrained_model_calls':0,'DiT_neural_forwards':0,'training_steps':0,'saved_responses_rescored':6968,
 'saved_responses_manually_read_row_by_row':False,'public_saved_output_macro_accuracy':rescore['rescored_macro_accuracy'],
 'formal_content':381,'navigation':7,'new_formal_pages':0,'weight_downloads':0,'dependency_environment_installs':0,
 'dependency_wheels_cached':1,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,
 'public_release':False,'whole_goal_complete':False,
 'limits':['No learned Cola generation or training replicated','No full package import, rotary dependency or neural DiT run',
 'Flex closure checked but GPU kernel not executed','Public saved output re-scoring does not validate underlying answers or sampling representativeness',
 'Current frozen-VAE trainer is not the full internal joint-training recipe','Original theory restrictions and internal VAE-pretraining-cost uncertainty retained']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/{N}/preservation-check.json',preservation)
lock_files=[D/'probe-attention-vae.py',D/'probe-attention-vae-source-v1.py',D/'probe-control-score.py',D/'score-reference-output.py',
            D/'attention-vae-v2.json',D/'reference-rescore-v1.json']+[p for p in (D/'control-score-v1').rglob('*') if p.is_file()]
save(f'research/{N}/probe-lock.json',{'files':[record(p) for p in sorted(lock_files)],'source_records':293})
save(f'research/manifests/{N}.json',{'date':'2026-10-26','parent_commit':BASE,'primary_sources':primary,
 'derived_files':derived,'reading':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
p=R/f'research/reading/{N}.jsonl';assert not p.exists();p.write_bytes((D/'reading-progress.jsonl').read_bytes())
save('research/cola-code-acceptance-v1.json',{'status':'adopted_code_and_CPU_evidence_checked_candidate_and_formal_pending',
 'parent_commit':BASE,'reading':summary,'preservation':preservation,'source_and_derived_hashes':293,
 'mechanisms':[f'{N}/attention-vae-v2.json',f'{N}/control-score-v1/results.json',f'{N}/reference-rescore-v1.json'],
 'next':f'{N}/adoption-next.md','site_rebuild':False,'formal_integration':False,'public_release':False,'whole_goal_complete':False})
paragraphs=[
'**最新续作定位（Cola公开实现与评测）**：2026-10-26，Goal active，父5a8f19f4。固定源码24文件与HF3配置已读，39条观察；论文全文沿用上一批不重计。正式381正文+7导航不变。详reading/cola-code-v1.md与cola-code-acceptance-v1.json。',
'**实际检查**：293源/派生摘要；48NA/1596格、24双副本/5040格、2520flex闭包格，27固定输出流程、8模板/7采样、64+8评分fixture通过。9800参数随机VAE的6编码/4解码共20block前向核因果/缓存；0预训Cola调用。6968条公开既有输出复算26.64615%=26.65，OBQA500/Story468，其余各1000；原始快照不改。',
'**直接下一与边界**：按cola-code-v1/adoption-next.md制作完整候选、Lab52独立伴随包及正式整合；预算/EOS/评分/文档差异、内部配方未知保留。未跑DiT神经或FlexGPU/完整训练；einops只缓存官方小wheel，未改venv，0权重/GPU/云费/新代理/听核。旧718实验文件与五批来源保持。继续其余Seed/全家族17方向/Datawhale及最终公开验收；私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    block=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8');(R/rel).write_bytes(old[:at]+block+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-26：Cola公开代码、CPU机制与既有响应复算\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
txt=raw.decode('utf-8');obj=json.loads(txt);seed=next(x for x in obj['families'] if x['family']=='Seed');previous=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_Cola_full_reading_and_adopted_code_CPU_checked_formal_pending_other_branches_pending'
seed['next']='按cola-code-v1/adoption-next.md制作Cola完整候选、Lab52独立包与正式整合；其余Seed/全家族17方向/Datawhale及最终公开验收继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散')
entry['state']='Coder_Diffusion_Stable_formal_local_checked_Cola_read_code_checked_teaching_pending';entry['next']=seed['next']
entry['discovery_sources'].append('https://huggingface.co/ByteDance-Seed/Cola-DLM/tree/c1eafdd9cfd8064aeb917d569ef70a075b353eed')
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['cola_code_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','acceptance':'cola-code-acceptance-v1.json',
 'repository_files_read':24,'journal_records':39,'new_full_paper_credit':0,'new_Datawhale_credit':0,
 'generation_double_cases':27,'random_tiny_VAE_parameters':9800,'neural_block_forwards':20,
 'saved_responses_rescored':6968,'pretrained_model_calls':0,'formal_integration':False,'family_complete':False,'public_release':False}
pos=txt.index('"family": "Seed"');start=txt.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(txt[start:]);assert decoded==previous
oldblock=txt[start:start+length];nl='\r\n' if '\r\n' in oldblock else '\n';prefix=txt[txt.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((txt[:start]+replacement+txt[start+length:]).encode('utf-8'));assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'sealed','records':293,'journal':39,'full_repository_files_read':24,'new_full_papers':0,'formal_content':381,'public_release':False},ensure_ascii=False))

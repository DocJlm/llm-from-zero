from pathlib import Path
import ast,copy,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def seed_block(raw):
    text=raw.decode('utf-8');pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos)
    obj,length=json.JSONDecoder().raw_decode(text[start:]);return text[:start],obj,text[start+length:]
changes=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes();at=before.index(b'\n')+1
    assert after[:at]==before[:at] and after.endswith(before[at:]) and len(after)>len(before)
    changes.append({'path':rel,'all_old_bytes_preserved':True,'before_sha256':sha(D/'before'/rel),'after_sha256':sha(R/rel)})
rel='research/implementation-log.md';before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes()
assert after.startswith(before) and len(after)>len(before)
changes.append({'path':rel,'all_old_bytes_preserved':True,'before_sha256':sha(D/'before'/rel),'after_sha256':sha(R/rel)})
rel='research/model-source-inbox.json';old_prefix,old_seed,old_suffix=seed_block((D/'before'/rel).read_bytes())
new_prefix,new_seed,new_suffix=seed_block((R/rel).read_bytes());assert old_prefix==new_prefix and old_suffix==new_suffix
restored=copy.deepcopy(new_seed)
for key in ['state','next','reading_records']:restored[key]=old_seed[key]
del restored['seed_vision_selected_code_checkpoint']
old_entry=next(x for x in old_seed['entries'] if x['name']=='Seed1.5-VL与统一多模态BAGEL')
entry=next(x for x in restored['entries'] if x['name']==old_entry['name'])
for key in ['state','next']:entry[key]=old_entry[key]
assert restored==old_seed
changes.append({'path':rel,'bytes_outside_Seed_preserved':True,'other_Seed_entries_and_old_checkpoints_preserved':True,'before_sha256':sha(D/'before'/rel),'after_sha256':sha(R/rel)})
assert (R/f'research/reading/{D.name}.jsonl').read_bytes()==(D/'reading-progress.jsonl').read_bytes()
assert read(D/'seal-v1.status.json')['exit_code']==0
s=read(D/'reading-summary.json')
assert s['full_ordinary_files_read']==12 and s['ordinary_source_lines_read']==5228
assert s['full_notebooks_source_read']==1 and s['notebook_cells_read']==35 and s['notebook_source_lines_read']==268
assert s['journal_records']==26 and s['mechanism_groups']==9 and s['actual_upstream_AST_definitions_executed']==18
assert s['neural_model_forwards']==s['new_full_paper_credit']==s['new_Datawhale_credit']==0
assert not s['whole_repository_audit'] and not s['whole_goal_complete'] and not s['public_release']
assert len(list((R/'docs/zh-cn').rglob('*.md')))==393
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
for p in D.glob('*.json'):read(p)
lock=read(D/'check-lock.json')
for row in [lock['script'],lock['results'],*lock['success_logs'],*lock['failed_logs'],lock['repair']]:
    assert sha(R/row['path'])==row['sha256'],row['path']
manifest=read(R/f'research/manifests/{D.name}.json')
assert len(manifest['primary_sources'])==13 and len(manifest['derived_files'])==1
assert manifest['reading']==s
out={'status':'passed','maintenance':changes,'journal_mirror_identical':True,'docs_and_labs_unchanged':True,
     'formal_content':386,'navigation':7,'reading_coverage_consistent':True,'actual_original_execution_scope_preserved':True,
     'failed_check_log_retained':True,'check_locks_valid':True,'source_snapshots_not_tracked':True,
     'book_goal_active':True,'public_release':False}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'status':'passed','maintenance_files':4,'docs_labs_changes':0,'read_sources':13,'public_release':False}))

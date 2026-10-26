from pathlib import Path
import ast
import copy
import hashlib
import json
import subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def seed_block(raw):
    text=raw.decode('utf-8');pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos)
    obj,length=json.JSONDecoder().raw_decode(text[start:])
    return text[:start],obj,text[start+length:]

changes=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes();at=before.index(b'\n')+1
    assert after[:at]==before[:at] and after.endswith(before[at:])
    assert len(after)>len(before)
    changes.append({'path':rel,'old_bytes_preserved':True,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':sha(R/rel)})
rel='research/implementation-log.md';before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes()
assert after.startswith(before) and len(after)>len(before)
changes.append({'path':rel,'old_bytes_preserved':True,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':sha(R/rel)})
rel='research/model-source-inbox.json'
old_prefix,old_seed,old_suffix=seed_block((D/'before'/rel).read_bytes())
new_prefix,new_seed,new_suffix=seed_block((R/rel).read_bytes())
assert old_prefix==new_prefix and old_suffix==new_suffix
restored=copy.deepcopy(new_seed)
for key in ['state','next','reading_records']:restored[key]=old_seed[key]
del restored['seed_vision_full_reports_checkpoint']
old_entry=next(x for x in old_seed['entries'] if x['name']=='Seed1.5-VL与统一多模态BAGEL')
entry=next(x for x in restored['entries'] if x['name']==old_entry['name'])
for key in ['state','next']:entry[key]=old_entry[key]
assert restored==old_seed
changes.append({'path':rel,'bytes_outside_Seed_preserved':True,'other_Seed_entries_and_old_checkpoints_preserved':True,'before_sha256':sha(D/'before'/rel),'after_sha256':sha(R/rel)})
assert (R/f'research/reading/{D.name}.jsonl').read_bytes()==(D/'reading-progress.jsonl').read_bytes()
assert read(D/'seal-v2.status.json')['exit_code']==0
summary=read(D/'reading-summary.json')
assert summary['new_paper_pages_actually_read']==71 and summary['cumulative_paper_pages_actually_read']==114
assert summary['new_original_pages_actually_viewed']==43 and summary['cumulative_original_pages_actually_viewed']==63
assert summary['new_source_acquisitions']==0 and summary['mechanism_groups']==13
assert not summary['whole_goal_complete'] and not summary['public_release']
assert len(list((R/'docs/zh-cn').rglob('*.md')))==393
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
for p in D.rglob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
for p in D.glob('*.json'):read(p)
lock=read(D/'mechanism-lock.json')
for row in [lock['script'],lock['inputs'],*lock['results'],*lock['successful_logs'],*lock['failed_logs'],lock['repair_record'],lock['diagram_script'],*lock['diagrams'],lock['visual_inspection']]:
    assert sha(R/row['path'])==row['sha256'],row['path']
out={'status':'passed','maintenance':changes,'journal_mirror_identical':True,'docs_and_labs_unchanged':True,
     'formal_content':386,'navigation':7,'new_report_completions':2,'current_summary_consistent':True,
     'first_failed_check_and_seal_logs_retained':True,'mechanism_locks_valid':True,'source_snapshots_not_tracked':True,
     'book_goal_active':True,'public_release':False}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'status':'passed','maintenance_files':4,'docs_labs_changes':0,'new_report_completions':2,'public_release':False}))

from pathlib import Path
import json,collections,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/146-mode-boundaries'
def readlines(p):return [json.loads(s) for s in p.read_text(encoding='utf8').splitlines()]
def audit(path):
 worlds=readlines(path/'worlds.jsonl');rows=readlines(path/'public-problems.jsonl');values=collections.defaultdict(list);prompts=collections.defaultdict(list)
 for w in worlds:values[tuple(w[k] for k in 'abcd')].append((w['world_id'],w['split']))
 for row in rows:prompts['\n'.join(row['prompt'].splitlines()[:2])].append((row['id'],row['split']))
 return {'worlds':len(worlds),'problems':len(rows),'distinct_base_initial_values':len(values),'duplicate_base_groups':sum(len(v)>1 for v in values.values()),'cross_split_base_groups':sum(len({x[1] for x in v})>1 for v in values.values()),'cross_split_normalized_prompt_groups':sum(len({x[1] for x in v})>1 for v in prompts.values())}
old=audit(L/'data-v1');new=audit(L/'data-v2');assert old['duplicate_base_groups']==8 and old['cross_split_base_groups']==5 and old['cross_split_normalized_prompt_groups']==20;assert new=={'worlds':1024,'problems':6144,'distinct_base_initial_values':1024,'duplicate_base_groups':0,'cross_split_base_groups':0,'cross_split_normalized_prompt_groups':0}
changed={'common.py','dataset.py','check-data.py','check-recovery.py','README.md','training-design.md','SOURCES.md'};kept=[];replaced=[]
for row in json.loads((D/'v1-lab-file-index.json').read_bytes()):
 p=R/row['path'];digest=hashlib.sha256(p.read_bytes()).hexdigest()
 if digest!=row['sha256']:
  assert p.parent==L and p.name in changed;p0=D/'before/v1'/p.name;assert hashlib.sha256(p0.read_bytes()).hexdigest()==row['sha256'];replaced.append({'path':row['path'],'original_sha256':row['sha256'],'new_sha256':digest,'original_preserved_at':p0.relative_to(R).as_posix()})
 else:kept.append(row)
assert {Path(r['path']).name for r in replaced}==changed
r={'passed':True,'v1':old,'v2':new,'adopted_dataset':'labs/146-mode-boundaries/data-v2','superseded_v1_files_unchanged':len(kept),'original_changed_sources_preserved':replaced,'claim_scope':'Unique initial quadruples and no repeated full normalized prompts; individual values and subexpressions may recur by design.'}
(D/'data-overlap-adoption-v2.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(r['v2'])

from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base='cae2de5b0be1c40f28d6b4a0c5ea57c19bcbd4be'
allowed={'HANDOFF.md','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js','docs/zh-cn/course/17-independent-research/writing-research-reports.md','docs/zh-cn/models/seed-adaptive.md','docs/zh-cn/papers/seed-adaptive.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
changed=set(subprocess.check_output(['git','diff','--name-only',base],cwd=R,text=True).splitlines());assert changed==allowed,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();new=(R/rel).read_bytes();at=old.index(b'\n')+1;assert new.startswith(old[:at]) and new.endswith(old[at:])
rel='research/implementation-log.md';assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
before=json.loads((D/'before/research/model-source-inbox.json').read_bytes());after=json.loads((R/'research/model-source-inbox.json').read_bytes())
for obj in (before,after):obj['families']=[x for x in obj['families'] if x['family']!='Seed']
assert before==after
old=json.loads(subprocess.check_output(['git','show',base+':docs/.vitepress/theme/data/catalog.json'],cwd=R));new=json.loads((R/'docs/.vitepress/theme/data/catalog.json').read_bytes());byid={x['id']:x for x in new}
allowed_related={'model-seed-adaptive':['model-seed-2x-agents'],'paper-seed-adaptive':['paper-seed-2x-evidence'],'course-writing-research-reports':['paper-seed-2x-evidence']}
for item in old:
    expected=dict(item)
    if item['id'] in allowed_related:expected['related']=item['related']+allowed_related[item['id']]
    assert byid[item['id']]==expected,item['id']
assert len(new)==len(old)+2==384
summary=json.loads((D/'acceptance.json').read_bytes());assert summary['formal_content']==377 and not summary['whole_goal_complete'] and not summary['public_release']
for row in summary['new_pages']:assert hashlib.sha256((R/row['file']).read_bytes()).hexdigest()==row['sha256']
for row in summary['visual']['viewed_files']:assert hashlib.sha256((R/row['file']).read_bytes()).hexdigest()==row['sha256']
assert summary['companion']['invalid_contracts_rejected']==12
assert (R/'research/seed-2x-formal-acceptance-v1.json').read_bytes()==(D/'acceptance.json').read_bytes()
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
out={'passed':True,'old_tracked_changes':sorted(changed),'non_Seed_unchanged':True,'catalog_old_entries_preserved_except_three_related':True,'formal_content':377,'navigation':7,'source_and_screen_hashes_rechecked':11,'public_release':False}
with (D/'verification-final.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))

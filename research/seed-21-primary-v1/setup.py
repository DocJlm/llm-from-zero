from pathlib import Path
import hashlib
import json
import shutil
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
base = 'c889cafb14f823aa0a993264bdb9ef3122e5a2ea'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip() == base
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p = D / 'before' / rel
    p.parent.mkdir(parents=True,exist_ok=True)
    assert not p.exists()
    shutil.copyfile(R/rel,p)
for name in ['run-command.py','append-reading.py']:
    shutil.copyfile(R/'research/seed-2x-primary-v1'/name,D/name)
manifest = json.loads((R/'research/manifests/seed-2x-primary-v1.json').read_bytes())
sources = [x for x in manifest['primary_sources']+manifest['derived_files'] if '/seed2.1' in x['path']]
for row in sources:
    assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
data = {'parent_commit':base,'previous_goal_turn':'progress','goal':'active',
        'scope':'Read Seed2.1 model card, resolve adopted metric definitions, prepare original teaching increment',
        'source_manifest':'research/manifests/seed-2x-primary-v1.json','source_records_checked':len(sources),
        'source_records':sources,'text_pages_read_at_stage_start':0,'original_pages_viewed_at_stage_start':0,
        'new_formal_pages':0,'formal_content':375,'navigation':7}
(D/'start.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print({'parent':base,'source_records_checked':len(sources),'previous_goal_turn':'progress'})

from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
src=R/'research/hunyuan-image-primary-v1/candidates';dest=D/'candidates';dest.mkdir(exist_ok=True)
records=[]
for p in sorted(src.glob('*.md')):
    q=dest/p.name;assert not q.exists();q.write_bytes(p.read_bytes())
    records.append({'source':p.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'target':q.relative_to(R).as_posix()})
with (D/'candidate-before-map.json').open('x',encoding='utf8',newline='\n') as f:json.dump(records,f,ensure_ascii=False,indent=2);f.write('\n')
print({'candidate_copies':len(records),'previous_candidates_unchanged':True})

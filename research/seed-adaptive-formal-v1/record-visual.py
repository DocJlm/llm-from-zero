from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
before=json.loads((D/'visual-progress-v1.json').read_bytes());after=json.loads((D/'visual-progress-v2.json').read_bytes())
old=set(before['actually_viewed']);accepted=set(after['actually_viewed']);assert len(accepted)>=10
rows=[];counts={}
for folder,round,viewed in [('seed-adaptive-formal','before_repair',old),('seed-adaptive-formal-v2','accepted_after_repair',accepted)]:
    files=sorted((R/'output/playwright'/folder).glob('*.png'));counts[round]=len(files)
    for p in files:
        rel=p.relative_to(R).as_posix();rows.append({'path':rel,'round':round,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actually_viewed':rel in viewed})
assert all(any(x['path']==name for x in rows)for name in old|accepted)
out={'captured':len(rows),'actually_viewed':len(old|accepted),'accepted_round_captured':counts['accepted_after_repair'],
     'accepted_round_actually_viewed':len(accepted),'before_repair_viewed':len(old),'screenshots':rows,
     'observations':after['observations'],'first_round_findings':before['observations'],'not_claimed':'capturing screenshots is not the same as visually inspecting all of them'}
with(D/'visual-review.json').open('x',encoding='utf8',newline='\n')as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in out.items()if k not in ['screenshots','observations','first_round_findings']})

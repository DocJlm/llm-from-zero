from pathlib import Path
import argparse,hashlib,json,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
a=argparse.ArgumentParser();a.add_argument('label');args=a.parse_args();target=D/args.label;target.mkdir(exist_ok=False);rows=[]
for p in sorted(L.glob('*.py')):
 shutil.copyfile(p,target/p.name);rows.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(target/'source-index.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8');print({'snapshot':args.label,'files':len(rows)})

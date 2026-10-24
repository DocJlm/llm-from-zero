from pathlib import Path
import argparse,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();out=D/a.label;out.mkdir(exist_ok=False);rows=[]
for f in sorted(L.glob('*.py')):shutil.copyfile(f,out/f.name);rows.append({'path':f.relative_to(R).as_posix(),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
(out/'source-index.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8');print({'snapshot':a.label,'sources':len(rows)})

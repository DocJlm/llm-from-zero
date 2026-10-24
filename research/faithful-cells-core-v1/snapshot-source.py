from pathlib import Path
import sys,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells';dest=D/sys.argv[1];dest.mkdir(exist_ok=False)
rows=[]
for p in sorted(L.iterdir()):
    if p.is_file():
        shutil.copyfile(p,dest/p.name);rows.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(dest/'source-index.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8');print({'snapshot':str(dest),'files':len(rows)})

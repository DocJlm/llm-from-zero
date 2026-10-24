from pathlib import Path
import ast,json,hashlib,sys,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells';dest=D/sys.argv[1];dest.mkdir(exist_ok=False);rows=[]
for p in sorted(L.glob('*.py')):
    ast.parse(p.read_text(encoding='utf8'));shutil.copyfile(p,dest/p.name);rows.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(dest/'source-index.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8');print({'snapshot':str(dest),'Python_files':len(rows)})

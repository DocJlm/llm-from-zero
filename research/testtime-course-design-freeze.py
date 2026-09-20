"""One approved design freeze, no numerical experiment."""
from pathlib import Path
import hashlib, json, sys
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'research/reading/testtime-course-design-freeze.json'
NAMES = ['reading-intake.md','outline.md','fixture.json','experiment-design.md','design-handoff.md','approval.md']
def row(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
if '--verify' in sys.argv:
    d=json.loads(OUT.read_text(encoding='utf-8'))
    for r in d['products']:
        if row(ROOT/r['path'])!=r: raise ValueError(r['path'])
    print(json.dumps({'products':len(d['products']),'sha256':row(OUT)['sha256'],'verified':True}))
else:
    if OUT.exists(): raise FileExistsError(OUT)
    paths=[ROOT/'research/reading'/('testtime-course-'+n) for n in NAMES]+[Path(__file__).resolve()]
    OUT.write_text(json.dumps({'status':'approved-before-numerical-execution','products':[row(p) for p in paths]},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'products':len(paths),'sha256':row(OUT)['sha256']}))

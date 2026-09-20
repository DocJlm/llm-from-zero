"""Freeze numerical package and retained failures; hashing is not replay."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/testtime-course-numerical-freeze.json'
def row(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
if '--verify' in sys.argv:
    d=json.loads(OUT.read_text(encoding='utf-8'))
    for r in d['products']:
        if row(ROOT/r['path'])!=r:raise ValueError(r['path'])
    print(json.dumps({'verified':len(d['products']),'sha256':row(OUT)['sha256'],'model_runs':0,'report_replays':0}))
else:
    if OUT.exists():raise FileExistsError(OUT)
    dirs=['labs/64-test-time-selection','research/reading/testtime-course-behavior-v1','research/reading/testtime-course-behavior-v2']
    paths=[p for d in dirs for p in (ROOT/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    paths += [Path(__file__).resolve(),ROOT/'research/testtime-course-behavior.py',ROOT/'research/testtime-course-behavior-resume.py',ROOT/'research/reading/testtime-course-numerical-handoff.md']
    record={'scope':'author numerical complete; 1110 writing and independent/site review pending',
            'design_freeze_sha256':hashlib.sha256((ROOT/'research/reading/testtime-course-design-freeze.json').read_bytes()).hexdigest(),
            'products':[row(p) for p in sorted(paths)]}
    OUT.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'products':len(paths),'sha256':row(OUT)['sha256']}))

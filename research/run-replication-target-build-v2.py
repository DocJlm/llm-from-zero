from pathlib import Path
import subprocess,time,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication-target-build-v2';OUT.mkdir(exist_ok=False)
paths=[x['path'] for x in json.loads((ROOT/'research/replication-target-build-v1/inputs.json').read_bytes())]
inputs=[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
(OUT/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8')
argv=['npm.cmd','run','build'];start=time.perf_counter()
with (OUT/'build.stdout').open('xb') as stdout,(OUT/'build.stderr').open('xb') as stderr:
    result=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
record={'phase':'build','command':argv,'exit_code':result.returncode,'seconds':time.perf_counter()-start,
        'reason':'matrix scroll-container repair only; original 190 numeric/unit checks retained, no numerical logic changed'}
(OUT/'report.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
assert all(hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in inputs)
print(json.dumps(record));raise SystemExit(result.returncode)

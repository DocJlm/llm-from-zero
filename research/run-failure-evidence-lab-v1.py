from pathlib import Path
import hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/119-failure-evidence'
OUT=LAB/'results/reference-v1';OUT.mkdir(parents=True,exist_ok=False)
paths=[p for p in LAB.iterdir() if p.suffix in ['.py','.json']]
before=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)]
(OUT/'before-execution-sources.json').write_text(json.dumps(before,indent=2)+'\n',encoding='utf-8')
records=[]
command=[sys.executable,'-E','-s','-X','utf8',str(LAB/'interpret_v1.py'),'--input',str(LAB/'normal-scenarios-v1.json'),'--output',str(OUT/'execution')]
for phase,argv,expected in [
    ('tests',[sys.executable,'-E','-s','-X','utf8',str(LAB/'test_interpret_v1.py')],0),
    ('execution',command,0),
    ('existing-output-refusal',command,1)
]:
    old=None
    if phase=='existing-output-refusal':old={p.name:p.read_bytes() for p in (OUT/'execution').iterdir()}
    start=time.perf_counter();r=subprocess.run(argv,cwd=ROOT,capture_output=True)
    (OUT/(phase+'.stdout')).write_bytes(r.stdout);(OUT/(phase+'.stderr')).write_bytes(r.stderr)
    record={'phase':phase,'argv':argv,'exit_code':r.returncode,'expected_exit':expected,'seconds_not_benchmark':time.perf_counter()-start,'passed':r.returncode==expected}
    if old is not None:
        record['original_unchanged']=old=={p.name:p.read_bytes() for p in (OUT/'execution').iterdir()}
        record['passed'] &= record['original_unchanged'] and b'output_must_be_new' in r.stderr
    records.append(record)
    (OUT/'commands.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False),flush=True)
    if not record['passed']:raise SystemExit(1)
assert all(hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in before)

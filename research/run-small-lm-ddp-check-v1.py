from pathlib import Path
import hashlib,json,subprocess,tempfile,time
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/121-small-lm-project'
OUT=LAB/'results/ddp-cpu-v1'
OUT.mkdir(parents=True,exist_ok=False)
PY=ROOT/'.venv-dense/Scripts/python.exe'
PREP=LAB/'results/data-stage-v2/prepared'
def sha(b):return hashlib.sha256(b).hexdigest()
def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
sources=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
         for p in sorted(LAB.glob('*')) if p.is_file() and p.suffix in ['.py','.json']]
write('before-execution-sources.json',sources)
commands=[]
def group(name,extra):
    # FileStore rendezvous is isolated to this temporary directory, using fresh paths per group.
    with tempfile.TemporaryDirectory(prefix='lab121-ddp-') as td:
        store=(Path(td)/'rendezvous').as_uri()
        workers=[]
        for rank in range(2):
            argv=[str(PY),'-X','utf8',str(LAB/'train_distributed_v1.py'),'--profile','cpu_ddp_check',
                  '--prepared',str(PREP),'--expected-manifest-sha256',sha((PREP/'manifest.json').read_bytes()),
                  '--output',str(OUT/name),'--rank',str(rank),'--world-size','2','--local-rank',str(rank),'--init-method',store,*map(str,extra)]
            out=(OUT/f'{name}-rank{rank}.stdout').open('xb');err=(OUT/f'{name}-rank{rank}.stderr').open('xb')
            started=time.perf_counter()
            proc=subprocess.Popen(argv,cwd=ROOT,stdout=out,stderr=err)
            workers.append((proc,out,err,argv,started,rank))
        # The parent owns these exact processes; stop only its remaining peers after a failure.
        failure=None
        try:
            while any(p.poll() is None for p,*_ in workers):
                failures=[p.returncode for p,*_ in workers if p.poll() not in [None,0]]
                if failures:
                    failure=failures[0]
                    for p,*_ in workers:
                        if p.poll() is None:p.terminate()
                    break
                time.sleep(.2)
            for proc,out,err,argv,started,rank in workers:
                code=proc.wait(timeout=30);out.close();err.close()
                entry={'group':name,'rank':rank,'argv':argv,'exit_code':code,'process_seconds':time.perf_counter()-started}
                commands.append(entry);print(json.dumps(entry),flush=True)
                if code:failure=code
        finally:
            for proc,out,err,*_ in workers:
                if proc.poll() is None:proc.terminate();proc.wait(timeout=30)
                out.close();err.close()
        with (OUT/'commands.json').open('w',encoding='utf-8') as f:json.dump(commands,f,indent=2);f.write('\n')
        if failure is not None:raise SystemExit(failure)
group('continuous',[])
group('prefix',['--stop-after','2'])
entry=json.loads((OUT/'prefix/checkpoint-000002.json').read_bytes())
group('resumed',['--resume',OUT/'prefix/checkpoint-000002.pt','--resume-sha256',entry['sha256']])
argv=[str(PY),'-X','utf8',str(LAB/'audit_distributed_v1.py'),'--root',str(OUT),'--prepared',str(PREP),'--output',str(OUT/'audit.json')]
with (OUT/'audit.stdout').open('xb') as out,(OUT/'audit.stderr').open('xb') as err:
    result=subprocess.run(argv,cwd=OUT,stdout=out,stderr=err)
write('audit-command.json',{'argv':argv,'exit_code':result.returncode})
if result.returncode:raise SystemExit(result.returncode)
assert all(sha((ROOT/s['path']).read_bytes())==s['sha256'] for s in sources)
audit=json.loads((OUT/'audit.json').read_bytes())
assert audit['passed']
write('report.json',{'passed':True,'workers':commands,'audit_argv':argv,'sources_unchanged':True,
                     'new_updates':8,'new_target_presentations':512,'backend':'CPU Gloo','GPU_executed':False})
print(json.dumps({'passed':True,'new_updates':8,'scope':'two-rank CPU Gloo'}),flush=True)

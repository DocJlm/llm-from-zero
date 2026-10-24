from pathlib import Path
import json,hashlib,zipfile,subprocess,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/151-preserve-edits';T=R/'tmp/preserve-edits-core-v1/package-check'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p,base=R):return {'path':p.relative_to(base).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def read(p):return json.loads(p.read_bytes())
T.mkdir(parents=True,exist_ok=False);archive=T/'151-preserve-edits-core.zip';items=[]
for p in sorted(L.rglob('*')):
    if p.is_file():
        assert p.suffix not in {'.pt','.pyc','.bin','.safetensors'};items.append(rec(p,L))
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for row in items:z.write(L/row['path'],'151-preserve-edits/'+row['path'])
outside=T/'outside';outside.mkdir();root=outside.resolve()
with zipfile.ZipFile(archive) as z:
    for info in z.infolist():
        dest=(outside/info.filename).resolve();assert root in dest.parents and not dest.exists();z.extract(info,outside)
U=outside/'151-preserve-edits'
for row in items:assert rec(U/row['path'],U)==row
commands=[['build-data.py','--out','data-rebuilt'],['check-data.py','--data','data-rebuilt','--out','external-data-check'],['check-protocol.py','--data','data-rebuilt','--out','external-protocol'],['check-model.py','--out','external-model'],['check-score.py','--data','data-rebuilt','--out','external-score'],['estimate.py','--out','external-estimates']]
runs=[]
for i,args in enumerate(commands):
    log=T/f'command-{i}.log';start=time.time()
    with log.open('xb') as f:proc=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=U,stdout=f,stderr=subprocess.STDOUT)
    record={'command':args,'exit_code':proc.returncode,'seconds':time.time()-start,'log':rec(log)};runs.append(record);print(json.dumps(record,ensure_ascii=False),flush=True)
    assert proc.returncode==0,args
    if i==0:
        original={p.relative_to(L/'data-v1').as_posix():sha(p) for p in (L/'data-v1').rglob('*') if p.is_file()}
        rebuilt={p.relative_to(U/'data-rebuilt').as_posix():sha(p) for p in (U/'data-rebuilt').rglob('*') if p.is_file()}
        assert original==rebuilt
for ext,local in [('external-data-check','data-check-v2'),('external-protocol','protocol-v1'),('external-model','model-check-v1'),('external-score','score-check-v1'),('external-estimates','estimates-v1')]:
    x=read(U/ext/'result.json');y=read(L/'results'/local/'result.json')
    if ext=='external-model':
        # The initial run predates later independent score/protocol files. Functional results must match;
        # every earlier source hash remains equal, and every newly inventoried module is packaged unchanged.
        old=y.pop('sources');new=x.pop('sources');lookup={r['path']:r['sha256'] for r in new}
        assert all(lookup[r['path']]==r['sha256'] for r in old)
        assert all(sha(U/r['path'])==r['sha256'] for r in new)
    assert x==y,ext
code="import pathlib,json,spec,render,oracle,protocol,model,score; print(json.dumps({m.__name__:str(pathlib.Path(m.__file__).resolve()) for m in [spec,render,oracle,protocol,model,score]}))"
origins=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8','-c',code],cwd=U,text=True,encoding='utf8'))
assert all(U.resolve() in Path(p).parents for p in origins.values())
# Existing output must fail rather than overwrite evidence.
blocked=subprocess.run([sys.executable,'-B','-X','utf8','build-data.py','--out','data-rebuilt'],cwd=U,capture_output=True,text=True,encoding='utf8');assert blocked.returncode!=0 and 'FileExistsError' in blocked.stderr
(T/'overwrite-rejection.log').write_text(blocked.stderr,encoding='utf8')
result={'passed':True,'archive':rec(archive),'members':len(items),'member_bytes':sum(r['bytes'] for r in items),'archive_files':items,'rebuilt_data_files_equal':len(original),'six_commands':runs,'five_functional_results_equal':True,'model_source_inventory_extension_disclosed':True,'module_origins':origins,'overwrite_refused':True,'additional_model_calls':read(U/'external-model/result.json')['calls'],'scope':'Original core only; training/generation/checkpoint/file-open role workflows remain pending.'}
with (D/'package-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:result[k] for k in ['passed','members','member_bytes','rebuilt_data_files_equal','overwrite_refused']},ensure_ascii=False))

"""Check the four evidence lab downloads in isolated folders, with no model or additional voice."""
import json,platform,sys,subprocess,os,re,time
from tempfile import TemporaryDirectory
from urllib.request import build_opener,ProxyHandler
from pathlib import Path
from part11_proof import HERE,ROOT,digest,sha,read,git
from io import BytesIO
from zipfile import ZipFile
pin='e76549f0d266faf2a21d5a3cb812df18139ab6fe'
packages=['docs/public/labs/'+s for s in ['114-evidence/llm-evidence-assistant-0.1.0.dev2-local.zip','114-evidence/version-walkthrough-v2.zip','evidence-transcripts/evidence-transcripts.zip','multimodal-plan-inputs/multimodal-plan-inputs.zip']]
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')
lab='labs/114-multimodal-evidence/'
archives=[]
assert platform.system()=='Windows'
def execute(exe,*args,decode=True):
    proc=subprocess.run([str(exe),*map(str,args)],cwd=work,env=env,capture_output=True,timeout=290)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-920:])
    return json.loads(proc.stdout) if decode else proc.stdout

def service(num):
    marker=work/f'stop-{num}'
    connect=work/f'session-00{num}.json'
    cmd=[str(cli),'serve','--workspace','my-study','--connection-file',connect.name,'--stop-file',marker.name]
    if num==1:cmd.append('--initialize')
    proc=subprocess.Popen(cmd,cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(300):
            if proc.poll() is not None:break
            if connect.exists() and connect.stat().st_size>0:break
            time.sleep(.1)
        if not connect.exists():raise RuntimeError('service failed to start')
        meta=read(connect)
        origin=meta['origin']
        assert re.fullmatch(r'http://127\.0\.0\.1:\d+',origin)
        reader=build_opener(ProxyHandler({}))
        for route,value in assets.items():
            with reader.open(origin+route,timeout=10) as resp:
                assert resp.status==200 and resp.geturl()==origin+route and sha(resp.read())==value
        return meta['capability']
    finally:
        marker.touch()
        try:_,err=proc.communicate(timeout=35)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise
        if proc.returncode:raise RuntimeError(err.decode('utf8','replace')[-570:])
        connect.unlink(missing_ok=True)
with TemporaryDirectory(dir=ROOT/'tmp',prefix='evidence154-') as path:
    work=Path(path).resolve()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PIP_NO_CACHE_DIR='1',PIP_DISABLE_PIP_VERSION_CHECK='1',
             TEMP=str(work),TMP=str(work),TMPDIR=str(work),PYTHONIOENCODING='utf-8',PYTHONUTF8='1')
    env.pop('PYTHONPATH',None)
    hashes={}
    for i,k in enumerate(packages):
        raw=git(pin,k)
        with get(i) as z:
            keys=z.namelist()
            assert len(keys)==len(set(keys))==[5,6,9,37][i]
            archives.append(dict(path=k,bytes=len(raw),entries=len(keys),sha256=sha(raw)))
            for key in keys:
                assert '..' not in key and '//' not in key and re.fullmatch('[-a-zA-Z0-9_./]+',key)
                if i>=2:assert key.startswith(Path(k).stem+'/')
                rel=key.split('/',1)[1] if i>=2 else key
                if i==3 and not rel.startswith((lab,'labs/105-','labs/106-','labs/107-','labs/108-')) and '/material' not in rel:
                    if not rel.endswith(('.wav','.png','.json','.jsonl')):continue
                p=work/rel
                assert p.resolve().is_relative_to(work)
                if p.exists():
                    assert rel in ('LICENSE.md','THIRD_PARTY_NOTICES.md','START.txt')
                    continue
                p.parent.mkdir(exist_ok=True,parents=True)
                p.write_bytes(z.read(key))
                hashes[rel]=digest(p)
                if rel.endswith('.py'):assert digest(ROOT/rel)==hashes[rel]
    for item in read(work/'SHA256SUMS.json')['files']:
        assert item['sha256']==hashes[item['file']] and item['bytes']==(work/item['file']).stat().st_size
    wheels=sorted([k for k in hashes if k.endswith('.whl')])
    assert len(wheels)==2
    with ZipFile(work/next(k for k in wheels if k.startswith('llm_evidence_'))) as z:
        prefix='llm_evidence_assistant/web-v1/'
        assets={('/' if k.endswith('/index.html') else '/'+k[len(prefix):]):sha(z.read(k)) for k in z.namelist() if k.startswith(prefix)}
        assert len(assets)==4
    transcripts=[]
    for args in [[],['--clip','B5','--quote','6除以9'],['--clip','B6','--quote','6改為七']]:
        out=execute(sys.executable,'-B','-S','-X','utf8',lab+'check_transcript.py',*args,decode=False)
        transcripts.extend(json.loads(row) for row in out.splitlines())
    assert len(transcripts)==6
    execute(sys.executable,'-B','-X','utf8',lab+'build_bundle_v1.py','--output',lab+'results/bundle-v1')
    probe=execute(sys.executable,'-B','-X','utf8',lab+'probe_locators_v1.py','--bundle',lab+'results/bundle-v1','--output',lab+'results/my-probe')
    assert probe['passed'] and not probe['failed']
    print('locators',probe['checks'],flush=True)
    execute(sys.executable,'-I','-m','venv','.venv-evidence',decode=False)
    exe=work/'.venv-evidence/Scripts/python.exe'
    cli=exe.with_name('llm-evidence.exe')
    execute(exe,'-m','pip','install','--no-cache-dir','--no-compile','--only-binary=:all:','--index-url','https://pypi.org/simple',
            '-c','constraints.txt',*wheels,decode=False)
    execute(exe,'-m','pip','check',decode=False)
    deps={v['name'].lower():v['version'] for v in execute(exe,'-m','pip','list','--format=json')}
    for line in (work/'constraints.txt').read_text('utf8').splitlines():
        if '==' in line:
            name,ver=line.split('==')
            assert deps[name]==ver
    doc=execute(cli,'doctor')
    assert doc['web_assets']==4 and not doc['model_loaded'] and doc['release']['version']=='0.1.0.dev2'
    print('install checked',flush=True)
    assert service(1)!=service(2)
    print('two sessions stopped',flush=True)
    dest=lab+'results/my-version-walkthrough'
    result=execute(sys.executable,'-B','-X','utf8',lab+'version_walkthrough_v2.py','--python',exe,'--output',dest)
    assert result['passed'] and result['checks']==9 and result['commands']==26
    data=read(work/dest/'report.json')
    errors=[i for i,row in enumerate(data['commands']) if row['exit_code']]
    bad,=errors
    rejected=read(work/dest/'commands'/('%02d.stdout'%bad))
    assert rejected.get('result',rejected)['code']=='source_stale'
    assert all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
receipt=dict(pin=pin,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archives=archives,python=platform.python_version(),
             deps=deps,model_loaded=False,release=doc['release']['manifest_sha256'],assets=assets,sessions=2,checks=9,
             commands=26,rejected=bad,reason='source_stale',transcripts=transcripts,locators=probe['checks'],released=True)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as stream:
        json.dump(receipt,stream,indent=2,ensure_ascii=False,allow_nan=False)
        stream.write('\n')
print('released')

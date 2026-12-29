"""Exercise the installed Lab96 v9 UI on loopback only. No model, paid call or persistent token."""
from part11_proof import ROOT,HERE,sha,digest,read,git
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO,StringIO
from tempfile import TemporaryDirectory
from importlib.metadata import version
import base64,csv,json,os,re,shutil,subprocess,sys,tarfile

if not __debug__:raise ValueError('Enable assertions')
SELF=Path(__file__).resolve()
pin='98b85f7b64967f3dc44f05bf949aa3cee39cbe6e'
page='docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md'
path='docs/public/labs/assistant-workbook/assistant-workbook.zip'
doc=git(pin,page).decode()
snippet,=[s for s in re.findall(r'^\x60{3}powershell\n(.+?)\n\x60{3}',doc,re.M|re.S) if '$saveInput = ' in s]
raw=git(pin,path)
assert sha(raw)+'  '+path[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
dist='assistant-workbook/dist/llm_study_assistant-0.1.0.dev1'
with ZipFile(BytesIO(raw)) as z:
    assert len(z.namelist())==1057 and z.testzip() is None
    wheel=z.read(dist+'-py3-none-any.whl')
    source=z.read(dist+'.tar.gz')
assert sha(wheel)=='02bd978db6b802dd066d828313a38af830e1fb2c9efd5939037fe3bde6879a5e'
assert sha(source)=='dad8eaf155a4f49c3ba87fd9dc20def336cf5df8fec062561c59a2ed692400b1'
prefix='llm_study_assistant/'
with ZipFile(BytesIO(wheel)) as wh,tarfile.open(fileobj=BytesIO(source)) as tar:
    assert wh.testzip() is None and len(wh.namelist())==len(set(wh.namelist()))==64
    index,=[k for k in wh.namelist() if k.endswith('/RECORD')]
    seen=set()
    payload={}
    for key,tag,size in csv.reader(StringIO(wh.read(index).decode())):
        assert key not in seen and '..' not in key and not key.startswith(('/','\\'))
        seen.add(key)
        if key==index:
            assert not tag and not size
            continue
        b=wh.read(key)
        assert tag=='sha256='+base64.urlsafe_b64encode(bytes.fromhex(sha(b))).decode().rstrip('=') and int(size)==len(b)
        if key.startswith(prefix):
            src=tar.extractfile(Path(dist).name+'/src/'+key)
            assert src and src.read()==b
            payload[key]=sha(b)
    assert seen==set(wh.namelist()) and len(payload)==47
assert version('jsonschema')=='4.26.0'
pwsh=shutil.which('pwsh')
assert pwsh
with TemporaryDirectory(prefix='ui96-',dir=ROOT) as tmp:
    folder=Path(tmp).resolve(strict=True)
    assert folder.parent==ROOT
    env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    env.pop('PYTHONPATH',None)
    def run(*cmd,fail=False):
        p=subprocess.run(cmd,cwd=folder,env=env,capture_output=True,encoding='utf8',timeout=100)
        if bool(p.returncode)!=fail:raise RuntimeError((p.stdout+p.stderr)[-550:])
        return p.stderr if fail else p.stdout
    name=Path(dist).name+'-py3-none-any.whl'
    (folder/name).write_bytes(wheel)
    run(sys.executable,'-B','-m','venv','--without-pip','.reader-env')
    scripts=folder/'.reader-env/Scripts'
    libs=folder/'.reader-env/Lib/site-packages'
    run(sys.executable,'-B','-m','pip','--python',str(scripts/'python.exe'),'install','--no-index','--no-cache-dir','--no-deps','--no-compile',name)
    # Only dependencies use the existing CPU environment, after the isolated wheel's own directory.
    dependency=Path(sys.prefix)/'Lib/site-packages'
    assert (dependency/'jsonschema').is_dir() and not (dependency/'llm_study_assistant').exists()
    (libs/'local-deps.pth').write_text(str(dependency)+'\n',encoding='utf8')
    assert all(digest(libs/key)==v for key,v in payload.items())
    def cli(*args,fail=False):
        return json.loads(run(str(scripts/'llm-study.exe'),*args,'--workspace','my-study','--json',fail=fail))
    cli('init')
    for key,label in [('delivery-reading','交付章节阅读'),('other-reading','另一份阅读')]:
        cli('task','create','--task-id',key,'--title',label)
    web=SELF.with_suffix('.cjs')
    playwright=Path(sys.argv[1]).resolve(strict=True)
    assert playwright.name=='playwright'
    program="""from pathlib import Path
from llm_study_assistant.runtime import Runtime
from llm_study_assistant.server import HTTPService
import sys,json
with Runtime(Path('my-study'),writable=True) as app:
    service=HTTPService(app,port=None)
    try:
        service.start()
        print(json.dumps(dict(origin=service.origin+'/',capability=service.capability)),flush=True)
        sys.stdin.readline()
    finally:service.close()
"""
    from concurrent.futures import ThreadPoolExecutor
    latest=None
    browser=[]
    for phase,width in [('write',1280),('reopen',320),('withdraw',320)]:
        if phase=='withdraw':
            change=dict(schema_version='lab96.v1',kind='policy_update',operation_id='withdraw-demo',expected_revision=1,
                allowed_collections=[],denied_documents=[],allow_note_write=True,allow_review=True)
            (folder/'policy.json').write_text(json.dumps(change),encoding='utf8')
            assert cli('policy','update','--input','policy.json')['outcome']=='committed'
        p=subprocess.Popen([scripts/'python.exe','-I','-B','-X','utf8','-c',program],cwd=folder,env=env,stdin=subprocess.PIPE,
             stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        with ThreadPoolExecutor(max_workers=1) as reader:
            try:
                info=json.loads(reader.submit(p.stdout.readline).result(timeout=45))
                assert re.fullmatch('http://127[.]0[.]0[.]1:[0-9]+/',info['origin'])
                assert info['capability'] and info['capability']!=latest
                args=dict(info,phase=phase,width=width,previous=latest)
                latest=info['capability']
                check=subprocess.run(['node',web,playwright],cwd=folder,env=env,input=json.dumps(args).encode(),capture_output=True,timeout=135)
                if check.returncode:raise RuntimeError(check.stderr.decode('utf8','replace')[-440:])
                row=json.loads(check.stdout)
                assert row['phase']==phase and row['width']==width and not row['errors'] and row['disconnected']
                if phase=='write':
                    assert row['writes']==1 and row['limits']==[5,160,161] and row['switched']
                    note=row.pop('note')
                    operation=row.pop('operation')
                    receipt=cli('operation','--id',operation)
                    assert receipt['outcome']=='committed' and receipt['target_id']==note and receipt['result_revision']==1
                    saved=cli('note','show','--note',note)['note']
                    assert saved['title']=='恢复前先查回执' and saved['task_id']=='delivery-reading'
                    assert saved['operation_id']==operation and saved['revision']==1
                    assert saved['annotation']=='确认同一个操作，不要再保存一份。'
                    assert cli('task','create','--task-id','busy-check','--title','写锁检查',fail=True)['error_code']=='workspace_busy'
                elif phase=='reopen':
                    assert row['previousDenied'] and row['sources']==browser[0]['sources']
                    assert cli('note','show','--note',note)['note']==saved
                    assert cli('operation','--id',operation)==receipt
                else:
                    assert row['previousDenied'] and row['redacted']
                    redacted=cli('note','show','--note',note)
                    assert redacted['visibility']=='redacted' and redacted['note'] is None
                browser.append(row)
                print(phase,width,'passed',flush=True)
            finally:
                if p.poll() is None:
                    try:p.communicate(input=b'close\n',timeout=35)
                    except subprocess.TimeoutExpired:
                        p.terminate()
                        p.wait(timeout=15)
                        raise
                assert p.returncode==0
assert not folder.exists()
result=dict(pin=pin,archive=sha(raw),wheel=sha(wheel),driver=digest(SELF),browser_script=digest(web),
    helper=digest(HERE/'part11_proof.py'),python=sys.version.split()[0],jsonschema=version('jsonschema'),
    playwright=read(playwright/'package.json')['version'],views=browser,read_only_while_serving=True,
    operation_verified=True,unchanged_after_restart=True,revoked=True,temporary_released=True,model=False)
out=SELF.with_suffix('.json')
if out.exists():assert read(out)==result
else:
    with out.open('x',encoding='utf8',newline='\n') as file:file.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('verified and released')

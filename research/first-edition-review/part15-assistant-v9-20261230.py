"""Check the packaged Lab96 v9 CLI, with a temporary local workspace and no service or model."""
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
with TemporaryDirectory(prefix='cli96-',dir=ROOT) as tmp:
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
    assert cli('doctor')['workspace_present'] is False
    cli('init')
    assert cli('init',fail=True)['error_code']=='workspace_exists'
    doctor=cli('doctor')
    assert doctor['status']=='ready' and doctor['workspace_present'] and not doctor['model_contacted']
    assert doctor['package_manifest_sha256']==payload[prefix+'package-manifest.json']
    cli('task','create','--task-id','delivery-reading','--title','交付章节阅读')
    (folder/'read.ps1').write_text("$ErrorActionPreference='Stop'\n"+snippet+'\n',encoding='utf8')
    run(pwsh,'-NoProfile','-NonInteractive','-File','read.ps1')
    saved=read(folder/'save-note.json')
    assert saved['operation_id']=='delivery-cli-save' and saved['draft_id']
    receipt=cli('operation','--id',saved['operation_id'])
    assert receipt['target_id']==saved['note_id'] and receipt['outcome']=='committed' and receipt['result_revision']==1
    assert receipt==cli('note','save','--input','save-note.json')
    view=cli('note','show','--note',saved['note_id'])
    assert view['note']['revision']==1 and view['note']['title']==saved['title'] and view['note']['annotation']==saved['annotation']
    (folder/'changed.json').write_text(json.dumps(dict(saved,title='另一个标题'),ensure_ascii=False),encoding='utf8')
    conflict=cli('note','save','--input','changed.json',fail=True)['error_code']
    assert conflict=='operation_conflict',conflict
    assert receipt==cli('operation','--id',saved['operation_id']) and view==cli('note','show','--note',saved['note_id'])
assert not folder.exists()
result=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=pin,archive=sha(raw),wheel=sha(wheel),source=sha(source),
            manifest=doctor['package_manifest_sha256'],record_rows=len(seen),payload=len(payload),page=page,
            command=sha(snippet.encode()),python=sys.version.split()[0],jsonschema=version('jsonschema'),pip=version('pip'),
            doctor=doctor['status'],duplicate_init='workspace_exists',committed_revision=1,same_receipt=True,changed_request=conflict,
            temporary_released=True,dependency_scope='existing local CPU environment',model=False,server=False)
target=SELF.with_suffix('.json')
if target.exists():assert read(target)==result
else:
    with target.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('V9',len(payload),conflict,'released')

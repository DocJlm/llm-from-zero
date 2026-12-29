"""Run Lab96 reading exercises and compare the original response bytes to installed fixtures."""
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
with TemporaryDirectory(prefix='fx96-',dir=ROOT) as tmp:
    folder=Path(tmp).resolve(strict=True)
    assert folder.parent==ROOT
    env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    env.pop('PYTHONPATH',None)
    def run(*cmd,fail=False):
        p=subprocess.run(cmd,cwd=folder,env=env,capture_output=True,encoding='utf8',timeout=270)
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
    child=SELF.with_name(SELF.stem+'-run.py')
    print(run(scripts/'python.exe','-I','-B','-X','utf8',child),flush=True)
    records=read(folder/'samples.json')
    snippets=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',doc,re.S|re.M)
    assert len(snippets)==2
    (folder/'two_edits.py').write_text(snippets[1],encoding='utf8')
    edits=run(scripts/'python.exe','-I','-B','-X','utf8','two_edits.py').splitlines()
    print(edits,flush=True)
    assert edits==['save-a 2','save-a 2','save-a operation_conflict','save-b revision_conflict','2 先查原回执'],edits
    reverse=snippets[1].replace('(a, a, dict(a, annotation="补记修订号"), b)','(b, a, b, a)')
    assert reverse!=snippets[1]
    (folder/'reverse.py').write_text(reverse,encoding='utf8')
    other=run(scripts/'python.exe','-I','-B','-X','utf8','reverse.py').splitlines()
    assert other==['save-b 2','save-a revision_conflict','save-b 2','save-a revision_conflict','2 补记修订号'],other
    cli('init')
    exercise=re.findall(r'^\x60{3}powershell\n(.+?)\n\x60{3}',doc,re.S|re.M)[-2:]
    assert 'reader-fresh-question' in exercise[0] and 'reader-duplicate-key' in exercise[1]
    extra="""
if ($badExit -ne 1 -or $LASTEXITCODE -ne 1) {throw 'wrong replay or show exit'}
$okView | ConvertTo-Json -Depth 70 | Set-Content -Encoding utf8 -LiteralPath 'ok.json'
$badView | ConvertTo-Json -Depth 70 | Set-Content -Encoding utf8 -LiteralPath 'bad.json'
"""
    (folder/'exercise.ps1').write_text("$ErrorActionPreference='Stop'\n"+'\n'.join(exercise)+extra,encoding='utf8')
    run(pwsh,'-NoProfile','-NonInteractive','-File','exercise.ps1')
    good,bad=read(folder/'ok.json'),read(folder/'bad.json')
    assert good['attempt']['status']=='completed' and good['draft'] and not bad['draft']
    assert bad['attempt']['status']=='failed' and bad['check']['layers'][1]['status']=='rejected'
    assert bad['check']['candidate_sha256']==records['receipt-duplicate-key']['sha256']
    assert records['receipt-duplicate-key']['size']==81
    with ZipFile(BytesIO(wheel)) as wh:
        documents={item['doc_id']:item['text'] for item in json.loads(wh.read(prefix+'data/course-pack.json'))['documents']}
    for e in good['packet']['evidence']:
        assert eval(snippets[0],dict(document_text=documents[e['doc_id']],start=e['start'],end=e['end'],evidence_text=e['text']))
    assert good['packet']['evidence']
assert not folder.exists()
output=ROOT/'docs/.vitepress/theme/data/attempt-inspector.json'
result=dict(driver=digest(SELF),runner=digest(child),helper=digest(HERE/'part11_proof.py'),pin=pin,archive=sha(raw),wheel=sha(wheel),
    python=sys.version.split()[0],jsonschema=version('jsonschema'),pip=version('pip'),edits=edits,reverse=other,fixtures=len(records)-1,
    recomputed=True,source_count=len(good['packet']['evidence']),duplicate_bytes=81,replay_exit=1,show_exit=1,
    scripts=[sha(s.encode()) for s in [*snippets,*exercise]],temporary_released=True,model=False)
if output.exists():assert read(output)==records
else:
    with output.open('x',encoding='utf8',newline='\n') as out:out.write(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
result['projection']=digest(output)
target=SELF.with_suffix('.json')
if target.exists():assert read(target)==result
else:
    with target.open('x',encoding='utf8',newline='\n') as out:out.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('verified and released')

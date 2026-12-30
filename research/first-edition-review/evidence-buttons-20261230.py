"""Exercise the unchanged dev2 wheel UI against local, constructed responses only."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from importlib import import_module
from base64 import b64encode
import json,os,sys
from part11_proof import ROOT,HERE,git,read,sha,digest

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
PIN='a13e7379350b8a92729d393fad7025615faeb953'
ARCHIVE='docs/public/labs/114-evidence/llm-evidence-assistant-0.1.0.dev2-local.zip'
WHEEL='llm_evidence_assistant-0.1.0.dev2-py3-none-any.whl'
PREFIX='llm_evidence_assistant/web-v1/'

def test(folder,cli):
    raw=git(PIN,ARCHIVE)
    assert sha(raw)=='e7f44d8ab7c0e98c3b78db676fc3bc3febe9286ffb61e8b875c9a19b17efaca9'
    with ZipFile(BytesIO(raw)) as z:
        app=z.read(WHEEL)
    assert sha(app)=='53cd6545e576318ca7e0323c2bb41b7c7ba95eb39da847a440c78c01dbc61421'
    assets={}
    paths={}
    with ZipFile(BytesIO(app)) as z:
        for name in z.namelist():
            if not name.startswith(PREFIX):continue
            key=name[len(PREFIX):]
            assert '..' not in key and key.endswith(('.html','.svg','.css','.js'))
            file=folder/Path(key).name
            content=z.read(name)
            with file.open('xb') as out:out.write(content)
            assets[key]=sha(content)
            paths['/' if key=='index.html' else '/'+key]=file.as_posix()
    assert len(paths)==len(assets)==4
    previous=read(HERE/'browser-notices-20261230.json')['sources'][2]
    assert assets[previous['default']['file']]==previous['default']['sha256']
    answer=dict(answer_type='insufficient',claims=[],follow_up='请提供总题数。')
    config=dict(folder=folder.as_posix(),files=paths,answer=b64encode(json.dumps(answer).encode()).decode())
    script=folder/'check.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    fn=import_module('kimi-sparse').exercise
    cwd=Path.cwd()
    try:
        os.chdir(folder)
        result=fn(cli,script)
    finally:
        os.chdir(cwd)
    assert {(r['code'],r['width']) for r in result['cases']}=={(c,w) for w in (320,1280) for c in ('unauthorized','note_unavailable')}
    photos={p.name:digest(p) for p in sorted(folder.glob('*.png'))}
    assert len(photos)==8
    return dict(pin=PIN,archive=sha(raw),wheel=sha(app),assets=assets,program=digest(SELF),script=digest(JS),
                mockedAPI=True,realSave=False,modelRun=False,results=result['cases'],screens=photos)

if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='buttons-',dir=ROOT/'tmp') as t:
        result=test(Path(t),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(t).exists()
    if '--record' in sys.argv[2:]:
        with SELF.with_suffix('.json').open('xb') as out:
            out.write((json.dumps(dict(result,removed=True),ensure_ascii=False,indent=2)+'\n').encode())
    original=read(SELF.with_suffix('.json'))
    assert all(original[k]==v for k,v in result.items() if k not in ('results','screens'))
    for case in result['results']:
        print(case['width'],case['code'],case['pending'],case['after'],case['reconnect'])

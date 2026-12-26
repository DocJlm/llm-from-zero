"""Exercise the archived Lab59 entry points in a fresh folder. Leave its old report intact."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
KEY='labs/reinforcement-experiments/reinforcement-experiments.zip'
PIN='0e0e6c1195612adb68a2fad02d448e83a228fa6c903ebbab21d2833d96ac9424'
PREFIX='reinforcement-experiments/'
LAB='labs/59-advantage-estimators/'
OLD=LAB+'outputs/cpu-formal-v2'
FRESH=LAB+'outputs/my-run'
PAGE=SELF.with_name('reverse-records-20261227.json')


def sha(b):
    return sha256(b).hexdigest()


def canonical(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode())


def run(folder):
    public=ROOT/'docs/public'
    check=(public/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    assert PIN+'  '+KEY in check and sha((public/KEY).read_bytes())==PIN
    original={}
    with ZipFile(public/KEY) as z:
        for name in z.namelist():
            if not name.startswith(PREFIX):continue
            key=name[len(PREFIX):]
            if not key.startswith((LAB,'research/reading/gae-course-lab59-')):continue
            dst=folder/key
            assert dst.resolve().is_relative_to(folder) and not dst.exists()
            dst.parent.mkdir(exist_ok=True,parents=True)
            content=z.read(name)
            assert (ROOT/key).read_bytes()==content,key
            original[key]=sha(content)
            dst.write_bytes(content)
    assert len(original)==13
    calls=[]
    def command(program,*flags,error=None):
        args=[LAB+program,*flags]
        proc=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=folder,
                            capture_output=True,timeout=120)
        out,err=proc.stdout,proc.stderr
        if error is None:assert proc.returncode==0,err[-350:]
        else:assert proc.returncode!=0 and error.encode() in err,err[-350:]
        calls.append(dict(args=args,exit=proc.returncode,expectedError=error))
        return out
    def report(name):return json.loads((folder/name/'report.json').read_bytes())
    old=report(OLD)
    saved=json.loads(command('verify_saved.py',OLD))
    assert saved.pop('mode')=='saved-verification-no-backward'
    assert saved.pop('report_sha256')==original[OLD+'/report.json']
    assert saved==old['verification'] and saved['check_count']==44
    command('run_lab.py','--output-dir',FRESH)
    fresh=report(FRESH)
    assert fresh['verification']==old['verification']
    for field in ['fixture','device','dtype','threads','sources','provenance','schema','status','limits']:
        assert fresh[field]==old[field],field
    assert fresh['status']=='passed'
    if not fresh['python'].startswith('3.12.'):
        failure='Expected recorded Python 3.12 series'
    elif not fresh['torch'].startswith('2.8.'):
        failure='Expected recorded PyTorch 2.8 series'
    else:failure=None
    command('verify_saved.py',FRESH,error=failure)
    unchanged=sha((folder/FRESH/'report.json').read_bytes())
    command('run_lab.py','--output-dir',FRESH,error='FileExistsError')
    assert unchanged==sha((folder/FRESH/'report.json').read_bytes())
    for key,h in original.items():assert h==sha((folder/key).read_bytes())
    example=json.loads(PAGE.read_bytes())['advanced'][0]['advantage']
    for result in [old['results'],fresh['results']]:
        data=result['boundary']
        rows=[r for r in data['rows'] if r['lambda']=='4/5']
        assert [r['kind'] for r in rows]==['terminal','truncated']
        assert [r['advantage'] for r in rows]==example
        assert data['padding']['advantage']==[r+[0.] for r in example]
        assert data['padding']['valid_count']==4
    # An endpoint-only comparison would miss this one-field error in the stored report.
    test=folder/'copied'
    test.mkdir()
    old['results']['boundary']['rows'][1]['advantage'][0]=0.
    (test/'report.json').write_text(json.dumps(old),'utf8')
    command('verify_saved.py','copied',error='AssertionError')
    old=report(OLD)
    return dict(archive=PIN,selected=original,calls=calls,oldEnv=[old['python'],old['torch']],
                freshEnv=[fresh['python'],fresh['torch']],results=[canonical(x['results']) for x in (old,fresh)],
                equalGroups={k:value==fresh['results'][k] for k,value in old['results'].items()},
                checks=saved['check_count'],advantage=example,page=sha(PAGE.read_bytes()),
                critic=saved['critic_fit_steps'],steps=saved['optimizer_steps'])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    with TemporaryDirectory(prefix='reverse-lab59-') as tmp:
        folder=Path(tmp).resolve()
        report59=run(folder)
    assert not folder.exists()
    report59.update(program=sha(SELF.read_bytes()),released=True)
    dest=SELF.with_suffix('.json')
    data=(json.dumps(report59,indent=2,ensure_ascii=False)+'\n').encode()
    if dest.exists():assert data==dest.read_bytes()
    else:dest.write_bytes(data)
    print(report59['freshEnv'],report59['equalGroups'],report59['advantage'])

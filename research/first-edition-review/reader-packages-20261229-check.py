"""Check the transformed ZIPs using original verifiers and the archived tensor metadata."""
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys
from part11_proof import ROOT,HERE,read,digest,sha

builder=import_module('reader-packages-20261229')
SELF=Path(__file__).resolve()
LAUNCH="""import sys,runpy
from pathlib import Path
assert sys.version_info[:3]==(3,12,10)
sys.argv=sys.argv[1:]
sys.path.insert(0,str(Path(sys.argv[0]).resolve().parent))
runpy.run_path(sys.argv[0],run_name='__main__')
"""


def execute(exe,root,*args):
    # The embeddable distribution omits the script directory from sys.path.
    p=subprocess.run([exe,'-B','-X','utf8','-c',LAUNCH,*args],cwd=root,timeout=240,
                     encoding='utf8',capture_output=True)
    if p.returncode:
        raise RuntimeError((args[0],p.stderr[-750:]))
    return json.loads(p.stdout.strip().splitlines()[-1])


def reinforcement(root,exe):
    codes={}
    for n,tail in [(58,'policy-gradient-tree'),(59,'advantage-estimators'),(60,'policy-divergence')]:
        path=f'labs/{n}-'+tail
        report=path+'/outputs/cpu-formal-v'+('2' if n==59 else '1')
        data=execute(exe,root,path+'/verify_saved.py',report)
        key={58:'checks',59:'check_count',60:'core_checks'}[n]
        assert data[key]=={58:30,59:44,60:28}[n]
        codes[n]=data[key]
        print('verified',n,codes[n],flush=True)
    p='labs/64-test-time-selection/'
    base=p+'outputs/formal-v1'
    proof=execute(exe,root,p+'verify_saved.py','--run-dir',base,'--record','checked-64.json')
    assert proof==read(root/'checked-64.json') and proof['status']=='pass'
    assert proof['random_samples']==proof['model_runs']==0
    codes[64]={k:proof[k] for k in ('mechanism_groups','comparisons','events','model_runs','random_samples')}
    print('verified 64',codes[64],flush=True)
    p='labs/65-small-reward-training/'
    base=p+'results/reference-v1/'
    out=execute(exe,root,p+'check_saved.py','--run-dir',base+'main','--resume-dir',base+'resumed',
                '--output',base+'checks','--verify-only')
    assert out['status']=='saved-identities-and-logical-states-verified' and out['new_backward']==out['new_rollout']==0
    codes[65]=out['status']
    print('verified 65',codes[65],flush=True)
    return {str(k):v for k,v in codes.items()}


def systems(root):
    p=root/'labs/67-training-profiling'
    report=p/'results/reference-v1/report.json'
    assert ('OLD_REPORT_SHA = "'+digest(report)+'"') in (p/'recover_trace.py').read_text('utf8')
    reference=read(report)
    seen=0
    def compare(path,record):
        nonlocal seen
        assert path.stat().st_size==record['bytes'] and digest(path)==record['sha256'],path.name
        seen+=1
    recovery=p/'results/trace-recovery-v1'
    record=read(recovery/'report.json')
    assert record['historical_report_sha256']==digest(report)
    for item in record['artifacts_excluding_report']:
        compare(recovery/item['file'],item)
    for item in record['recovery_sources']:
        compare(root/item['path'],item)
    for label in ['T4','T8']:
        v=builder.pt_object((recovery/label/'recovered-S5.pt').read_bytes())
        assert v['recovery_sources']==record['recovery_sources']
    for path in (root/'labs').glob('7[3-6]-*/results/reference-v1/manifest.json'):
        for name,entry in read(path)['artifacts'].items():
            compare(path.parent/name,entry)
    assert len(list((root/'labs').glob('7[3-6]-*/results/reference-v1/manifest.json')))==4
    return dict(checked=seen,checkpoints=2,reference=sha(report.read_bytes()))


def check(exe):
    out,versions=builder.prepare()
    with TemporaryDirectory(prefix='reader-archives-') as directory:
        folder=Path(directory).resolve()
        for name,raw in out.items():
            base=folder/Path(name).stem
            with ZipFile(BytesIO(raw)) as archive:
                for entry in archive.infolist():
                    assert (folder/entry.filename).resolve().is_relative_to(base)
                archive.extractall(folder)
        runs=reinforcement(folder/'reinforcement-experiments',exe)
        checks=systems(folder/'training-systems')
        for name,raw in out.items():
            with ZipFile(BytesIO(raw)) as archive:
                for path in archive.namelist():
                    assert (folder/path).read_bytes()==archive.read(path),path
    assert not folder.exists()
    result=dict(pin=builder.BASE,inventory=digest(builder.INVENTORY),driver=digest(SELF),builder=digest(builder.SELF),
                archives=versions,verification=runs,systems=checks,python='3.12.10',torch='2.8.0+cpu',
                released=True,submittedToPublic=False)
    target=builder.SELF.with_suffix('.json')
    if target.exists():
        assert read(target)==result
    else:
        with target.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2,ensure_ascii=False)
            f.write('\n')
    print('systems',checks,'released')


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    check(Path(sys.argv[1]).resolve(strict=True))

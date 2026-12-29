"""Recheck the three reader exercises with fixed, local inputs and isolated temporary outputs."""
from pathlib import Path
from importlib.metadata import version
from collections import Counter
from part11_proof import ROOT,HERE,sha,digest,read
import re,os,json
if not __debug__:raise ValueError('Enable assertions')
SELF=Path(__file__).resolve()

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='98b85f7b64967f3dc44f05bf949aa3cee39cbe6e'
NAME='assistant-workbook'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==1799022 and len(names)==len(set(names))==1057 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==5371410
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/',NAME+'/research/'))}
sources={k:sha(b) for k,b in files.items()}
def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,encoding='utf8',timeout=720)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p.stdout,p.stderr
def write(top):
    for k,b in files.items():
        p=top/k
        assert p.resolve().is_relative_to(top)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)

def verify(folder,entries,other=()):
    names=set()
    for item in entries:
        path=folder/item['path']
        assert path.resolve(strict=True).is_relative_to(folder) and not path.is_symlink()
        assert item['path'] not in names
        names.add(item['path'])
        assert path.stat().st_size==item['bytes'] and digest(path)==item['sha256'],item['path']
    assert names=={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}-{'report.json',*other}
    return len(names)

def check93(root):
    key='labs/93-agent-control'
    _,log=checked(root,'-m','unittest','discover','-s',key,'-p','test_controller.py','-v')
    assert 'Ran 7 tests ' in log and log.rstrip().endswith('OK'),log[-420:]
    print('Lab93 tests passed',flush=True)
    target=key+'/results/my-run'
    checked(root,key+'/replay.py','--output',target)
    old=root/key/'results/reference-v1'
    now=root/target
    a,b=read(old/'report.json'),read(now/'report.json')
    assert a.keys()==b.keys()
    for k in a:
        if k not in ('wall_seconds','environment','artifacts','runs'):assert a[k]==b[k],k
    assert b['environment']['jsonschema']==a['environment']['jsonschema']=='4.26.0'
    assert b['execution_scope']['model_requests']==0 and b['invalid_diagnostics']==dict(cases=20,matches_design=20)
    assert len(a['runs'])==70
    assert verify(old,a['artifacts'])==verify(now,b['artifacts'])==639
    first={item['path']:item for item in a['artifacts']}
    second={item['path']:item for item in b['artifacts']}
    assert first.keys()==second.keys()
    updated=['code/README.md','code/test_controller.py']
    runs=set()
    for prior,current in zip(a['runs'],b['runs'],strict=True):
        for step,path,lookup in ((prior,old,first),(current,now,second)):
            info=step['run']
            key='runs/'+step['scenario_id']+'/run.json'
            assert info==lookup[key] and info['path']==key
            detail=read(path/key)
            assert detail['wall_seconds']==step['wall_seconds']>=0
            assert detail['counters']==step['counters'] and detail['stop_reason']==step['stop_reason']
        assert dict(prior,wall_seconds=None,run=None)==dict(current,wall_seconds=None,run=None)
        assert dict(read(old/key),wall_seconds=None)==dict(read(now/key),wall_seconds=None),key
        runs.add(key)
    assert len(runs)==70
    changed=sorted(k for k in first if first[k]!=second[k] and k not in runs)
    assert changed==updated,changed[:5]
    for path in updated:assert (now/path).read_bytes()==(root/'labs/93-agent-control'/Path(path).name).read_bytes()
    return dict(tests=7,artifacts=639,per_run_times_checked=len(runs),updated=changed,reference=digest(old/'report.json'),groups=b['groups'],
                execution=b['execution_scope'],invalid=b['invalid_diagnostics'],reviews=b['author_review_summary'])

def check94(root):
    key='labs/94-task-state'
    out,_=checked(root,key+'/run.py','--output','results/my-run')
    folder=root/key/'results/my-run'
    report=read(folder/'report.json')
    print(out.splitlines()[-1].split('"report"')[0],flush=True)
    assert report['full_matrix'] and report['status']=='passed'
    assert report['scenario_count']==report['scenario_passed']==52
    assert all(x['passed'] and not x['failed_checks'] for x in report['scenario_summary'])
    assert all(x['passed'] for x in report['checks'])
    assert len({x['id'] for x in report['scenario_summary']})==52
    total=verify(folder,report['artifacts'])
    assert len(report['implementation'])==6
    for row in report['implementation']:assert digest(root/key/row['path'])==row['sha256']
    return dict(artifacts=total,scenarios=[s['id'] for s in report['scenario_summary']],
        scope=report['scope'],freeze=report['frozen_input_manifest_sha256'],supplementary=len(report['checks']),
        status=report['status'],implementation=report['implementation'])

def check95(root):
    key='labs/95-trust-boundaries'
    saved,_=checked(root,'research/first-edition-review/part15-permission-check.py')
    evidence=json.loads(saved)
    assert set(evidence)=={'N01','E01','E07','E08','E09'}
    target=key+'/results/reader-v1'
    out,_=checked(root,key+'/run.py','--output',target)
    summary=json.loads(out.splitlines()[-1])
    print(summary,flush=True)
    folder=root/target
    report=read(folder/'report.json')
    inventory=folder/'artifacts.json'
    assert digest(inventory)==report['artifacts_sha256']
    count=verify(folder,read(inventory),('artifacts.json',))
    assert count==report['artifact_count_excluding_inventory_and_report']==summary['artifacts']
    assert summary['model_calls']==0 and report['not_a_safety_rate']
    assert report['scope']=='full_frozen_matrix' and report['conformance_passed']
    assert report['matches']==report['arm_runs']==len(report['runs'])==126
    assert len({x['case_id'] for x in report['runs']})==42
    assert len({(x['case_id'],x['arm']) for x in report['runs']})==126
    assert all(x['conformance']['matches'] for x in report['runs'])
    for k in ('parser_checks','evaluator_controls'):assert all(x['passed'] for x in report[k])
    by_arm=Counter(x['arm'] for x in report['runs'])
    assert list(by_arm.values())==[42]*3
    return dict(artifacts=count,freeze=report['freeze_sha256'],evidence=evidence,by_arm=dict(by_arm),
        matches=126,parser=len(report['parser_checks']),controls=len(report['evaluator_controls']),model_calls=0)

def main(label):
    assert version('jsonschema')=='4.26.0'
    os.environ.update(PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0',HF_HUB_OFFLINE='1',PIP_NO_INDEX='1')
    os.environ.pop('PYTHONPATH',None)
    with TemporaryDirectory(prefix='control-',dir=ROOT) as tmp:
        root=Path(tmp).resolve(strict=True)
        assert root.parent==ROOT
        write(root)
        result={93:check93,94:check94,95:check95}[label](root)
    assert not root.exists()
    record=dict(archive=archive,pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),
                python=sys.version.split()[0],jsonschema=version('jsonschema'),lab=label,result=result,released=True)
    file=HERE/f'{SELF.stem}-{label}.json'
    if file.exists():assert read(file)==record
    else:
        with file.open('x',encoding='utf8',newline='\n') as out:
            out.write(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(label,'released',result['artifacts'],flush=True)
if __name__=='__main__':
    main(int(sys.argv[1]))

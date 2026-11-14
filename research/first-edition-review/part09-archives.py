"""Replay each architecture experiment on CPU and compare its verifier on the saved and fresh outputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LABS=[
    (41,'budgets','--out',False), (43,'attention_positions','--output',True), (44,'run','--output',True),
    (49,'run','--output',True), (50,'linear_state','--output-dir',False),
    (51,'run','--output-dir',False), (52,'run','--output',False),
]


def invoke(path, folder, *args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',path,*map(str,args)],cwd=folder,
                     env=dict(os.environ,PYTHONIOENCODING='utf8',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'),
                     encoding='utf8',capture_output=True,timeout=500)
    if p.returncode:raise RuntimeError(f'{path.name}: {p.stderr[-1600:]}')
    return p


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(project,temp,number,entry,flag,report_only):
    lab=next((project/'labs').glob(f'{number}-*'))
    archived=sorted((lab/'runs').glob('*/report.json'))
    assert archived
    ref=archived[-1]
    output=temp/(str(number)+' 新运行')
    invoke(lab/(entry+'.py'),temp,flag,output)
    verification=lab/'verify_saved.py'
    ref_check=json.loads(invoke(verification,temp,ref if report_only else ref.parent).stdout)
    result=json.loads(invoke(verification,temp,output/'report.json' if report_only else output).stdout)
    if 'report' in ref_check:
        assert Path(ref_check['report']).resolve()==ref.resolve()
        assert Path(result['report']).resolve()==(output/'report.json').resolve()
        ref_check['report']=ref.relative_to(project).as_posix()
        result['report']=(output/'report.json').relative_to(temp).as_posix()
    original=json.loads(ref.read_bytes())
    observed=json.loads((output/'report.json').read_bytes())
    timing={}
    if number==52:
        timing={key:report['provenance'].pop('check_seconds') for key,report in [('archive',original),('fresh',observed)]}
    assert original==observed,number
    checker=lab/'check_examples.py'
    checks={}
    if checker.is_file():
        p=invoke(checker,temp)
        match=re.search(r'Ran (\d+) tests?',p.stderr)
        if match:
            assert p.stderr.strip().endswith('OK')
            checks={'unittest':int(match[1])}
        else:
            checks=json.loads(p.stdout)
    return dict(number=number,entry=entry+'.py',reference=ref.relative_to(project).as_posix(),
                reference_sha256=digest(ref),fresh_sha256=digest(output/'report.json'),
                reference_verification=ref_check,fresh_verification=result,checks=checks,timing=timing)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    archive=parser.parse_args().archive
    expected=json.loads((HERE/'part09-bundle.json').read_bytes())
    assert digest(archive)==expected['sha256']
    rows=[]
    with TemporaryDirectory() as tmp:
        with ZipFile(archive) as z:
            assert z.testzip() is None
            assert {n.partition('/')[2]:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==expected['members']
            z.extractall(tmp)
        project=Path(tmp)/'architecture-experiments'
        for args in LABS:
            rows.append(replay(project,Path(tmp),*args))
            print(args[0],'passed',flush=True)
        historical=project/'research/reading/moe-mtp-repair-before/labs/49-moe-mtp/verify_saved.py'
        old_report=project/'labs/49-moe-mtp/runs/cpu-fixed-v1/report.json'
        old_verification=json.loads(invoke(historical,Path(tmp),old_report).stdout)
    record=dict(python=sys.version.split()[0],scope='Extracted CPU labs; normal entry points, archived and fresh report verification.',
                archive_sha256=expected['sha256'],labs=rows,historical_moe=old_verification)
    (HERE/'part09-archives.json').write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

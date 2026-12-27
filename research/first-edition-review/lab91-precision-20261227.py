"""Test the revised Lab91 directly from the reader ZIP, using four local tokenizer files."""
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
BOOK='application-retrieval'
NAME='labs/91-grounded-answers'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def validate(parent=ROOT):
    row,=[r for r in json.loads((parent/'docs/.vitepress/application-versions.json').read_bytes())
          if r['path']==f'labs/{BOOK}/{BOOK}.zip']
    archive=parent/'docs/public'/row['path']
    assert digest(archive)==row['current']
    env={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}
    env.update(PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONUTF8='1')
    with TemporaryDirectory(prefix='a91-') as tmp:
        base=Path(tmp)
        home=base/BOOK
        with ZipFile(archive) as z:
            assert len(set(z.namelist()))==len(z.infolist())==1238
            assert all((base/p).resolve().is_relative_to(home) for p in z.namelist())
            z.extractall(base)
        lab=home/NAME
        inputs=json.loads((lab/'config.json').read_bytes())['model_files']
        assert len(inputs)==4
        for entry in inputs:
            source=ROOT/entry['path']
            dest=home/entry['path']
            assert dest.resolve().is_relative_to(home) and not dest.exists()
            assert digest(source)==entry['sha256']
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(source.read_bytes())
        def run(program,*args):
            trial=subprocess.run([sys.executable,'-B','-X','utf8',NAME+'/'+program,*args],
                                 cwd=home,env=env,capture_output=True,timeout=540)
            if trial.returncode:
                raise ValueError(program,trial.returncode,trial.stdout.decode('utf8','replace')[-350:],
                                 trial.stderr.decode('utf8','replace')[-1400:])
        run('test_answers.py','--report','tests.json')
        tests=json.loads((home/'tests.json').read_bytes())
        assert tests['successful'] and tests['tests_run']==8
        run('replay.py','--output',NAME+'/results/probe')
        ref=lab/'results/reference-v1'
        new=lab/'results/probe'
        a,b=[json.loads((p/'report.json').read_bytes()) for p in [ref,new]]
        assert a['contract_id']!=b['contract_id']
        assert a['counts']==b['counts'] and a['responses']==b['responses']
        assert a['models']==b['models'] and b['models']['forward_calls']==0
        assert len(a['requests'])==len(b['requests'])
        for x,y in zip(a['requests'],b['requests'],strict=True):
            assert {**x,'packet_id':y['packet_id']}==y
        for entry in b['responses']:
            name='checks/'+entry['fixture_id']+'.json'
            x,y=[json.loads((p/name).read_bytes()) for p in (ref,new)]
            assert x['citations']==y['citations'] and x['checks']==y['checks']
        assert json.loads((new/'checks/F20.json').read_bytes())['citations'][0]['codepoints']==[6,9]
        assert len(b['artifacts'])==171
        for line in b['artifacts']:
            item=new/line['path']
            assert item.stat().st_size==line['bytes'] and digest(item)==line['sha256']
        evidence=dict(archive=digest(archive),tests=tests['tests_run'],python=sys.version.split()[0],
                      files={n:digest(lab/n) for n in ('test_answers.py','answers.py','replay.py')},
                      tokenizerFiles=len(inputs),models=b['models'],counts=b['counts'],artifacts=171,
                      original=a['contract_id'],replay=b['contract_id'],sameChecksAndCitations=len(b['responses']))
    assert not base.exists()
    return dict(evidence,temporaryReleased=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=validate()
    receipt=SELF.with_suffix('.json')
    if not receipt.exists():
        receipt.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    assert json.loads(receipt.read_bytes())==result
    print(result)

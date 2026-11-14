"""Package the first four labs at their documented repo-relative paths and replay their entry points."""
from hashlib import sha256
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'first-four-labs'
PUBLIC = ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
LABS = ('01-one-parameter','02-model-budget','03-checkpoint-observer','04-practice-audit')


def members():
    names = ['LICENSE.md','THIRD_PARTY_NOTICES.md']
    for lab in LABS:
        names.extend(subprocess.check_output(['git','ls-files','--','labs/'+lab],cwd=ROOT,
                                             encoding='utf8').splitlines())
    return sorted(names)


def replay(file):
    with TemporaryDirectory() as tmp, ZipFile(file) as archive:
        names=members()
        assert sorted(archive.namelist())==[NAME+'/'+n for n in names] and archive.testzip() is None
        archive.extractall(tmp)
        folder=Path(tmp)/NAME
        for n in names:
            assert (folder/n).read_bytes()==(ROOT/n).read_bytes()
        def run(*args):
            return subprocess.check_output([sys.executable,'-B','-X','utf8',*args],cwd=folder)
        train=json.loads(run('labs/'+LABS[0]+'/train.py','--steps','4','--rate','0.1','--input','3','--json'))
        assert train['inference']['prediction']==5.625
        counter='labs/'+LABS[1]+'/count_model.py'
        params=[json.loads(run(counter,*opt,'--json'))['total_parameters'] for opt in ([],['--tied-embeddings'])]
        assert params==[70426624,44670976]
        pyroot=folder/'labs'/LABS[2]
        record=json.loads((pyroot/'results/reference-cpu.json').read_bytes())
        assert record['complete'] and record['script_sha256']==sha256((pyroot/'observe.py').read_bytes()).hexdigest()
        assert record['data_sha256']==sha256((pyroot/'examples.json').read_bytes()).hexdigest()
        sums=[]
        for c in record['checkpoints']:
            for lang,summary in c['by_language'].items():
                rows=[r for r in c['examples'] if r['language']==lang]
                n=sum(r['scored_tokens'] for r in rows)
                assert n==summary['scored_tokens'] and abs(sum(r['nll_sum'] for r in rows)/n-summary['mean_nll'])<1e-12
                sums.append([c['step'],lang,n])
        assert len(sums)==6
        audit=json.loads(run('labs/'+LABS[3]+'/audit.py'))
        suites={}
        for name in LABS[1:]:
            p=subprocess.run([sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','labs/'+name],
                             cwd=folder,capture_output=True,check=True)
            suites[name]=p.stderr.decode('utf8',errors='replace').splitlines()[-3:]
    return dict(sha256=sha256(file.read_bytes()).hexdigest(),bytes=file.stat().st_size,members=names,
                training_prediction=train['inference']['prediction'],parameter_counts=params,
                reference_checkpoint_counts=sums,audit=audit,unit_suites=suites,
                torch=importlib.metadata.version('torch'),transformers=importlib.metadata.version('transformers'),
                pretrained_model_runs=0)


if __name__=='__main__':
    PUBLIC.parent.mkdir(exist_ok=True,parents=True)
    with ZipFile(PUBLIC,'w') as archive:
        for n in members():
            entry=ZipInfo(NAME+'/'+n,(2026,11,14,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644 << 16
            archive.writestr(entry,(ROOT/n).read_bytes(),compress_type=ZIP_DEFLATED)
    result=replay(PUBLIC)
    (HERE/'replay.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result)

"""Replay Lab91 and Lab92 from the unchanged private reader ZIP with local tokenizer files.
Requires the CPU environment in Lab91. No installation, weight loading or inference.
"""
from part11_proof import ROOT,HERE,digest,sha,read
from pathlib import Path
from importlib.metadata import version
import os,json,re

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError("Enable assertions")

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='184a5fddfa05e83185214f1c017cc55a3268e56d'
NAME='application-retrieval'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==6212021 and len(names)==len(set(names))==1238 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(tuple(NAME+'/labs/'+str(j)+'-' for j in (87,90,91,92))) or n.startswith(NAME+'/research/application-rag') or n.startswith(NAME+'/research/reading/application-rag-eval') or n.startswith(NAME+'/research/results/application-rag-eval')}
sources={k:sha(b) for k,b in files.items()}
def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,encoding='utf8',timeout=420)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p.stdout,p.stderr
def write(top):
    for k,b in files.items():
        p=top/k
        assert p.resolve().is_relative_to(top)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)

def identity(obj):
    return sha(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def compare(lab,label):
    old=lab/'results/reference-v1'
    out=lab/'results/my-run'
    reference=read(old/'report.json')
    report=read(out/'report.json')
    assert reference.keys()==report.keys()
    mapping={}
    ids={}
    if label==91:
        assert report['contract_id']!=reference['contract_id']
        for obj,path in ((reference,old),(report,out)):
            impl=obj['contract']['implementation']
            src=path/'code/answers.py'
            assert impl==dict(path='labs/91-grounded-answers/answers.py',bytes=src.stat().st_size,sha256=digest(src))
            assert identity(obj['contract'])==obj['contract_id']
            ids[path.name]=obj['contract_id']
        assert dict(report['contract'],implementation=None)==dict(reference['contract'],implementation=None)
        mapping[report['contract_id']]=reference['contract_id']
        for req in report['requests']:
            packet='packets/'+req['request_id']+'.json'
            now,prior=read(out/packet),read(old/packet)
            for data,target in ((now,report),(prior,reference)):
                assert data['contract_id']==target['contract_id']
                assert identity({k:v for k,v in data.items() if k!='packet_id'})==data['packet_id']
            assert now['packet_id']==req['packet_id']
            mapping[now['packet_id']]=prior['packet_id']
        assert len(mapping)==len(set(mapping.values()))==23
    def norm(v):
        if isinstance(v,dict):return {k:norm(val) for k,val in v.items()}
        if isinstance(v,list):return [norm(val) for val in v]
        return mapping.get(v,v)
    for k,v in report.items():
        if k not in ('started_utc','elapsed_seconds','artifacts','contract'):assert norm(v)==reference[k],k
    def index(obj,path):
        result={}
        for entry in obj['artifacts']:
            key=entry['path']
            if label==92:
                prefix=path.relative_to(path.parents[3]).as_posix()+'/'
                assert key.startswith(prefix),key
                key=key.removeprefix(prefix)
            p=path/key
            assert p.resolve(strict=True).is_relative_to(path) and key not in result
            assert p.stat().st_size==entry['bytes'] and digest(p)==entry['sha256']
            result[key]=p
        return result
    before,after=index(reference,old),index(report,out)
    assert before.keys()==after.keys() and len(before)=={91:171,92:14}[label]
    changes={}
    for key,p in after.items():
        if p.read_bytes()==before[key].read_bytes():continue
        assert label==91,key
        group=key.split('/')[0]
        changes[group]=changes.get(group,0)+1
        if group=='code':
            assert p.name in ('answers.py','README.md','test_answers.py') and p.read_bytes()==(lab/p.name).read_bytes()
        elif group in ('packets','checks'):
            assert norm(read(p))==read(before[key]),key
        else:
            assert key=='invalid-checks.json',key
            current,previous=norm(read(p)),read(before[key])
            assert len(current)==len(previous)==16
            for a,b in zip(current,previous,strict=True):
                assert a['state_unchanged'] and a['matches_expected'] and a['state_before']==a['state_after']
                for field in ('state_before','state_after'):
                    a[field]['issued_packets'].sort()
                if a['id']=='I11':
                    assert a['status']=='output_exists' and a['detail']!=b['detail']
                    assert 'lab91-existing-' in a['detail'] and 'lab91-existing-' in b['detail']
                    assert dict(a,detail='')==dict(b,detail='')
                else:assert a==b,a['id']
    assert changes==({'code':3,'invalid-checks.json':1,'packets':22,'checks':51} if label==91 else {}),changes
    return dict(tests=8,artifacts=len(after),differences=changes,reference=digest(old/'report.json'),
                identical=len(after)-sum(changes.values()),contracts=ids)

def main():
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',
                      PYTHONHASHSEED='0',CUDA_VISIBLE_DEVICES='',TOKENIZERS_PARALLELISM='false')
    with TemporaryDirectory(prefix='ground-',dir=ROOT) as work:
        top=Path(work).resolve(strict=True)
        assert top.parent==ROOT
        write(top)
        os.environ['HF_HOME']=str(top/'hf')
        lab='labs/91-grounded-answers'
        cfg=read(top/lab/'config.json')
        assert all(version(k)==v for k,v in cfg['runtime'].items())
        assert len(cfg['model_files'])==4
        for row in cfg['model_files']:
            src=ROOT/row['path']
            dest=top/row['path']
            assert src.resolve(strict=True)==src and src.is_relative_to(ROOT/'.references')
            assert src.parent==ROOT/cfg['model']['directory'] and src.name in ('config.json','generation_config.json','tokenizer.json','tokenizer_config.json')
            assert digest(src)==row['sha256'] and row['bytes']==src.stat().st_size
            assert dest.resolve().is_relative_to(top)
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(src.read_bytes())
            assert digest(dest)==row['sha256']
        checked(top,lab+'/prepare_tokenizer.py')
        print('verified four local files',flush=True)
        checked(top,lab+'/test_answers.py','--report','research/my-lab91-tests.json')
        tests=read(top/'research/my-lab91-tests.json')
        assert tests['successful'] and tests['tests_run']==8 and not tests['failures'] and not tests['errors']
        checked(top,lab+'/replay.py','--output',lab+'/results/my-run')
        a=compare(top/lab,91)
        rep=read(top/lab/'results/my-run/report.json')
        assert rep['counts']['deliverable_responses']==0
        print('Lab91',a,flush=True)
        lab='labs/92-rag-evaluation'
        bindings=read(top/lab/'source-bindings.json')['files']
        assert len(bindings)==68
        for b in bindings:
            raw=files[b['path']]
            assert sha(raw)==b['sha256'] and len(raw)==b['bytes']
            assert (top/b['path']).read_bytes()==raw
        _,log=checked(top,'-m','unittest','discover','-s',lab,'-p','test_evaluate.py','-v')
        assert 'Ran 8 tests ' in log and log.strip().endswith('OK'),log[-750:]
        checked(top,lab+'/evaluate.py','--output','results/my-run')
        b=compare(top/lab,92)
        print('Lab92',b,flush=True)
    assert not top.exists()
    result=dict(pin=PIN,archive=archive,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),
        python=sys.version.split()[0],packages=cfg['runtime'],tokenizer=cfg['model'],bindings=len(bindings),
        assembly=a,evaluation=b,counts=rep['counts'],execution=rep['models'],temporary_released=True)
    path=SELF.with_suffix('.json')
    if path.exists():assert read(path)==result
    else:
        with path.open('x',encoding='utf8',newline='\n') as out:
            out.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('released',flush=True)

if __name__=='__main__':main()

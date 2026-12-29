"""Replay the two CPU experiments from the reader ZIP against the specified local weights.
Run with the lock-file environment on the same Windows volume as .references.
Only verified temporary hard links to model files are used. Never fetch models here.
"""
from pathlib import Path
from importlib.metadata import version
from part11_proof import ROOT,HERE,read,digest,sha
import re,json,os
SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='87e20c30ef789d861c5c4b35b74dac1c5a97a84d'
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
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(tuple(NAME+'/labs/'+str(j)+'-' for j in range(87,91))) or n.startswith(NAME+'/research/application-')}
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

def bind(lab,top):
    cfg=read(lab/'config.json')
    for name,value in cfg['runtime'].items():
        assert version(name)==value,(name,version(name),value)
    model=cfg['model']
    assert len(model['file_bindings'])==6
    identity={}
    for row in model['file_bindings']:
        k=row['path']
        orig=ROOT/k
        dest=top/k
        assert orig.resolve(strict=True)==orig and orig.is_file() and orig.parent==ROOT/model['directory']
        assert orig.is_relative_to(ROOT/'.references') and dest.resolve().is_relative_to(top)
        assert orig.stat().st_size==row['bytes'] and digest(orig)==row['sha256']
        dest.parent.mkdir(parents=True,exist_ok=True)
        identity[k]=(orig.stat().st_ino,orig.stat().st_nlink,row['sha256'])
        os.link(orig,dest)
        assert dest.samefile(orig)
    return cfg,identity


def compare_errors(new,old,path):
    rows=[(new,old)] if path.startswith('requests/') else list(zip(new,old,strict=True))
    a,b=('state_before','state_after') if path.startswith('requests/') else ('before','after')
    for x,y in rows:
        assert x[a]==x[b] and y[a]==y[b]
        assert {k:v for k,v in x.items() if k not in (a,b)}=={k:v for k,v in y.items() if k not in (a,b)}


def replay(n):
    folder={89:'89-retrieval-vectors',90:'90-fusion-reranking'}[n]
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',
                      PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0',CUDA_VISIBLE_DEVICES='')
    os.environ.pop('LLM0_LAB90_TEST_EVIDENCE',None)
    with TemporaryDirectory(dir=ROOT,prefix='ranking-') as tmp:
        top=Path(tmp).resolve(strict=True)
        assert top.parent==ROOT
        write(top)
        lab=top/'labs'/folder
        cfg,identity=bind(lab,top)
        os.environ['HF_HOME']=str(top/'hf')
        print(n,'verified',cfg['model']['id'],cfg['model']['revision'],flush=True)
        _,log=checked(top,'-m','unittest','discover','-s',str(lab.relative_to(top)),'-p','test_retrieval.py','-v')
        tests=re.findall(r'^(test_\w+) \(test_retrieval\.[^\n]+\) \.\.\.',log,re.M)
        assert len(re.findall(r'(?:^|\.\.\. )ok$',log,re.M))==7 and len(set(tests))==7,log[-760:]
        assert len(tests)==7 and 'Ran 7 tests' in log and log.strip().endswith('OK'),log[-650:]
        print(n,'tests',len(tests),flush=True)
        out=lab/'results/my-first-run'
        checked(top,str((lab/'retrieval.py').relative_to(top)),'--out',str(out.relative_to(top)))
        previous=lab/'results/reference-v1'
        old=read(previous/'report.json')
        actual=read(out/'report.json')
        stats={k:v for k,v in actual['stats'].items() if not k.endswith('seconds')}
        assert stats=={k:v for k,v in old['stats'].items() if not k.endswith('seconds')}
        assert actual.keys()==old.keys()
        for k,v in actual.items():
            if k not in ('stats','artifacts'): assert v==old[k],k
        assert len(actual['artifacts'])=={89:157,90:316}[n]
        delta={}
        counts={}
        assert {row['path'] for row in actual['artifacts']}=={row['path'] for row in old['artifacts']}
        for row in actual['artifacts']:
            k=row['path']
            new=out/k
            prior=previous/k
            assert new.resolve().is_relative_to(out) and digest(new)==row['sha256'] and new.stat().st_size==row['bytes']
            if new.read_bytes()==prior.read_bytes():continue
            delta[k]=[digest(prior),digest(new)]
            if k.startswith('inputs/'):
                assert k in ['inputs/README.md','inputs/lab90/README.md','inputs/lab90/retrieval.py','inputs/lab90/test_retrieval.py'],k
                assert new.read_bytes()==(lab/new.name).read_bytes()
            else:
                assert n==90 and k in ['invalid-results.json',*[f'requests/toy-learner-Q{i:02}-main.json' for i in [9,10,11]]],k
                compare_errors(read(new),read(prior),k)
        expected=read(HERE/'part15-reader-check.json')['results'][str(n)]
        assert sorted(delta)==sorted(expected['files_differing_from_reference']),list(delta)
        if n==90:
            assert not actual['dense_model_rerun']
            for row in read(lab/'upstream-bindings.json')['bindings']:
                p=out/'inputs/upstream'/row['path']
                assert p.stat().st_size==row['bytes'] and digest(p)==row['sha256']
            counts['upstream']=len(read(lab/'upstream-bindings.json')['bindings'])
        counts['requests']=len(actual['request_summaries' if n==89 else 'requests'])
        receipt=dict(lab=n,pin=PIN,archive=archive,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),
                     previous=digest(HERE/'part15-reader-check.json'),version=sys.version.split()[0],
                     offline=True,model=cfg['model'],runtime=actual['runtime'],stats=stats,counts=counts,tests=tests,
                     original_report=digest(previous/'report.json'),artifacts=len(actual['artifacts']),differences=delta)
    assert not top.exists()
    for k,(inode,links,h) in identity.items():
        src=ROOT/k
        assert (src.stat().st_ino,src.stat().st_nlink,digest(src))==(inode,links,h)
    receipt['released']=True
    target=SELF.with_name(SELF.stem+f'-{n}.json')
    if target.exists():assert read(target)==receipt
    else:
        with target.open('x',encoding='utf8',newline='\n') as out:
            out.write(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(n,stats,counts,len(delta),'released',flush=True)


if __name__=='__main__':
    replay(int(sys.argv[1]))

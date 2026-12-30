from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


import sys,subprocess,os,platform
from tempfile import TemporaryDirectory
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='c5bc6248607d457f881adefd4a9e6317c7dfe712'
packages=["docs/public/labs/118-controlled-comparisons/controlled-comparisons-v1.zip","docs/public/labs/missing-condition/missing-condition.zip"]
def get(i):
    key=packages[i]
    raw=git(pin,key)
    assert sha(raw)+'  '+key[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    return ZipFile(BytesIO(raw))
archives=[]
def extract(i,work,count,strip=False):
    key=packages[i]
    raw=git(pin,key)
    with get(i) as z:
        names=z.namelist()
        assert len(names)==len(set(names))==count
        archives.append(dict(path=key,bytes=len(raw),entries=len(names),sha256=sha(raw)))
        hashes={}
        for name in names:
            assert '..' not in name and '//' not in name and re.fullmatch('[-a-zA-Z0-9_./]+',name)
            if strip:assert name.startswith(Path(key).stem+'/')
            rel=name.split('/',1)[1] if strip else name
            p=work/rel
            assert p.resolve().is_relative_to(work) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read(name))
            hashes[rel]=digest(p)
            if rel.endswith(('.py','.mjs')) and (ROOT/rel).is_file():assert hashes[rel]==digest(ROOT/rel)
        return hashes

def launch(*args,stdlib=False):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH',None)
    cmd=[sys.executable,'-B','-X','utf8']+(['-S'] if stdlib else [])+list(args)
    proc=subprocess.run(cmd,cwd=work,timeout=330,env=env,capture_output=True)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-1150:])
    return proc

from collections import Counter
from itertools import product
lab='labs/118-controlled-comparisons/'
cases=read(ROOT/'docs/.vitepress/theme/data/controlled-comparisons-examples.json')
for src in cases['sources']:assert src['sha256']==digest(ROOT/src['path'])
keys=['00','01','10','11']
scores={}
for i in [0,1]:
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='compare158-') as folder:
        work=Path(folder).resolve()
        hashes=extract(i,work,[10,7][i],bool(i))
        assert read(work/lab/'author-table-v1.json')==cases['fixture']
        if i==0:
            unit=launch(lab+'test_compare_v1.py',stdlib=True)
            assert b'Ran 8 tests' in unit.stderr and b'OK' in unit.stderr
            args=[lab+'compare_v1.py','--input',lab+'author-table-v1.json','--output',lab+'results/my-comparison']
            assert 'python -X utf8 '+' '.join(args) in page
            launch(*args,stdlib=True)
            report=read(work/args[-1]/'report.json')
            assert not report['model_executed'] and not report['training_executed']
            for field in ['question','parent','rng']:assert report[field]==cases[field]
            rng=report['rng']
            assert not rng['shared_next_stream_equal'] and rng['separate_next_stream_equal']
        else:
            for hide in keys:
                examples=['00000000','11111111'] if hide=='01' else ['11001111','11111100']
                args=[lab+'missing_cell.py','--hide',hide,'--example',examples[0],'--example',examples[1]]
                if hide in ('11','01'):assert 'python -B -X utf8 '+' '.join(args) in page
                result=json.loads(launch(*args,stdlib=True).stdout)
                assert result['number_of_completions']==256
                limits={}
                for mode,weights in [('question',[1]*8),('parent',[2]*4+[1]*4)]:
                    total=sum(weights)
                    known={k:F(v) for k,v in cases[mode]['means'].items() if k!=hide}
                    dist=Counter()
                    values={}
                    for bits in product((0,1),repeat=8):
                        points=sum(a*b for a,b in zip(weights,bits,strict=True))
                        mean=F(points,total)
                        table=known|{hide:mean}
                        value=table['11']-table['10']-table['01']+table['00']
                        dist[str(value)]+=1
                        values[points]=str(value)
                        label=''.join(map(str,bits))
                        if label in examples:
                            assert result['examples'][label][mode]==dict(mean=str(mean),interaction=str(value))
                    assert result[mode]['counts']==dist and result[mode]['zero']==dist['0']
                    limits[mode]=[values[j] for j in range(total+1)]
                scores[hide]=dict(limits=limits,zero=[result[k]['zero'] for k in ('question','parent')])
        assert all(digest(work/k)==v for k,v in hashes.items())
    assert not work.exists()
assert scores['11']['zero']==[28,10] and scores['01']['limits']['question'][::8]==['3/4','-1/4']
extras=dict(pin=pin,archives=archives,assets={},scores=scores,checks=8,completions=1024,comparisons=2048,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))

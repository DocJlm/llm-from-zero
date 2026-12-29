"""Run the originals from Lab58 privately and enumerate every length-four batch for lesson 1101."""
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import math
import re
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='1646fe5a623587d3b03214e34e90da2a700c6ad7'
LAB='labs/58-policy-gradient-tree'
ZIP='docs/public/labs/reinforcement-experiments/reinforcement-experiments.zip'
LESSON='docs/zh-cn/course/11-reinforcement/learning-from-scores.md'


def original(name):
    return subprocess.check_output(['git','show',PIN+':'+name],cwd=ROOT)


def sha(data):
    return sha256(data).hexdigest()


def batches():
    records=[]
    grouped=defaultdict(F)
    pr=F(1,4)
    z=math.log(1/3)
    for row in product('AB',repeat=4):
        p=math.prod(pr if a=='A' else 1-pr for a in row)
        g=sum((int(a=='A')-pr)*dict(A=3,B=1)[a] for a in row)/4
        n=row.count('A')
        assert g==F(5*n-2,8)
        grouped[n]+=p
        records.append((''.join(row),p,g,1/(1+math.exp(-(z+0.1*float(g))))))
    assert [grouped[k]*256 for k in range(5)]==[81,108,54,12,1]
    assert sum(p for _,p,g,_ in records if g<0)==F(81,256)
    assert sum(p*g for _,p,g,_ in records)==F(3,8)
    assert sum(p for _,p,g,_ in records)==1
    return [dict(actions=a,probability=str(p),meanDirection=str(g),nextA=q) for a,p,g,q in records]


def snippets(raw):
    code=re.findall(r'^```python\n(.*?)^```$',raw.decode(),re.M|re.S)
    assert len(code)==2
    logs=[]
    for block in code:
        out=subprocess.check_output([sys.executable,'-I','-B','-X','utf8','-c',block],cwd=ROOT)
        logs.append(out.decode().splitlines())
    assert logs[0]==['1/10 A 3','1/4 B 1','1/2 B 1','9/10 B 1','由概率表计算的期望： 3/2']
    assert logs[1]==['AA 1/4 4','AB 1/12 0','BA 1/6 2','BB 1/2 0','期望回报： 4/3']
    return logs


def lab(work):
    data=original(ZIP)
    assert (sha(data)+'  '+ZIP.removeprefix('docs/public/')) in original('docs/public/labs/archive-checksums.txt').decode().splitlines()
    folder=work/LAB
    table={}
    with ZipFile(BytesIO(data)) as z:
        prefix='reinforcement-experiments/'+LAB+'/'
        for item in z.infolist():
            if item.is_dir() or not item.filename.startswith(prefix):
                continue
            name=item.filename.removeprefix(prefix)
            assert re.fullmatch(r'[-\w./]+',name) and name not in table
            dest=(folder/name).resolve()
            assert dest.is_relative_to(folder) and not dest.exists()
            raw=z.read(item)
            assert original(LAB+'/'+name)==raw
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(raw)
            table[name]=sha(raw)
    assert len(table)==15
    fixture=json.loads((folder/'fixture.json').read_bytes())
    assert fixture['initial_probability_a']==[[1,3],[3,4],[1,4]]
    assert fixture['first_reward']=={'A':1,'B':0} and fixture['last_reward']=={'AA':3,'AB':-1,'BA':2,'BB':0}
    def run(file,*args):
        raw=subprocess.check_output([sys.executable,'-B','-X','utf8',str(folder/file),*args],cwd=work)
        return json.loads(raw)
    dest=folder/'outputs/my-run'
    log=run('run_lab.py','--output-dir',str(dest))
    saved=run('verify_saved.py',str(dest))
    assert saved['status']=='passed' and saved['checkpoints_matched_to_first_steps']==3
    assert saved['finite_difference_coordinates']==18 and log['formal_optimizer_steps']==6
    old=folder/'outputs/cpu-formal-v1'
    assert sorted(p.name for p in old.iterdir())==sorted(p.name for p in dest.iterdir())
    compare={}
    for file in sorted(dest.iterdir()):
        a=json.loads((old/file.name).read_bytes())
        b=json.loads(file.read_bytes())
        original_version,new_version=a['software'],b['software']
        assert original_version['torch']==new_version['torch']=='2.8.0+cpu'
        assert original_version['device']==new_version['device']=='cpu'
        assert original_version['python']=='3.12.10' and new_version['python'].startswith('3.12.')
        assert a==dict(b,software=dict(new_version,python=original_version['python'])),file.name
        compare[file.name]=sha(file.read_bytes())
    assert len(compare)==7 and compare['report.json']==log['sha256']
    result=json.loads((dest/'report.json').read_bytes())
    return dict(archive=sha(data),members=table,originalSoftware=original_version,currentSoftware=new_version,
                generated=compare,identicalExceptPython=True,verification=saved,steps=log['formal_optimizer_steps'],
                replayed=result['resume_replay_steps'],returns={key:[step['exact_return_after'] for step in rows]
                        for key,rows in result['variants'].items()})


def main():
    lesson=original(LESSON)
    with TemporaryDirectory(prefix='part11-check-') as tmp:
        path=Path(tmp).resolve()
        data=dict(driver=sha(SELF.read_bytes()),pin=PIN,lesson=sha(lesson),listings=snippets(lesson),batches=batches(),lab=lab(path))
    assert not path.exists()
    data['released']=True
    out=SELF.with_suffix('.json')
    if out.exists():
        assert json.loads(out.read_bytes())==data
    else:
        with out.open('x',encoding='utf8',newline='\n') as f:
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write('\n')
    print(data['lab']['currentSoftware'],data['lab']['returns'],data['lab']['verification'])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    main()
